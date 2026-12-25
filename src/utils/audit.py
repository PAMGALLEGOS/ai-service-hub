from sqlalchemy.orm import Session

from src.db.models import AuditLog, TicketHistory
from src.utils.logger import get_logger, trace_id_var

log = get_logger("ash.audit")


def audit(db: Session, action: str, user_id: int | None = None, resource: str = "", detail: dict | None = None, ip: str = "") -> None:
    db.add(AuditLog(user_id=user_id, action=action, resource=resource, detail=detail or {}, trace_id=trace_id_var.get(), ip=ip))
    log.info(action, extra={"user_id": user_id, "resource": resource})


def history(db: Session, ticket_id: int, event: str, actor: str, detail: dict | None = None) -> None:
    db.add(TicketHistory(ticket_id=ticket_id, event=event, actor=actor, detail=detail or {}))
