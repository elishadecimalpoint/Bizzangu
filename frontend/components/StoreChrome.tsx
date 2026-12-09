"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { Logo } from "./Logo";
import { ProductImage } from "./ProductCard";
import { api, money } from "@/lib/api";
import { cart, useCart } from "@/lib/cart";
import { siteUrl, storeHref } from "@/lib/urls";

export function StoreHeader() {
  const { count } = useCart();
  const [q, setQ] = useState("");
  const [bump, setBump] = useState(false);
  const [me, setMe] = useState<any>(null);
  useEffect(() => {
    api("/api/store/account/me/").then(setMe).catch(() => setMe(null));
    const on = () => { setBump(true); setTimeout(() => setBump(false), 400); };
    window.addEventListener("bizzangu-cart", on);
    return () => window.removeEventListener("bizzangu-cart", on);
  }, []);
  return (
    <header className="sticky top-0 z-40 shadow-sm">
      <div className="relative overflow-hidden bg-gradient-to-r from-espresso-900 via-espresso to-espresso-900 py-2 text-center text-xs font-medium text-cocoa-100">
        <span className="inline-flex items-center gap-2"><span className="h-1.5 w-1.5 rounded-full bg-skyb animate-pulse-ring" />
          Tracked delivery to the US, UK, Canada, Australia &amp; Europe · 30-day returns</span>
      </div>
      <div className="border-b border-cocoa-100 bg-white/95 backdrop-blur-xl">
        <div className="container-x flex h-[72px] items-center gap-6">
          <Link href={storeHref("/")} aria-label="Bizzangu Store home"><Logo suffix="Store" warm /></Link>
          <form action={storeHref("/shop")} className="relative hidden flex-1 md:block">
            <svg className="pointer-events-none absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><circle cx="11" cy="11" r="7" /><path d="M20 20l-3.5-3.5" /></svg>
            <input name="q" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search organisers, storage, travel…"
              className="input max-w-md rounded-full border-cocoa-100 bg-cocoa-50 pl-10 focus:border-cocoa focus:ring-cocoa/15" />
          </form>
          <nav className="ml-auto flex items-center gap-1 text-sm font-medium">
            <Link href={storeHref("/shop")} className="rounded-full px-3.5 py-2 text-slate-700 transition hover:bg-cocoa-50 hover:text-espresso">Shop</Link>
            <Link href={storeHref("/track")} className="hidden rounded-full px-3.5 py-2 text-slate-700 transition hover:bg-cocoa-50 hover:text-espresso sm:block">Track order</Link>
            <Link href={storeHref("/account")} className="hidden items-center gap-1.5 rounded-full px-3.5 py-2 text-slate-700 transition hover:bg-cocoa-50 hover:text-espresso sm:flex">
              <svg className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24"><circle cx="12" cy="8" r="4" /><path d="M4 21c1.5-4 4.5-6 8-6s6.5 2 8 6" /></svg>
              {me ? me.name.split(" ")[0] : "Sign in"}
            </Link>
            <button onClick={() => window.dispatchEvent(new Event("bizzangu-cart-open"))}
              className={`relative rounded-full bg-espresso p-2.5 text-white transition hover:bg-cocoa ${bump ? "animate-pop" : ""}`} aria-label={`Cart, ${count} items`}>
              <svg className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24">
                <path d="M3 4h2l2.4 10.2a2 2 0 002 1.6h7.7a2 2 0 002-1.5L21 8H6.2M10 20a1 1 0 100-2 1 1 0 000 2zm8 0a1 1 0 100-2 1 1 0 000 2z" />
              </svg>
              {count > 0 && <span className="absolute -right-1 -top-1 flex h-5 min-w-5 items-center justify-center rounded-full bg-skyb px-1 text-[10px] font-bold text-ink ring-2 ring-white">{count}</span>}
            </button>
          </nav>
        </div>
      </div>
    </header>
  );
}

