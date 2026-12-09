import Link from "next/link";
import { ProductCard } from "@/components/ProductCard";
import { serverGet } from "@/lib/api";
import { storeHref } from "@/lib/urls";

export const dynamic = "force-dynamic";

export default async function StoreHome() {
  const [products, categories] = await Promise.all([
    serverGet<any[]>("/api/store/products/?sort=new&limit=8"),
    serverGet<any[]>("/api/store/categories/"),
  ]);
  return (
    <>
      <section className="bg-mist">
        <div className="container-x grid items-center gap-10 py-14 md:grid-cols-2 md:py-20">
          <div>
            <p className="eyebrow">Home organisation & lifestyle</p>
            <h1 className="h1 mt-3">A calmer home, one drawer at a time.</h1>
            <p className="mt-4 max-w-md text-lg text-slate-600">Practical organisers for kitchens, desks, wardrobes and travel. Tracked delivery and 30-day returns.</p>
            <div className="mt-7 flex gap-3">
              <Link href={storeHref("/shop")} className="btn-primary px-6 py-3">Shop all</Link>
              <Link href={storeHref("/track")} className="btn-outline px-6 py-3">Track an order</Link>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            {["Kitchen", "Desk", "Travel", "Storage"].map((t, i) => (
              <div key={t} className={`flex aspect-square items-end rounded-2xl p-5 ${["bg-emerald", "bg-navy", "bg-navy-500", "bg-emerald-600"][i]}`}>
                <span className="text-lg font-bold text-white">{t}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {categories && categories.length > 0 && (
        <section className="container-x py-12">
          <h2 className="text-xl font-bold text-navy">Shop by category</h2>
          <div className="mt-5 flex flex-wrap gap-2">
            {categories.map((c) => (
              <Link key={c.slug} href={storeHref(`/shop?category=${c.slug}`)} className="rounded-full border border-slate-200 px-4 py-2 text-sm font-medium text-navy hover:border-emerald hover:text-emerald">
                {c.name}
              </Link>
            ))}
          </div>
        </section>
      )}

      <section className="container-x pb-8">
        <div className="flex items-end justify-between">
          <h2 className="text-xl font-bold text-navy">New arrivals</h2>
          <Link href={storeHref("/shop")} className="text-sm font-semibold text-emerald">View all →</Link>
        </div>
        {products === null ? (
          <p className="mt-6 rounded-lg bg-amber-50 p-4 text-sm text-amber-900">The store is temporarily unavailable. Please try again shortly.</p>
        ) : products.length === 0 ? (
          <p className="mt-6 text-slate-500">New products are coming soon.</p>
        ) : (
          <div className="mt-6 grid grid-cols-2 gap-5 md:grid-cols-4">
            {products.map((p) => <ProductCard key={p.sku} p={p} />)}
          </div>
        )}
      </section>

      <section className="container-x grid gap-4 py-12 sm:grid-cols-3">
        {[["Tracked delivery", "Every order ships with tracking you can follow."], ["Secure payment", "Pay safely on Paystack. We never see your card details."],
          ["30-day returns", "Not right? Return unused items within 30 days."]].map(([t, d]) => (
          <div key={t} className="card p-5"><h3 className="font-semibold text-navy">{t}</h3><p className="mt-1 text-sm text-slate-600">{d}</p></div>
        ))}
      </section>
    </>
  );
}
