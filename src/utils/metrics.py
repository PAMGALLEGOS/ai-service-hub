"""Indicadores del dashboard calculados desde la base de datos (nunca valores fijos en el frontend)."""
from collections import Counter
from statistics import mean

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.models import EvalRun, Ticket


def _pct(n: int, d: int) -> float:
    return round(100 * n / d, 1) if d else 0.0


def _p95(values: list[int]) -> int:
    if not values:
        return 0
    v = sorted(values)
    return v[min(len(v) - 1, int(round(0.95 * (len(v) - 1))))]


def dashboard(db: Session) -> dict:
    tickets = list(db.scalars(select(Ticket).where(Ticket.source != "eval")))
    total = len(tickets)
    res = Counter(t.resolution for t in tickets)
    by_agent = Counter(t.agent_key or "sin_asignar" for t in tickets)
    by_status = Counter(t.status for t in tickets)
    by_priority = Counter(t.priority for t in tickets)
    cls = [t.classification_ms for t in tickets if t.classification_ms]
    first = [t.first_response_ms for t in tickets if t.first_response_ms]
    agents = {}
    for key in ["payroll", "documents", "systems", "hr_operations"]:
        ts = [t for t in tickets if t.agent_key == key]
        agents[key] = {
            "tickets": len(ts),
            "automated_pct": _pct(sum(1 for t in ts if t.resolution == "automated"), len(ts)),
            "escalated_pct": _pct(sum(1 for t in ts if t.resolution == "escalated"), len(ts)),
            "avg_first_response_ms": int(mean([t.first_response_ms for t in ts if t.first_response_ms] or [0])),
            "p95_first_response_ms": _p95([t.first_response_ms for t in ts if t.first_response_ms]),
        }
    days = Counter(t.created_at.date().isoformat() for t in tickets)
    evals = {}
    for kind in ["router", "rag", "load", "baseline"]:
        runs = db.scalars(select(EvalRun).where(EvalRun.kind == kind).order_by(EvalRun.id.desc()).limit(20))
        run = next((x for x in runs if x.metrics.get("status", "done") == "done"), None)
        if run:
            summary = {k: v for k, v in run.metrics.items() if k != "results"}
            evals[kind] = {"label": run.label, "metrics": summary, "notes": run.notes, "at": run.created_at.isoformat()}
    return {
        "label": "real",
        "total_tickets": total,
        "open_tickets": sum(by_status[s] for s in ("received", "needs_info", "pending_approval")),
        "automated_pct": _pct(res["automated"], total),
        "escalated_pct": _pct(res["escalated"], total),
        "clarification_pct": _pct(res["clarification"], total),
        "avg_classification_ms": int(mean(cls or [0])),
        "p95_classification_ms": _p95(cls),
        "avg_first_response_ms": int(mean(first or [0])),
        "p95_first_response_ms": _p95(first),
        "by_agent": dict(by_agent),
        "by_status": dict(by_status),
        "by_priority": dict(by_priority),
        "per_agent": agents,
        "trend": [{"date": d, "tickets": n} for d, n in sorted(days.items())],
        "evaluations": evals,
    }
