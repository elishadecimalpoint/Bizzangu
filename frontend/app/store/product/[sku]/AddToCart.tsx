"use client";
import Link from "next/link";
import { useState } from "react";
import { cart } from "@/lib/cart";
import { storeHref } from "@/lib/urls";

export function AddToCart({ product }: { product: { sku: string; name: string; price: string; currency: string; image: string | null } }) {
  const [qty, setQty] = useState(1);
  const [added, setAdded] = useState(false);
  return (
    <div className="mt-6">
      <div className="flex items-center gap-3">
        <div className="flex items-center rounded-lg border border-slate-300">
          <button className="px-3 py-2" onClick={() => setQty(Math.max(1, qty - 1))} aria-label="Decrease">−</button>
          <span className="w-10 text-center text-sm font-semibold" aria-live="polite">{qty}</span>
          <button className="px-3 py-2" onClick={() => setQty(Math.min(20, qty + 1))} aria-label="Increase">+</button>
        </div>
        <button className="btn-primary flex-1 py-3" onClick={() => { cart.add({ ...product, quantity: qty }); setAdded(true); }}>
          Add to cart
        </button>
      </div>
      {added && (
        <p className="mt-3 text-sm text-emerald">Added to your cart. <Link href={storeHref("/cart")} className="font-semibold underline">View cart</Link></p>
      )}
    </div>
  );
}
