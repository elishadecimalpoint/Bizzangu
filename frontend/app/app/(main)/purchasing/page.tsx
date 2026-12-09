"use client";
import Link from "next/link";
import { useState } from "react";
import { useApp } from "@/components/app/context";
import { ResourceForm } from "@/components/app/form";
import { Alert, Badge, Modal, PageHeader, Pager, Tabs, useList } from "@/components/app/ui";
import { useToast } from "@/components/toast";
import { api, dateTime, money } from "@/lib/api";
import { appHref } from "@/lib/urls";

const TABS: [string, string][] = [["attention", "Needs attention"], ["manual", "Place manually"], ["active", "In progress"], ["shipped", "Shipped"], ["all", "All"]];
const FILTER: Record<string, string> = { attention: "status=needs_review", manual: "queue=manual", active: "status__in=pending,placing,placed,paid,failed", shipped: "status=shipped", all: "" };
const COLORS: Record<string, string> = { needs_review: "urgent", manual: "pending", pending: "processing", placing: "processing", placed: "sent", paid: "paid", shipped: "shipped", failed: "error", cancelled: "cancelled" };

export default function Purchasing() {
  const { clientQs, me } = useApp();
  const [tab, setTab] = useState("attention");
  const [open, setOpen] = useState<any>(null);
  const q = tab === "active" ? "" : FILTER[tab];
  const list = useList(`/api/purchase-orders/?${clientQs}${q}${tab === "active" ? "" : ""}&ordering=-created_at`, [tab]);
  const attention = useList(`/api/purchase-orders/?${clientQs}status=needs_review&page_size=1`);
  const manual = useList(`/api/purchase-orders/?${clientQs}queue=manual&page_size=1`);
  const rows = tab === "active" ? list.results.filter((r: any) => ["pending", "placing", "placed", "paid", "failed"].includes(r.status) && !(r.status === "placing" && !r.automatic)) : list.results;
  const canWrite = !!me && ["admin", "order_officer", "store_manager", "supplier_coordinator", "client_owner"].includes(me.role);

  return (
    <>
      <PageHeader title="Supplier purchasing" subtitle="Every paid order is bought from its supplier automatically, or queued here for you." />
      <div className="mb-6 grid gap-4 sm:grid-cols-3">
        <div className={`card p-5 ${attention.count ? "border-orange-300 bg-orange-50/60" : ""}`}>
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Needs attention</p>
          <p className="mt-2 text-3xl font-extrabold text-ink">{attention.count}</p>
          <p className="text-xs text-slate-500">Low profit, spend limit, supplier errors</p>
        </div>
        <div className="card p-5">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">To place manually</p>
          <p className="mt-2 text-3xl font-extrabold text-ink">{manual.count}</p>
          <p className="text-xs text-slate-500">Suppliers without automatic ordering</p>
        </div>
        <div className="card bg-gradient-to-br from-ink to-royal-700 p-5 text-white">
          <p className="text-xs font-semibold uppercase tracking-wide text-skyb-300">How it works</p>
          <p className="mt-2 text-sm text-slate-200">API suppliers (CJ, BigBuy): customer pays your price → live supplier quote → profit and spend checks → placed and paid automatically. Website suppliers: open the staff-only supplier link, buy it, record the order and tracking — the customer is emailed.</p>
        </div>
      </div>
      <Tabs value={tab} onChange={setTab} tabs={TABS} />
      {list.error && <Alert>{list.error}</Alert>}
      {rows.length === 0 ? (
        <div className="card p-12 text-center text-sm text-slate-500">{list.loading ? "Loading…" : tab === "attention" ? "Nothing needs attention. 🎉" : "Nothing here."}</div>
      ) : (
        <div className="space-y-3">
          {rows.map((po: any) => (
            <button key={po.id} onClick={() => setOpen(po)} className="card card-hover block w-full p-5 text-left animate-fade-up">
              <div className="flex flex-wrap items-center gap-3">
                <span className="font-mono text-sm font-bold text-ink">{po.reference}</span>
                <Badge value={COLORS[po.status] || po.status} label={po.status_label} />
                {po.automatic && <span className="badge bg-royal-50 text-royal">⚡ automatic</span>}
                {po.order_is_demo && <span className="badge bg-amber-100 text-amber-800">demo</span>}
                <span className="ml-auto text-sm text-slate-500">{dateTime(po.created_at)}</span>
              </div>
              <div className="mt-3 grid gap-2 text-sm sm:grid-cols-4">
                <p><span className="text-slate-500">Order</span><br /><strong>{po.order_reference}</strong></p>
                <p><span className="text-slate-500">Supplier</span><br />{po.supplier_name || "Not linked"}</p>
                <p><span className="text-slate-500">Customer paid / supplier cost</span><br />
                  {money(po.revenue_allocated, po.revenue_currency)} / {money(po.actual_cost ?? po.quoted_cost ?? po.expected_cost, po.cost_currency)}</p>
                <p><span className="text-slate-500">Profit</span><br /><strong className={Number(po.margin) < 0 ? "text-red-600" : "text-emerald-700"}>{po.margin != null ? money(po.margin, po.revenue_currency) : "—"}</strong></p>
              </div>
              {po.review_reason && <p className="mt-3 rounded-xl bg-orange-50 px-3 py-2 text-sm text-orange-900">⚠ {po.review_reason}</p>}
              {po.status === "failed" && <p className="mt-3 rounded-xl bg-red-50 px-3 py-2 text-sm text-red-700">{po.last_error} · retry {dateTime(po.next_attempt_at)}</p>}
            </button>
          ))}
        </div>
      )}
      <Pager list={list} />
      {open && <Detail po={open} canWrite={canWrite} onClose={() => setOpen(null)} onChange={(p) => { setOpen(p); list.reload(); attention.reload(); manual.reload(); }} />}
    </>
  );
}

