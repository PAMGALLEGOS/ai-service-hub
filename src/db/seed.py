"""Datos 100 % sintéticos: roles, usuarios demo, agentes, categorías, reglas y base de conocimiento."""
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.agents.specialists import AGENTS
from src.core.config import get_settings
from src.db.models import Agent, Base, Category, PriorityRule, Role, User
from src.db.session import engine
from src.rag.ingestion import ingest_folder
from src.rules.priority_engine import DEFAULT_RULES
from src.security.auth import hash_password

KB_DIR = Path(__file__).resolve().parents[2] / "data" / "knowledge"

DEMO_USERS = [
    ("admin@servicehub.demo", "Ana Admin (demo)", "admin", "Shared Services", "MX"),
    ("laura.empleado@servicehub.demo", "Laura Gómez (demo)", "employee", "Finanzas", "MX"),
    ("carlos.empleado@servicehub.demo", "Carlos Ruiz (demo)", "employee", "Ventas", "CO"),
]


def init_db() -> None:
    Base.metadata.create_all(engine)


def seed(db: Session) -> None:
    s = get_settings()
    if db.scalar(select(Role).limit(1)) is None:
        db.add_all([Role(name="employee", description="Empleado: crea y consulta solo sus tickets"),
                    Role(name="admin", description="Shared Services: ve todo, aprueba y monitorea")])
        db.flush()
    roles = {r.name: r for r in db.scalars(select(Role))}
    for email, name, role, dept, country in DEMO_USERS:
        if db.scalar(select(User).where(User.email == email)) is None:
            db.add(User(email=email, full_name=name, role_id=roles[role].id, department=dept, country=country,
                        password_hash=hash_password(s.demo_password)))
    for spec in AGENTS.values():
        if db.scalar(select(Agent).where(Agent.key == spec.key)) is None:
            db.add(Agent(code=spec.code, key=spec.key, name=spec.name, description=spec.scope))
    db.flush()
    for spec in AGENTS.values():
        if db.scalar(select(Category).where(Category.key == spec.key)) is None:
            agent = db.scalar(select(Agent).where(Agent.key == spec.key))
            db.add(Category(key=spec.key, name=spec.name.replace(" Agent", ""), agent_id=agent.id))
    for i, r in enumerate(DEFAULT_RULES):
        if db.scalar(select(PriorityRule).where(PriorityRule.code == r.code)) is None:
            db.add(PriorityRule(code=r.code, description=r.description, category_key=r.category_key,
                                keywords=list(r.keywords), priority=r.priority, sla_hours=r.sla_hours,
                                requires_approval=r.requires_approval, order=i))
    db.commit()
    from src.db.models import KnowledgeBase
    from src.core.llm_client import get_llm
    first = db.scalar(select(KnowledgeBase).limit(1))
    dims = len(get_llm().embed(["dimension check"])[0])
    if KB_DIR.exists() and (first is None or len(first.embedding or []) != dims):
        ingest_folder(db, KB_DIR)  # idempotente: re-indexa si cambió el proveedor de embeddings
