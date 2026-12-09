import Link from "next/link";
import { notFound } from "next/navigation";
import { AddToCart } from "./AddToCart";
import { ProductCard, ProductImage } from "@/components/ProductCard";
import { money, serverGet } from "@/lib/api";
import { storeHref } from "@/lib/urls";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ sku: string }> }) {
  const p = await serverGet<any>(`/api/store/products/${encodeURIComponent((await params).sku)}/`);
  return { title: p?.name || "Product", description: p?.description?.slice(0, 150) };
}

export default async function ProductPage({ params }: { params: Promise<{ sku: string }> }) {
  const { sku } = await params;
  const p = await serverGet<any>(`/api/store/products/${encodeURIComponent(sku)}/`);
  if (!p) notFound();
  const specs = Object.entries(p.specifications || {});
  return (
    <div className="container-x py-10">
      <nav className="text-sm text-slate-500">
        <Link href={storeHref("/shop")} className="hover:text-navy">Shop</Link>
        {p.category && <> / <Link href={storeHref(`/shop?category=${p.category_slug}`)} className="hover:text-navy">{p.category}</Link></>}
      </nav>
      <div className="mt-6 grid gap-10 md:grid-cols-2">
        <div className="space-y-3">
          <div className="aspect-square overflow-hidden rounded-2xl bg-mist"><ProductImage src={p.images?.[0]} name={p.name} /></div>
          {p.images?.length > 1 && (
            <div className="grid grid-cols-4 gap-3">
              {p.images.slice(1, 5).map((src: string) => (
                <div key={src} className="aspect-square overflow-hidden rounded-lg bg-mist"><ProductImage src={src} name={p.name} /></div>
              ))}
            </div>
          )}
        </div>
        <div>
          <h1 className="text-3xl font-bold text-navy">{p.name}</h1>
          <p className="mt-3 text-2xl font-semibold">{money(p.price, p.currency)}</p>
          {p.is_demo && <p className="mt-2 rounded-md bg-amber-50 px-3 py-2 text-sm text-amber-800">Demonstration product. Figures are illustrative.</p>}
          <AddToCart product={{ sku: p.sku, name: p.name, price: p.price, currency: p.currency, image: p.images?.[0] || null }} />
          <ul className="mt-6 space-y-2 text-sm text-slate-600">
            {p.delivery_estimate && <li>🚚 Estimated delivery: {p.delivery_estimate}</li>}
            <li>↩︎ 30-day returns on unused items</li>
            <li>🔒 Secure checkout with Paystack</li>
          </ul>
          {p.description && <div className="mt-8"><h2 className="font-semibold text-navy">Description</h2><p className="mt-2 whitespace-pre-line leading-7 text-slate-700">{p.description}</p></div>}
          {specs.length > 0 && (
            <div className="mt-8">
              <h2 className="font-semibold text-navy">Specifications</h2>
              <dl className="mt-3 divide-y divide-slate-100 rounded-lg border border-slate-200 text-sm">
                {specs.map(([k, v]) => (
                  <div key={k} className="grid grid-cols-3 px-4 py-2"><dt className="text-slate-500">{k}</dt><dd className="col-span-2">{String(v)}</dd></div>
                ))}
              </dl>
            </div>
          )}
        </div>
      </div>
      {p.related?.length > 0 && (
        <section className="mt-16">
          <h2 className="text-xl font-bold text-navy">You may also like</h2>
          <div className="mt-5 grid grid-cols-2 gap-5 md:grid-cols-4">{p.related.map((r: any) => <ProductCard key={r.sku} p={r} />)}</div>
        </section>
      )}
    </div>
  );
}
