"use client";
import Link from "next/link";
import { useState } from "react";
import { Logo } from "./Logo";
import { useCart } from "@/lib/cart";
import { siteUrl, storeHref } from "@/lib/urls";

export function StoreHeader() {
  const { count } = useCart();
  const [q, setQ] = useState("");
  return (
    <header className="sticky top-0 z-40 border-b border-slate-200 bg-white">
      <div className="bg-navy py-1.5 text-center text-xs text-slate-200">
        Free shipping on orders over $50 · 30-day returns
      </div>
      <div className="container-x flex h-16 items-center gap-6">
        <Link href={storeHref("/")} aria-label="Bizzangu Store home"><Logo suffix="Store" /></Link>
        <form action={storeHref("/shop")} className="hidden flex-1 md:block">
          <input name="q" value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search organisers, storage, travel…" className="input max-w-md" />
        </form>
        <nav className="ml-auto flex items-center gap-1 text-sm font-medium">
          <Link href={storeHref("/shop")} className="rounded-md px-3 py-2 text-slate-600 hover:text-navy">Shop</Link>
          <Link href={storeHref("/track")} className="hidden rounded-md px-3 py-2 text-slate-600 hover:text-navy sm:block">Track order</Link>
          <Link href={storeHref("/cart")} className="relative rounded-md px-3 py-2 text-navy hover:bg-mist" aria-label={`Cart, ${count} items`}>
            <svg className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24">
              <path d="M3 4h2l2.4 10.2a2 2 0 002 1.6h7.7a2 2 0 002-1.5L21 8H6.2M10 20a1 1 0 100-2 1 1 0 000 2zm8 0a1 1 0 100-2 1 1 0 000 2z" />
            </svg>
            {count > 0 && <span className="absolute -right-0.5 -top-0.5 rounded-full bg-emerald px-1.5 text-[10px] font-bold text-white">{count}</span>}
          </Link>
        </nav>
      </div>
    </header>
  );
}

export function StoreFooter() {
  return (
    <footer className="mt-16 border-t border-slate-200 bg-mist">
      <div className="container-x grid gap-8 py-12 text-sm sm:grid-cols-4">
        <div><Logo suffix="Store" /><p className="mt-3 text-slate-500">Home organisation and lifestyle accessories, shipped to your door.</p></div>
        <div><h3 className="font-semibold text-navy">Shop</h3><ul className="mt-3 space-y-2 text-slate-600">
          <li><Link href={storeHref("/shop")}>All products</Link></li><li><Link href={storeHref("/track")}>Track your order</Link></li></ul></div>
        <div><h3 className="font-semibold text-navy">Help</h3><ul className="mt-3 space-y-2 text-slate-600">
          <li><Link href={storeHref("/contact")}>Contact support</Link></li><li><Link href={storeHref("/returns")}>Returns policy</Link></li>
          <li><Link href={storeHref("/faq")}>FAQ</Link></li></ul></div>
        <div><h3 className="font-semibold text-navy">Company</h3><ul className="mt-3 space-y-2 text-slate-600">
          <li><a href={siteUrl("/")}>About Bizzangu</a></li><li><a href={siteUrl("/privacy")}>Privacy</a></li><li><a href={siteUrl("/terms")}>Terms</a></li></ul></div>
      </div>
      <p className="border-t border-slate-200 py-4 text-center text-xs text-slate-500">© {new Date().getFullYear()} Bizzangu Technologies. Secure payments by Paystack.</p>
    </footer>
  );
}
