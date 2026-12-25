"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { BarChart3, Bot, Gauge, Home, LayoutList, LogOut, MessageSquareText, PlusCircle, Ticket, Menu, X, Sparkles } from "lucide-react";
import { useAuth } from "./AuthProvider";
import { Spinner } from "./ui";

const EMPLOYEE = [
  { href: "/", label: "Inicio", icon: Home },
  { href: "/request", label: "Nueva solicitud", icon: PlusCircle },
  { href: "/assistant", label: "Asistente", icon: MessageSquareText },
  { href: "/my-tickets", label: "Mis tickets", icon: Ticket },
];
const ADMIN = [
  { href: "/admin", label: "Dashboard", icon: Gauge },
  { href: "/admin/tickets", label: "Tickets", icon: LayoutList },
  { href: "/admin/agents", label: "Agentes", icon: Bot },
  { href: "/admin/analytics", label: "Analítica", icon: BarChart3 },
];

function NavLink({ item, active, onClick }) {
  const Icon = item.icon;
  return (
    <Link href={item.href} onClick={onClick}
      className={`group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-all ${active ? "bg-violet/15 text-ink shadow-[inset_2px_0_0_#8b5cf6]" : "text-muted hover:bg-white/5 hover:text-ink"}`}>
      <Icon size={18} className={active ? "text-violet-soft" : "group-hover:text-violet-soft"} />
      {item.label}
    </Link>
  );
}

export default function Shell({ children, admin = false }) {
  const { user, logout } = useAuth();
  const path = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (user === null) router.replace(`/login?next=${encodeURIComponent(path)}`);
    else if (user && admin && user.role !== "admin") router.replace("/");
  }, [user, admin, path, router]);

  if (!user || (admin && user.role !== "admin")) {
    return <div className="flex min-h-screen items-center justify-center"><Spinner label="Verificando sesión" /></div>;
  }
  const isActive = (href) => (href === "/" || href === "/admin" ? path === href : path.startsWith(href));
  const sidebar = (
    <nav className="flex h-full flex-col gap-1 p-4">
      <Link href="/" className="mb-6 flex items-center gap-2.5 px-2">
        <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-violet to-electric"><Sparkles size={18} /></span>
        <span><span className="block text-sm font-semibold leading-tight">AI Service Hub</span><span className="block text-[11px] text-muted">Intelligent People Services</span></span>
      </Link>
      <p className="px-3 pb-1 text-[11px] uppercase tracking-wider text-muted">Autoservicio</p>
      {EMPLOYEE.map((i) => <NavLink key={i.href} item={i} active={isActive(i.href)} onClick={() => setOpen(false)} />)}
      {user.role === "admin" && <>
        <p className="mt-5 px-3 pb-1 text-[11px] uppercase tracking-wider text-muted">Shared Services</p>
        {ADMIN.map((i) => <NavLink key={i.href} item={i} active={isActive(i.href)} onClick={() => setOpen(false)} />)}
      </>}
      <div className="mt-auto rounded-xl border border-line bg-surface-2 p-3">
        <div className="text-sm font-medium truncate">{user.full_name}</div>
        <div className="text-xs text-muted truncate">{user.email}</div>
        <div className="mt-2 flex items-center justify-between">
          <span className="rounded-full bg-violet/15 px-2 py-0.5 text-[11px] text-violet-soft">{user.role === "admin" ? "Administrador" : "Empleado"}</span>
          <button onClick={async () => { await logout(); router.replace("/login"); }} className="flex items-center gap-1 text-xs text-muted hover:text-ink"><LogOut size={14} />Salir</button>
        </div>
      </div>
    </nav>
  );
  return (
    <div className="min-h-screen lg:pl-64">
      <aside className="fixed inset-y-0 left-0 z-30 hidden w-64 border-r border-line bg-surface/80 backdrop-blur lg:block">{sidebar}</aside>
      {open && <div className="fixed inset-0 z-40 bg-black/60 lg:hidden" onClick={() => setOpen(false)}>
        <aside className="h-full w-72 border-r border-line bg-surface" onClick={(e) => e.stopPropagation()}>{sidebar}</aside></div>}
      <header className="sticky top-0 z-20 flex h-14 items-center justify-between border-b border-line bg-bg/80 px-4 backdrop-blur lg:hidden">
        <button onClick={() => setOpen(true)} aria-label="Abrir menú"><Menu size={22} /></button>
        <span className="text-sm font-semibold">AI Service Hub</span><span className="w-6" />
      </header>
      <main className="glow min-h-screen px-4 py-8 sm:px-8"><div className="mx-auto max-w-7xl">{children}</div></main>
    </div>
  );
}
