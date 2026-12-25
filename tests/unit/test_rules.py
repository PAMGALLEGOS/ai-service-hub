import pytest

from src.rules.priority_engine import RuleInput, evaluate, normalize


def ri(agent, text, conf=0.9, missing=(), change=False):
    return RuleInput(agent, agent, conf, text, tuple(missing), change)


def test_normalize_strips_accents():
    assert normalize("Nómina ÁRBOL") == "nomina arbol"


def test_low_confidence_asks_clarification():
    d = evaluate(ri("payroll", "algo", conf=0.4))
    assert d.action == "clarify" and d.rule_code == "PR-AMB"


def test_no_agent_asks_clarification():
    assert evaluate(ri(None, "hola", conf=0.95)).action == "clarify"


def test_missing_info_asks_clarification():
    d = evaluate(ri("documents", "necesito una carta", missing=["destinatario"]))
    assert d.action == "clarify" and d.rule_code == "PR-MIS"


@pytest.mark.parametrize("text", ["No me pagaron la quincena", "No me llegó el depósito"])
def test_missing_info_keeps_critical_priority(text):
    d = evaluate(ri("payroll", text, missing=["número de empleado"]))
    assert (d.priority, d.sla_hours, d.rule_code, d.action) == ("critical", 4, "PR-001", "clarify")
    assert "número de empleado" in d.reason


def test_missing_info_on_sensitive_change_keeps_priority_and_asks_first():
    d = evaluate(ri("hr_operations", "Quiero cambiar mi centro de costos", missing=["fecha efectiva"], change=True))
    assert (d.priority, d.sla_hours, d.rule_code, d.action, d.requires_approval) == ("high", 24, "PR-003", "clarify", False)


def test_payment_not_received_is_critical():
    d = evaluate(ri("payroll", "No me pagaron la quincena"))
    assert (d.priority, d.sla_hours, d.rule_code, d.action) == ("critical", 4, "PR-001", "resolve")


def test_locked_account_is_high():
    assert evaluate(ri("systems", "Mi cuenta está bloqueada")).rule_code == "PR-002"


def test_salary_change_keyword_requires_approval():
    d = evaluate(ri("hr_operations", "Solicito un aumento de salario para mi equipo"))
    assert d.requires_approval and d.action == "escalate"


@pytest.mark.parametrize("agent", ["payroll", "hr_operations"])
def test_change_request_requires_approval(agent):
    d = evaluate(ri(agent, "quiero modificar algo", change=True))
    assert d.requires_approval and d.rule_code == "PR-003"


def test_change_request_on_systems_does_not_escalate():
    assert evaluate(ri("systems", "cambiar mi foto", change=True)).action == "resolve"


@pytest.mark.parametrize("agent,code", [("payroll", "PR-005"), ("documents", "PR-006"), ("systems", "PR-007"), ("hr_operations", "PR-008")])
def test_category_rules(agent, code):
    assert evaluate(ri(agent, "consulta general")).rule_code == code


def test_deterministic():
    inp = ri("payroll", "No me pagaron")
    assert evaluate(inp) == evaluate(inp)


def test_default_rule():
    assert evaluate(ri("otro", "texto")).rule_code == "PR-099"
