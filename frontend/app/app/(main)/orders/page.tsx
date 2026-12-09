"use client";
import { useState } from "react";
import { useApp } from "@/components/app/context";
import { Alert, Badge, DataTable, ExportButton, Modal, PageHeader, Pager, useList } from "@/components/app/ui";
import { api, dateTime, money } from "@/lib/api";
import { appHref } from "@/lib/urls";

const STATUSES = ["pending", "payment_pending", "paid", "processing", "supplier_confirmed", "shipped", "in_transit", "delivered", "cancelled", "refund_pending", "refunded"];
const CHANNELS = ["manual", "bizzangu_store", "woocommerce", "shopify", "ebay", "amazon", "demo"];

export default function Orders() {
  const { clientQs, me } = useApp();
  const [status, setStatus] = useState("");
  const [channel, setChannel] = useState("");
  const [q, setQ] = useState("");
  const [creating, setCreating] = useState(false);
  const list = useList(`/api/orders/?${clientQs}status=${status}&channel=${channel}&search=${encodeURIComponent(q)}&ordering=-placed_at`);
  const canCreate = me && ["admin", "order_officer", "store_manager", "support_agent"].includes(me.role);
  return (
    <>
      <PageHeader title="Orders" subtitle="Every order across your store and connected channels."
        actions={<><ExportButton kind="orders" /><ExportButton kind="order-items" label="Export lines" />{canCreate && <button className="btn-primary" onClick={() => setCreating(true)}>+ New manual order</button>}</>} />
      <div className="mb-4 flex flex-wrap gap-2">
        <input className="input max-w-xs" placeholder="Search reference, customer…" value={q} onChange={(e) => setQ(e.target.value)} />
        <select className="input max-w-[200px]" value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">All statuses</option>{STATUSES.map((s) => <option key={s} value={s}>{s.replace(/_/g, " ")}</option>)}
        </select>
        <select className="input max-w-[200px]" value={channel} onChange={(e) => setChannel(e.target.value)}>
          <option value="">All channels</option>{CHANNELS.map((s) => <option key={s} value={s}>{s.replace(/_/g, " ")}</option>)}
        </select>
      </div>
      {list.error && <Alert>{list.error}</Alert>}
      <DataTable rows={list.results} href={(r) => appHref(`/orders/${r.id}`)} empty={list.loading ? "Loading…" : "No orders match."}
        columns={[
          { key: "reference", label: "Reference", render: (r) => <>{r.reference}{r.is_demo && <span className="badge ml-2 bg-amber-100 text-amber-800">demo</span>}</> },
          { key: "placed_at", label: "Placed", render: (r) => dateTime(r.placed_at) },
          { key: "customer_name", label: "Customer", render: (r) => r.customer_name || "—" },
          { key: "channel", label: "Channel", render: (r) => r.channel.replace("_", " ") },
          { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> },
          { key: "total", label: "Total", render: (r) => money(r.total, r.currency), className: "text-right" },
          { key: "gross_contribution", label: "Contribution", render: (r) => money(r.gross_contribution, r.currency), className: "text-right" },
        ]} />
      <Pager list={list} />
      {creating && <NewOrder onClose={() => setCreating(false)} onCreated={(o) => (window.location.href = appHref(`/orders/${o.id}`))} />}
    </>
  );
}

function NewOrder({ onClose, onCreated }: { onClose: () => void; onCreated: (o: any) => void }) {
  const { clientId, clients, me } = useApp();
  const [client, setClient] = useState<number | null>(clientId || me?.client || null);
  const [items, setItems] = useState<any[]>([{ product: "", quantity: 1, unit_price: "" }]);
  const [shipping, setShipping] = useState("0");
  const [currency, setCurrency] = useState("USD");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState("");
  const products = useList(client ? `/api/products/?client=${client}&page_size=200` : null, [client]);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const body = {
        client, currency, shipping_charged: shipping, notes,
        items: items.filter((i) => i.product).map((i) => {
          const p = products.results.find((x: any) => x.id === Number(i.product));
          const offer = p?.supplier_offers?.find((o: any) => o.is_primary) || p?.supplier_offers?.[0];
          return { product: Number(i.product), supplier_offer: offer?.id ?? null, title: p?.name, quantity: Number(i.quantity), unit_price: i.unit_price || p?.selling_price };
        }),
      };
      onCreated(await api("/api/orders/", { method: "POST", body }));
    } catch (err: any) { setError(err.message); }
  }
  return (
    <Modal title="New manual order" onClose={onClose} wide>
      <form onSubmit={submit} className="space-y-4">
        {me?.is_bizzangu_staff && (
          <div><label className="label">Client *</label>
            <select className="input" required value={client ?? ""} onChange={(e) => setClient(Number(e.target.value) || null)}>
              <option value="">Choose…</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.business_name}</option>)}
            </select></div>
        )}
        <div className="space-y-2">
          <label className="label">Items</label>
          {items.map((it, i) => (
            <div key={i} className="grid grid-cols-[1fr_80px_110px_auto] gap-2">
              <select className="input" value={it.product} onChange={(e) => setItems(items.map((x, j) => j === i ? { ...x, product: e.target.value } : x))}>
                <option value="">Product…</option>{products.results.map((p: any) => <option key={p.id} value={p.id}>{p.sku} · {p.name}</option>)}
              </select>
              <input className="input" type="number" min={1} value={it.quantity} onChange={(e) => setItems(items.map((x, j) => j === i ? { ...x, quantity: e.target.value } : x))} />
              <input className="input" type="number" step="0.01" placeholder="Unit price" value={it.unit_price} onChange={(e) => setItems(items.map((x, j) => j === i ? { ...x, unit_price: e.target.value } : x))} />
              <button type="button" className="btn-ghost btn-sm" onClick={() => setItems(items.filter((_, j) => j !== i))}>✕</button>
            </div>
          ))}
          <button type="button" className="btn-outline btn-sm" onClick={() => setItems([...items, { product: "", quantity: 1, unit_price: "" }])}>+ Add item</button>
          <p className="text-xs text-slate-500">Leave unit price empty to use the product's selling price. Supplier cost is taken from its primary offer.</p>
        </div>
        <div className="grid gap-4 sm:grid-cols-3">
          <div><label className="label">Currency</label><input className="input" value={currency} maxLength={3} onChange={(e) => setCurrency(e.target.value.toUpperCase())} /></div>
          <div><label className="label">Shipping charged</label><input className="input" type="number" step="0.01" value={shipping} onChange={(e) => setShipping(e.target.value)} /></div>
        </div>
        <div><label className="label">Notes</label><textarea className="input" rows={2} value={notes} onChange={(e) => setNotes(e.target.value)} /></div>
        {error && <Alert>{error}</Alert>}
        <div className="flex justify-end"><button className="btn-primary">Create order</button></div>
      </form>
    </Modal>
  );
}
