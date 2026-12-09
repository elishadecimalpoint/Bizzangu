"use client";
import Link from "next/link";
import { use, useCallback, useEffect, useState } from "react";
import { useApp } from "@/components/app/context";
import { ResourceForm } from "@/components/app/form";
import { Alert, Badge, Loading, Modal, PageHeader } from "@/components/app/ui";
import { useToast } from "@/components/toast";
import { api, dateTime, money } from "@/lib/api";
import { appHref } from "@/lib/urls";

const LABEL: Record<string, string> = { payment_pending: "Payment pending", paid: "Mark paid", processing: "Start processing",
  supplier_confirmed: "Supplier confirmed", shipped: "Mark shipped", in_transit: "In transit", delivered: "Mark delivered",
  cancelled: "Cancel order", refund_pending: "Start refund", refunded: "Mark refunded" };

export default function OrderDetail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { me } = useApp();
  const [o, setO] = useState<any>(null);
  const [error, setError] = useState("");
  const [msg, setMsg] = useState("");
  const [target, setTarget] = useState<string | null>(null);
  const [shipping, setShipping] = useState(false);
  const load = useCallback(() => api(`/api/orders/${id}/`).then(setO).catch((e) => setError(e.message)), [id]);
  useEffect(() => { load(); }, [load]);
  const canWrite = me && ["admin", "order_officer", "store_manager", "support_agent"].includes(me.role);

  async function pushTracking(sid: number) {
    setMsg(""); setError("");
    try { const r = await api(`/api/shipments/${sid}/push-tracking/`, { method: "POST" }); setMsg(r.detail); load(); }
    catch (e: any) { setError(e.message); }
  }

  if (!o) return error ? <Alert>{error}</Alert> : <Loading />;
  return (
    <>
      <Link href={appHref("/orders")} className="text-sm text-slate-500 hover:text-ink">← Orders</Link>
      <PageHeader title={o.reference} subtitle={`${o.channel.replace("_", " ")}${o.external_order_id ? ` · ${o.external_order_id}` : ""} · placed ${dateTime(o.placed_at)}`}
        actions={<Badge value={o.status} />} />
      {o.is_demo && <div className="mb-4"><Alert tone="warn">Demonstration order. Not a real sale.</Alert></div>}
      {msg && <div className="mb-4"><Alert tone="ok">{msg}</Alert></div>}
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}

      {canWrite && o.allowed_next_statuses.length > 0 && (
        <div className="card mb-6 flex flex-wrap items-center gap-2 p-4">
          <span className="mr-2 text-sm font-semibold text-ink">Next step:</span>
          {o.allowed_next_statuses.map((s: string) => (
            <button key={s} onClick={() => setTarget(s)} className={["cancelled", "refund_pending", "refunded"].includes(s) ? "btn-outline btn-sm" : "btn-primary btn-sm"}>{LABEL[s] || s}</button>
          ))}
        </div>
      )}

      <div className="grid gap-6 xl:grid-cols-3">
        <div className="space-y-6 xl:col-span-2">
          <section className="card overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-cloud text-left text-xs uppercase text-slate-500"><tr>
                <th className="px-4 py-2">Item</th><th className="px-4 py-2 text-right">Qty</th><th className="px-4 py-2 text-right">Price</th>
                <th className="px-4 py-2 text-right">Cost</th><th className="px-4 py-2 text-right">Total</th><th className="px-4 py-2">Supplier order</th></tr></thead>
              <tbody className="divide-y divide-slate-100">
                {o.items.map((i: any) => (
                  <tr key={i.id}><td className="px-4 py-2">{i.title}<p className="text-xs text-slate-500">{i.external_sku}{!i.product && " · not linked to catalogue"}</p></td>
                    <td className="px-4 py-2 text-right">{i.quantity}</td><td className="px-4 py-2 text-right">{money(i.unit_price, o.currency)}</td>
                    <td className="px-4 py-2 text-right text-slate-500">{money(i.line_cost, o.currency)}</td><td className="px-4 py-2 text-right">{money(i.line_total, o.currency)}</td>
                    <td className="px-4 py-2"><SupplierRef orderId={o.id} item={i} canWrite={!!canWrite} onSaved={setO} /></td></tr>
                ))}
              </tbody>
            </table>
            <dl className="grid grid-cols-2 gap-x-6 gap-y-1 border-t border-slate-200 p-4 text-sm sm:grid-cols-4">
              {Number(o.discount_amount) > 0 && <><dt className="text-slate-500">Discount{o.discount_code ? ` (${o.discount_code})` : ""}</dt><dd className="text-royal">−{money(o.discount_amount, o.currency)}</dd></>}
              <dt className="text-slate-500">Shipping</dt><dd>{money(o.shipping_charged, o.currency)}</dd>
              <dt className="text-slate-500">Tax</dt><dd>{money(o.tax, o.currency)}</dd>
              <dt className="text-slate-500">Channel fees</dt><dd>{money(o.channel_fees, o.currency)}</dd>
              <dt className="text-slate-500">Refunded</dt><dd>{money(o.refunded_amount, o.currency)}</dd>
              <dt className="font-semibold text-ink">Total</dt><dd className="font-semibold">{money(o.total, o.currency)}</dd>
              <dt className="font-semibold text-ink">Contribution</dt><dd className="font-semibold text-royal">{money(o.gross_contribution, o.currency)}</dd>
            </dl>
          </section>

          <SupplierOrders orderId={o.id} />

          <section className="card p-5">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-ink">Shipments</h2>
              {canWrite && <button className="btn-outline btn-sm" onClick={() => setShipping(true)}>Add shipment</button>}
            </div>
            {o.shipments.length === 0 ? <p className="mt-3 text-sm text-slate-500">No shipments yet.</p> : (
              <ul className="mt-3 divide-y divide-slate-100">
                {o.shipments.map((s: any) => (
                  <li key={s.id} className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm">
                    <div><p className="font-medium">{s.carrier || "Carrier"} · {s.tracking_number || "no tracking yet"}</p>
                      <p className="text-xs text-slate-500">{s.pushed_to_channel_at ? `Sent to channel ${dateTime(s.pushed_to_channel_at)}` : s.channel_push_error || "Not sent to channel"}</p></div>
                    <div className="flex items-center gap-2"><Badge value={s.status} />
                      {canWrite && o.connection && s.tracking_number && <button className="btn-outline btn-sm" onClick={() => pushTracking(s.id)}>Send tracking to channel</button>}</div>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>

        <div className="space-y-6">
          <section className="card p-5 text-sm">
            <h2 className="font-semibold text-ink">Customer</h2>
            <p className="mt-2">{o.customer_name || "—"}</p>
            {o.shipping_address && Object.values(o.shipping_address).some(Boolean) && (
              <address className="mt-2 not-italic text-slate-600">
                {["line1", "line2", "city", "region", "postcode", "country"].map((k) => o.shipping_address[k]).filter(Boolean).join(", ")}
              </address>
            )}
            <h2 className="mt-5 font-semibold text-ink">Payment</h2>
            <p className="mt-2 text-slate-600">{o.payment_source ? `${o.payment_source} · ${o.payment_reference}` : "Not verified yet"}</p>
            {o.paid_at && <p className="text-xs text-slate-500">Paid {dateTime(o.paid_at)}</p>}
            {o.notes && <><h2 className="mt-5 font-semibold text-ink">Notes</h2><p className="mt-2 whitespace-pre-line text-slate-600">{o.notes}</p></>}
          </section>
          <section className="card p-5">
            <h2 className="font-semibold text-ink">History</h2>
            <ol className="mt-3 space-y-3 border-l-2 border-slate-200 pl-4 text-sm">
              {o.status_history.map((h: any, i: number) => (
                <li key={i}>
                  <p className="font-medium text-ink">{h.from_status ? `${h.from_status.replace(/_/g, " ")} → ` : ""}{h.to_status.replace(/_/g, " ")}</p>
                  <p className="text-xs text-slate-500">{dateTime(h.created_at)} · {h.changed_by_name || h.source}</p>
                  {h.note && <p className="text-xs text-slate-600">{h.note}</p>}
                </li>
              ))}
            </ol>
          </section>
        </div>
      </div>

      {target && <TransitionModal order={o} target={target} onClose={() => setTarget(null)} onDone={(n) => { setO(n); setTarget(null); }} />}
      {shipping && (
        <Modal title="Add shipment" onClose={() => setShipping(false)}>
          <ResourceForm submitLabel="Add shipment"
            initial={{ status: "shipped", shipped_at: new Date().toISOString().slice(0, 16) }}
            fields={[
              { name: "carrier", label: "Carrier", placeholder: "e.g. USPS, Royal Mail, YunExpress" },
              { name: "tracking_number", label: "Tracking number" },
              { name: "tracking_url", label: "Tracking link", type: "url", full: true },
              { name: "status", label: "Status", type: "select", required: true, options: [["awaiting", "Awaiting dispatch"], ["shipped", "Shipped"], ["in_transit", "In transit"], ["delivered", "Delivered"]] },
            ]}
            onSubmit={(d) => api("/api/shipments/", { method: "POST", body: { ...d, order: o.id, shipped_at: d.status === "awaiting" ? null : new Date().toISOString() } })}
            onDone={() => { setShipping(false); load(); }} />
          <p className="mt-3 text-xs text-slate-500">Store customers get an email when a shipment with a tracking number is added.</p>
        </Modal>
      )}
    </>
  );
}

function TransitionModal({ order, target, onClose, onDone }: { order: any; target: string; onClose: () => void; onDone: (o: any) => void }) {
  const [note, setNote] = useState("");
  const [ref, setRef] = useState("");
  const [source, setSource] = useState(order.is_demo ? "demo" : "manual");
  const [error, setError] = useState("");
  async function go(e: React.FormEvent) {
    e.preventDefault();
    try {
      onDone(await api(`/api/orders/${order.id}/transition/`, { method: "POST", body: { status: target, note, payment_reference: ref, payment_source: target === "paid" ? source : "" } }));
    } catch (err: any) { setError(err.message); }
  }
  return (
    <Modal title={LABEL[target] || target} onClose={onClose}>
      <form onSubmit={go} className="space-y-4">
        {target === "paid" && (
          <>
            <Alert tone="info">Only mark paid after you have confirmed the money was received.</Alert>
            <div><label className="label">Payment reference *</label><input className="input" required value={ref} onChange={(e) => setRef(e.target.value)} placeholder="Bank / M-Pesa / gateway reference" /></div>
            <div><label className="label">How was it verified? *</label>
              <select className="input" value={source} onChange={(e) => setSource(e.target.value)}>
                <option value="manual">Checked manually by me</option><option value="gateway">Payment gateway confirmation</option>
                <option value="marketplace">Collected by the marketplace</option>{order.is_demo && <option value="demo">Demonstration</option>}
              </select></div>
          </>
        )}
        <div><label className="label">Note</label><textarea className="input" rows={2} value={note} onChange={(e) => setNote(e.target.value)} /></div>
        {error && <Alert>{error}</Alert>}
        <div className="flex justify-end gap-2"><button type="button" className="btn-outline" onClick={onClose}>Cancel</button><button className="btn-primary">Confirm</button></div>
      </form>
    </Modal>
  );
}


function SupplierRef({ orderId, item, canWrite, onSaved }: { orderId: number; item: any; canWrite: boolean; onSaved: (o: any) => void }) {
  const [editing, setEditing] = useState(false);
  const [ref, setRef] = useState(item.supplier_order_ref || "");
  const toast = useToast();
  async function save() {
    try { onSaved(await api(`/api/orders/${orderId}/items/${item.id}/`, { method: "POST", body: { supplier_order_ref: ref } })); setEditing(false); toast({ tone: "ok", text: "Supplier order saved" }); }
    catch (e: any) { toast({ tone: "error", text: e.message }); }
  }
  if (editing) return (
    <span className="flex gap-1"><input className="input py-1 text-xs" value={ref} onChange={(e) => setRef(e.target.value)} placeholder="e.g. AE-81234" autoFocus />
      <button className="btn-primary btn-sm" onClick={save}>Save</button></span>
  );
  return item.supplier_order_ref
    ? <button disabled={!canWrite} onClick={() => setEditing(true)} className="font-mono text-xs text-ink hover:text-royal">{item.supplier_order_ref}</button>
    : canWrite ? <button onClick={() => setEditing(true)} className="text-xs font-semibold text-royal">+ Add</button> : <span className="text-slate-400">—</span>;
}


function SupplierOrders({ orderId }: { orderId: number }) {
  const [rows, setRows] = useState<any[] | null>(null);
  useEffect(() => { api(`/api/purchase-orders/?order=${orderId}`).then((d) => setRows(d.results)).catch(() => setRows([])); }, [orderId]);
  if (!rows || rows.length === 0) return null;
  return (
    <section className="card p-5">
      <div className="flex items-center justify-between"><h2 className="font-semibold text-ink">Supplier orders</h2>
        <Link href={appHref("/purchasing")} className="text-sm font-semibold text-royal">Purchasing →</Link></div>
      <ul className="mt-3 divide-y divide-slate-100">
        {rows.map((po) => (
          <li key={po.id} className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm">
            <div><p className="font-medium">{po.supplier_name || "No supplier"} · <span className="font-mono">{po.reference}</span>{po.automatic && <span className="badge ml-2 bg-royal-50 text-royal">⚡ auto</span>}</p>
              <p className="text-xs text-slate-500">{po.supplier_order_id ? `Supplier order ${po.supplier_order_id}` : po.review_reason || po.last_error || "Not placed yet"}</p></div>
            <div className="text-right"><span className="badge bg-cloud text-ink">{po.status_label}</span>
              {po.margin != null && <p className="mt-1 text-xs text-slate-500">Profit {money(po.margin, po.revenue_currency)}</p>}</div>
          </li>
        ))}
      </ul>
    </section>
  );
}
