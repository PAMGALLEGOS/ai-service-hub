"""Orquestación de una solicitud: ticket -> Router (IA) -> reglas (determinísticas) -> agente o escalamiento.
Cada paso queda en ticket_history y audit_logs con sus tiempos."""
import time
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.agents.specialists import AGENTS, answer
from src.core.config import get_settings
from src.core.router import classify
from src.db.models import ApprovalRequest, Message, Ticket, User
from src.rules.priority_engine import RuleInput, evaluate
from src.utils.audit import audit, history


def _next_code(db: Session) -> str:
    n = (db.scalar(select(func.count(Ticket.id))) or 0) + 1
    return f"ASH-{n:05d}"


def _route_and_answer(db: Session, ticket: Ticket, text: str, started: float) -> dict:
    s = get_settings()
    route = classify(text)
    ticket.classification_ms = route.latency_ms
    decision = evaluate(
        RuleInput(route.category_key, route.agent_key, route.confidence, text, tuple(route.missing_info), route.change_request),
        min_confidence=s.router_min_confidence,
    )
    ticket.category_key, ticket.agent_key, ticket.confidence = route.category_key, route.agent_key, route.confidence
    ticket.priority, ticket.sla_hours, ticket.rule_code = decision.priority, decision.sla_hours, decision.rule_code
    history(db, ticket.id, "classified", "router", {
        "agent": route.agent_key, "confidence": route.confidence, "intent": route.intent,
        "change_request": route.change_request, "model": route.model, "latency_ms": route.latency_ms})
    history(db, ticket.id, "rule_applied", "rules_engine", {
        "rule": decision.rule_code, "priority": decision.priority, "action": decision.action, "reason": decision.reason})

    sources: list[dict] = []
    if decision.action == "clarify":
        ticket.status, ticket.resolution = "needs_info", "clarification"
        if route.missing_info:
            reply = "Para atenderte necesito: " + "; ".join(route.missing_info) + ". Responde en este ticket."
        else:
            reply = ("No identifiqué con certeza tu solicitud. ¿Se trata de nómina y pagos, un documento laboral, "
                     "un problema de sistemas o un cambio de datos o de puesto? Agrega un detalle y lo asigno.")
        sender, agent_key = "system", None
    else:
        ans = answer(db, route.agent_key, text, escalate=decision.requires_approval)
        reply, sources, sender, agent_key = ans.text, ans.sources, "agent", route.agent_key
        if decision.requires_approval:
            ticket.status, ticket.resolution = "pending_approval", "escalated"
            db.add(ApprovalRequest(ticket_id=ticket.id, action=route.summary or text[:200]))
            history(db, ticket.id, "escalated", "rules_engine", {"reason": decision.reason})
        else:
            ticket.status, ticket.resolution = "resolved", "automated"
            history(db, ticket.id, "auto_resolved", AGENTS[route.agent_key].code, {"sources": [x["doc_id"] for x in sources]})
    db.add(Message(ticket_id=ticket.id, sender=sender, agent_key=agent_key, content=reply, sources=sources))
    elapsed = int((time.perf_counter() - started) * 1000)
    ticket.first_response_ms = ticket.first_response_ms or elapsed
    ticket.total_ms = elapsed if ticket.status == "resolved" else ticket.total_ms
    ticket.updated_at = datetime.now(timezone.utc)
    return {"reply": reply, "sources": sources, "decision": decision.__dict__, "route": route.__dict__}


def process_request(db: Session, user: User, text: str, source: str = "live") -> tuple[Ticket, dict]:
    started = time.perf_counter()
    ticket = Ticket(code=_next_code(db), requester_id=user.id, subject=text[:120], description=text, source=source)
    db.add(ticket)
    db.flush()
    db.add(Message(ticket_id=ticket.id, sender="user", content=text))
    history(db, ticket.id, "received", f"user:{user.id}")
    result = _route_and_answer(db, ticket, text, started)
    audit(db, "ticket.create", user.id, f"ticket:{ticket.code}", {"status": ticket.status, "agent": ticket.agent_key})
    db.commit()
    db.refresh(ticket)
    return ticket, result


def add_user_message(db: Session, user: User, ticket: Ticket, text: str) -> dict:
    """Respuesta del empleado a una aclaración: se re-clasifica con todo el contexto."""
    started = time.perf_counter()
    db.add(Message(ticket_id=ticket.id, sender="user", content=text))
    history(db, ticket.id, "user_reply", f"user:{user.id}")
    if ticket.status == "needs_info":
        ticket.description = f"{ticket.description}\n{text}"
        result = _route_and_answer(db, ticket, ticket.description, started)
    else:
        result = {"reply": "Recibimos tu mensaje; queda registrado en el ticket.", "sources": []}
        db.add(Message(ticket_id=ticket.id, sender="system", content=result["reply"]))
    audit(db, "ticket.message", user.id, f"ticket:{ticket.code}")
    db.commit()
    return result


def decide_approval(db: Session, admin: User, ticket: Ticket, approve: bool, note: str = "") -> None:
    req = db.scalar(select(ApprovalRequest).where(ApprovalRequest.ticket_id == ticket.id, ApprovalRequest.status == "pending"))
    if req is None:
        raise ValueError("El ticket no tiene aprobaciones pendientes")
    req.status = "approved" if approve else "rejected"
    req.decided_by, req.decided_at = admin.id, datetime.now(timezone.utc)
    ticket.status = "approved" if approve else "rejected"
    ticket.total_ms = int((req.decided_at - ticket.created_at.replace(tzinfo=ticket.created_at.tzinfo or timezone.utc)).total_seconds() * 1000)
    msg = ("Un especialista aprobó tu solicitud; el cambio se aplicará en el sistema de RH por el equipo responsable."
           if approve else "Un especialista revisó tu solicitud y no fue aprobada.") + (f" Nota: {note}" if note else "")
    db.add(Message(ticket_id=ticket.id, sender="admin", content=msg))
    history(db, ticket.id, req.status, f"admin:{admin.id}", {"note": note})
    audit(db, f"approval.{req.status}", admin.id, f"ticket:{ticket.code}", {"note": note})
    db.commit()
