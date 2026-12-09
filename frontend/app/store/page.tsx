import Link from "next/link";
import { Blobs, Reveal } from "@/components/motion";
import { ProductCard } from "@/components/ProductCard";
import { serverGet } from "@/lib/api";
import { storeHref } from "@/lib/urls";

export const dynamic = "force-dynamic";

const tiles = [
  { t: "Kitchen", d: "Pantry, fridge & drawers", c: "from-cocoa to-espresso", q: "kitchen" },
  { t: "Desk", d: "Tidy, calm workspaces", c: "from-royal to-ink", q: "desk" },
  { t: "Travel", d: "Pack light, pack smart", c: "from-skyb to-royal", q: "travel" },
  { t: "Storage", d: "Every room, sorted", c: "from-espresso-700 to-cocoa-400", q: "storage" },
];

export default async function StoreHome() {
  const [products, categories, config] = await Promise.all([
    serverGet<any[]>("/api/store/products/?sort=new&limit=8"),
    serverGet<any[]>("/api/store/categories/"),
    serverGet<any>("/api/store/config/"),
  ]);
  const freeOver = config?.free_shipping_over && Number(config.free_shipping_over) > 0 ? config.free_shipping_over : null;
  return (
    <>
      <section className="relative overflow-hidden bg-espresso">
        <Blobs tone="warm" />
        <div className="noise pointer-events-none absolute inset-0 opacity-30" />
        <div className="container-x relative grid items-center gap-12 py-16 md:grid-cols-2 md:py-24">
          <div>
            <p className="inline-flex items-center gap-2 rounded-full bg-white/10 px-3.5 py-1.5 text-xs font-semibold text-skyb-300 backdrop-blur animate-fade-up">✦ New season organisers</p>
            <h1 className="mt-5 text-4xl font-extrabold leading-[1.05] tracking-tight text-white animate-fade-up [animation-delay:80ms] sm:text-6xl">
              A calmer home,<br /><span className="text-gradient-warm">one drawer at a time.</span>
            </h1>
            <p className="mt-5 max-w-md text-lg text-cocoa-100 animate-fade-up [animation-delay:160ms]">Practical organisers for kitchens, desks, wardrobes and travel. Tracked delivery and 30-day returns.</p>
            <div className="mt-8 flex flex-wrap gap-3 animate-fade-up [animation-delay:240ms]">
              <Link href={storeHref("/shop")} className="btn-sky px-7 py-3.5 text-base">Shop all →</Link>
              <Link href={storeHref("/track")} className="btn border border-white/25 px-7 py-3.5 text-base text-white hover:bg-white/10">Track an order</Link>
            </div>
            <div className="mt-10 flex flex-wrap gap-6 text-sm text-cocoa-100 animate-fade-up [animation-delay:320ms]">
              <span>🚚 Tracked shipping</span><span>🔒 Secure Paystack checkout</span><span>↩︎ 30-day returns</span>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-4">
            {tiles.map((t, i) => (
              <Link key={t.t} href={storeHref(`/shop?q=${t.q}`)}
                className={`group relative flex aspect-square flex-col justify-end overflow-hidden rounded-3xl bg-gradient-to-br ${t.c} p-5 shadow-xl transition duration-500 hover:-translate-y-1.5 hover:rotate-[-1deg] animate-pop`}
                style={{ animationDelay: `${200 + i * 90}ms` }}>
                <div className="noise absolute inset-0 opacity-30" />
                <div className="absolute -right-6 -top-6 h-24 w-24 rounded-full bg-white/10 transition duration-500 group-hover:scale-150" />
                <span className="relative text-xl font-extrabold text-white">{t.t}</span>
                <span className="relative text-xs text-white/80">{t.d}</span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {freeOver && (
        <div className="bg-skyb-100 py-3 text-center text-sm font-semibold text-ink">🎁 Free shipping on orders over ${freeOver}</div>
      )}

      {categories && categories.length > 0 && (
        <section className="container-x py-14">
          <Reveal><h2 className="text-2xl font-extrabold text-espresso">Shop by category</h2></Reveal>
          <div className="mt-6 flex flex-wrap gap-2.5">
            {categories.map((c, i) => (
              <Reveal key={c.slug} delay={i * 50}>
                <Link href={storeHref(`/shop?category=${c.slug}`)}
                  className="block rounded-full border border-cocoa-100 bg-cocoa-50 px-5 py-2.5 text-sm font-semibold text-espresso transition hover:-translate-y-0.5 hover:border-cocoa hover:bg-cocoa hover:text-white">
                  {c.name}
                </Link>
              </Reveal>
            ))}
          </div>
        </section>
      )}

      <section className="container-x pb-10">
        <Reveal className="flex items-end justify-between">
          <div><p className="eyebrow !text-cocoa">Just in</p><h2 className="mt-1 text-2xl font-extrabold text-espresso">New arrivals</h2></div>
          <Link href={storeHref("/shop")} className="text-sm font-semibold text-royal hover:underline">View all →</Link>
        </Reveal>
        {products === null ? (
          <p className="mt-6 rounded-xl bg-amber-50 p-4 text-sm text-amber-900">The store is temporarily unavailable. Please try again shortly.</p>
        ) : products.length === 0 ? (
          <p className="mt-6 text-slate-500">New products are coming soon.</p>
        ) : (
          <div className="mt-8 grid grid-cols-2 gap-x-5 gap-y-10 md:grid-cols-4">
            {products.map((p, i) => <Reveal key={p.sku} delay={(i % 4) * 70}><ProductCard p={p} /></Reveal>)}
          </div>
        )}
      </section>

      <section className="container-x grid gap-5 py-14 sm:grid-cols-3">
        {[["🚚", "Tracked delivery", "Every order ships with tracking you can follow."], ["🔒", "Secure payment", "Pay safely on Paystack. We never see your card."],
          ["↩︎", "30-day returns", "Not right? Return unused items within 30 days."]].map(([e, t, d], i) => (
          <Reveal key={t} delay={i * 90} className="card card-hover p-6">
            <span className="text-3xl">{e}</span><h3 className="mt-3 font-bold text-espresso">{t}</h3><p className="mt-1 text-sm text-slate-600">{d}</p>
          </Reveal>
        ))}
      </section>
    </>
  );
}
