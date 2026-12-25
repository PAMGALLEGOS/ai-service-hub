// Cliente de la API: misma URL de origen; la sesión viaja en cookie httpOnly (nunca en localStorage).
const BASE = process.env.NEXT_PUBLIC_API_BASE || "";

export class ApiError extends Error {
  constructor(status, message) { super(message); this.status = status; }
}

export async function api(path, { method = "GET", body } = {}) {
  const res = await fetch(`${BASE}/api/v1${path}`, {
    method,
    credentials: "include",
    headers: body ? { "Content-Type": "application/json" } : {},
    body: body ? JSON.stringify(body) : undefined,
  });
  let data = null;
  try { data = await res.json(); } catch { /* sin cuerpo */ }
  if (!res.ok) {
    const detail = Array.isArray(data?.detail) ? data.detail[0]?.msg : data?.detail || data?.error;
    throw new ApiError(res.status, detail || `Error ${res.status}`);
  }
  return data;
}

export const AGENTS = {
  payroll: { code: "AGENT-01", name: "Payroll Agent", short: "Nómina", color: "#8b5cf6",
    desc: "Nómina, pagos, deducciones, recibos y conceptos salariales." },
  documents: { code: "AGENT-02", name: "Document Agent", short: "Documentos", color: "#3b82f6",
    desc: "Cartas laborales, constancias salariales y certificados de empleo." },
  systems: { code: "AGENT-03", name: "Systems Agent", short: "Sistemas", color: "#22d3ee",
    desc: "Errores de sistemas, accesos, cuentas bloqueadas e incidencias técnicas." },
  hr_operations: { code: "AGENT-04", name: "HR Operations Agent", short: "Operaciones RH", color: "#f472b6",
    desc: "Salario, centro de costos, puesto, supervisor y movimientos organizacionales." },
};

export const STATUS = {
  received: { label: "Recibido", tone: "muted" },
  needs_info: { label: "Requiere información", tone: "warn" },
  pending_approval: { label: "Pendiente de aprobación", tone: "violet" },
  resolved: { label: "Resuelto por IA", tone: "ok" },
  approved: { label: "Aprobado", tone: "ok" },
  rejected: { label: "Rechazado", tone: "bad" },
};

export const PRIORITY = {
  critical: { label: "Crítica", tone: "bad" },
  high: { label: "Alta", tone: "warn" },
  medium: { label: "Media", tone: "electric" },
  low: { label: "Baja", tone: "muted" },
};

export function fmtDate(iso) {
  if (!iso) return "";
  const d = new Date(iso.endsWith("Z") || iso.includes("+") ? iso : iso + "Z");
  return d.toLocaleString("es-MX", { dateStyle: "medium", timeStyle: "short" });
}

export function fmtMs(ms) {
  if (!ms && ms !== 0) return "—";
  return ms < 1000 ? `${ms} ms` : `${(ms / 1000).toFixed(1)} s`;
}
