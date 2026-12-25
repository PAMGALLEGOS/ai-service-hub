from dataclasses import dataclass

from sqlalchemy.orm import Session

from src.core.config import get_settings
from src.core.llm_client import get_llm
from src.rag.vector_store import search


@dataclass
class Retrieved:
    doc_id: str
    title: str
    content: str
    score: float


def retrieve(db: Session, query: str, agent_key: str | None) -> list[Retrieved]:
    s = get_settings()
    qv = get_llm().embed([query])[0]
    hits = search(db, qv, agent_key, s.rag_top_k, s.rag_min_score)
    return [Retrieved(r.doc_id, r.title, r.content, round(score, 3)) for r, score in hits]
