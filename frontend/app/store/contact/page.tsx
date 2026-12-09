"use client";
import { useState } from "react";
import { api } from "@/lib/api";

export default function StoreContact() {
  const [done, setDone] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      const r = await api("/api/public/store-contact/", { method: "POST", body: Object.fromEntries(new FormData(e.currentTarget).entries()) });
      setDone(r.message);
    } catch (err: any) { setError(err.message); }
    setBusy(false);
  }
  return (
    <div className="container-x max-w-2xl py-12">
      <h1 className="text-3xl font-bold text-navy">Contact support</h1>
      <p className="mt-2 text-slate-600">Questions about an order, a return or a product? We reply by email, usually within one business day.</p>
      {done ? <p className="card mt-6 border-emerald bg-emerald-50 p-6">{done}</p> : (
        <form onSubmit={submit} className="card mt-6 space-y-4 p-6">
          <div className="grid gap-4 sm:grid-cols-2">
            <div><label className="label" htmlFor="name">Name *</label><input id="name" name="name" required className="input" /></div>
            <div><label className="label" htmlFor="email">Email *</label><input id="email" name="email" type="email" required className="input" /></div>
            <div><label className="label" htmlFor="category">Topic</label>
              <select id="category" name="category" className="input">
                <option value="order">Order / delivery</option><option value="return">Return or refund</option>
                <option value="product">Product question</option><option value="other">Other</option>
              </select></div>
            <div><label className="label" htmlFor="order_reference">Order reference</label><input id="order_reference" name="order_reference" className="input" placeholder="Optional" /></div>
          </div>
          <div><label className="label" htmlFor="message">Message *</label><textarea id="message" name="message" required minLength={10} rows={5} className="input" /></div>
          <input type="text" name="website" tabIndex={-1} autoComplete="off" className="hidden" aria-hidden="true" />
          {error && <p className="rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}
          <button className="btn-primary" disabled={busy}>{busy ? "Sending…" : "Send message"}</button>
        </form>
      )}
    </div>
  );
}
