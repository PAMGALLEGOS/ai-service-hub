"use client";
import { useState } from "react";
import { Send, Wand2 } from "lucide-react";
import Shell from "@/components/Shell";
import RoutingResult from "@/components/RoutingResult";
import { api } from "@/lib/api";
import { ErrorBox, PageTitle, Spinner } from "@/components/ui";

const EXAMPLES = [
  "No me llegó el depósito de la quincena y ya son las 3 PM",
  "Necesito una carta laboral en inglés para mi trámite de visa",
  "Mi cuenta está bloqueada y no puedo entrar al portal",
  "Quiero cambiar mi centro de costos a partir de enero",
  "¿Por qué aparece un descuento nuevo en mi recibo de nómina?",
  "Hola, necesito ayuda",
];

export default function RequestPage() {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  const submit = async (e) => {
    e?.preventDefault();
    if (text.trim().length < 3) return;
    setBusy(true); setError(""); setResult(null);
    try { setResult(await api("/query", { method: "POST", body: { text } })); }
    catch (err) { setError(err.message); }
    finally { setBusy(false); }
  };

  return (
    <Shell>
      <PageTitle title="Nueva solicitud" subtitle="Describe lo que necesitas con tus palabras. No tienes que elegir categoría." />
      <form onSubmit={submit} className="card p-5 fade-in">
        <textarea className="input min-h-32 resize-y text-base" maxLength={2000} placeholder="Ej.: No me llegó el pago de la quincena…" value={text}
          onChange={(e) => setText(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) submit(); }} />
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2">
            {EXAMPLES.map((x) => <button key={x} type="button" onClick={() => setText(x)} className="flex items-center gap-1 rounded-lg border border-line px-2.5 py-1 text-xs text-muted transition hover:border-violet hover:text-ink"><Wand2 size={12} />{x.length > 38 ? x.slice(0, 38) + "…" : x}</button>)}
          </div>
          <button className="btn btn-primary" disabled={busy || text.trim().length < 3}><Send size={16} />{busy ? "Procesando…" : "Enviar solicitud"}</button>
        </div>
      </form>
      <div className="mt-4"><ErrorBox error={error} /></div>
      {busy && <div className="mt-8"><Spinner label="Clasificando con el Router y consultando la base de conocimiento" /></div>}
      {result && <RoutingResult r={result} />}
    </Shell>
  );
}
