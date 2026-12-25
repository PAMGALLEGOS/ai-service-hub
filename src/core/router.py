"""Router inteligente: el LLM identifica intención y categoría con salida JSON validada."""
from dataclasses import dataclass

from src.core.llm_client import get_llm, mock_classify

AGENT_KEYS = ["payroll", "documents", "systems", "hr_operations"]

ROUTER_SYSTEM = """Eres el Router de un centro de servicios compartidos de Recursos Humanos.
Clasifica la solicitud del empleado en UN agente:
- payroll: nómina, pagos, depósitos, deducciones, recibos, impuestos, aguinaldo, bonos, horas extra.
- documents: cartas laborales, constancias salariales, certificados o comprobantes de empleo.
- systems: errores de sistemas, accesos, contraseñas, cuentas bloqueadas, VPN, correo, portal.
- hr_operations: cambios de salario, centro de costos, puesto, supervisor, datos del empleado, movimientos organizacionales.
confidence: 0 a 1. Si la solicitud es vaga o mezcla temas sin uno principal, usa confidence < 0.6 y agent_key "none".
change_request: true si el empleado pide MODIFICAR algo (salario, puesto, supervisor, centro de costos, datos, cuenta bancaria); false si solo pregunta.
missing_info: datos imprescindibles que faltan para atenderla (lista vacía si no falta nada).
summary: asunto corto (máx. 8 palabras)."""

ROUTER_SCHEMA = {
    "type": "object",
    "properties": {
        "agent_key": {"type": "string", "enum": AGENT_KEYS + ["none"]},
        "intent": {"type": "string"},
        "confidence": {"type": "number"},
        "change_request": {"type": "boolean"},
        "missing_info": {"type": "array", "items": {"type": "string"}},
        "summary": {"type": "string"},
    },
    "required": ["agent_key", "intent", "confidence", "change_request", "missing_info", "summary"],
}


@dataclass
class RouteResult:
    agent_key: str | None
    category_key: str | None
    intent: str
    confidence: float
    change_request: bool
    missing_info: list[str]
    summary: str
    latency_ms: int
    tokens: int
    model: str


def classify(text: str) -> RouteResult:
    fallback = mock_classify(text)
    res = get_llm().generate_json(ROUTER_SYSTEM, f"Solicitud: {text}", ROUTER_SCHEMA, fallback)
    d = res.data
    agent = d.get("agent_key") if d.get("agent_key") in AGENT_KEYS else None
    conf = float(d.get("confidence") or 0.0)
    conf = max(0.0, min(1.0, conf))
    return RouteResult(
        agent_key=agent, category_key=agent, intent=str(d.get("intent", ""))[:80], confidence=conf,
        change_request=bool(d.get("change_request")), missing_info=[str(x)[:80] for x in (d.get("missing_info") or [])][:3],
        summary=str(d.get("summary") or text[:60])[:120], latency_ms=res.latency_ms,
        tokens=res.input_tokens + res.output_tokens, model=res.model,
    )
