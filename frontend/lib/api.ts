/** Server-side fetch to Django (store and site pages). */
export async function serverGet<T = any>(path: string): Promise<T | null> {
  const base = process.env.INTERNAL_API_URL || "http://127.0.0.1:8000";
  try {
    const res = await fetch(`${base}${path}`, { cache: "no-store", headers: { Accept: "application/json" } });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

function cookie(name: string) {
  if (typeof document === "undefined") return "";
  const m = document.cookie.match(new RegExp("(?:^|; )" + name + "=([^;]*)"));
  return m ? decodeURIComponent(m[1]) : "";
}

let csrfReady: Promise<void> | null = null;
async function ensureCsrf() {
  if (cookie("csrftoken")) return;
  csrfReady ||= fetch("/api/auth/csrf/", { credentials: "same-origin" }).then(() => undefined);
  await csrfReady;
}

export class ApiError extends Error {
  status: number;
  data: any;
  constructor(status: number, data: any) {
    super(ApiError.message(data) || `Request failed (${status})`);
    this.status = status;
    this.data = data;
  }
  static message(data: any): string {
    if (!data) return "";
    if (typeof data === "string") return data;
    if (data.detail) return String(data.detail);
    const first = Object.entries(data)[0];
    if (!first) return "";
    const [k, v] = first;
    const msg = Array.isArray(v) ? v[0] : typeof v === "object" ? ApiError.message(v) : v;
    return k === "non_field_errors" ? String(msg) : `${k.replace(/_/g, " ")}: ${msg}`;
  }
}

/** Browser fetch to the same-origin /api with session cookie + CSRF. */
export async function api<T = any>(path: string, opts: { method?: string; body?: any } = {}): Promise<T> {
  const method = (opts.method || "GET").toUpperCase();
  const headers: Record<string, string> = { Accept: "application/json" };
  if (method !== "GET") {
    await ensureCsrf();
    headers["X-CSRFToken"] = cookie("csrftoken");
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(path.startsWith("/api") ? path : `/api${path}`, {
    method, headers, credentials: "same-origin",
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
  });
  const text = await res.text();
  const data = text ? (() => { try { return JSON.parse(text); } catch { return text; } })() : null;
  if (!res.ok) throw new ApiError(res.status, data);
  return data as T;
}

export const money = (amount: string | number | null | undefined, currency = "USD") => {
  const n = Number(amount ?? 0);
  try {
    return new Intl.NumberFormat("en-US", { style: "currency", currency }).format(n);
  } catch {
    return `${currency} ${n.toFixed(2)}`;
  }
};

export const dateTime = (v?: string | null) =>
  v ? new Date(v).toLocaleString("en-GB", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "—";
export const dateOnly = (v?: string | null) =>
  v ? new Date(v).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" }) : "—";
