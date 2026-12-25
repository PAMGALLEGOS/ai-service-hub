import time

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from src.agents.specialists import AGENTS
from src.api.schemas import (DecisionIn, EvalBatchIn, LoadIn, IngestIn, IngestOut, LoginIn, LoginOut, QueryIn, QueryOut, ReplyIn,
                             TicketDetail, TicketOut, UserOut)
from src.core.config import get_settings
from src.core.llm_client import get_llm
from src.core.evaluation import record_baseline, record_load, run_batch
from src.core.orchestrator import add_user_message, decide_approval, process_request
from src.db.models import AuditLog, KnowledgeBase, Message, PriorityRule, Ticket, TicketHistory, User
from src.db.session import get_db
from src.rag.ingestion import ingest_document
from src.security.auth import COOKIE_NAME, create_token, get_current_user, is_admin, require_admin, verify_password
from src.security.guardrails import GuardrailError, check_input
from src.security.rate_limit import limiter
from src.utils.audit import audit
from src.utils.metrics import dashboard

router = APIRouter(prefix="/api/v1")


def _user_out(u: User) -> UserOut:
    return UserOut(id=u.id, email=u.email, full_name=u.full_name, role=u.role.name, department=u.department, country=u.country)


def _ticket_out(t: Ticket) -> TicketOut:
    out = TicketOut.model_validate(t)
    out.requester_name = t.requester.full_name if t.requester else None
    return out


