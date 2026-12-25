"use client";
import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Bot, BookOpen, RotateCcw, Send, User } from "lucide-react";
import Shell from "@/components/Shell";
import { AGENTS, api } from "@/lib/api";
import { AgentIcon, ErrorBox, PageTitle, PriorityBadge, StatusBadge } from "@/components/ui";

const WELCOME = { role: "agent", text: "Hola, soy el asistente de Shared Services. Cuéntame qué necesitas: nómina, documentos, sistemas o cambios de RH. Yo te conecto con el agente indicado." };

export default function AssistantPage() {
  const [messages, setMessages] = useState([WELCOME]);
  const [ticket, setTicket] = useState(null);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const end = useRef(null);
  useEffect(() => { end.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, busy]);

  const send = async (e) => {
    e?.preventDefault();
    const q = text.trim();
    if (q.length < 1 || busy) return;
    setText(""); setError(""); setBusy(true);
    setMessages((m) => [...m, { role: "user", text: q }]);
    try {
      if (!ticket || ticket.status !== "needs_info") {
        const r = await api("/query", { method: "POST", body: { text: q } });
        setTicket({ code: r.ticket.code, status: r.status, agent: r.agent_key, priority: r.priority });
        setMessages((m) => [...m, { role: "agent", text: r.reply, agent: r.agent_key, sources: r.sources }]);
      } else {
        const r = await api(`/tickets/${ticket.code}/messages`, { method: "POST", body: { text: q } });
        setTicket((t) => ({ ...t, status: r.status, agent: r.agent_key }));
        setMessages((m) => [...m, { role: "agent", text: r.reply, agent: r.agent_key, sources: r.sources }]);
      }
    } catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  const agent = ticket?.agent ? AGENTS[ticket.agent] : null;
  return (
    <Shell>
      <PageTitle title="Asistente inteligente" subtitle="Conversación con el agente especializado; cada conversación queda registrada como ticket.">
        <button onClick={() => { setMessages([WELCOME]); setTicket(null); }} className="btn btn-ghost"><RotateCcw size={15} />Nueva conversación</button>
      </PageTitle>
      <div className="card flex h-[calc(100vh-14rem)] min-h-[480px] flex-col overflow-hidden">
        <div className="flex flex-wrap items-center gap-3 border-b border-line px-5 py-3 text-sm">
          {agent ? <><AgentIcon agent={ticket.agent} size={12} /><span className="font-medium">{agent.name}</span></> : <><Bot size={18} className="text-violet-soft" /><span className="font-medium">Router inteligente</span></>}
          {ticket && <><Link href={`/my-tickets?code=${ticket.code}`} className="font-mono text-xs text-violet-soft hover:underline">{ticket.code}</Link><StatusBadge status={ticket.status} /><PriorityBadge priority={ticket.priority} /></>}
        </div>
        <div className="flex-1 space-y-4 overflow-y-auto p-5">
          {messages.map((m, i) => (
            <div key={i} className={`flex gap-3 fade-in ${m.role === "user" ? "flex-row-reverse" : ""}`}>
              <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full ${m.role === "user" ? "bg-electric/20 text-electric" : "bg-violet/20 text-violet-soft"}`}>{m.role === "user" ? <User size={15} /> : <Bot size={15} />}</div>
              <div className={`max-w-[75%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${m.role === "user" ? "bg-electric/15 rounded-tr-sm" : "bg-surface-2 border border-line rounded-tl-sm"}`}>
                {m.agent && <div className="mb-1 text-[11px] text-muted">{AGENTS[m.agent]?.name}</div>}
                <p className="whitespace-pre-line">{m.text}</p>
                {m.sources?.length > 0 && <div className="mt-2 flex flex-wrap gap-1.5">{m.sources.map((s) => <span key={s.doc_id} className="flex items-center gap-1 rounded bg-black/20 px-1.5 py-0.5 text-[11px] text-muted"><BookOpen size={10} />{s.doc_id}</span>)}</div>}
              </div>
            </div>
          ))}
          {busy && <div className="flex items-center gap-2 pl-11 text-sm text-muted"><span className="h-2 w-2 rounded-full bg-violet pulse-dot" /><span className="h-2 w-2 rounded-full bg-violet pulse-dot [animation-delay:.2s]" /><span className="h-2 w-2 rounded-full bg-violet pulse-dot [animation-delay:.4s]" /></div>}
          <div ref={end} />
        </div>
        <div className="border-t border-line p-4">
          <ErrorBox error={error} />
          <form onSubmit={send} className="flex gap-3">
            <input className="input" placeholder={ticket?.status === "needs_info" ? "Agrega el detalle que te pidió el asistente…" : "Escribe tu mensaje…"} value={text} maxLength={2000} onChange={(e) => setText(e.target.value)} />
            <button className="btn btn-primary" disabled={busy || !text.trim()} aria-label="Enviar"><Send size={16} /></button>
          </form>
        </div>
      </div>
    </Shell>
  );
}
