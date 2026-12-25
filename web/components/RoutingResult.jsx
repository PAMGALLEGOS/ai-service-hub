"use client";
import Link from "next/link";
import { BrainCircuit, Scale, UserCheck, BookOpen, ShieldAlert, HelpCircle, CheckCircle2 } from "lucide-react";
import { AGENTS, fmtMs } from "@/lib/api";
import { AgentIcon, PriorityBadge, StatusBadge } from "./ui";

function Step({ icon: Icon, title, children, delay, tone = "#8b5cf6" }) {
  return (
    <div className="card relative p-4 fade-in" style={{ animationDelay: `${delay}ms` }}>
      <div className="flex items-center gap-2 text-xs uppercase tracking-wider text-muted"><Icon size={14} style={{ color: tone }} />{title}</div>
      <div className="mt-2 text-sm">{children}</div>
    </div>
  );
}

export default function RoutingResult({ r }) {
  const agent = AGENTS[r.agent_key];
  const outcome = r.status === "resolved" ? { icon: CheckCircle2, text: "Resuelto automáticamente", tone: "#22c55e" }
    : r.status === "pending_approval" ? { icon: ShieldAlert, text: "Escalado a aprobación humana", tone: "#a78bfa" }
    : { icon: HelpCircle, text: "Se necesita más información", tone: "#f59e0b" };
  const O = outcome.icon;
  return (
    <div className="mt-8 space-y-4">
      <div className="grid gap-3 md:grid-cols-3">
        <Step icon={BrainCircuit} title="1 · Router (IA)" delay={0}>
          {agent ? <div className="flex items-center gap-2"><AgentIcon agent={r.agent_key} size={12} /><span className="font-medium">{agent.name}</span></div> : <span className="text-warn">Sin agente claro</span>}
          <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-white/5"><div className="h-full rounded-full bg-gradient-to-r from-violet to-electric" style={{ width: `${Math.round(r.confidence * 100)}%` }} /></div>
          <div className="mt-1 text-xs text-muted">Confianza {Math.round(r.confidence * 100)} % · {fmtMs(r.classification_ms)}</div>
        </Step>
        <Step icon={Scale} title="2 · Reglas determinísticas" delay={120} tone="#3b82f6">
          <div className="flex flex-wrap items-center gap-2"><PriorityBadge priority={r.priority} /><span className="font-mono text-xs text-muted">{r.rule_code}</span></div>
          <div className="mt-2 text-xs text-muted">SLA {r.ticket.sla_hours} h · regla auditable, no decide la IA</div>
        </Step>
        <Step icon={O} title="3 · Resultado" delay={240} tone={outcome.tone}>
          <div className="font-medium" style={{ color: outcome.tone }}>{outcome.text}</div>
          <div className="mt-2 flex items-center gap-2 text-xs text-muted"><StatusBadge status={r.status} /> 1.ª respuesta {fmtMs(r.first_response_ms)}</div>
        </Step>
      </div>
      <div className="card p-6 fade-in" style={{ animationDelay: "360ms" }}>
        <div className="mb-3 flex items-center justify-between">
          <div className="flex items-center gap-2 text-sm font-medium"><UserCheck size={16} className="text-violet-soft" />{agent ? agent.name : "AI Service Hub"}</div>
          <Link href={`/my-tickets?code=${r.ticket.code}`} className="font-mono text-xs text-violet-soft hover:underline">{r.ticket.code}</Link>
        </div>
        <p className="whitespace-pre-line leading-relaxed">{r.reply}</p>
        {r.sources?.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2 border-t border-line pt-4">
            <span className="flex items-center gap-1 text-xs text-muted"><BookOpen size={13} />Fuentes:</span>
            {r.sources.map((s) => <span key={s.doc_id} className="rounded-md border border-line bg-surface-2 px-2 py-0.5 text-xs" title={`Similitud ${s.score}`}><span className="font-mono text-electric">{s.doc_id}</span> {s.title}</span>)}
          </div>
        )}
      </div>
    </div>
  );
}