function Detail({ po, canWrite, onClose, onChange }: { po: any; canWrite: boolean; onClose: () => void; onChange: (p: any) => void }) {
  const toast = useToast();
  const [manual, setManual] = useState(false);
  const [tracking, setTracking] = useState(false);
  const [busy, setBusy] = useState("");
  const act = async (path: string, body?: any, ok = "Done") => {
    setBusy(path);
    try { onChange(await api(`/api/purchase-orders/${po.id}/${path}/`, { method: "POST", body })); toast({ tone: "ok", text: ok }); }
    catch (e: any) { toast({ tone: "error", text: e.message }); }
    setBusy("");
  };
  const s = po.ship_to || {};
  const address = [s.line1, s.line2, s.city, s.region, s.postcode, s.country].filter(Boolean).join(", ");
  return (
    <Modal title={`${po.reference} · ${po.supplier_name || "No supplier"}`} onClose={onClose} wide>
      <div className="space-y-5">
        <div className="flex flex-wrap items-center gap-2">
          <Badge value={COLORS[po.status] || po.status} label={po.status_label} />
          <Link href={appHref(`/orders/${po.order}`)} className="text-sm font-semibold text-royal">Customer order {po.order_reference} →</Link>
          {po.supplier_order_id && <span className="text-sm text-slate-600">Supplier order <code className="font-bold">{po.supplier_order_id}</code></span>}
        </div>
        {po.review_reason && <Alert tone="warn">{po.review_reason}</Alert>}
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-2xl bg-cloud p-4 text-sm">
            <p className="flex items-center justify-between font-semibold text-ink">Items
              <span className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${po.supplier_has_api ? "bg-royal-50 text-royal" : "bg-cocoa-50 text-cocoa-600"}`}>{po.supplier_has_api ? "API supplier" : "Website supplier"}</span></p>
            <ul className="mt-2 space-y-2">{po.lines.map((l: any) => (
              <li key={l.id}>
                <span>{l.quantity} × {l.title}</span> <span className="text-xs text-slate-500">({l.supplier_ref || "no supplier ID"})</span>
                {l.supplier_url
                  ? <a href={l.supplier_url} target="_blank" rel="noreferrer noopener" className="mt-1 flex w-fit items-center gap-1 rounded-lg bg-white px-2.5 py-1 text-xs font-semibold text-royal shadow-sm ring-1 ring-royal-100 hover:bg-royal-50">Open supplier page ↗</a>
                  : !po.supplier_has_api && <p className="mt-1 text-xs text-orange-700">No supplier link saved — add one on the product&apos;s supplier offer.</p>}
              </li>))}
            </ul>
            {po.supplier_store_url && <a href={po.supplier_store_url} target="_blank" rel="noreferrer noopener" className="mt-3 inline-block text-xs text-slate-500 underline">Supplier store ↗</a>}
            <p className="mt-3 text-[11px] text-slate-400">Supplier links are visible to staff only — customers never see them.</p>
          </div>
          <div className="rounded-2xl bg-cloud p-4 text-sm">
            <p className="flex items-center justify-between font-semibold text-ink">Ship to
              <button className="text-xs text-royal" onClick={() => { navigator.clipboard?.writeText(`${s.name}\n${address}\n${s.phone || ""}\n${s.email || ""}`); toast({ tone: "ok", text: "Address copied" }); }}>Copy</button></p>
            <p className="mt-2">{s.name}<br />{address}<br />{s.phone} {s.email}</p>
          </div>
        </div>
        <dl className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
          <div><dt className="text-slate-500">Customer paid</dt><dd className="font-semibold">{money(po.revenue_allocated, po.revenue_currency)}</dd></div>
          <div><dt className="text-slate-500">Expected cost</dt><dd>{money(po.expected_cost, po.cost_currency)}</dd></div>
          <div><dt className="text-slate-500">Live quote</dt><dd>{po.quoted_cost ? money(po.quoted_cost, po.cost_currency) : "—"}</dd></div>
          <div><dt className="text-slate-500">Charged</dt><dd className="font-semibold">{po.actual_cost ? money(po.actual_cost, po.cost_currency) : "—"}</dd></div>
        </dl>
        {po.tracking_number && <p className="text-sm">Tracking: <strong>{po.carrier} {po.tracking_number}</strong></p>}
        <div>
          <p className="mb-2 text-sm font-semibold text-ink">Timeline</p>
          <ol className="space-y-2 border-l-2 border-royal-100 pl-4 text-sm">
            {po.events.map((e: any, i: number) => (
              <li key={i}><p className="text-slate-700">{e.message}</p><p className="text-xs text-slate-400">{dateTime(e.created_at)}{e.actor_name ? ` · ${e.actor_name}` : ""}</p></li>
            ))}
          </ol>
        </div>
        {canWrite && (
          <div className="flex flex-wrap gap-2 border-t border-slate-100 pt-4">
            {["needs_review", "failed"].includes(po.status) && !po.order_is_demo && po.automatic !== null && (
              <button className="btn-primary btn-sm" disabled={!!busy} onClick={() => act("retry", undefined, "Retried")}>{busy === "retry" ? "Working…" : "Retry checks & place"}</button>
            )}
            {po.status === "needs_review" && !po.order_is_demo && (
              <button className="btn-outline btn-sm" disabled={!!busy} onClick={() => { if (confirm("Place this order even though a safety check failed?")) act("approve", undefined, "Placed"); }}>Place anyway</button>
            )}
            {["manual", "needs_review", "failed"].includes(po.status) && !po.automatic && (
              <button className="btn-primary btn-sm" disabled={!!busy} onClick={() => act("claim", undefined, "Marked as being placed by you")}>I&apos;m placing this now</button>
            )}
            {po.status === "placing" && !po.automatic && <button className="btn-ghost btn-sm" disabled={!!busy} onClick={() => act("release", undefined, "Back in the queue")}>Put back in queue</button>}
            {["manual", "needs_review", "failed"].includes(po.status) || (po.status === "placing" && !po.automatic)
              ? <button className="btn-outline btn-sm" onClick={() => setManual(true)}>I placed it myself</button> : null}
            {["placed", "paid", "shipped"].includes(po.status) && !po.automatic && <button className="btn-outline btn-sm" onClick={() => setTracking(true)}>{po.tracking_number ? "Update tracking" : "Add tracking"}</button>}
            {["placed", "paid"].includes(po.status) && po.automatic && <button className="btn-outline btn-sm" onClick={() => act("sync-tracking", undefined, "Checked for tracking")}>Check tracking now</button>}
            {["manual", "needs_review", "failed", "pending"].includes(po.status) && (
              <button className="btn-ghost btn-sm text-red-600" onClick={() => { if (confirm("Cancel this purchase order?")) act("cancel", { reason: "Cancelled by staff" }, "Cancelled"); }}>Cancel</button>
            )}
          </div>
        )}
        {manual && (
          <div className="rounded-2xl border border-slate-200 p-4 animate-fade-up">
            <p className="mb-3 text-sm font-semibold text-ink">Record the supplier order you placed</p>
            <ResourceForm submitLabel="Save" onSubmit={(d) => api(`/api/purchase-orders/${po.id}/mark-placed/`, { method: "POST", body: d })}
              onDone={(p) => { setManual(false); onChange(p); toast({ tone: "ok", text: "Recorded" }); }}
              fields={[
                { name: "supplier_order_id", label: "Supplier order number", required: true },
                { name: "actual_cost", label: `Amount paid (${po.cost_currency})`, type: "number" },
                { name: "tracking_number", label: "Tracking number (if you have it)" }, { name: "carrier", label: "Carrier" },
                { name: "tracking_url", label: "Tracking link (optional)", type: "url" },
              ]} />
          </div>
        )}
        {tracking && (
          <div className="rounded-2xl border border-slate-200 p-4 animate-fade-up">
            <p className="mb-3 text-sm font-semibold text-ink">Tracking from the supplier — the customer is emailed</p>
            <ResourceForm submitLabel="Save tracking" onSubmit={(d) => api(`/api/purchase-orders/${po.id}/add-tracking/`, { method: "POST", body: d })}
              onDone={(p) => { setTracking(false); onChange(p); toast({ tone: "ok", text: "Tracking saved" }); }}
              fields={[
                { name: "tracking_number", label: "Tracking number", required: true }, { name: "carrier", label: "Carrier" },
                { name: "tracking_url", label: "Tracking link (optional)", type: "url" },
              ]} />
          </div>
        )}
      </div>
    </Modal>
  );
}
