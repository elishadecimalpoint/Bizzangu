"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { ProductImage } from "@/components/ProductCard";
import { api, money } from "@/lib/api";
import { cart, useCart } from "@/lib/cart";
import { storeHref } from "@/lib/urls";

export default function CartPage() {
  const { lines, ready } = useCart();
  const [quote, setQuote] = useState<any>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!ready) return;
    if (lines.length === 0) { setQuote(null); return; }
    api("/api/store/quote/", { method: "POST", body: { items: lines.map((l) => ({ sku: l.sku, quantity: l.quantity })) } })
      .then((q) => { setQuote(q); setError(""); })
      .catch((e) => setError(e.message));
  }, [lines, ready]);

  if (!ready) return <div className="container-x py-16" />;
  if (lines.length === 0) {
    return (
      <div className="container-x py-20 text-center">
        <h1 className="text-2xl font-bold text-navy">Your cart is empty</h1>
        <Link href={storeHref("/shop")} className="btn-primary mt-6">Start shopping</Link>
      </div>
    );
  }
  return (
    <div className="container-x py-10">
      <h1 className="text-3xl font-bold text-navy">Your cart</h1>
      <div className="mt-8 grid gap-10 lg:grid-cols-[1fr_340px]">
        <ul className="divide-y divide-slate-200 border-y border-slate-200">
          {lines.map((l) => (
            <li key={l.sku} className="flex gap-4 py-5">
              <div className="h-24 w-24 shrink-0 overflow-hidden rounded-lg bg-mist"><ProductImage src={l.image} name={l.name} /></div>
              <div className="flex flex-1 flex-col">
                <Link href={storeHref(`/product/${encodeURIComponent(l.sku)}`)} className="font-medium text-navy">{l.name}</Link>
                <p className="text-sm text-slate-500">{money(l.price, l.currency)} each</p>
                <div className="mt-auto flex items-center gap-3">
                  <select value={l.quantity} onChange={(e) => cart.set(l.sku, Number(e.target.value))} className="input w-20 py-1" aria-label="Quantity">
                    {Array.from({ length: 20 }, (_, i) => i + 1).map((n) => <option key={n}>{n}</option>)}
                  </select>
                  <button onClick={() => cart.remove(l.sku)} className="text-sm text-slate-500 hover:text-red-600">Remove</button>
                </div>
              </div>
              <p className="font-semibold">{money(Number(l.price) * l.quantity, l.currency)}</p>
            </li>
          ))}
        </ul>
        <aside className="card h-fit p-6">
          <h2 className="font-semibold text-navy">Order summary</h2>
          {error && <p className="mt-3 rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}
          {quote && (
            <dl className="mt-4 space-y-2 text-sm">
              <div className="flex justify-between"><dt>Subtotal</dt><dd>{money(quote.subtotal, quote.currency)}</dd></div>
              <div className="flex justify-between"><dt>Shipping</dt><dd>{Number(quote.shipping) === 0 ? "Free" : money(quote.shipping, quote.currency)}</dd></div>
              <div className="flex justify-between border-t border-slate-200 pt-2 text-base font-semibold"><dt>Total</dt><dd>{money(quote.total, quote.currency)}</dd></div>
            </dl>
          )}
          <Link href={storeHref("/checkout")} className={`btn-primary mt-6 w-full py-3 ${error ? "pointer-events-none opacity-50" : ""}`}>Checkout</Link>
          <p className="mt-3 text-center text-xs text-slate-500">Prices are confirmed at checkout.</p>
        </aside>
      </div>
    </div>
  );
}
