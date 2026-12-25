"use client";
import { useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { BarsChart, TrendChart } from "@/components/charts";
import { AGENTS, STATUS, api, fmtMs } from "@/lib/api";
import { DataLabel, ErrorBox, Kpi, PageTitle, Spinner } from "@/components/ui";

export default function AdminDashboard() {
  const [m, setM] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { api("/metrics").then(setM).catch((e) => setError(e.message)); }, []);
  const router = m?.evaluations?.router;
  return (
    <Shell admin>
      <PageTitle title="Dashboard ejecutivo" subtitle="Indicadores calculados en vivo desde la base de datos de tickets."><DataLabel kind="real" /></PageTitle>
      <ErrorBox error={error} />
      {!m && !error && <Spinner />}
      {m && <>
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
          <Kpi label="Tickets" value={m.total_tickets} hint={`${m.open_tickets} abiertos`} />
          <Kpi label="Resolución automática" value={`${m.automated_pct}%`} hint="Primer nivel resuelto por IA" accent="#22c55e" />
          <Kpi label="Escalamiento humano" value={`${m.escalated_pct}%`} hint="Cambios sensibles a aprobación" accent="#a78bfa" />
          <Kpi label="Clasificación p95" value={fmtMs(m.p95_classification_ms)} hint={`Promedio ${fmtMs(m.avg_classification_ms)}`} accent="#3b82f6" />
          <Kpi label="Precisión del Router" value={router ? `${router.metrics.accuracy}%` : "—"} hint={router ? `${router.metrics.cases} casos de prueba` : "Ejecuta la evaluación"} accent="#22d3ee" tag={router && <DataLabel kind={router.label} />} />
        </div>
        <div className="mt-6 grid gap-4 lg:grid-cols-3">
          <div className="card p-5 lg:col-span-2"><h3 className="mb-4 text-sm font-semibold">Tickets por día</h3><TrendChart data={m.trend} /></div>
          <div className="card p-5"><h3 className="mb-4 text-sm font-semibold">Por agente</h3>
            <BarsChart layout="vertical" data={Object.entries(AGENTS).map(([k, a]) => ({ name: a.short, value: m.by_agent[k] || 0, color: a.color }))} />
          </div>
        </div>
        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          <div className="card p-5"><h3 className="mb-4 text-sm font-semibold">Por estado</h3>
            <BarsChart data={Object.entries(m.by_status).map(([k, v]) => ({ name: STATUS[k]?.label || k, value: v, color: { resolved: "#22c55e", approved: "#22c55e", pending_approval: "#a78bfa", needs_info: "#f59e0b", rejected: "#ef4444" }[k] }))} />
          </div>
          <div className="card p-5"><h3 className="mb-4 text-sm font-semibold">Tiempo de primera respuesta</h3>
            <div className="grid grid-cols-2 gap-3">
              {Object.entries(AGENTS).map(([k, a]) => (
                <div key={k} className="rounded-xl bg-surface-2 p-4"><div className="text-xs text-muted">{a.short}</div>
                  <div className="mt-1 font-mono text-xl">{fmtMs(m.per_agent[k].avg_first_response_ms)}</div>
                  <div className="text-xs text-muted">p95 {fmtMs(m.per_agent[k].p95_first_response_ms)}</div></div>))}
            </div>
          </div>
        </div>
      </>}
    </Shell>
  );
}
