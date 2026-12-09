import Link from "next/link";
import { money } from "@/lib/api";
import { storeHref } from "@/lib/urls";

const palette = ["from-emerald/80 to-navy", "from-navy-500 to-navy", "from-emerald to-emerald-600", "from-slate-500 to-navy-700"];

export function ProductImage({ src, name, className = "" }: { src?: string | null; name: string; className?: string }) {
  if (src) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={src} alt={name} className={`h-full w-full object-cover ${className}`} loading="lazy" />;
  }
  const i = name.length % palette.length;
  const initials = name.split(" ").slice(0, 2).map((w) => w[0]).join("").toUpperCase();
  return (
    <div className={`flex h-full w-full items-center justify-center bg-gradient-to-br ${palette[i]} ${className}`} role="img" aria-label={name}>
      <span className="text-4xl font-bold text-white/85">{initials}</span>
    </div>
  );
}

export function ProductCard({ p }: { p: any }) {
  return (
    <Link href={storeHref(`/product/${encodeURIComponent(p.sku)}`)} className="group block">
      <div className="aspect-square overflow-hidden rounded-xl bg-mist">
        <ProductImage src={p.image} name={p.name} className="transition duration-300 group-hover:scale-105" />
      </div>
      <div className="mt-3">
        {p.category && <p className="text-xs text-slate-500">{p.category}</p>}
        <h3 className="font-medium text-navy group-hover:text-emerald">{p.name}</h3>
        <p className="mt-1 font-semibold text-slate-900">{money(p.price, p.currency)}</p>
        {p.is_demo && <span className="badge mt-1 bg-amber-100 text-amber-800">Demo product</span>}
      </div>
    </Link>
  );
}
