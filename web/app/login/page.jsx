"use client";
import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Lock, Sparkles, ShieldCheck } from "lucide-react";
import { useAuth } from "@/components/AuthProvider";
import { ErrorBox } from "@/components/ui";

const DEMO = [
  ["Empleada (Laura)", "laura.empleado@servicehub.demo"],
  ["Empleado (Carlos)", "carlos.empleado@servicehub.demo"],
  ["Administradora", "admin@servicehub.demo"],
];

function LoginForm() {
  const { login } = useAuth();
  const router = useRouter();
  const params = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      const u = await login(email, password);
      const next = params.get("next");
      router.replace(next && next.startsWith("/") && next !== "/login" ? next : u.role === "admin" ? "/admin" : "/");
    } catch (err) {
      setError(err.status === 429 ? "Demasiados intentos. Espera un minuto." : "Correo o contraseña incorrectos.");
    } finally { setBusy(false); }
  };

  return (
    <form onSubmit={submit} className="card w-full max-w-md p-8 fade-in">
      <div className="mb-8 flex items-center gap-3">
        <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-violet to-electric"><Sparkles size={22} /></span>
        <div><h1 className="text-xl font-semibold">AI Service Hub</h1><p className="text-sm text-muted">Intelligent People Services</p></div>
      </div>
      <label className="mb-1.5 block text-sm text-muted" htmlFor="email">Correo corporativo</label>
      <input id="email" className="input mb-4" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} required />
      <label className="mb-1.5 block text-sm text-muted" htmlFor="password">Contraseña</label>
      <input id="password" className="input mb-6" type="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
      <ErrorBox error={error} />
      <button className="btn btn-primary mt-4 w-full justify-center py-3" disabled={busy}><Lock size={16} />{busy ? "Verificando…" : "Iniciar sesión"}</button>
      <div className="mt-8 border-t border-line pt-5">
        <p className="mb-3 flex items-center gap-2 text-xs text-muted"><ShieldCheck size={14} />Cuentas de demostración con datos sintéticos</p>
        <div className="flex flex-wrap gap-2">
          {DEMO.map(([l, e]) => <button type="button" key={e} onClick={() => setEmail(e)} className="rounded-lg border border-line px-2.5 py-1 text-xs text-muted hover:border-violet hover:text-ink">{l}</button>)}
        </div>
      </div>
    </form>
  );
}

export default function LoginPage() {
  return (
    <main className="glow flex min-h-screen items-center justify-center p-4">
      <Suspense><LoginForm /></Suspense>
    </main>
  );
}
