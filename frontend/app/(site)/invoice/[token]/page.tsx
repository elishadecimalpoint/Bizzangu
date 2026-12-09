"use client";
import { use, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Confetti } from "@/components/motion";
import { api, dateOnly, money } from "@/lib/api";

export default function InvoicePage({ params }: { params: Promise<{ token: string }> }) {
  const { token } = use(params);
  const search = useSearchParams();
  const [inv, setInv] = useState<any>(null);
  const [error, setError] = useState("");
  const [email, setEmail] = useState("");
  const [busy, setBusy] = useState(false);
  const reference = search.get("reference") || search.get("trxref");

  useEffect(() => {
    const path = reference ? `/api/public/invoices/${token}/verify/?reference=${encodeURIComponent(reference)}` : `/api/public/invoices/${token}/`;
    api(path).then(setInv).catch((e) => setError(e.message));
  }, [token, reference]);

  async function pay() {
    setBusy(true); setError("");
    try { window.location.href = (await api(`/api/public/invoices/${token}/pay/`, { method: "POST", body: { email } })).redirect_url; }
    catch (e: any) { setError(e.message); setBusy(false); }
  }

  if (error && !inv) return <div className="container-x max-w-2xl py-24 text-center"><h1 className="h2">Invoice unavailable</h1><p className="mt-3 text-slate-600">{error}</p></div>;
  if (!inv) return <div className="container-x max-w-2xl py-24"><div className="skeleton h-96" /></div>;
  const paid = inv.status === "paid";
  return (
    <div className="bg-cloud py-16">
      {paid && reference && <Confetti />}
      <div className="container-x max-w-3xl">
        <div className="card overflow-hidden shadow-xl animate-pop">
          <div className="relative overflow-hidden bg-ink p-8 text-white">
            <div className="absolute -right-16 -top-16 h-56 w-56 rounded-full bg-royal/40 blur-3xl" />
            <div className="relative flex flex-wrap items-start justify-between gap-4">
              <div><p className="text-sm text-slate-400">Invoice</p><h1 className="text-3xl font-extrabold">{inv.number}</h1><p className="mt-1 text-slate-300">for {inv.client}</p></div>
              <div className="text-right"><p className="text-sm text-slate-400">Amount</p><p className="text-3xl font-extrabold text-skyb">{money(inv.total, inv.currency)}</p>
                <span className={`badge mt-2 ${paid ? "bg-emerald-400/20 text-emerald-300" : "bg-skyb/20 text-skyb-300"}`}>{inv.status_label}</span></div>
            </div>
          </div>
          <div className="p-8">
            <div className="flex gap-8 text-sm"><p><span className="text-slate-500">Issued</span><br />{dateOnly(inv.issue_date)}</p><p><span className="text-slate-500">Due</span><br />{dateOnly(inv.due_date)}</p></div>
            <table className="mt-6 w-full text-sm">
              <thead className="border-b text-left text-xs uppercase text-slate-500"><tr><th className="py-2">Description</th><th className="text-right">Qty</th><th className="text-right">Amount</th></tr></thead>
              <tbody className="divide-y">{inv.lines.map((l: any, i: number) => (
                <tr key={i}><td className="py-3">{l.description}</td><td className="text-right">{Number(l.quantity)}</td><td className="text-right">{money(l.amount, inv.currency)}</td></tr>))}</tbody>
            </table>
            <div className="mt-8 flex flex-wrap items-center justify-between gap-4 border-t pt-6">
              <a href={`/api/public/invoices/${token}/pdf/`} target="_blank" rel="noreferrer" className="btn-outline">Download PDF</a>
              {paid ? <p className="font-semibold text-emerald-600">✓ Paid — thank you!</p> : inv.can_pay ? (
                <div className="flex flex-wrap items-center gap-2">
                  <input className="input w-60" type="email" placeholder="Email for the receipt" value={email} onChange={(e) => setEmail(e.target.value)} />
                  <button className="btn-primary" onClick={pay} disabled={busy}>{busy ? "Opening Paystack…" : `Pay ${money(inv.total, inv.currency)}`}</button>
                </div>
              ) : <p className="text-sm text-slate-500">Online payment isn't available for this invoice. Please use the bank details provided.</p>}
            </div>
            {error && <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
          </div>
        </div>
        <p className="mt-6 text-center text-xs text-slate-500">Secure card payment by Paystack. Bizzangu never sees your card details.</p>
      </div>
    </div>
  );
}
