"""Los 4 agentes especializados comparten una clase; solo cambian su rol y su base de conocimiento.

Regla de oro: ningún agente ejecuta pagos, cambios de salario ni cambios de datos maestros.
Solo informan con la base de conocimiento o registran una solicitud para aprobación humana."""
from dataclasses import dataclass

from sqlalchemy.orm import Session

from src.core.llm_client import get_llm
from src.rag.retriever import Retrieved, retrieve
from src.security.guardrails import check_output


@dataclass(frozen=True)
class AgentSpec:
    key: str
    code: str
    name: str
    scope: str


AGENTS: dict[str, AgentSpec] = {
    "payroll": AgentSpec("payroll", "AGENT-01", "Payroll Agent",
                         "nómina, pagos, deducciones, recibos de nómina y conceptos salariales"),
    "documents": AgentSpec("documents", "AGENT-02", "Document Agent",
                           "cartas laborales, constancias salariales y certificados de empleo"),
    "systems": AgentSpec("systems", "AGENT-03", "Systems Agent",
                         "errores de sistemas, problemas de acceso, cuentas bloqueadas e incidencias técnicas"),
    "hr_operations": AgentSpec("hr_operations", "AGENT-04", "HR Operations Agent",
                               "cambios de salario, centro de costos, posición, supervisor, datos de empleados y movimientos organizacionales"),
}

SYSTEM_TEMPLATE = """Eres {name} ({code}) del AI Service Hub de Shared Services. Atiendes solo: {scope}.
Reglas obligatorias:
- Responde en español, claro y breve (máximo 6 líneas), con pasos concretos.
- Usa ÚNICAMENTE el CONTEXTO. Si no alcanza, dilo y explica que un especialista dará seguimiento.
- Nunca ejecutes ni prometas pagos, cambios de salario o cambios de datos: no tienes esa facultad.
- No inventes montos, fechas ni políticas. No pidas contraseñas.
- Termina citando las fuentes usadas entre corchetes, por ejemplo [KB-PAY-01]."""


@dataclass
class AgentAnswer:
    agent_key: str
    text: str
    sources: list[dict]
    latency_ms: int
    tokens: int


def _fallback_answer(spec: AgentSpec, hits: list[Retrieved], escalate: bool) -> str:
    if escalate:
        return (f"Soy {spec.name}. Tu solicitud implica un cambio sensible, así que la registré para "
                "aprobación de un especialista humano. Te avisaremos en este ticket cuando se resuelva.")
    if not hits:
        return (f"Soy {spec.name}. No encontré información suficiente en la base de conocimiento; "
                "un especialista dará seguimiento a tu ticket.")
    best = hits[0]
    snippet = best.content.split("\n\n")[0][:500]
    return f"Soy {spec.name}. {snippet} [{best.doc_id}]"


def answer(db: Session, agent_key: str, question: str, escalate: bool) -> AgentAnswer:
    spec = AGENTS[agent_key]
    hits = retrieve(db, question, agent_key)
    sources = [{"doc_id": h.doc_id, "title": h.title, "score": h.score} for h in hits]
    context = "\n\n".join(f"[{h.doc_id}] {h.title}\n{h.content}" for h in hits) or "(sin contexto)"
    instruction = (
        "La solicitud requiere aprobación humana: explica que quedó registrada para aprobación y qué "
        "información o documentos ayudarán al especialista. NO digas que el cambio se hizo."
        if escalate else "Responde la solicitud con el contexto."
    )
    prompt = f"CONTEXTO:\n{context}\n\nSOLICITUD DEL EMPLEADO:\n{question}\n\nINSTRUCCIÓN: {instruction}"
    res = get_llm().generate_text(SYSTEM_TEMPLATE.format(**spec.__dict__), prompt,
                                  fallback=_fallback_answer(spec, hits, escalate))
    return AgentAnswer(agent_key, check_output(res.text), sources, res.latency_ms, res.input_tokens + res.output_tokens)
