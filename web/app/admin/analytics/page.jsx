"use client";
import { useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { BarsChart } from "@/components/charts";
import EvalRunner from "@/components/EvalRunner";
import { api, fmtMs } from "@/lib/api";
import { DataLabel, Empty, Kpi, PageTitle, Spinner } from "@/components/ui";

export default function AnalyticsPage() {
  const [m, setM] = useState(null);
  const load = () => api("/metrics").then(setM);
  useEffect(() => { load(); }, []);
  const ev = m?.evaluations || {};
  const r = ev.router, rag = ev.rag, lt = ev.load, base = ev.baseline;
  return (
    <Shell admin>
      <PageTitle title="Indicadores de desempeño" subtitle="Resultados de pruebas controladas. Cada cifra indica si es real, meta o simulada." />
      <EvalRunner onDone={load} />
      {!m && <Spinner />}
      {m && !r && !rag && !ev.load && <Empty>Aún no hay corridas de evaluación registradas.</Empty>}
      {r && <section className="mb-8">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-muted">Router: precisión de asignación <DataLabel kind={r.label} /></h2>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <Kpi label="Precisión" value={`${r.metrics.accuracy}%`} hint={`Meta ≥ ${r.metrics.target_accuracy}%`} />
          <Kpi label="Ambigüedad detectada" value={`${r.metrics.ambiguity_recall}%`} hint="Casos ambiguos que piden aclaración" accent="#f59e0b" />
          <Kpi label="Escalamiento correcto" value={`${r.metrics.escalation_accuracy}%`} hint="Cambios sensibles enviados a aprobación" accent="#a78bfa" />
          <Kpi label="Clasificación p95" value={fmtMs(r.metrics.p95_classification_ms)} hint={`${r.metrics.cases} casos · ${r.metrics.model}`} accent="#3b82f6" />
        </div>
        {r.metrics.per_agent && <div className="card mt-4 p-5"><h3 className="mb-4 text-sm font-semibold">Precisión por agente (%)</h3>
          <BarsChart unit="%" data={Object.entries(r.metrics.per_agent).map(([k, v]) => ({ name: k, value: v, color: { payroll: "#8b5cf6", documents: "#3b82f6", systems: "#22d3ee", hr_operations: "#f472b6", ambiguous: "#f59e0b" }[k] }))} /></div>}
      </section>}
      {rag && <section className="mb-8">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-muted">RAG: calidad de respuesta <DataLabel kind={rag.label} /></h2>
        <div className="grid gap-4 sm:grid-cols-3">
          {Object.entries(rag.metrics).filter(([, v]) => typeof v === "number").map(([k, v]) => <Kpi key={k} label={k.replaceAll("_", " ")} value={v} accent="#22d3ee" />)}
        </div></section>}
      {lt && <section className="mb-8">
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-muted">Prueba de carga <DataLabel kind={lt.label} /></h2>
        <div className="grid gap-4 sm:grid-cols-4">
          <Kpi label="Usuarios concurrentes" value={lt.metrics.users} />
          <Kpi label="Latencia p95" value={fmtMs(lt.metrics.p95_ms)} accent="#3b82f6" />
          <Kpi label="Tasa de error" value={`${lt.metrics.error_rate}%`} accent="#ef4444" />
          <Kpi label="Solicitudes" value={lt.metrics.requests} accent="#22c55e" />
        </div></section>}
      {base && <section>
        <h2 className="mb-3 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-muted">Comparativo contra proceso manual <DataLabel kind="simulado" /> vs <DataLabel kind="real" /></h2>
        <div className="card p-5">
          <BarsChart layout="vertical" unit=" min" height={200} data={[
            { name: "Manual: clasificar y asignar", value: base.metrics.manual_triage_min, color: "#9aa0ae" },
            { name: "Hub: clasificar y asignar", value: base.metrics.hub_triage_min, color: "#8b5cf6" },
            { name: "Manual: 1.ª respuesta", value: base.metrics.manual_first_response_min, color: "#9aa0ae" },
            { name: "Hub: 1.ª respuesta", value: base.metrics.hub_first_response_min, color: "#3b82f6" },
          ]} />
          <p className="mt-3 text-xs text-muted">{base.notes}</p>
        </div></section>}
    </Shell>
  );
}
