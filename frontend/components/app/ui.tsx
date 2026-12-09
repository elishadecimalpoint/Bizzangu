"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api } from "@/lib/api";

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
        <h1 className="text-2xl font-bold text-navy">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-slate-500">{subtitle}</p>}
      </div>
      <div className="flex flex-wrap gap-2">{actions}</div>
    </div>
  );
}

export function Alert({ tone = "error", children }: { tone?: "error" | "info" | "ok" | "warn"; children: React.ReactNode }) {
  const c = { error: "bg-red-50 text-red-700", info: "bg-sky-50 text-sky-800", ok: "bg-emerald-50 text-emerald-800", warn: "bg-amber-50 text-amber-900" }[tone];
  return <div className={`rounded-lg px-4 py-3 text-sm ${c}`}>{children}</div>;
}

export function Modal({ title, onClose, children, wide }: { title: string; onClose: () => void; children: React.ReactNode; wide?: boolean }) {
  useEffect(() => {
    const k = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, [onClose]);
  return (
    <div className="fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-navy/40 p-4 pt-16" onClick={onClose}>
      <div role="dialog" aria-modal="true" aria-label={title} className={`card w-full ${wide ? "max-w-3xl" : "max-w-lg"} p-6 shadow-2xl`} onClick={(e) => e.stopPropagation()}>
        <div className="mb-4 flex items-center justify-between">
          <h2 className="text-lg font-semibold text-navy">{title}</h2>
          <button onClick={onClose} className="btn-ghost btn-sm" aria-label="Close">✕</button>
        </div>
        {children}
      </div>
    </div>
  );
}

export type Column = { key: string; label: string; render?: (row: any) => React.ReactNode; className?: string };

export function DataTable({ columns, rows, href, empty = "Nothing here yet." }: { columns: Column[]; rows: any[]; href?: (r: any) => string; empty?: string }) {
  if (!rows.length) return <div className="card p-10 text-center text-sm text-slate-500">{empty}</div>;
  return (
    <div className="card overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 bg-mist text-xs uppercase tracking-wide text-slate-500">
          <tr>{columns.map((c) => <th key={c.key} className={`px-4 py-3 font-semibold ${c.className || ""}`}>{c.label}</th>)}</tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {rows.map((r) => (
            <tr key={r.id ?? JSON.stringify(r)} className="hover:bg-mist/60">
              {columns.map((c, i) => {
                const v = c.render ? c.render(r) : (r[c.key] ?? "—");
                return (
                  <td key={c.key} className={`px-4 py-3 align-top ${c.className || ""}`}>
                    {i === 0 && href ? <Link href={href(r)} className="font-medium text-navy hover:text-emerald">{v}</Link> : v}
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

export function Stat({ label, value, hint }: { label: string; value: React.ReactNode; hint?: string }) {
  return (
    <div className="card p-5">
      <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-2 text-2xl font-bold text-navy">{value}</p>
      {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
    </div>
  );
}

export function Loading() {
  return <div className="flex items-center gap-2 py-10 text-sm text-slate-500"><span className="h-4 w-4 animate-spin rounded-full border-2 border-emerald border-t-transparent" />Loading…</div>;
}
