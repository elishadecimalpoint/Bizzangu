import Link from "next/link";
import { ProductCard } from "@/components/ProductCard";
import { serverGet } from "@/lib/api";
import { storeHref } from "@/lib/urls";

export const dynamic = "force-dynamic";
export const metadata = { title: "Shop" };

export default async function Shop({ searchParams }: { searchParams: Promise<{ category?: string; q?: string; sort?: string }> }) {
  const sp = await searchParams;
  const qs = new URLSearchParams();
  if (sp.category) qs.set("category", sp.category);
  if (sp.q) qs.set("q", sp.q);
  if (sp.sort) qs.set("sort", sp.sort);
  const [products, categories] = await Promise.all([
    serverGet<any[]>(`/api/store/products/?${qs}`), serverGet<any[]>("/api/store/categories/"),
  ]);
  const link = (extra: Record<string, string | undefined>) => {
    const p = new URLSearchParams();
    const merged = { category: sp.category, q: sp.q, sort: sp.sort, ...extra };
    Object.entries(merged).forEach(([k, v]) => v && p.set(k, v));
    const s = p.toString();
    return storeHref(`/shop${s ? `?${s}` : ""}`);
  };
  return (
    <div className="container-x py-10">
      <h1 className="text-3xl font-extrabold text-espresso">{sp.q ? `Results for “${sp.q}”` : "All products"}</h1>
      <div className="mt-8 grid gap-8 md:grid-cols-[200px_1fr]">
        <aside>
          <h2 className="label">Categories</h2>
          <ul className="space-y-1 text-sm">
            <li><Link href={link({ category: undefined })} className={!sp.category ? "font-semibold text-cocoa" : "text-slate-600"}>All</Link></li>
            {(categories || []).map((c) => (
              <li key={c.slug}><Link href={link({ category: c.slug })} className={sp.category === c.slug ? "font-semibold text-cocoa" : "text-slate-600 transition hover:translate-x-0.5 hover:text-espresso"}>{c.name}</Link></li>
            ))}
          </ul>
          <h2 className="label mt-6">Sort</h2>
          <ul className="space-y-1 text-sm">
            {[["", "Name"], ["price", "Price: low to high"], ["-price", "Price: high to low"], ["new", "Newest"]].map(([v, l]) => (
              <li key={v}><Link href={link({ sort: v || undefined })} className={(sp.sort || "") === v ? "font-semibold text-cocoa" : "text-slate-600 transition hover:translate-x-0.5 hover:text-espresso"}>{l}</Link></li>
            ))}
          </ul>
          <form action={storeHref("/shop")} className="mt-6 md:hidden">
            <input name="q" defaultValue={sp.q} placeholder="Search" className="input" />
          </form>
        </aside>
        <div>
          {products === null ? (
            <p className="rounded-lg bg-amber-50 p-4 text-sm text-amber-900">The store is temporarily unavailable.</p>
          ) : products.length === 0 ? (
            <p className="text-slate-500">No products match. <Link href={storeHref("/shop")} className="text-royal">Clear filters</Link></p>
          ) : (
            <>
              <p className="mb-4 text-sm text-slate-500">{products.length} product{products.length === 1 ? "" : "s"}</p>
              <div className="grid grid-cols-2 gap-x-5 gap-y-10 lg:grid-cols-3">{products.map((p) => <ProductCard key={p.sku} p={p} />)}</div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
