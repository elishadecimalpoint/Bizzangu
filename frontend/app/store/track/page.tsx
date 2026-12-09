"use client";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api, dateOnly, money } from "@/lib/api";

const STEPS = ["payment_pending", "paid", "processing", "supplier_confirmed", "shipped", "in_transit", "delivered"];
const LABELS: Record<string, string> = { payment_pending: "Awaiting payment", paid: "Paid", processing: "Processing", supplier_confirmed: "Being prepared",
  shipped: "Shipped", in_transit: "In transit", delivered: "Delivered" };

function Track() {
  const params = useSearchParams();
  const [order, setOrder] = useState<any>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true); setError("");
    const f = Object.fromEntries(new FormData(e.currentTarget).entries());
    try { setOrder(await api("/api/store/track/", { method: "POST", body: f })); }
    catch (err: any) { setError(err.message); setOrder(null); }
    setBusy(false);
  }
  const idx = order ? STEPS.indexOf(order.status) : -1;
  return (
    <div className="container-x max-w-2xl py-12">
      <h1 className="text-3xl font-bold text-navy">Track your order</h1>
      <form onSubmit={submit} className="card mt-6 grid gap-4 p-6 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
        <div><label className="label" htmlFor="reference">Order reference</label><input id="reference" name="reference" required defaultValue={params.get("reference") || ""} className="input" placeholder="BZ-…" /></div>
        <div><label className="label" htmlFor="email">Email used at checkout</label><input id="email" name="email" type="email" required className="input" /></div>
        <button className="btn-primary" disabled={busy}>{busy ? "Checking…" : "Track"}</button>
      </form>
      {error && <p className="mt-4 rounded bg-red-50 p-3 text-sm text-red-700">{error}</p>}
      {order && (
        <div className="card mt-6 p-6">
          <div className="flex justify-between"><h2 className="font-semibold text-navy">{order.reference}</h2><span className="badge bg-emerald-50 text-emerald">{order.status_label}</span></div>
          <p className="text-sm text-slate-500">Placed {dateOnly(order.placed_at)}</p>
          {idx >= 0 && (
            <ol className="mt-6 grid grid-cols-7 gap-1 text-center text-[11px]">
              {STEPS.map((s, i) => (
                <li key={s}><div className={`mx-auto h-2 rounded-full ${i <= idx ? "bg-emerald" : "bg-slate-200"}`} /><span className={i <= idx ? "text-navy" : "text-slate-400"}>{LABELS[s]}</span></li>
              ))}
            </ol>
          )}
          {["cancelled", "refund_pending", "refunded"].includes(order.status) && <p className="mt-4 text-sm text-slate-600">This order is {order.status_label.toLowerCase()}.</p>}
          {order.shipments.length > 0 && (
            <div className="mt-6">
              <h3 className="text-sm font-semibold text-navy">Shipments</h3>
              {order.shipments.map((s: any, i: number) => (
                <p key={i} className="mt-1 text-sm">{s.carrier || "Courier"}: {s.tracking_url ? <a href={s.tracking_url} className="text-emerald underline" target="_blank" rel="noreferrer">{s.tracking_number}</a> : s.tracking_number} · {s.status}</p>
              ))}
            </div>
          )}
          <ul className="mt-6 space-y-1 border-t pt-3 text-sm">
            {order.items.map((i: any) => <li key={i.title} className="flex justify-between"><span>{i.quantity} × {i.title}</span><span>{money(i.line_total, order.currency)}</span></li>)}
            <li className="flex justify-between font-semibold"><span>Total</span><span>{money(order.total, order.currency)}</span></li>
          </ul>
        </div>
      )}
    </div>
  );
}

export default function Page() {
  return <Suspense><Track /></Suspense>;
}
