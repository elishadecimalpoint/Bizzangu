"use client";
import Link from "next/link";
import { use, useCallback, useEffect, useState } from "react";
import { useApp } from "@/components/app/context";
import { Alert, Badge, Loading, PageHeader } from "@/components/app/ui";
import { api, dateTime } from "@/lib/api";
import { appHref } from "@/lib/urls";

export default function Ticket({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { me } = useApp();
  const [t, setT] = useState<any>(null);
  const [body, setBody] = useState("");
  const [internal, setInternal] = useState(false);
  const [error, setError] = useState("");
  const load = useCallback(() => api(`/api/tickets/${id}/`).then(setT).catch((e) => setError(e.message)), [id]);
  useEffect(() => { load(); }, [load]);
  async function reply(e: React.FormEvent) {
    e.preventDefault();
    try { setT(await api(`/api/tickets/${id}/reply/`, { method: "POST", body: { body, is_internal: internal } })); setBody(""); setInternal(false); }
    catch (err: any) { setError(err.message); }
  }
  async function patch(data: any) {
    try { setT(await api(`/api/tickets/${id}/`, { method: "PATCH", body: data })); } catch (err: any) { setError(err.message); }
  }
  if (!t) return error ? <Alert>{error}</Alert> : <Loading />;
  const staff = me?.is_bizzangu_staff;
  return (
    <>
      <Link href={appHref("/support")} className="text-sm text-slate-500 hover:text-navy">← Support</Link>
      <PageHeader title={`#${t.id} ${t.subject}`} subtitle={`${t.requester_name || ""} ${t.requester_email ? `<${t.requester_email}>` : ""} · ${t.category}`}
        actions={<><Badge value={t.priority} /><Badge value={t.status} /></>} />
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}
      <div className="grid gap-6 xl:grid-cols-3">
        <div className="space-y-4 xl:col-span-2">
          {t.messages.map((m: any) => (
            <div key={m.id} className={`card p-4 ${m.is_internal ? "border-amber-300 bg-amber-50" : ""}`}>
              <p className="text-xs text-slate-500"><strong className="text-navy">{m.author_display}</strong> · {dateTime(m.created_at)}{m.is_internal && " · internal note"}</p>
              <p className="mt-2 whitespace-pre-line text-sm">{m.body}</p>
            </div>
          ))}
          {t.status !== "closed" && (
            <form onSubmit={reply} className="card space-y-3 p-4">
              <textarea className="input" rows={4} required value={body} onChange={(e) => setBody(e.target.value)} placeholder="Write a reply…" />
              <div className="flex items-center justify-between">
                {staff ? <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={internal} onChange={(e) => setInternal(e.target.checked)} />Internal note (not visible to the customer)</label> : <span />}
                <button className="btn-primary">{internal ? "Add note" : "Send reply"}</button>
              </div>
              {staff && !internal && t.requester_email && <p className="text-xs text-slate-500">The reply is emailed to {t.requester_email}.</p>}
            </form>
          )}
        </div>
        <aside className="card h-fit space-y-4 p-5 text-sm">
          {t.order_reference && <p>Order: <Link className="text-emerald" href={appHref(`/orders/${t.order}`)}>{t.order_reference}</Link></p>}
          {staff && (
            <>
              <div><label className="label">Status</label>
                <select className="input" value={t.status} onChange={(e) => patch({ status: e.target.value })}>
                  {["open", "pending", "resolved", "closed"].map((s) => <option key={s} value={s}>{s}</option>)}
                </select></div>
              <div><label className="label">Priority</label>
                <select className="input" value={t.priority} onChange={(e) => patch({ priority: e.target.value })}>
                  {["low", "normal", "high", "urgent"].map((s) => <option key={s} value={s}>{s}</option>)}
                </select></div>
              {me && <button className="btn-outline btn-sm w-full" onClick={() => patch({ assigned_to: me.id })}>{t.assigned_to === me.id ? "Assigned to you" : "Assign to me"}</button>}
            </>
          )}
          <p className="text-xs text-slate-500">Opened {dateTime(t.created_at)}{t.resolved_at && ` · resolved ${dateTime(t.resolved_at)}`}</p>
        </aside>
      </div>
    </>
  );
}
