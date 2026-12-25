"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, MessageSquareText, PlusCircle } from "lucide-react";
import Shell from "@/components/Shell";
import { useAuth } from "@/components/AuthProvider";
import { AGENTS, api, fmtDate } from "@/lib/api";
import { AgentChip, AgentIcon, Empty, PriorityBadge, StatusBadge } from "@/components/ui";

function Portal() {
  const { user } = useAuth();
  const [tickets, setTickets] = useState(null);
  useEffect(() => { api("/tickets?limit=5").then(setTickets).catch(() => setTickets([])); }, []);
  const first = user.full_name.split(" ")[0];
  return (
    <>
      <section className="card relative overflow-hidden p-8 fade-in">
        <div className="absolute -right-24 -top-24 h-72 w-72 rounded-full bg-violet/20 blur-3xl" />
        <div className="absolute -bottom-24 right-40 h-60 w-60 rounded-full bg-electric/15 blur-3xl" />
        <p className="text-sm text-violet-soft">Hola, {first}</p>
        <h1 className="mt-2 max-w-2xl text-3xl font-semibold tracking-tight sm:text-4xl">¿En qué te ayudamos hoy?</h1>
        <p className="mt-3 max-w-xl text-muted">Escribe tu solicitud en lenguaje natural. La IA la clasifica, la asigna al agente especializado y te responde al instante, o la escala a una persona cuando hace falta.</p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link href="/request" className="btn btn-primary"><PlusCircle size={16} />Nueva solicitud</Link>
          <Link href="/assistant" className="btn btn-ghost"><MessageSquareText size={16} />Hablar con el asistente</Link>
        </div>
      </section>

      <h2 className="mb-3 mt-10 text-sm font-semibold uppercase tracking-wider text-muted">Agentes especializados</h2>
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {Object.entries(AGENTS).map(([key, a], i) => (
          <div key={key} className="card group p-5 fade-in transition-all hover:-translate-y-0.5 hover:border-violet/50" style={{ animationDelay: `${i * 60}ms` }}>
            <div className="flex items-center justify-between"><AgentIcon agent={key} /><span className="font-mono text-[11px] text-muted">{a.code}</span></div>
            <h3 className="mt-4 font-semibold">{a.name}</h3>
            <p className="mt-1 text-sm text-muted">{a.desc}</p>
          </div>
        ))}
      </div>

      <div className="mb-3 mt-10 flex items-center justify-between">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-muted">Mis solicitudes recientes</h2>
        <Link href="/my-tickets" className="flex items-center gap-1 text-sm text-violet-soft hover:underline">Ver todas<ArrowRight size={14} /></Link>
      </div>
      {tickets && tickets.length === 0 && <Empty>Aún no tienes solicitudes. Crea la primera en un minuto.</Empty>}
      {tickets && tickets.length > 0 && (
        <div className="card divide-y divide-line">
          {tickets.map((t) => (
            <Link key={t.code} href={`/my-tickets?code=${t.code}`} className="flex flex-wrap items-center gap-4 px-5 py-4 hover:bg-white/[.02]">
              <span className="font-mono text-xs text-muted">{t.code}</span>
              <span className="min-w-0 flex-1 truncate text-sm">{t.subject}</span>
              <AgentChip agent={t.agent_key} /><PriorityBadge priority={t.priority} /><StatusBadge status={t.status} />
              <span className="hidden text-xs text-muted md:inline">{fmtDate(t.created_at)}</span>
            </Link>
          ))}
        </div>
      )}
    </>
  );
}

export default function Home() {
  return <Shell><Portal /></Shell>;
}