def _get_visible_ticket(db: Session, user: User, code: str) -> Ticket:
    t = db.scalar(select(Ticket).where(Ticket.code == code))
    # 404 (no 403) para no revelar que el ticket de otra persona existe.
    if t is None or (not is_admin(user) and t.requester_id != user.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Ticket no encontrado")
    return t


# ---------- Salud ----------
@router.get("/health", tags=["sistema"])
def health(db: Session = Depends(get_db)) -> dict:
    s = get_settings()
    comps: dict[str, dict] = {}
    t0 = time.perf_counter()
    try:
        db.execute(text("SELECT 1"))
        comps["database"] = {"status": "ok", "latency_ms": int((time.perf_counter() - t0) * 1000)}
    except Exception as exc:  # noqa: BLE001
        comps["database"] = {"status": "error", "detail": type(exc).__name__}
    try:
        n = db.query(KnowledgeBase).count()
        comps["vector_store"] = {"status": "ok" if n else "empty", "chunks": n}
    except Exception as exc:  # noqa: BLE001
        comps["vector_store"] = {"status": "error", "detail": type(exc).__name__}
    try:
        llm = get_llm()
        comps["llm"] = {"status": "ok", "provider": llm.provider, "model": llm.model}
    except Exception as exc:  # noqa: BLE001
        comps["llm"] = {"status": "error", "detail": str(exc)[:80]}
    overall = "ok" if all(c["status"] == "ok" for c in comps.values()) else "degraded"
    return {"status": overall, "environment": s.environment, "components": comps}


# ---------- Autenticación ----------
@router.post("/auth/login", response_model=LoginOut, tags=["auth"])
@limiter.limit("10/minute")
def login(request: Request, body: LoginIn, response: Response, db: Session = Depends(get_db)) -> LoginOut:
    user = db.scalar(select(User).where(User.email == body.email.strip().lower()))
    ip = request.client.host if request.client else ""
    if not user or not user.is_active or not verify_password(body.password, user.password_hash):
        audit(db, "auth.login_failed", user.id if user else None, "auth", {"email": body.email[:120]}, ip)
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Credenciales inválidas")
    token = create_token(user)
    s = get_settings()
    response.set_cookie(COOKIE_NAME, token, httponly=True, secure=s.cookie_secure, samesite="strict", max_age=s.jwt_minutes * 60)
    audit(db, "auth.login", user.id, "auth", {}, ip)
    db.commit()
    return LoginOut(user=_user_out(user), access_token=token)


@router.post("/auth/logout", tags=["auth"])
def logout(response: Response, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    response.delete_cookie(COOKIE_NAME)
    audit(db, "auth.logout", user.id, "auth")
    db.commit()
    return {"ok": True}


@router.get("/auth/me", response_model=UserOut, tags=["auth"])
def me(user: User = Depends(get_current_user)) -> UserOut:
    return _user_out(user)


# ---------- Consulta (Router + agentes + RAG) ----------
@router.post("/query", response_model=QueryOut, tags=["solicitudes"])
@limiter.limit(lambda: get_settings().rate_limit)
def query(request: Request, body: QueryIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> QueryOut:
    try:
        clean = check_input(body.text)
    except GuardrailError as exc:
        audit(db, "guardrail.blocked", user.id, "query", {"reason": str(exc)})
        db.commit()
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))
    ticket, result = process_request(db, user, clean)
    return QueryOut(ticket=_ticket_out(ticket), reply=result["reply"], sources=result["sources"],
                    agent_key=ticket.agent_key, status=ticket.status, priority=ticket.priority,
                    confidence=ticket.confidence, rule_code=ticket.rule_code,
                    classification_ms=ticket.classification_ms, first_response_ms=ticket.first_response_ms)


# ---------- Tickets ----------
@router.get("/tickets", response_model=list[TicketOut], tags=["tickets"])
def list_tickets(status_filter: str | None = None, agent: str | None = None, limit: int = 200,
                 user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[TicketOut]:
    stmt = select(Ticket).where(Ticket.source != "eval").order_by(Ticket.id.desc()).limit(min(limit, 500))
    if not is_admin(user):
        stmt = stmt.where(Ticket.requester_id == user.id)
    if status_filter:
        stmt = stmt.where(Ticket.status == status_filter)
    if agent:
        stmt = stmt.where(Ticket.agent_key == agent)
    return [_ticket_out(t) for t in db.scalars(stmt)]


@router.get("/tickets/{code}", response_model=TicketDetail, tags=["tickets"])
def get_ticket(code: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TicketDetail:
    t = _get_visible_ticket(db, user, code)
    msgs = list(db.scalars(select(Message).where(Message.ticket_id == t.id).order_by(Message.id)))
    hist = list(db.scalars(select(TicketHistory).where(TicketHistory.ticket_id == t.id).order_by(TicketHistory.id)))
    if is_admin(user) and t.requester_id != user.id:
        audit(db, "admin.ticket_view", user.id, f"ticket:{t.code}")
        db.commit()
    base = _ticket_out(t).model_dump()
    return TicketDetail(**base, messages=msgs, history=hist)


@router.post("/tickets/{code}/messages", tags=["tickets"])
def reply_ticket(code: str, body: ReplyIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    t = _get_visible_ticket(db, user, code)
    try:
        clean = check_input(body.text)
    except GuardrailError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc))
    result = add_user_message(db, user, t, clean)
    return {"reply": result["reply"], "sources": result.get("sources", []), "status": t.status, "agent_key": t.agent_key}


@router.post("/tickets/{code}/decision", tags=["admin"])
def decide(code: str, body: DecisionIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    t = _get_visible_ticket(db, admin, code)
    try:
        decide_approval(db, admin, t, body.approve, body.note)
    except ValueError as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, str(exc))
    return {"code": t.code, "status": t.status}


# ---------- Ingesta RAG ----------
@router.post("/ingest", response_model=IngestOut, tags=["rag"])
def ingest(body: IngestIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> IngestOut:
    n = ingest_document(db, body.doc_id, body.title, body.agent_key, body.content)
    audit(db, "kb.ingest", admin.id, f"kb:{body.doc_id}", {"chunks": n})
    db.commit()
    return IngestOut(doc_id=body.doc_id, chunks=n)


@router.get("/knowledge", tags=["rag"])
def knowledge(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict]:
    seen: dict[str, dict] = {}
    for kb in db.scalars(select(KnowledgeBase).order_by(KnowledgeBase.doc_id)):
        seen.setdefault(kb.doc_id, {"doc_id": kb.doc_id, "title": kb.title, "agent_key": kb.agent_key, "chunks": 0})
        seen[kb.doc_id]["chunks"] += 1
    return list(seen.values())


# ---------- Catálogos y métricas ----------
@router.get("/agents", tags=["catálogos"])
def agents() -> list[dict]:
    return [{"key": a.key, "code": a.code, "name": a.name, "scope": a.scope} for a in AGENTS.values()]


@router.get("/rules", tags=["admin"])
def rules(admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> list[dict]:
    return [{"code": r.code, "description": r.description, "priority": r.priority, "sla_hours": r.sla_hours,
             "requires_approval": r.requires_approval} for r in db.scalars(select(PriorityRule).order_by(PriorityRule.order))]


@router.get("/metrics", tags=["admin"])
def metrics(admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    return dashboard(db)


@router.get("/audit", tags=["admin"])
def audit_logs(limit: int = 100, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> list[dict]:
    rows = db.scalars(select(AuditLog).order_by(AuditLog.id.desc()).limit(min(limit, 500)))
    return [{"id": a.id, "user_id": a.user_id, "action": a.action, "resource": a.resource, "trace_id": a.trace_id,
             "created_at": a.created_at.isoformat()} for a in rows]


# ---------- Evaluación controlada ----------
@router.post("/evals/{kind}", tags=["evaluación"])
def eval_batch(kind: str, body: EvalBatchIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    if kind not in ("router", "rag"):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Tipo de evaluación no válido")
    try:
        run = run_batch(db, kind, body.run_id, body.offset, body.limit, pause_s=body.pause_s)
    except ValueError as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(exc))
    audit(db, f"eval.{kind}.batch", admin.id, f"eval:{run.id}", {"offset": body.offset})
    db.commit()
    m = {k: v for k, v in run.metrics.items() if k != "results"}
    return {"run_id": run.id, "done": run.metrics["status"] == "done", "processed": len(run.metrics["results"]), **m}


@router.post("/evals-baseline", tags=["evaluación"])
def eval_baseline(admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    run = record_baseline(db)
    return {"run_id": run.id, **run.metrics}


@router.post("/evals-load", tags=["evaluación"])
def eval_load(body: LoadIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)) -> dict:
    run = record_load(db, body.model_dump(exclude={"notes"}), body.notes)
    return {"run_id": run.id}
