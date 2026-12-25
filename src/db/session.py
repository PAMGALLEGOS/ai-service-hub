from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from src.core.config import get_settings

_settings = get_settings()
_url = _settings.database_url
if _url.startswith("postgres://"):
    _url = _url.replace("postgres://", "postgresql+psycopg://", 1)
elif _url.startswith("postgresql://"):
    _url = _url.replace("postgresql://", "postgresql+psycopg://", 1)

# Supabase "Transaction pooler" (PgBouncer) no admite prepared statements: se desactivan.
_kwargs = {"check_same_thread": False} if _url.startswith("sqlite") else {"prepare_threshold": None}
engine = create_engine(_url, connect_args=_kwargs, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
