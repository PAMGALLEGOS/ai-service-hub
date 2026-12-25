"""Vector store en la propia base de datos (embeddings en JSON + similitud coseno).

Decisión (ADR-002): con ~20 documentos sintéticos, una tabla en PostgreSQL/SQLite evita un
servicio adicional (Qdrant/pgvector) y cuesta US$0. Camino de mejora: pgvector."""
import math

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.db.models import KnowledgeBase


def cosine(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def search(db: Session, query_vec: list[float], agent_key: str | None, top_k: int, min_score: float) -> list[tuple[KnowledgeBase, float]]:
    stmt = select(KnowledgeBase)
    if agent_key:
        stmt = stmt.where(KnowledgeBase.agent_key.in_([agent_key, "general"]))
    scored = [(row, cosine(query_vec, row.embedding or [])) for row in db.scalars(stmt)]
    scored = [(r, s) for r, s in scored if s >= min_score]
    scored.sort(key=lambda x: x[1], reverse=True)
    return scored[:top_k]
