"use client";
import Link from "next/link";
import { Stars } from "./motion";
import { money } from "@/lib/api";
import { cart } from "@/lib/cart";
import { storeHref } from "@/lib/urls";

const palette = ["from-cocoa-400 to-espresso", "from-skyb to-royal", "from-espresso-700 to-cocoa", "from-royal to-ink"];

export function ProductImage({ src, name, className = "" }: { src?: string | null; name: string; className?: string }) {
  if (src) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={src} alt={name} className={`h-full w-full object-cover ${className}`} loading="lazy" />;
  }
  const i = name.length % palette.length;
  const initials = name.split(" ").slice(0, 2).map((w) => w[0]).join("").toUpperCase();
  return (
    <div className={`relative flex h-full w-full items-center justify-center overflow-hidden bg-gradient-to-br ${palette[i]} ${className}`} role="img" aria-label={name}>
      <div className="noise absolute inset-0 opacity-40" />
      <span className="relative text-4xl font-extrabold text-white/90 drop-shadow">{initials}</span>
    </div>
  );
}

export function ProductCard({ p }: { p: any }) {
  const href = storeHref(`/product/${encodeURIComponent(p.sku)}`);
  return (
    <div className="group relative">
      <Link href={href} className="block">
        <div className="relative aspect-square overflow-hidden rounded-2xl bg-cocoa-50 ring-1 ring-cocoa-100 transition duration-300 group-hover:shadow-2xl group-hover:shadow-cocoa/20">
          <ProductImage src={p.image} name={p.name} className="transition duration-500 group-hover:scale-110" />
          <div className="absolute left-3 top-3 flex flex-col gap-1.5">
            {p.is_demo && <span className="badge bg-amber-100 text-amber-800">Demo</span>}
            {p.stock_left && <span className="badge bg-espresso text-white">Only {p.stock_left} left</span>}
            {p.in_stock === false && <span className="badge bg-slate-800 text-white">Sold out</span>}
          </div>
        </div>
      </Link>
      {p.in_stock !== false && (
        <button onClick={() => cart.add({ sku: p.sku, name: p.name, price: p.price, currency: p.currency, image: p.image, quantity: 1 })}
          className="absolute right-3 top-3 flex h-10 w-10 translate-y-2 items-center justify-center rounded-full bg-white text-espresso opacity-0 shadow-lg transition duration-300 hover:bg-skyb hover:text-ink group-hover:translate-y-0 group-hover:opacity-100 focus:opacity-100"
          aria-label={`Add ${p.name} to cart`}>
          <svg className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24"><path d="M12 5v14M5 12h14" /></svg>
        </button>
      )}
      <Link href={href} className="mt-3 block">
        {p.category && <p className="text-xs font-medium uppercase tracking-wide text-cocoa">{p.category}</p>}
        <h3 className="mt-0.5 font-semibold text-espresso transition group-hover:text-royal">{p.name}</h3>
        <div className="mt-1 flex items-center justify-between">
          <p className="text-lg font-bold text-ink">{money(p.price, p.currency)}</p>
          {p.rating ? <span className="flex items-center gap-1 text-xs text-slate-500"><Stars value={p.rating} size="h-3.5 w-3.5" />({p.review_count})</span> : null}
        </div>
      </Link>
    </div>
  );
}
