"use client";
import { useEffect, useState } from "react";
import { BookOpen, X, Check, Ban } from "lucide-react";
import { AGENTS, api, fmtDate, fmtMs } from "@/lib/api";
import { AgentChip, ErrorBox, PriorityBadge, Spinner, StatusBadge } from "./ui";

const EVENTS = { received: "Solicitud recibida", classified: "Clasificada por el Router", rule_applied: "Regla aplicada", auto_resolved: "Resuelta por el agente",
  escalated: "Escalada a aprobación humana", user_reply: "Respuesta del empleado", approved: "Aprobada", rejected: "Rechazada" };

export default function TicketDetail({ code, onClose, admin = false, onChanged }) {
  const [t, setT] = useState(null);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const load = () => api(`/tickets/${code}`).then(setT).catch((e) => setError(e.message));
  useEffect(() => { setT(null); setError(""); load(); }, [code]); // eslint-disable-line react-hooks/exhaustive-deps

  const decide = async (approve) => {
    try { await api(`/tickets/${code}/decision`, { method: "POST", body: { approve, note } }); await load(); onChanged?.(); }
    catch (e) { setError(e.message); }
  };

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-black/60" onClick={onClose}>
      <aside className="h-full w-full max-w-xl overflow-y-auto border-l border-line bg-surface p-6 fade-in" onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-center justify-between"><span className="font-mono text-sm text-violet-soft">{code}</span><button onClick={onClose} aria-label="Cerrar"><X size={20} /></button></div>
        <ErrorBox error={error} />
        {!t && !error && <Spinner />}
        {t && <>
          <h2 className="text-lg font-semibold">{t.subject}</h2>
          <div className="mt-3 flex flex-wrap gap-2"><StatusBadge status={t.status} /><PriorityBadge priority={t.priority} /><AgentChip agent={t.agent_key} /></div>
          <dl className="mt-5 grid grid-cols-2 gap-3 text-sm">
            {[["Solicitante", t.requester_name], ["Creado", fmtDate(t.created_at)], ["Confianza", `${Math.round(t.confidence * 100)} %`], ["Regla", t.rule_code],
              ["SLA", `${t.sla_hours} h`], ["Clasificación", fmtMs(t.classification_ms)]].map(([k, v]) => (
              <div key={k} className="rounded-lg bg-surface-2 px-3 py-2"><dt className="text-[11px] uppercase text-muted">{k}</dt><dd className="mt-0.5">{v}</dd></div>))}
          </dl>
          {admin && t.status === "pending_approval" && (
            <div className="mt-5 rounded-xl border border-violet/40 bg-violet/10 p-4">
              <p className="text-sm font-medium">Aprobación humana requerida</p>
              <p className="mt-1 text-xs text-muted">Ningún agente ejecuta cambios sensibles. Tu decisión queda en la auditoría.</p>
              <input className="input mt-3" placeholder="Nota (opcional)" value={note} onChange={(e) => setNote(e.target.value)} />
              <div className="mt-3 flex gap-2"><button onClick={() => decide(true)} className="btn btn-primary"><Check size={15} />Aprobar</button><button onClick={() => decide(false)} className="btn btn-ghost"><Ban size={15} />Rechazar</button></div>
            </div>)}
          <h3 className="mb-3 mt-6 text-xs font-semibold uppercase tracking-wider text-muted">Conversación</h3>
          <div className="space-y-3">
            {t.messages.map((m) => (
              <div key={m.id} className={`rounded-xl border p-3 text-sm ${m.sender === "user" ? "border-electric/30 bg-electric/5" : "border-line bg-surface-2"}`}>
                <div className="mb-1 text-[11px] text-muted">{m.sender === "user" ? "Empleado" : m.sender === "admin" ? "Shared Services" : AGENTS[m.agent_key]?.name || "Sistema"} · {fmtDate(m.created_at)}</div>
                <p className="whitespace-pre-line">{m.content}</p>
                {m.sources?.length > 0 && <div className="mt-2 flex flex-wrap gap-1.5">{m.sources.map((s) => <span key={s.doc_id} className="flex items-center gap-1 rounded bg-black/20 px-1.5 py-0.5 text-[11px] text-muted"><BookOpen size={10} />{s.doc_id}</span>)}</div>}
              </div>))}
          </div>
          <h3 className="mb-3 mt-6 text-xs font-semibold uppercase tracking-wider text-muted">Trazabilidad</h3>
          <ol className="relative ml-2 border-l border-line">
            {t.history.map((h, i) => (
              <li key={i} className="mb-4 ml-4">
                <span className="absolute -left-1.5 mt-1.5 h-3 w-3 rounded-full border-2 border-surface bg-violet" />
                <div className="text-sm">{EVENTS[h.event] || h.event} <span className="text-xs text-muted">· {h.actor}</span></div>
                <div className="text-xs text-muted">{fmtDate(h.created_at)}{h.detail?.rule ? ` · ${h.detail.rule}` : ""}{h.detail?.confidence !== undefined ? ` · confianza ${Math.round(h.detail.confidence * 100)} %` : ""}</div>
              </li>))}
          </ol>
        </>}
      </aside>
    </div>
  );
}
