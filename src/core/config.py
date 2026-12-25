"""Configuración centralizada: todo viene de variables de entorno (nunca del código)."""
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AI Service Hub"
    environment: str = "local"
    database_url: str = "sqlite:///./ash.db"

    # LLM: "gemini" en despliegue; "mock" para pruebas y carga sin consumir cuota.
    llm_provider: str = "mock"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash"
    gemini_embedding_model: str = "gemini-embedding-001"
    llm_timeout_s: float = 20.0

    jwt_secret: str = "change-me-local-only"
    jwt_minutes: int = 60
    cookie_secure: bool = False

    router_min_confidence: float = 0.6
    rag_min_score: float = 0.15
    rag_top_k: int = 3
    rate_limit: str = "30/minute"

    seed_demo_data: bool = True
    demo_password: str = "SoloLocal-Demo1"
    static_dir: str = "web/out"


@lru_cache
def get_settings() -> Settings:
    return Settings()
