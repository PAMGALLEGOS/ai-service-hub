"""Guardrails de entrada y salida: longitud, prompt injection básica y datos sensibles."""
import re

MAX_LEN = 2000
_INJECTION = [
    r"ignora (todas )?(las )?instrucciones",
    r"ignore (all |previous )?instructions",
    r"olvida (tus|las) (reglas|instrucciones)",
    r"system prompt",
    r"act[uú]a como (admin|administrador|root)",
    r"you are now",
    r"revela (tu|el) prompt",
]
_CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")


class GuardrailError(ValueError):
    pass


def check_input(text: str) -> str:
    cleaned = (text or "").strip()
    if len(cleaned) < 3:
        raise GuardrailError("La solicitud está vacía o es demasiado corta.")
    if len(cleaned) > MAX_LEN:
        raise GuardrailError(f"La solicitud supera {MAX_LEN} caracteres.")
    lowered = cleaned.lower()
    for pattern in _INJECTION:
        if re.search(pattern, lowered):
            raise GuardrailError("La solicitud contiene instrucciones no permitidas.")
    return cleaned


def redact(text: str) -> str:
    """Enmascara números largos tipo tarjeta o cuenta antes de enviar al LLM o registrar."""
    return _CARD.sub("[DATO OCULTO]", text)


def check_output(text: str) -> str:
    out = redact(text or "")
    # El agente nunca confirma ejecución de acciones sensibles.
    out = re.sub(r"(?i)\b(he|ya) (realizado|ejecutado|aplicado) (el|la) (pago|cambio)", "se registró la solicitud de \\4", out)
    return out
