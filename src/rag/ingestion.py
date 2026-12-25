"""Ingesta: documento -> chunks por párrafo -> embeddings -> tabla knowledge_base (idempotente por doc_id)."""
from pathlib import Path

from sqlalchemy import delete
from sqlalchemy.orm import Session

from src.core.llm_client import get_llm
from src.db.models import KnowledgeBase

MAX_CHUNK = 900


def chunk_text(text: str, max_len: int = MAX_CHUNK) -> list[str]:
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    chunks: list[str] = []
    current = ""
    for p in paragraphs:
        if current and len(current) + len(p) + 2 > max_len:
            chunks.append(current)
            current = p
        else:
            current = f"{current}\n\n{p}" if current else p
    if current:
        chunks.append(current)
    return chunks


def ingest_document(db: Session, doc_id: str, title: str, agent_key: str, text: str) -> int:
    chunks = chunk_text(text)
    if not chunks:
        raise ValueError("Documento vacío")
    vectors = get_llm().embed([f"{title}\n{c}" for c in chunks])
    db.execute(delete(KnowledgeBase).where(KnowledgeBase.doc_id == doc_id))
    for i, (c, v) in enumerate(zip(chunks, vectors)):
        db.add(KnowledgeBase(doc_id=doc_id, title=title, agent_key=agent_key, chunk_index=i, content=c, embedding=v))
    db.commit()
    return len(chunks)


def parse_markdown_doc(path: Path) -> tuple[str, str, str, str]:
    """Formato: primera línea '# Título', segunda 'agent: <key>', resto contenido."""
    lines = path.read_text(encoding="utf-8").splitlines()
    title = lines[0].lstrip("# ").strip()
    agent_key = lines[1].split(":", 1)[1].strip()
    body = "\n".join(lines[2:]).strip()
    return path.stem, title, agent_key, body


def ingest_folder(db: Session, folder: Path) -> int:
    total = 0
    for path in sorted(folder.glob("*.md")):
        doc_id, title, agent_key, body = parse_markdown_doc(path)
        total += ingest_document(db, doc_id, title, agent_key, body)
    return total