export function CartDrawer() {
  const { lines, count } = useCart();
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const on = () => setOpen(true);
    window.addEventListener("bizzangu-cart-open", on);
    return () => window.removeEventListener("bizzangu-cart-open", on);
  }, []);
  useEffect(() => {
    const k = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    window.addEventListener("keydown", k);
    return () => window.removeEventListener("keydown", k);
  }, []);
  if (!open) return null;
  const subtotal = lines.reduce((s, l) => s + Number(l.price) * l.quantity, 0);
  const currency = lines[0]?.currency || "USD";
  return (
    <div className="fixed inset-0 z-50" role="dialog" aria-modal="true" aria-label="Your cart">
      <div className="absolute inset-0 bg-espresso-900/40 backdrop-blur-sm animate-fade-in" onClick={() => setOpen(false)} />
      <aside className="absolute right-0 top-0 flex h-full w-full max-w-md flex-col bg-white shadow-2xl animate-slide-in-right">
        <div className="flex items-center justify-between border-b border-cocoa-100 px-6 py-5">
          <h2 className="text-lg font-bold text-espresso">Your cart <span className="text-sm font-medium text-slate-500">({count})</span></h2>
          <button onClick={() => setOpen(false)} className="btn-ghost btn-sm" aria-label="Close">✕</button>
        </div>
        <div className="flex-1 overflow-y-auto px-6 py-4">
          {lines.length === 0 ? (
            <div className="py-16 text-center"><p className="text-5xl">🛒</p><p className="mt-4 text-slate-500">Your cart is empty.</p></div>
          ) : (
            <ul className="space-y-4">
              {lines.map((l) => (
                <li key={l.sku} className="flex gap-4 animate-fade-up">
                  <div className="h-20 w-20 shrink-0 overflow-hidden rounded-xl bg-cocoa-50"><ProductImage src={l.image} name={l.name} /></div>
                  <div className="flex flex-1 flex-col">
                    <p className="font-medium text-espresso">{l.name}</p>
                    <p className="text-sm text-slate-500">{money(l.price, l.currency)}</p>
                    <div className="mt-auto flex items-center gap-2">
                      <div className="flex items-center rounded-full border border-cocoa-100">
                        <button className="px-2.5 py-0.5 text-lg" onClick={() => (l.quantity > 1 ? cart.set(l.sku, l.quantity - 1) : cart.remove(l.sku))} aria-label="Decrease">−</button>
                        <span className="w-6 text-center text-sm font-semibold">{l.quantity}</span>
                        <button className="px-2.5 py-0.5 text-lg" onClick={() => cart.set(l.sku, l.quantity + 1)} aria-label="Increase">+</button>
                      </div>
                      <button onClick={() => cart.remove(l.sku)} className="ml-auto text-xs text-slate-400 hover:text-red-600">Remove</button>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
        {lines.length > 0 && (
          <div className="border-t border-cocoa-100 bg-cocoa-50 px-6 py-5">
            <div className="flex justify-between text-base font-bold text-espresso"><span>Subtotal</span><span>{money(subtotal, currency)}</span></div>
            <p className="mt-1 text-xs text-slate-500">Shipping, tax and discounts are calculated at checkout.</p>
            <Link href={storeHref("/checkout")} onClick={() => setOpen(false)} className="btn-brown mt-4 w-full py-3.5 text-base">Checkout →</Link>
            <Link href={storeHref("/cart")} onClick={() => setOpen(false)} className="mt-2 block text-center text-sm font-medium text-cocoa hover:underline">View full cart</Link>
          </div>
        )}
      </aside>
    </div>
  );
}

export function StoreFooter() {
  return (
    <footer className="relative mt-20 overflow-hidden bg-espresso-900 text-cocoa-100">
      <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-cocoa/40 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-32 left-10 h-72 w-72 rounded-full bg-skyb/20 blur-3xl" />
      <div className="container-x relative grid gap-10 py-14 text-sm sm:grid-cols-4">
        <div><Logo suffix="Store" light /><p className="mt-4 text-cocoa-100/70">Home organisation and lifestyle accessories, delivered to your door.</p></div>
        <div><h3 className="font-semibold text-white">Shop</h3><ul className="mt-4 space-y-2 text-cocoa-100/80">
          <li><Link className="hover:text-skyb" href={storeHref("/shop")}>All products</Link></li>
          <li><Link className="hover:text-skyb" href={storeHref("/track")}>Track your order</Link></li>
          <li><Link className="hover:text-skyb" href={storeHref("/account")}>My account</Link></li></ul></div>
        <div><h3 className="font-semibold text-white">Help</h3><ul className="mt-4 space-y-2 text-cocoa-100/80">
          <li><Link className="hover:text-skyb" href={storeHref("/contact")}>Contact support</Link></li>
          <li><Link className="hover:text-skyb" href={storeHref("/returns")}>Returns policy</Link></li>
          <li><Link className="hover:text-skyb" href={storeHref("/faq")}>FAQ</Link></li></ul></div>
        <div><h3 className="font-semibold text-white">Company</h3><ul className="mt-4 space-y-2 text-cocoa-100/80">
          <li><a className="hover:text-skyb" href={siteUrl("/")}>About Bizzangu</a></li>
          <li><a className="hover:text-skyb" href={siteUrl("/privacy")}>Privacy</a></li>
          <li><a className="hover:text-skyb" href={siteUrl("/terms")}>Terms</a></li></ul></div>
      </div>
      <p className="relative border-t border-white/10 py-5 text-center text-xs text-cocoa-100/60">© {new Date().getFullYear()} Bizzangu Technologies · Secure payments by Paystack</p>
    </footer>
  );
}
