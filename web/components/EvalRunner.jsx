"use client";
import { useState } from "react";
import { FlaskConical, Play } from "lucide-react";
import { api } from "@/lib/api";
import { ErrorBox } from "./ui";

// Ejecuta la evaluación por lotes (respeta el timeout de Cloud Run y la cuota del LLM).
const PLANS = {
  router: { label: "Evaluar Router (50 casos)", total: 50, limit: 8, pause: 4 },
  rag: { label: "Evaluar RAG (12 casos)", total: 12, limit: 3, pause: 4 },
};

export default function EvalRunner({ onDone }) {
  const [state, setState] = useState({});
  const [error, setError] = useState("");
  const run = async (kind) => {
    const p = PLANS[kind];
    setError(""); setState((s) => ({ ...s, [kind]: 0 }));
    try {
      let runId = null, offset = 0, done = false;
      while (!done) {
        const r = await api(`/evals/${kind}`, { method: "POST", body: { run_id: runId, offset, limit: p.limit, pause_s: p.pause } });
        runId = r.run_id; offset += p.limit; done = r.done;
        setState((s) => ({ ...s, [kind]: r.processed }));
      }
      if (kind === "router") await api("/evals-baseline", { method: "POST" });
      onDone?.();
    } catch (e) { setError(e.message); }
    finally { setState((s) => ({ ...s, [kind]: undefined })); }
  };
  return (
    <div className="card mb-8 p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2 text-sm"><FlaskConical size={16} className="text-violet-soft" />Pruebas controladas sobre datasets sintéticos etiquetados</div>
        <div className="flex gap-2">
          {Object.entries(PLANS).map(([k, p]) => (
            <button key={k} className="btn btn-ghost" disabled={state[k] !== undefined} onClick={() => run(k)}>
              <Play size={14} />{state[k] !== undefined ? `${state[k]}/${p.total}…` : p.label}
            </button>))}
        </div>
      </div>
      {Object.entries(state).filter(([, v]) => v !== undefined).map(([k, v]) => (
        <div key={k} className="mt-3 h-1.5 overflow-hidden rounded-full bg-white/5"><div className="h-full bg-gradient-to-r from-violet to-electric transition-all" style={{ width: `${(100 * v) / PLANS[k].total}%` }} /></div>))}
      <div className="mt-2"><ErrorBox error={error} /></div>
    </div>
  );
}
