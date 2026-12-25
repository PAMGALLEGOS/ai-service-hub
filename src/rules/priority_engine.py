"""Motor de reglas determinístico y auditable.

La IA sugiere la categoría; estas reglas deciden prioridad, SLA, si se requiere aprobación
humana y si hay que pedir aclaración. Mismas entradas -> misma salida, siempre.
"""
from dataclasses import dataclass
import unicodedata

# Acciones que ningún agente puede ejecutar: siempre pasan por aprobación humana.
SENSITIVE_CATEGORIES = {"salary_change", "cost_center_change", "position_change", "payment_issue_adjustment"}
SENSITIVE_KEYWORDS = [
    "aumento de salario", "cambio de salario", "subir salario", "ajuste salarial", "modificar salario",
    "cambio de centro de costos", "centro de costo", "cambio de puesto", "cambio de posicion",
    "cambio de supervisor", "pago extraordinario", "reembolso", "transferencia", "baja del empleado",
    "modificar cuenta bancaria", "cambiar cuenta bancaria",
]


@dataclass(frozen=True)
class RuleInput:
    category_key: str | None
    agent_key: str | None
    confidence: float
    text: str
    missing_info: tuple[str, ...] = ()
    change_request: bool = False  # el usuario pide modificar algo (no solo consultar)


@dataclass(frozen=True)
class RuleDecision:
    priority: str
    sla_hours: int
    requires_approval: bool
    action: str  # resolve | clarify | escalate
    rule_code: str
    reason: str


@dataclass(frozen=True)
class Rule:
    code: str
    description: str
    priority: str
    sla_hours: int
    keywords: tuple[str, ...] = ()
    category_key: str | None = None
    requires_approval: bool = False


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c))


DEFAULT_RULES: tuple[Rule, ...] = (
    Rule("PR-001", "Pago no recibido o nómina incorrecta", "critical", 4,
         ("no me pagaron", "no recibi mi pago", "no he recibido mi pago", "no me llego el pago", "pago incompleto", "me pagaron menos", "no me depositaron", "no me llego el deposito", "no recibi el deposito", "no he recibido el deposito")),
    Rule("PR-002", "Cuenta bloqueada o sin acceso", "high", 8,
         ("bloquead", "no puedo entrar", "no puedo acceder", "sin acceso", "contrasena", "password", "no puedo iniciar sesion")),
    Rule("PR-003", "Cambio sensible de datos maestros (requiere aprobación)", "high", 24,
         tuple(SENSITIVE_KEYWORDS), requires_approval=True),
    Rule("PR-004", "Documento con fecha límite (visa, crédito, trámite)", "high", 24,
         ("urgente", "visa", "embajada", "credito", "hipoteca", "para manana", "hoy mismo")),
    Rule("PR-005", "Consulta de nómina", "medium", 24, category_key="payroll"),
    Rule("PR-006", "Solicitud de documento", "medium", 48, category_key="documents"),
    Rule("PR-007", "Incidencia de sistemas", "medium", 24, category_key="systems"),
    Rule("PR-008", "Consulta de operaciones de RH", "medium", 48, category_key="hr_operations"),
    Rule("PR-099", "Regla por defecto", "low", 72),
)


PRIORITY_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def _apply_rules(inp: RuleInput, rules: tuple[Rule, ...]) -> RuleDecision:
    """Decisión que corresponde al caso cuando ya hay un agente identificado con confianza."""
    text = normalize(inp.text)

    # Petición de cambio sobre nómina o datos de RH: siempre aprobación humana.
    if inp.change_request and inp.agent_key in ("payroll", "hr_operations"):
        return RuleDecision("high", 24, True, "escalate", "PR-003",
                            "Cambio sensible de datos maestros (requiere aprobación)")

    # Primera regla que aplica (por palabra clave y luego por categoría).
    for rule in rules:
        by_keyword = bool(rule.keywords) and any(normalize(k) in text for k in rule.keywords)
        by_category = rule.category_key is not None and rule.category_key == inp.agent_key and not rule.keywords
        is_default = not rule.keywords and rule.category_key is None
        if by_keyword or by_category or is_default:
            requires_approval = rule.requires_approval or inp.category_key in SENSITIVE_CATEGORIES
            action = "escalate" if requires_approval else "resolve"
            return RuleDecision(rule.priority, rule.sla_hours, requires_approval, action, rule.code, rule.description)
    raise RuntimeError("Sin regla por defecto")  # pragma: no cover


def evaluate(inp: RuleInput, min_confidence: float = 0.6, rules: tuple[Rule, ...] = DEFAULT_RULES) -> RuleDecision:
    # 1) Baja confianza o sin agente: no se asigna a ciegas, se pide aclaración.
    if not inp.agent_key or inp.confidence < min_confidence:
        return RuleDecision("low", 72, False, "clarify", "PR-AMB",
                            f"Confianza {inp.confidence:.2f} menor al umbral {min_confidence:.2f}")

    decision = _apply_rules(inp, rules)
    if not inp.missing_info:
        return decision

    # 2) Faltan datos: se piden, pero la urgencia del caso se conserva. Un pago no recibido
    #    sigue siendo crítico aunque falte el número de empleado. La aprobación, si aplica,
    #    se decide al volver a evaluar el caso con los datos completos.
    missing = "Falta información: " + ", ".join(inp.missing_info)
    if PRIORITY_RANK[decision.priority] > PRIORITY_RANK["medium"]:
        return RuleDecision(decision.priority, decision.sla_hours, False, "clarify", decision.rule_code,
                            f"{decision.reason}. {missing}")
    return RuleDecision("medium", 48, False, "clarify", "PR-MIS", missing)
