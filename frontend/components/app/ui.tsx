"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";
import { useApp } from "./context";

const STATUS_COLORS: Record<string, string> = {
  pending: "bg-slate-100 text-slate-700", payment_pending: "bg-amber-100 text-amber-800", paid: "bg-sky-100 text-sky-800",
  processing: "bg-indigo-100 text-indigo-800", supplier_confirmed: "bg-violet-100 text-violet-800", shipped: "bg-teal-100 text-teal-800",
  in_transit: "bg-teal-100 text-teal-800", delivered: "bg-emerald-100 text-emerald-800", cancelled: "bg-slate-200 text-slate-600",
  refund_pending: "bg-orange-100 text-orange-800", refunded: "bg-rose-100 text-rose-800",
  active: "bg-emerald-100 text-emerald-800", approved: "bg-emerald-100 text-emerald-800", verified: "bg-emerald-100 text-emerald-800",
  success: "bg-emerald-100 text-emerald-800", open: "bg-sky-100 text-sky-800", new: "bg-sky-100 text-sky-800",
  research: "bg-slate-100 text-slate-700", paused: "bg-amber-100 text-amber-800", error: "bg-rose-100 text-rose-800",
  failed: "bg-rose-100 text-rose-800", expired: "bg-orange-100 text-orange-800", disconnected: "bg-slate-200 text-slate-600",
  partial: "bg-amber-100 text-amber-800", resolved: "bg-emerald-100 text-emerald-800", closed: "bg-slate-200 text-slate-600",
  draft: "bg-slate-100 text-slate-700", sent: "bg-sky-100 text-sky-800", overdue: "bg-rose-100 text-rose-800", void: "bg-slate-200 text-slate-600",
  urgent: "bg-rose-100 text-rose-800", high: "bg-orange-100 text-orange-800", won: "bg-emerald-100 text-emerald-800", spam: "bg-slate-200 text-slate-500",
};

export function Badge({ value, label }: { value?: string | null; label?: string }) {
  if (!value) return <span className="text-slate-400">—</span>;
  return <span className={`badge ${STATUS_COLORS[value] || "bg-slate-100 text-slate-700"}`}>{label || value.replace(/_/g, " ")}</span>;
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: React.ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-extrabold tracking-tight text-ink sm:text-3xl">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-slate-500">{subtitle}</p>}
      </div>
      <div className="flex flex-wrap gap-2">{actions}</div>
    </div>
  );
}

export function Alert({ tone = "error", children }: { tone?: "error" | "info" | "ok" | "warn"; children: React.ReactNode }) {
  const c = { error: "bg-red-50 text-red-700", info: "bg-sky-50 text-sky-800", ok: "bg-royal-50 text-emerald-800", warn: "bg-amber-50 text-amber-900" }[tone];
  return <div className={`rounded-lg px-4 py-3 text-sm ${c}`}>{children}</div>;
}

