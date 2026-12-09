"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { api, money } from "@/lib/api";
import { promo, useCart } from "@/lib/cart";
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
  const [me, setMe] = useState<any>(null);
  const [country, setCountry] = useState("US");
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [applied, setApplied] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api("/api/store/config/").then(setConfig).catch(() => setConfig({}));
    api("/api/store/account/me/").then((m) => { setMe(m); setEmail(m.email); if (m.address?.country) setCountry(m.address.country); }).catch(() => null);
    const c = promo.get(); setCode(c); setApplied(c);
  }, []);
  const requote = useCallback(() => {
    if (!ready || !lines.length) return;
    api("/api/store/quote/", { method: "POST", body: { items: lines.map((l) => ({ sku: l.sku, quantity: l.quantity })), country, discount_code: applied, email } })
      .then((q) => { setQuote(q); setError(""); }).catch((e) => setError(e.message));
  }, [lines, ready, country, applied, email]);
  useEffect(() => { requote(); }, [lines, ready, country, applied]); // eslint-disable-line react-hooks/exhaustive-deps

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true); setError("");
    const f = Object.fromEntries(new FormData(e.currentTarget).entries()) as any;
    try {
      const r = await api("/api/store/checkout/", {
        method: "POST",
        body: { ...f, discount_code: quote?.discount_code || "", accept_terms: f.accept_terms === "on", items: lines.map((l) => ({ sku: l.sku, quantity: l.quantity })) },
      });
      promo.set("");
      window.location.href = r.redirect_url;
    } catch (err: any) { setError(err.message); setBusy(false); }
  }

  if (!ready) return <div className="container-x py-16"><div className="skeleton h-96" /></div>;
  if (!lines.length) return <div className="container-x py-24 text-center"><p className="text-slate-600">Your cart is empty.</p><Link href={storeHref("/shop")} className="btn-brown mt-6">Shop</Link></div>;
  const a = me?.address || {};
  return (
    <div className="bg-cocoa-50/50 py-12">
      <div className="container-x">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-3xl font-extrabold text-espresso">Checkout</h1>
          {!me && <p className="text-sm text-slate-600">Have an account? <Link href={storeHref("/account?next=/checkout")} className="font-semibold text-royal">Sign in</Link> for faster checkout.</p>}
        </div>
        {config && !config.payments_enabled && <p className="mt-4 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">Online payment isn't switched on yet. Please contact us to place an order.</p>}
        {config?.simulated_checkout && <p className="mt-4 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">Test mode: checkout is simulated. No payment is taken and no order will ship.</p>}
        <form onSubmit={submit} className="mt-8 grid gap-8 lg:grid-cols-[1fr_400px]">
          <div className="space-y-6">
            <fieldset className="card space-y-4 p-6 animate-fade-up">
              <legend className="sr-only">Contact</legend>
              <h2 className="flex items-center gap-2 font-bold text-espresso"><span className="flex h-7 w-7 items-center justify-center rounded-full bg-espresso text-xs text-white">1</span>Contact</h2>
              <div className="grid gap-4 sm:grid-cols-2">
                <div><label className="label" htmlFor="name">Full name *</label><input id="name" name="name" required autoComplete="name" defaultValue={me?.name} className="input" /></div>
                <div><label className="label" htmlFor="email">Email *</label><input id="email" name="email" type="email" required autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} onBlur={requote} className="input" /></div>
                <div><label className="label" htmlFor="phone">Phone</label><input id="phone" name="phone" autoComplete="tel" defaultValue={me?.phone} className="input" /></div>
              </div>
            </fieldset>
            <fieldset className="card space-y-4 p-6 animate-fade-up [animation-delay:80ms]">
              <legend className="sr-only">Delivery</legend>
              <h2 className="flex items-center gap-2 font-bold text-espresso"><span className="flex h-7 w-7 items-center justify-center rounded-full bg-espresso text-xs text-white">2</span>Delivery address</h2>
              <div><label className="label" htmlFor="country">Country *</label>
                <select id="country" name="country" required className="input" value={country} onChange={(e) => setCountry(e.target.value)}>
                  {COUNTRIES.map(([c, n]) => <option key={c} value={c}>{n}</option>)}
                </select></div>
              <div><label className="label" htmlFor="line1">Address line 1 *</label><input id="line1" name="line1" required autoComplete="address-line1" defaultValue={a.line1} className="input" /></div>
              <div><label className="label" htmlFor="line2">Address line 2</label><input id="line2" name="line2" autoComplete="address-line2" defaultValue={a.line2} className="input" /></div>
              <div className="grid gap-4 sm:grid-cols-3">
                <div><label className="label" htmlFor="city">City *</label><input id="city" name="city" required autoComplete="address-level2" defaultValue={a.city} className="input" /></div>
                <div><label className="label" htmlFor="region">State / county</label><input id="region" name="region" autoComplete="address-level1" defaultValue={a.region} className="input" /></div>
                <div><label className="label" htmlFor="postcode">Postcode / ZIP</label><input id="postcode" name="postcode" autoComplete="postal-code" defaultValue={a.postcode} className="input" /></div>
              </div>
              <div><label className="label" htmlFor="notes">Delivery notes</label><textarea id="notes" name="notes" rows={2} maxLength={1000} className="input" /></div>
            </fieldset>
          </div>
          <aside className="card h-fit p-6 lg:sticky lg:top-32 animate-fade-up [animation-delay:160ms]">
            <h2 className="flex items-center gap-2 font-bold text-espresso"><span className="flex h-7 w-7 items-center justify-center rounded-full bg-espresso text-xs text-white">3</span>Review &amp; pay</h2>
            <ul className="mt-4 space-y-2 text-sm">
              {(quote?.lines || []).map((l: any) => <li key={l.sku} className="flex justify-between gap-2"><span>{l.quantity} × {l.name}</span><span>{money(l.line_total, quote.currency)}</span></li>)}
            </ul>
            <div className="mt-4 flex gap-2">
              <input className="input py-2" placeholder="Discount code" value={code} onChange={(e) => setCode(e.target.value)} aria-label="Discount code" />
              <button type="button" className="btn-outline btn-sm" onClick={() => { const c = code.trim().toUpperCase(); promo.set(c); setApplied(c); }}>Apply</button>
            </div>
            {quote?.discount_error && <p className="mt-2 text-xs text-red-600">{quote.discount_error}</p>}
            {quote ? (
              <dl className="mt-4 space-y-1.5 border-t border-cocoa-100 pt-4 text-sm">
                <div className="flex justify-between"><dt>Subtotal</dt><dd>{money(quote.subtotal, quote.currency)}</dd></div>
                {Number(quote.discount) > 0 && <div className="flex justify-between text-royal"><dt>Discount ({quote.discount_code})</dt><dd>−{money(quote.discount, quote.currency)}</dd></div>}
                <div className="flex justify-between"><dt>Shipping{quote.shipping_zone ? ` · ${quote.shipping_zone}` : ""}</dt><dd>{Number(quote.shipping) === 0 ? <span className="font-semibold text-royal">Free</span> : money(quote.shipping, quote.currency)}</dd></div>
                {Number(quote.tax) > 0 && <div className="flex justify-between"><dt>{quote.tax_label}</dt><dd>{money(quote.tax, quote.currency)}</dd></div>}
                {quote.delivery_estimate && <p className="text-xs text-slate-500">Estimated delivery: {quote.delivery_estimate}</p>}
                <div className="flex justify-between pt-2 text-xl font-extrabold text-espresso"><dt>Total</dt><dd>{money(quote.total, quote.currency)}</dd></div>
              </dl>
            ) : <div className="skeleton mt-4 h-28" />}
            <label className="mt-5 flex items-start gap-2 text-xs text-slate-600">
              <input type="checkbox" name="accept_terms" required className="mt-0.5 accent-cocoa" />
              <span>I accept the <a href={siteUrl("/terms")} className="text-royal underline" target="_blank">terms</a> and <Link href={storeHref("/returns")} className="text-royal underline" target="_blank">returns policy</Link>.</span>
            </label>
            {error && <p className="mt-3 rounded-lg bg-red-50 p-2 text-sm text-red-700">{error}</p>}
            <button className="btn-brown mt-5 w-full py-4 text-base" disabled={busy || !quote || (config && !config.payments_enabled)}>
              {busy ? "Redirecting to secure payment…" : `Pay ${quote ? money(quote.total, quote.currency) : ""}`}
            </button>
            <p className="mt-3 text-center text-xs text-slate-500">🔒 You'll pay on Paystack's secure page. Card details never reach our servers.</p>
          </aside>
        </form>
      </div>
    </div>
  );
}
