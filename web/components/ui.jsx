"use client";
import { Banknote, FileText, MonitorCog, Users, Sparkles } from "lucide-react";
import { AGENTS, PRIORITY, STATUS } from "@/lib/api";

const TONES = {
  ok: "bg-ok/12 text-ok border-ok/30",
  warn: "bg-warn/12 text-warn border-warn/30",
  bad: "bg-bad/12 text-bad border-bad/30",
  violet: "bg-violet/15 text-violet-soft border-violet/35",
  electric: "bg-electric/12 text-electric border-electric/30",
  muted: "bg-white/5 text-muted border-line",
};

export function Badge({ tone = "muted", children, className = "" }) {
  return <span className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium whitespace-nowrap ${TONES[tone]} ${className}`}>{children}</span>;
}
export const StatusBadge = ({ status }) => <Badge tone={STATUS[status]?.tone}>{STATUS[status]?.label || status}</Badge>;
export const PriorityBadge = ({ priority }) => <Badge tone={PRIORITY[priority]?.tone}>{PRIORITY[priority]?.label || priority}</Badge>;
export const DataLabel = ({ kind }) => {
  const map = { real: ["Real", "ok"], meta: ["Meta", "electric"], simulado: ["Simulado", "warn"] };
  const [l, t] = map[kind] || [kind, "muted"];
  return <Badge tone={t}>{l}</Badge>;
};

const ICONS = { payroll: Banknote, documents: FileText, systems: MonitorCog, hr_operations: Users };
export function AgentIcon({ agent, size = 18 }) {
  const Icon = ICONS[agent] || Sparkles;
  const color = AGENTS[agent]?.color || "#9aa0ae";
  return (
    <span className="inline-flex items-center justify-center rounded-xl" style={{ width: size * 2, height: size * 2, background: `${color}22`, color }}>
      <Icon size={size} />
    </span>
  );
}
export function AgentChip({ agent }) {
  if (!agent) return <Badge>Sin asignar</Badge>;
  return <span className="inline-flex items-center gap-2 text-sm"><AgentIcon agent={agent} size={11} />{AGENTS[agent]?.short}</span>;
}

export function Kpi({ label, value, hint, accent = "#8b5cf6", tag }) {
  return (
    <div className="card p-5 fade-in relative overflow-hidden">
      <div className="absolute inset-x-0 top-0 h-0.5" style={{ background: `linear-gradient(90deg, ${accent}, transparent)` }} />
      <div className="flex items-center justify-between text-xs uppercase tracking-wider text-muted">{label}{tag}</div>
      <div className="mt-2 text-3xl font-semibold font-mono">{value}</div>
      {hint && <div className="mt-1 text-xs text-muted">{hint}</div>}
    </div>
  );
}

export function PageTitle({ title, subtitle, children }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4 fade-in">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
      </div>
      {children}
    </div>
  );
}

export function Empty({ children }) {
  return <div className="card p-10 text-center text-sm text-muted">{children}</div>;
}

export function Spinner({ label = "Cargando" }) {
  return <div className="flex items-center gap-2 text-sm text-muted"><span className="h-2 w-2 rounded-full bg-violet pulse-dot" />{label}…</div>;
}

export function ErrorBox({ error }) {
  if (!error) return null;
  return <div className="rounded-xl border border-bad/40 bg-bad/10 px-4 py-3 text-sm text-bad">{error}</div>;
}
