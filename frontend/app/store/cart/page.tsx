"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ProductImage } from "@/components/ProductCard";
import { api, money } from "@/lib/api";
import { cart, promo, useCart } from "@/lib/cart";
import { storeHref } from "@/lib/urls";

export default function CartPage() {
  const { lines, ready } = useCart();
  const [quote, setQuote] = useState<any>(null);
  const [error, setError] = useState("");
  const [code, setCode] = useState("");
  const [applied, setApplied] = useState("");

  useEffect(() => { const c = promo.get(); setCode(c); setApplied(c); }, []);
  useEffect(() => {
    if (!ready) return;
    if (lines.length === 0) { setQuote(null); return; }
    api("/api/store/quote/", { method: "POST", body: { items: lines.map((l) => ({ sku: l.sku, quantity: l.quantity })), discount_code: applied } })
      .then((q) => { setQuote(q); setError(""); })
      .catch((e) => setError(e.message));
  }, [lines, ready, applied]);

  if (!ready) return <div className="container-x py-16"><div className="skeleton h-64" /></div>;
  if (lines.length === 0) {
    return (
      <div className="container-x py-24 text-center animate-fade-up">
        <p className="text-6xl">🛒</p>
        <h1 className="mt-4 text-3xl font-extrabold text-espresso">Your cart is empty</h1>
        <p className="mt-2 text-slate-500">Find something that makes your home a little calmer.</p>
        <Link href={storeHref("/shop")} className="btn-brown mt-8 px-8 py-3.5">Start shopping →</Link>
      </div>
    );
  }
  return (
    <div className="container-x py-12">
      <h1 className="text-3xl font-extrabold text-espresso">Your cart</h1>
      <div className="mt-8 grid gap-10 lg:grid-cols-[1fr_380px]">
        <ul className="divide-y divide-cocoa-100 border-y border-cocoa-100">
          {lines.map((l) => (
            <li key={l.sku} className="flex gap-5 py-6 animate-fade-up">
              <div className="h-28 w-28 shrink-0 overflow-hidden rounded-2xl bg-cocoa-50"><ProductImage src={l.image} name={l.name} /></div>
              <div className="flex flex-1 flex-col">
                <Link href={storeHref(`/product/${encodeURIComponent(l.sku)}`)} className="font-semibold text-espresso hover:text-royal">{l.name}</Link>
                <p className="text-sm text-slate-500">{money(l.price, l.currency)} each</p>
                <div className="mt-auto flex items-center gap-4">
                  <div className="flex items-center rounded-full border border-cocoa-100">
                    <button className="px-3 py-1 text-lg" onClick={() => (l.quantity > 1 ? cart.set(l.sku, l.quantity - 1) : cart.remove(l.sku))} aria-label="Decrease">−</button>
                    <span className="w-8 text-center text-sm font-semibold">{l.quantity}</span>
                    <button className="px-3 py-1 text-lg" onClick={() => cart.set(l.sku, l.quantity + 1)} aria-label="Increase">+</button>
                  </div>
                  <button onClick={() => cart.remove(l.sku)} className="text-sm text-slate-400 transition hover:text-red-600">Remove</button>
                </div>
              </div>
              <p className="font-bold text-ink">{money(Number(l.price) * l.quantity, l.currency)}</p>
            </li>
          ))}
        </ul>
        <aside className="card h-fit p-6 lg:sticky lg:top-32">
          <h2 className="font-bold text-espresso">Order summary</h2>
          <form className="mt-4 flex gap-2" onSubmit={(e) => { e.preventDefault(); const c = code.trim().toUpperCase(); promo.set(c); setApplied(c); }}>
            <input className="input py-2" placeholder="Discount code" value={code} onChange={(e) => setCode(e.target.value)} aria-label="Discount code" />
            <button className="btn-outline btn-sm whitespace-nowrap">Apply</button>
          </form>
          {quote?.discount_error && <p className="mt-2 text-xs text-red-600">{quote.discount_error}</p>}
          {quote?.discount_code && <p className="mt-2 text-xs font-semibold text-royal">✓ {quote.discount_code} applied</p>}
          {error && <p className="mt-3 rounded-lg bg-red-50 p-2 text-sm text-red-700">{error}</p>}
          {quote ? (
            <dl className="mt-5 space-y-2 text-sm">
              <div className="flex justify-between"><dt>Subtotal</dt><dd>{money(quote.subtotal, quote.currency)}</dd></div>
              {Number(quote.discount) > 0 && <div className="flex justify-between text-royal"><dt>Discount</dt><dd>−{money(quote.discount, quote.currency)}</dd></div>}
              <div className="flex justify-between text-slate-500"><dt>Shipping &amp; tax</dt><dd>At checkout</dd></div>
              <div className="flex justify-between border-t border-cocoa-100 pt-3 text-lg font-extrabold text-espresso"><dt>Estimated total</dt><dd>{money(Number(quote.subtotal) - Number(quote.discount), quote.currency)}</dd></div>
            </dl>
          ) : <div className="skeleton mt-5 h-24" />}
          <Link href={storeHref("/checkout")} className={`btn-brown mt-6 w-full py-3.5 text-base ${error ? "pointer-events-none opacity-50" : ""}`}>Checkout →</Link>
        </aside>
      </div>
    </div>
  );
}
