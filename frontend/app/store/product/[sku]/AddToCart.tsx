"use client";
import { useState } from "react";
import { useToast } from "@/components/toast";
import { cart } from "@/lib/cart";

export function AddToCart({ product, soldOut }: { product: { sku: string; name: string; price: string; currency: string; image: string | null }; soldOut?: boolean }) {
  const [qty, setQty] = useState(1);
  const toast = useToast();
  if (soldOut) return <p className="mt-6 rounded-xl bg-slate-100 px-4 py-3 text-sm font-semibold text-slate-600">Sold out — check back soon.</p>;
  return (
    <div className="mt-7 flex items-center gap-3">
      <div className="flex items-center rounded-full border border-cocoa-100 bg-white">
        <button className="px-4 py-3 text-lg transition hover:text-cocoa" onClick={() => setQty(Math.max(1, qty - 1))} aria-label="Decrease">−</button>
        <span className="w-8 text-center font-semibold" aria-live="polite">{qty}</span>
        <button className="px-4 py-3 text-lg transition hover:text-cocoa" onClick={() => setQty(Math.min(20, qty + 1))} aria-label="Increase">+</button>
      </div>
      <button className="btn-brown flex-1 py-3.5 text-base" onClick={() => { cart.add({ ...product, quantity: qty }); toast({ tone: "ok", text: `${product.name} added to your cart` }); }}>
        Add to cart
      </button>
    </div>
  );
}
