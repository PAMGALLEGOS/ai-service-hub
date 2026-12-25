"""Punto de entrada: FastAPI sirve la API (/api/v1) y el frontend exportado (web/out) en un solo servicio."""
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from starlette.staticfiles import StaticFiles

from src.api.routes import router
from src.core.config import get_settings
from src.db.seed import init_db, seed
from src.db.session import SessionLocal
from src.security.rate_limit import limiter
from src.utils.logger import get_logger, trace_id_var

log = get_logger("ash.api")
ROOT = Path(__file__).resolve().parents[2]


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if get_settings().seed_demo_data:
        with SessionLocal() as db:
            seed(db)
    log.info("startup_complete")
    yield


app = FastAPI(title="AI Service Hub API", version="1.0.0", lifespan=lifespan,
              description="Mesa de servicio inteligente de Shared Services: Router + 4 agentes + RAG. Datos 100 % sintéticos.")
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000"], allow_credentials=True,
                   allow_methods=["GET", "POST"], allow_headers=["*"])


@app.middleware("http")
async def trace_and_headers(request: Request, call_next):
    tid = request.headers.get("x-trace-id") or uuid.uuid4().hex[:16]
    trace_id_var.set(tid)
    try:
        response = await call_next(request)
    except Exception:
        log.exception("unhandled_error", extra={"path": request.url.path})
        response = JSONResponse({"detail": "Error interno", "trace_id": tid}, status_code=500)
    response.headers["x-trace-id"] = tid
    response.headers["x-content-type-options"] = "nosniff"
    response.headers["x-frame-options"] = "DENY"
    response.headers["referrer-policy"] = "strict-origin-when-cross-origin"
    return response


app.include_router(router)

static = ROOT / get_settings().static_dir
if static.exists():
    app.mount("/_next", StaticFiles(directory=static / "_next"), name="next-assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        candidate = (static / path).resolve()
        if path and candidate.is_relative_to(static.resolve()):
            for c in (candidate, candidate.with_suffix(".html"), candidate / "index.html"):
                if c.is_file():
                    return FileResponse(c)
        if path.startswith("api/"):
            return JSONResponse({"detail": "No encontrado"}, status_code=404)
        if not path:
            return FileResponse(static / "index.html")
        not_found = static / "404.html"
        return FileResponse(not_found if not_found.exists() else static / "index.html", status_code=404)
