"""Wrapper del proveedor LLM. "gemini" usa la API de Google; "mock" es determinístico
para pruebas unitarias y de carga (no consume cuota ni dinero)."""
import json
import zlib
import math
import re
import time
from collections import Counter
from dataclasses import dataclass, field

from src.core.config import get_settings
from src.rules.priority_engine import normalize
from src.utils.logger import get_logger

log = get_logger("ash.llm")


@dataclass
class LLMResult:
    text: str
    latency_ms: int
    input_tokens: int = 0
    output_tokens: int = 0
    model: str = ""
    data: dict = field(default_factory=dict)


class LLMError(RuntimeError):
    pass


# ---------- Mock determinístico (palabras clave) ----------
_KEYWORDS = {
    "payroll": ["nomina", "pago", "deposito", "recibo", "deduccion", "descuento", "isr", "impuesto", "aguinaldo",
                "prima", "quincena", "horas extra", "bono", "salario neto", "salario bruto", "imss", "pagaron",
                "vacaciones pagadas", "finiquito", "retencion", "cfdi"],
    "documents": ["carta", "constancia", "certificado", "laboral", "documento", "comprobante de empleo",
                  "antiguedad", "carta de trabajo", "visa", "embajada", "credito", "referencia laboral"],
    "systems": ["sistema", "contrasena", "password", "bloquead", "acceso", "error", "vpn", "correo",
                "portal", "login", "iniciar sesion", "no carga", "pantalla", "usuario", "aplicacion", "laptop"],
    "hr_operations": ["centro de costo", "supervisor", "jefe", "puesto", "posicion", "cambio de area",
                      "promocion", "aumento", "organigrama", "transferencia", "alta", "baja", "datos personales",
                      "direccion", "estado civil", "beneficiario", "movimiento"],
}
_CHANGE = ["cambiar", "cambio", "modificar", "actualizar", "aumento", "subir", "ajustar", "transferir", "mover",
           "reasignar", "corregir mi", "dar de baja"]


def mock_classify(text: str) -> dict:
    t = normalize(text)
    scores = {k: sum(1 for w in words if w in t) for k, words in _KEYWORDS.items()}
    best = max(scores, key=scores.get)
    total = sum(scores.values())
    if total == 0:
        return {"agent_key": None, "category_key": None, "intent": "desconocida", "confidence": 0.2,
                "missing_info": [], "change_request": False, "summary": text[:80]}
    confidence = round(min(0.95, 0.55 + 0.4 * scores[best] / total), 2)
    if sorted(scores.values())[-2] == scores[best]:
        confidence = 0.5  # empate: ambiguo
    change = any(w in t for w in _CHANGE) and best in ("payroll", "hr_operations")
    return {"agent_key": best, "category_key": best, "intent": f"consulta_{best}", "confidence": confidence,
            "missing_info": [], "change_request": change, "summary": text[:80]}


def mock_embed(text: str, dims: int = 256) -> list[float]:
    """Embedding de bolsa de palabras con hashing (solo para pruebas)."""
    vec = [0.0] * dims
    for tok, n in Counter(re.findall(r"[a-z0-9]{3,}", normalize(text))).items():
        vec[zlib.crc32(tok.encode()) % dims] += float(n)
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


# ---------- Cliente ----------
class LLMClient:
    def __init__(self) -> None:
        self.s = get_settings()
        self.provider = self.s.llm_provider
        self._client = None
        if self.provider == "gemini":
            if not self.s.gemini_api_key:
                raise LLMError("GEMINI_API_KEY no configurada")
            from google import genai

            self._client = genai.Client(api_key=self.s.gemini_api_key)

    @property
    def model(self) -> str:
        return self.s.gemini_model if self.provider == "gemini" else "mock"

    def generate_json(self, system: str, prompt: str, schema: dict, fallback: dict) -> LLMResult:
        start = time.perf_counter()
        if self.provider != "gemini":
            data = fallback
            return LLMResult(json.dumps(data, ensure_ascii=False), int((time.perf_counter() - start) * 1000), model="mock", data=data)
        from google.genai import types

        try:
            resp = self._client.models.generate_content(
                model=self.s.gemini_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system, temperature=0.0,
                    response_mime_type="application/json", response_json_schema=schema,
                ),
            )
            data = json.loads(resp.text)
        except Exception as exc:  # noqa: BLE001 - se registra y se usa el respaldo determinístico
            log.warning("llm_json_fallback", extra={"error": str(exc)[:200]})
            data = dict(fallback, llm_fallback=True)
            return LLMResult(json.dumps(data), int((time.perf_counter() - start) * 1000), model="fallback", data=data)
        return self._result(resp, start, data=data)

    def generate_text(self, system: str, prompt: str, fallback: str) -> LLMResult:
        start = time.perf_counter()
        if self.provider != "gemini":
            return LLMResult(fallback, int((time.perf_counter() - start) * 1000), model="mock")
        from google.genai import types

        try:
            resp = self._client.models.generate_content(
                model=self.s.gemini_model, contents=prompt,
                config=types.GenerateContentConfig(system_instruction=system, temperature=0.2),
            )
            return self._result(resp, start, text=resp.text or fallback)
        except Exception as exc:  # noqa: BLE001
            log.warning("llm_text_fallback", extra={"error": str(exc)[:200]})
            return LLMResult(fallback, int((time.perf_counter() - start) * 1000), model="fallback")

    def embed(self, texts: list[str]) -> list[list[float]]:
        if self.provider != "gemini":
            return [mock_embed(t) for t in texts]
        from google.genai import types

        resp = self._client.models.embed_content(
            model=self.s.gemini_embedding_model, contents=texts,
            config=types.EmbedContentConfig(output_dimensionality=768),
        )
        return [list(e.values) for e in resp.embeddings]

    def _result(self, resp, start: float, text: str | None = None, data: dict | None = None) -> LLMResult:
        usage = getattr(resp, "usage_metadata", None)
        res = LLMResult(
            text=text if text is not None else (resp.text or ""),
            latency_ms=int((time.perf_counter() - start) * 1000),
            input_tokens=getattr(usage, "prompt_token_count", 0) or 0,
            output_tokens=getattr(usage, "candidates_token_count", 0) or 0,
            model=self.s.gemini_model, data=data or {},
        )
        log.info("llm_call", extra={"model": res.model, "latency_ms": res.latency_ms,
                                    "input_tokens": res.input_tokens, "output_tokens": res.output_tokens})
        return res


_client: LLMClient | None = None


def get_llm() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client


def reset_llm() -> None:
    global _client
    _client = None
