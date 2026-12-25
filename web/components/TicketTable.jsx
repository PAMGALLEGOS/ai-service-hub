"use client";
import { fmtDate } from "@/lib/api";
import { AgentChip, PriorityBadge, StatusBadge } from "./ui";

export default function TicketTable({ tickets, onOpen, showRequester = false }) {
  return (
    <div className="card overflow-x-auto fade-in">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-line text-xs uppercase tracking-wider text-muted">
          <tr><th className="px-5 py-3">Ticket</th><th className="px-3 py-3">Solicitud</th>{showRequester && <th className="px-3 py-3">Solicitante</th>}<th className="px-3 py-3">Agente</th><th className="px-3 py-3">Prioridad</th><th className="px-3 py-3">Estado</th><th className="px-5 py-3">Creado</th></tr>
        </thead>
        <tbody className="divide-y divide-line">
          {tickets.map((t) => (
            <tr key={t.code} onClick={() => onOpen(t.code)} className="cursor-pointer transition hover:bg-white/[.03]">
              <td className="px-5 py-3 font-mono text-xs text-violet-soft">{t.code}</td>
              <td className="max-w-xs truncate px-3 py-3">{t.subject}</td>
              {showRequester && <td className="px-3 py-3 text-muted">{t.requester_name}</td>}
              <td className="px-3 py-3"><AgentChip agent={t.agent_key} /></td>
              <td className="px-3 py-3"><PriorityBadge priority={t.priority} /></td>
              <td className="px-3 py-3"><StatusBadge status={t.status} /></td>
              <td className="whitespace-nowrap px-5 py-3 text-xs text-muted">{fmtDate(t.created_at)}</td>
            </tr>))}
        </tbody>
      </table>
    </div>
  );
}