export function Modal({ title, onClose, children, wide }: { title: string; onClose: () => void; children: React.ReactNode; wide?: boolean }) {
  useEffect(() => {
    const k = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-ink/50 p-4 pt-16 backdrop-blur-sm animate-fade-in" onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-label={title} className={`card w-full ${wide ? "max-w-3xl" : "max-w-lg"} p-6 shadow-2xl animate-pop`} onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-ink">{title}</h2>
          <button onClick={onClose} className="btn-ghost btn-sm" aria-label="Close">✕</button>
        </div>
        {children}
      </div>
    </div>
  );
}

export type Column = { key: string; label: string; render?: (row: any) => React.ReactNode; className?: string };

export function DataTable({ columns, rows, href, empty = "Nothing here yet." }: { columns: Column[]; rows: any[]; href?: (r: any) => string; empty?: string }) {
  if (!rows.length) return (
    <div className="card flex flex-col items-center p-12 text-center text-sm text-slate-500">
      {empty === "Loading…" ? <div className="w-full space-y-3">{[0, 1, 2, 3].map((i) => <div key={i} className="skeleton h-10" />)}</div> : (
        <><span className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-royal-50 text-xl">✦</span>{empty}</>)}
    </div>
  );
  return (
    <div className="card overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 bg-gradient-to-r from-cloud to-white text-[11px] uppercase tracking-wider text-slate-500">
          <tr>{columns.map((c) => <th key={c.key} className={`px-4 py-3 font-semibold ${c.className || ""}`}>{c.label}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((r) => (
            <tr key={r.id ?? JSON.stringify(r)} className="transition hover:bg-royal-50/50">
              {columns.map((c, i) => {
                const v = c.render ? c.render(r) : (r[c.key] ?? "—");
                return (
                  <td key={c.key} className={`px-4 py-3 align-top ${c.className || ""}`}>
                    {i === 0 && href ? <Link href={href(r)} className="font-medium text-ink hover:text-royal">{v}</Link> : v}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Paged list loader for DRF endpoints. */
export function useList(endpoint: string | null, deps: any[] = []) {
  const [data, setData] = useState<{ results: any[]; count: number; next: string | null; previous: string | null }>({ results: [], count: 0, next: null, previous: null });
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [page, setPage] = useState(1);
  const load = useCallback(async () => {
    if (!endpoint) return;
    setLoading(true);
    try {
      const sep = endpoint.includes("?") ? "&" : "?";
      const d = await api<any>(`${endpoint}${sep}page=${page}`);
      setData(Array.isArray(d) ? { results: d, count: d.length, next: null, previous: null } : d);
      setError("");
    } catch (e: any) {
      setError(e.status === 403 ? "You don't have access to this section." : e.message);
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [endpoint, page, ...deps]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { setPage(1); }, [endpoint]);
  return { ...data, loading, error, reload: load, page, setPage };
}

export function Pager({ list }: { list: ReturnType<typeof useList> }) {
  if (!list.next && !list.previous) return null;
  return (
    <div className="mt-4 flex items-center justify-between text-sm text-slate-500">
      <span>{list.count} total</span>
      <div className="flex gap-2">
        <button className="btn-outline btn-sm" disabled={!list.previous} onClick={() => list.setPage(list.page - 1)}>Previous</button>
        <button className="btn-outline btn-sm" disabled={!list.next} onClick={() => list.setPage(list.page + 1)}>Next</button>
      </div>
    </div>
  );
}

const ACCENTS = { royal: "from-royal to-azure", sky: "from-skyb to-royal-400", brown: "from-cocoa to-espresso", ink: "from-ink-700 to-ink" };

export function Stat({ label, value, hint, accent = "royal", icon }: { label: string; value: React.ReactNode; hint?: string; accent?: keyof typeof ACCENTS; icon?: string }) {
  return (
    <div className="card card-hover group relative overflow-hidden p-5">
      <div className={`absolute -right-6 -top-6 h-20 w-20 rounded-full bg-gradient-to-br ${ACCENTS[accent]} opacity-10 transition duration-500 group-hover:scale-150 group-hover:opacity-20`} />
      <div className="relative flex items-start justify-between">
        <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</p>
        {icon && <span className={`flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br ${ACCENTS[accent]} text-sm text-white shadow`}>{icon}</span>}
      </div>
      <p className="relative mt-3 text-2xl font-extrabold tracking-tight text-ink">{value}</p>
      {hint && <p className="relative mt-1 text-xs text-slate-500">{hint}</p>}
    </div>
  );
}

export function Loading() {
  return (
    <div className="space-y-4 py-4" aria-label="Loading">
      <div className="skeleton h-8 w-60" />
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">{[0, 1, 2, 3].map((i) => <div key={i} className="skeleton h-28" />)}</div>
      <div className="skeleton h-64" />
    </div>
  );
}

export function ExportButton({ kind, label = "Export CSV" }: { kind: string; label?: string }) {
  const { clientQs, me } = useApp();
  if (!me || !["admin", "store_manager", "data_analyst", "client_owner", "order_officer"].includes(me.role)) return null;
  return (
    <a href={`/api/exports/${kind}/?${clientQs}`} className="btn-outline btn-sm" download>
      <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 3v12m0 0l-4-4m4 4l4-4M4 17v3h16v-3" /></svg>{label}
    </a>
  );
}

export function Tabs({ tabs, value, onChange }: { tabs: [string, string][]; value: string; onChange: (v: string) => void }) {
  return (
    <div className="mb-6 inline-flex rounded-2xl bg-white p-1 shadow-sm ring-1 ring-slate-200">
      {tabs.map(([k, l]) => (
        <button key={k} onClick={() => onChange(k)}
          className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${value === k ? "bg-gradient-to-r from-royal to-azure text-white shadow" : "text-slate-600 hover:text-ink"}`}>{l}</button>
      ))}
    </div>
  );
}
