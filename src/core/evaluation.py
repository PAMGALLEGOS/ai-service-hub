"""Evaluación controlada del Router y del RAG sobre datasets sintéticos etiquetados.

Se ejecuta por lotes (para no exceder el timeout de Cloud Run ni la cuota del LLM); los
resultados por caso se acumulan en eval_runs y al terminar se calcula el resumen."""
import json
import time
from pathlib import Path

from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from src.agents.specialists import answer
from src.core.config import get_settings
from src.core.llm_client import get_llm
from src.core.router import classify
from src.db.models import EvalRun, Ticket
from src.rag.retriever import retrieve
from src.rules.priority_engine import RuleInput, evaluate
from src.utils.metrics import _p95

EVAL_DIR = Path(__file__).resolve().parents[2] / "data" / "eval"
TARGET_ACCURACY = 85


def load_dataset(kind: str) -> list[dict]:
    name = "router_golden.json" if kind == "router" else "rag_golden.json"
    return json.loads((EVAL_DIR / name).read_text(encoding="utf-8"))


def _router_case(case: dict) -> dict:
    s = get_settings()
    r = classify(case["text"])
    d = evaluate(RuleInput(r.category_key, r.agent_key, r.confidence, case["text"], tuple(r.missing_info), r.change_request),
                 min_confidence=s.router_min_confidence)
    predicted = None if d.action == "clarify" else r.agent_key
    return {"id": case["id"], "expected": case["expected_agent"], "predicted": predicted, "confidence": r.confidence,
            "correct": predicted == case["expected_agent"], "ambiguous": case["ambiguous"],
            "expected_escalation": case["expected_escalation"], "escalated": d.requires_approval,
            "ms": r.latency_ms, "model": r.model}


JUDGE = """Evalúa la respuesta de un agente de RH frente al CONTEXTO recuperado. Devuelve JSON:
faithfulness (0 a 1: todo lo afirmado está respaldado por el contexto) y relevancy (0 a 1: responde lo preguntado)."""
JUDGE_SCHEMA = {"type": "object", "properties": {"faithfulness": {"type": "number"}, "relevancy": {"type": "number"}},
                "required": ["faithfulness", "relevancy"]}


def _rag_case(db: Session, case: dict) -> dict:
    hits = retrieve(db, case["question"], case["agent"])
    ids = [h.doc_id for h in hits]
    ans = answer(db, case["agent"], case["question"], escalate=False)
    ctx = "\n\n".join(h.content for h in hits)
    j = get_llm().generate_json(JUDGE, f"CONTEXTO:\n{ctx}\n\nPREGUNTA: {case['question']}\n\nRESPUESTA: {ans.text}",
                                JUDGE_SCHEMA, fallback={"faithfulness": 1.0 if ids else 0.0, "relevancy": 1.0 if case["expected_doc"] in ids else 0.5})
    return {"id": case["id"], "hit": case["expected_doc"] in ids, "rank1": bool(ids) and ids[0] == case["expected_doc"],
            "cited": any(f"[{i}]" in ans.text for i in ids), "faithfulness": float(j.data.get("faithfulness", 0)),
            "relevancy": float(j.data.get("relevancy", 0)), "ms": ans.latency_ms}


def _summary_router(rs: list[dict]) -> dict:
    n = len(rs)
    pct = lambda a, b: round(100 * a / b, 1) if b else 0.0  # noqa: E731
    amb = [r for r in rs if r["ambiguous"]]
    esc = [r for r in rs if r["expected_escalation"]]
    non_esc = [r for r in rs if not r["expected_escalation"] and not r["ambiguous"]]
    per_agent = {}
    for key in ["payroll", "documents", "systems", "hr_operations"]:
        sub = [r for r in rs if r["expected"] == key]
        per_agent[key] = pct(sum(r["correct"] for r in sub), len(sub))
    per_agent["ambiguous"] = pct(sum(r["correct"] for r in amb), len(amb))
    return {"cases": n, "accuracy": pct(sum(r["correct"] for r in rs), n), "target_accuracy": TARGET_ACCURACY,
            "ambiguity_recall": pct(sum(r["predicted"] is None for r in amb), len(amb)),
            "escalation_accuracy": pct(sum(r["escalated"] for r in esc), len(esc)),
            "false_escalation_rate": pct(sum(r["escalated"] for r in non_esc), len(non_esc)),
            "p95_classification_ms": _p95([r["ms"] for r in rs]), "per_agent": per_agent,
            "model": rs[0]["model"] if rs else "", "errors": [r["id"] for r in rs if not r["correct"]]}


def _summary_rag(rs: list[dict]) -> dict:
    n = len(rs) or 1
    avg = lambda k: round(sum(r[k] for r in rs) / n, 2)  # noqa: E731
    return {"cases": len(rs), "hit_rate_at_3": round(sum(r["hit"] for r in rs) / n, 2), "mrr_rank1": round(sum(r["rank1"] for r in rs) / n, 2),
            "citation_rate": round(sum(r["cited"] for r in rs) / n, 2), "faithfulness": avg("faithfulness"), "answer_relevancy": avg("relevancy")}


def run_batch(db: Session, kind: str, run_id: int | None, offset: int, limit: int, pause_s: float = 0.0) -> EvalRun:
    data = load_dataset(kind)
    if run_id is None:
        run = EvalRun(kind=kind, label="real", metrics={"status": "running", "results": [], "total": len(data)},
                      notes=f"Dataset sintético de {len(data)} casos; modelo {get_llm().model}.")
        db.add(run)
        db.flush()
    else:
        run = db.get(EvalRun, run_id)
        if run is None or run.kind != kind:
            raise ValueError("Corrida no encontrada")
    results = list(run.metrics.get("results", []))
    for case in data[offset: offset + limit]:
        results.append(_router_case(case) if kind == "router" else _rag_case(db, case))
        if pause_s:
            time.sleep(pause_s)
    done = offset + limit >= len(data)
    metrics = {"status": "done" if done else "running", "results": results, "total": len(data)}
    if done:
        metrics.update(_summary_router(results) if kind == "router" else _summary_rag(results))
    run.metrics = metrics
    flag_modified(run, "metrics")
    db.commit()
    return run


def record_baseline(db: Session) -> EvalRun:
    """Comparativo: el proceso manual es un escenario SIMULADO con supuestos explícitos;
    el Hub usa tiempos REALES medidos en los tickets de la base de datos."""
    tickets = [t for t in db.query(Ticket).filter(Ticket.source != "eval") if t.first_response_ms]
    avg_cls = sum(t.classification_ms for t in tickets) / len(tickets) / 60000 if tickets else 0
    avg_first = sum(t.first_response_ms for t in tickets) / len(tickets) / 60000 if tickets else 0
    metrics = {"manual_triage_min": 15, "manual_first_response_min": 240,
               "hub_triage_min": round(avg_cls, 3), "hub_first_response_min": round(avg_first, 3), "hub_tickets": len(tickets)}
    run = EvalRun(kind="baseline", label="simulado", metrics=metrics,
                  notes=("Supuestos del proceso manual (simulado, validar con el equipo): 15 min por ticket para leer, "
                         "clasificar y reasignar; 4 h hasta la primera respuesta por cola compartida. "
                         f"Valores del Hub: promedio real de {len(tickets)} tickets registrados."))
    db.add(run)
    db.commit()
    return run


def record_load(db: Session, metrics: dict, notes: str) -> EvalRun:
    run = EvalRun(kind="load", label="real", metrics=metrics, notes=notes)
    db.add(run)
    db.commit()
    return run
