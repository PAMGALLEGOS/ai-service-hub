"use client";
import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Shell from "@/components/Shell";
import TicketTable from "@/components/TicketTable";
import TicketDetail from "@/components/TicketDetail";
import { AGENTS, STATUS, api } from "@/lib/api";
import { Empty, PageTitle, Spinner } from "@/components/ui";

function AdminTickets() {
  const params = useSearchParams();
  const router = useRouter();
  const code = params.get("code");
  const [status, setStatus] = useState("");
  const [agent, setAgent] = useState("");
  const [tickets, setTickets] = useState(null);
  const [pending, setPending] = useState([]);
  const load = () => {
    const q = new URLSearchParams(); if (status) q.set("status_filter", status); if (agent) q.set("agent", agent);
    api(`/tickets?${q}`).then(setTickets).catch(() => setTickets([]));
    api("/tickets?status_filter=pending_approval").then(setPending).catch(() => setPending([]));
  };
  useEffect(load, [status, agent]); // eslint-disable-line react-hooks/exhaustive-deps
  return (
    <>
      <PageTitle title="Gestión de tickets" subtitle="Todas las solicitudes, filtros y bandeja de aprobaciones humanas.">
        <div className="flex gap-2">
          <select className="input w-auto" value={status} onChange={(e) => setStatus(e.target.value)}><option value="">Todos los estados</option>{Object.entries(STATUS).map(([k, s]) => <option key={k} value={k}>{s.label}</option>)}</select>
          <select className="input w-auto" value={agent} onChange={(e) => setAgent(e.target.value)}><option value="">Todos los agentes</option>{Object.entries(AGENTS).map(([k, a]) => <option key={k} value={k}>{a.short}</option>)}</select>
        </div>
      </PageTitle>
      {pending.length > 0 && (
        <div className="mb-6 rounded-2xl border border-violet/40 bg-violet/10 p-5 fade-in">
          <p className="text-sm font-semibold">{pending.length} solicitud(es) esperan aprobación humana</p>
          <div className="mt-3 flex flex-wrap gap-2">{pending.map((t) => <button key={t.code} onClick={() => router.push(`/admin/tickets?code=${t.code}`)} className="rounded-lg border border-violet/40 px-3 py-1.5 text-xs hover:bg-violet/20"><span className="font-mono">{t.code}</span> · {t.subject.slice(0, 40)}</button>)}</div>
        </div>)}
      {!tickets && <Spinner />}
      {tickets?.length === 0 && <Empty>No hay tickets con esos filtros.</Empty>}
      {tickets?.length > 0 && <TicketTable tickets={tickets} showRequester onOpen={(c) => router.push(`/admin/tickets?code=${c}`)} />}
      {code && <TicketDetail admin code={code} onClose={() => router.push("/admin/tickets")} onChanged={load} />}
    </>
  );
}

export default function Page() {
  return <Shell admin><Suspense><AdminTickets /></Suspense></Shell>;
}
