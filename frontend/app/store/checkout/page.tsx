"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, money } from "@/lib/api";
import { useCart } from "@/lib/cart";
import { siteUrl, storeHref } from "@/lib/urls";

const COUNTRIES: [string, string][] = [
  ["US", "United States"], ["GB", "United Kingdom"], ["CA", "Canada"], ["AU", "Australia"], ["IE", "Ireland"],
  ["DE", "Germany"], ["FR", "France"], ["NL", "Netherlands"], ["BE", "Belgium"], ["ES", "Spain"], ["IT", "Italy"],
  ["SE", "Sweden"], ["DK", "Denmark"], ["NO", "Norway"], ["FI", "Finland"], ["AT", "Austria"], ["CH", "Switzerland"],
  ["PT", "Portugal"], ["PL", "Poland"], ["NZ", "New Zealand"], ["KE", "Kenya"],
];

export default function Checkout() {
  const { lines, ready } = useCart();
  const [quote, setQuote] = useState<any>(null);
  const [config, setConfig] = useState<any>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => { api("/api/store/config/").then(setConfig).catch(() => setConfig({})); }, []);
  useEffect(() => {
    if (!ready || !lines.length) return;
    api("/api/store/quote/", { method: "POST", body: { items: lines.map((l) => ({ sku: l.sku, quantity: l.quantity })) } })
      .then(setQuote).catch((e) => setError(e.message));
  }, [lines, ready]);

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const f = Object.fromEntries(new FormData(e.currentTarget).entries()) as any;
    try {
      const r = await api("/api/store/checkout/", {
        method: "POST",
        body: { ...f, accept_terms: f.accept_terms === "on", items: lines.map((l) => ({ sku: l.sku, quantity: l.quantity })) },
      });
      sessionStorage.setItem("bizzangu_last_order", r.order_reference);
      window.location.href = r.redirect_url; // Paystack hosted page (or the simulated completion page)
    } catch (err: any) {
      setError(err.message);
      setBusy(false);
    }
  }

  if (!ready) return <div className="container-x py-16" />;
  if (!lines.length) {
    return <div className="container-x py-20 text-center"><p>Your cart is empty.</p><Link href={storeHref("/shop")} className="btn-primary mt-4">Shop</Link></div>;
  }
  return (
    <div className="container-x py-10">
      <h1 className="text-3xl font-bold text-navy">Checkout</h1>
      {config && !config.payments_enabled && (
        <p className="mt-4 rounded-lg bg-amber-50 p-4 text-sm text-amber-900">Online payment is not switched on yet. Please contact us to place an order.</p>
      )}
      {config?.simulated_checkout && (
        <p className="mt-4 rounded-lg bg-amber-50 p-4 text-sm text-amber-900">Test mode: checkout is simulated. No payment is taken and no order will ship.</p>
      )}
      <form onSubmit={submit} className="mt-8 grid gap-10 lg:grid-cols-[1fr_340px]">
        <div className="space-y-6">
          <fieldset className="card space-y-4 p-6">
            <legend className="px-1 font-semibold text-navy">Contact</legend>
            <div className="grid gap-4 sm:grid-cols-2">
              <div><label className="label" htmlFor="name">Full name *</label><input id="name" name="name" required autoComplete="name" className="input" /></div>
              <div><label className="label" htmlFor="email">Email *</label><input id="email" name="email" type="email" required autoComplete="email" className="input" /></div>
              <div><label className="label" htmlFor="phone">Phone</label><input id="phone" name="phone" autoComplete="tel" className="input" /></div>
            </div>
          </fieldset>
          <fieldset className="card space-y-4 p-6">
            <legend className="px-1 font-semibold text-navy">Delivery address</legend>
            <div><label className="label" htmlFor="line1">Address line 1 *</label><input id="line1" name="line1" required autoComplete="address-line1" className="input" /></div>
            <div><label className="label" htmlFor="line2">Address line 2</label><input id="line2" name="line2" autoComplete="address-line2" className="input" /></div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div><label className="label" htmlFor="city">City *</label><input id="city" name="city" required autoComplete="address-level2" className="input" /></div>
              <div><label className="label" htmlFor="region">State / county</label><input id="region" name="region" autoComplete="address-level1" className="input" /></div>
              <div><label className="label" htmlFor="postcode">Postcode / ZIP</label><input id="postcode" name="postcode" autoComplete="postal-code" className="input" /></div>
              <div><label className="label" htmlFor="country">Country *</label>
                <select id="country" name="country" required className="input" defaultValue="US">
                  {COUNTRIES.map(([c, n]) => <option key={c} value={c}>{n}</option>)}
                </select>
              </div>
            </div>
            <div><label className="label" htmlFor="notes">Delivery notes</label><textarea id="notes" name="notes" rows={2} maxLength={1000} className="input" /></div>
          </fieldset>
        </div>
        <aside className="card h-fit p-6">
          <h2 className="font-semibold text-navy">Your order</h2>
          <ul className="mt-4 space-y-2 text-sm">
            {(quote?.lines || []).map((l: any) => (
              <li key={l.sku} className="flex justify-between gap-2"><span>{l.quantity} × {l.name}</span><span>{money(l.line_total, quote.currency)}</span></li>
            ))}
          </ul>
          {quote && (
            <dl className="mt-4 space-y-1 border-t border-slate-200 pt-3 text-sm">
              <div className="flex justify-between"><dt>Shipping</dt><dd>{Number(quote.shipping) === 0 ? "Free" : money(quote.shipping, quote.currency)}</dd></div>
              <div className="flex justify-between text-base font-semibold"><dt>Total</dt><dd>{money(quote.total, quote.currency)}</dd></div>
            </dl>
          )}
          <label className="mt-5 flex items-start gap-2 text-xs text-slate-600">
            <input type="checkbox" name="accept_terms" required className="mt-0.5" />
            <span>I accept the <a href={siteUrl("/terms")} className="text-emerald underline" target="_blank">terms</a> and{" "}
              <Link href={storeHref("/returns")} className="text-emerald underline" target="_blank">returns policy</Link>.</span>
          </label>
          {error && <p className="mt-3 rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}
          <button className="btn-primary mt-5 w-full py-3" disabled={busy || !quote || (config && !config.payments_enabled)}>
            {busy ? "Redirecting to payment…" : `Pay ${quote ? money(quote.total, quote.currency) : ""}`}
          </button>
          <p className="mt-3 text-center text-xs text-slate-500">You'll pay securely on Paystack. Card details never reach our servers.</p>
        </aside>
      </form>
    </div>
  );
}
