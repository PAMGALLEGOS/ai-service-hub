"use client";
import { useEffect, useState } from "react";
import Shell from "@/components/Shell";
import { AGENTS, api, fmtMs } from "@/lib/api";
import { AgentIcon, Badge, DataLabel, PageTitle, Spinner } from "@/components/ui";

export default function AgentsPage() {
  const [m, setM] = useState(null);
  const [kb, setKb] = useState([]);
  useEffect(() => { api("/metrics").then(setM); api("/knowledge").then(setKb).catch(() => {}); }, []);
  return (
    <Shell admin>
      <PageTitle title="Monitoreo de agentes" subtitle="Volumen, resolución, escalamiento y latencia de cada agente especializado."><DataLabel kind="real" /></PageTitle>
      {!m && <Spinner />}
      {m && <div className="grid gap-4 md:grid-cols-2">
        {Object.entries(AGENTS).map(([k, a], i) => {
          const s = m.per_agent[k];
          const docs = kb.filter((d) => d.agent_key === k);
          return (
            <div key={k} className="card p-6 fade-in" style={{ animationDelay: `${i * 70}ms` }}>
              <div className="flex items-start justify-between">
                <div className="flex items-center gap-3"><AgentIcon agent={k} /><div><h3 className="font-semibold">{a.name}</h3><p className="font-mono text-xs text-muted">{a.code}</p></div></div>
                <Badge tone="ok"><span className="h-1.5 w-1.5 rounded-full bg-ok" />Activo</Badge>
              </div>
              <p className="mt-3 text-sm text-muted">{a.desc}</p>
              <div className="mt-5 grid grid-cols-4 gap-2 text-center">
                {[["Tickets", s.tickets], ["Auto", `${s.automated_pct}%`], ["Escalado", `${s.escalated_pct}%`], ["p95", fmtMs(s.p95_first_response_ms)]].map(([l, v]) => (
                  <div key={l} className="rounded-xl bg-surface-2 py-3"><div className="font-mono text-lg">{v}</div><div className="text-[11px] text-muted">{l}</div></div>))}
              </div>
              <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-white/5"><div className="h-full" style={{ width: `${s.automated_pct}%`, background: a.color }} /></div>
              <p className="mt-4 text-xs text-muted">Base de conocimiento: {docs.length} documento(s) {docs.map((d) => d.doc_id).join(", ")}</p>
            </div>);
        })}
      </div>}
    </Shell>
  );
}
