import Link from "next/link";
import { notFound } from "next/navigation";
import { AddToCart } from "./AddToCart";
import { Gallery } from "./Gallery";
import { Reviews } from "./Reviews";
import { Stars } from "@/components/motion";
import { ProductCard } from "@/components/ProductCard";
import { money, serverGet } from "@/lib/api";
import { storeHref } from "@/lib/urls";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ sku: string }> }) {
  const { sku } = await params;
  const p = await serverGet<any>(`/api/store/products/${encodeURIComponent(sku)}/`);
  return { title: p?.name || "Product", description: p?.description?.slice(0, 150), openGraph: p?.images?.[0] ? { images: [p.images[0]] } : undefined };
}

export default async function ProductPage({ params }: { params: Promise<{ sku: string }> }) {
  const { sku } = await params;
  const p = await serverGet<any>(`/api/store/products/${encodeURIComponent(sku)}/`);
  if (!p) notFound();
  const specs = Object.entries(p.specifications || {});
  return (
    <div className="container-x py-10">
      <nav className="text-sm text-slate-500">
        <Link href={storeHref("/shop")} className="hover:text-cocoa">Shop</Link>
        {p.category && <> <span className="mx-1">/</span> <Link href={storeHref(`/shop?category=${p.category_slug}`)} className="hover:text-cocoa">{p.category}</Link></>}
      </nav>
      <div className="mt-6 grid gap-12 md:grid-cols-2">
        <Gallery images={p.images || []} name={p.name} />
        <div className="animate-fade-up">
          {p.category && <p className="text-xs font-bold uppercase tracking-[0.2em] text-cocoa">{p.category}</p>}
          <h1 className="mt-2 text-3xl font-extrabold tracking-tight text-espresso sm:text-4xl">{p.name}</h1>
          {p.rating && <a href="#reviews" className="mt-3 flex items-center gap-2 text-sm text-slate-600"><Stars value={p.rating} /> {p.rating} · {p.review_count} review{p.review_count === 1 ? "" : "s"}</a>}
          <p className="mt-5 text-3xl font-extrabold text-ink">{money(p.price, p.currency)}</p>
          {p.is_demo && <p className="mt-3 rounded-xl bg-amber-50 px-3 py-2 text-sm text-amber-800">Demonstration product. Figures are illustrative.</p>}
          {p.stock_left && <p className="mt-3 inline-flex items-center gap-2 rounded-full bg-espresso px-3 py-1 text-xs font-semibold text-white"><span className="h-1.5 w-1.5 rounded-full bg-skyb animate-pulse-ring" />Only {p.stock_left} left</p>}
          <AddToCart product={{ sku: p.sku, name: p.name, price: p.price, currency: p.currency, image: p.images?.[0] || null }} soldOut={p.in_stock === false} />
          <div className="mt-6 grid grid-cols-3 gap-3 text-center text-xs text-slate-600">
            {[["🚚", p.delivery_estimate || "Tracked delivery"], ["↩︎", "30-day returns"], ["🔒", "Secure Paystack"]].map(([e, t]) => (
              <div key={t} className="rounded-xl bg-cocoa-50 px-2 py-3"><p className="text-lg">{e}</p><p className="mt-1">{t}</p></div>
            ))}
          </div>
          {p.description && <div className="mt-8"><h2 className="font-bold text-espresso">Description</h2><p className="mt-2 whitespace-pre-line leading-7 text-slate-700">{p.description}</p></div>}
          {specs.length > 0 && (
            <div className="mt-8">
              <h2 className="font-bold text-espresso">Specifications</h2>
              <dl className="mt-3 divide-y divide-cocoa-100 overflow-hidden rounded-xl border border-cocoa-100 text-sm">
                {specs.map(([k, v]) => <div key={k} className="grid grid-cols-3 px-4 py-2.5 odd:bg-cocoa-50/60"><dt className="text-slate-500">{k}</dt><dd className="col-span-2">{String(v)}</dd></div>)}
              </dl>
            </div>
          )}
        </div>
      </div>
      <Reviews sku={p.sku} />
      {p.related?.length > 0 && (
        <section className="mt-20">
          <h2 className="text-2xl font-extrabold text-espresso">You may also like</h2>
          <div className="mt-6 grid grid-cols-2 gap-x-5 gap-y-10 md:grid-cols-4">{p.related.map((r: any) => <ProductCard key={r.sku} p={r} />)}</div>
        </section>
      )}
    </div>
  );
}
