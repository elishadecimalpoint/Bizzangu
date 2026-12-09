import Link from "next/link";
import { Icon } from "@/components/Section";
import { divisions, portfolio, reasons, services, steps } from "@/lib/content";
import { appUrl, siteHref, storeUrl } from "@/lib/urls";

const divisionIcons = ["cart", "code", "chart", "cog"];

export default function Home() {
  return (
    <>
      {/* Hero */}
      <section className="relative overflow-hidden bg-navy">
        <div className="pointer-events-none absolute inset-0"
          style={{ backgroundImage: "radial-gradient(circle at 80% 10%, rgba(8,127,91,.55) 0, transparent 42%), radial-gradient(circle at 0% 100%, rgba(52,73,107,.8) 0, transparent 50%)" }} />
        <div className="container-x relative grid items-center gap-12 py-20 lg:grid-cols-2 lg:py-28">
          <div>
            <p className="eyebrow !text-emerald-50/80">Global commerce · Digital solutions · Technology</p>
            <h1 className="mt-4 text-4xl font-bold leading-tight tracking-tight text-white sm:text-5xl lg:text-6xl">
              Powering Businesses Through Digital Commerce and Technology.
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-slate-300">
              At Bizzangu, we help businesses establish, manage and grow their digital commerce operations through
              e-commerce management, technology, automation and data-driven solutions.
            </p>
            <div className="mt-8 flex flex-wrap gap-3">
              <Link href={siteHref("/services")} className="btn-primary px-6 py-3">Explore Our Services</Link>
              <Link href={siteHref("/contact")} className="btn border border-white/30 px-6 py-3 text-white hover:bg-white/10">Work With Us</Link>
            </div>
          </div>
          <div className="hidden lg:block">
            <div className="rounded-2xl border border-white/10 bg-white/5 p-5 shadow-2xl backdrop-blur">
              <div className="flex items-center justify-between">
                <p className="text-sm font-semibold text-white">Operations overview</p>
                <span className="badge bg-emerald/20 text-emerald-50">Illustrative</span>
              </div>
              <div className="mt-4 grid grid-cols-3 gap-3">
                {[["Orders today", "128"], ["Shipped", "94"], ["Margin", "38%"]].map(([k, v]) => (
                  <div key={k} className="rounded-lg bg-white/10 p-3">
                    <p className="text-xs text-slate-300">{k}</p>
                    <p className="mt-1 text-2xl font-bold text-white">{v}</p>
                  </div>
                ))}
              </div>
              <div className="mt-4 flex h-32 items-end gap-2 rounded-lg bg-white/5 p-3">
                {[40, 55, 48, 70, 62, 85, 78, 92, 88, 100, 94, 110].map((h, i) => (
                  <div key={i} className="flex-1 rounded-t bg-emerald/80" style={{ height: `${h * 0.8}%` }} />
                ))}
              </div>
              <div className="mt-4 space-y-2">
                {["Shopify · 42 orders synced", "Amazon · tracking sent for 18 orders", "eBay · 7 new orders"].map((t) => (
                  <div key={t} className="flex items-center gap-2 rounded-md bg-white/5 px-3 py-2 text-xs text-slate-200">
                    <span className="h-2 w-2 rounded-full bg-emerald" />{t}
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Divisions */}
      <section className="py-20">
        <div className="container-x">
          <p className="eyebrow">What we do</p>
          <h2 className="h2 mt-2 max-w-2xl">One partner for running and growing your online business</h2>
          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {divisions.map((d, i) => (
              <Link key={d.name} href={siteHref(`/services/${d.slug}`)} className="card group p-6 transition hover:-translate-y-0.5 hover:shadow-lg">
                <span className="inline-flex h-11 w-11 items-center justify-center rounded-lg bg-emerald-50 text-emerald">
                  <Icon name={divisionIcons[i]} />
                </span>
                <h3 className="mt-4 font-semibold text-navy">{d.name}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-600">{d.text}</p>
                <span className="mt-4 inline-block text-sm font-semibold text-emerald group-hover:underline">Learn more →</span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* Services overview */}
      <section className="bg-mist py-20">
        <div className="container-x">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="eyebrow">Services</p>
              <h2 className="h2 mt-2">Services built around e-commerce operations</h2>
            </div>
            <Link href={siteHref("/services")} className="btn-outline">All services</Link>
          </div>
          <div className="mt-10 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {services.slice(0, 6).map((s) => (
              <Link key={s.slug} href={siteHref(`/services/${s.slug}`)} className="card p-6 hover:border-emerald">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">Bizzangu {s.division}</p>
                <h3 className="mt-2 font-semibold text-navy">{s.title}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-600">{s.short}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>

      {/* Why choose */}
      <section className="py-20">
        <div className="container-x grid gap-12 lg:grid-cols-2">
          <div>
            <p className="eyebrow">Why Bizzangu</p>
            <h2 className="h2 mt-2">Professional operations, built on secure technology</h2>
            <p className="mt-4 text-slate-600 leading-7">
              We combine an experienced operations team with our own platform, so every product, supplier and order is
              tracked in one place, and you can see it all.
            </p>
          </div>
          <div className="grid gap-5 sm:grid-cols-2">
            {reasons.map((r, i) => (
              <div key={r.title}>
                <span className="inline-flex h-10 w-10 items-center justify-center rounded-lg bg-navy text-white">
                  <Icon name={["link", "lock", "chart", "globe"][i]} className="h-5 w-5" />
                </span>
                <h3 className="mt-3 font-semibold text-navy">{r.title}</h3>
                <p className="mt-1 text-sm leading-6 text-slate-600">{r.text}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="bg-navy py-20 text-white">
        <div className="container-x">
          <p className="eyebrow !text-emerald-50/80">How it works</p>
          <h2 className="mt-2 text-3xl font-bold">From first call to running operations</h2>
          <ol className="mt-10 grid gap-6 md:grid-cols-4">
            {steps.map((s, i) => (
              <li key={s.title} className="rounded-xl border border-white/10 bg-white/5 p-6">
                <span className="text-sm font-bold text-emerald">0{i + 1}</span>
                <h3 className="mt-2 font-semibold">{s.title}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-300">{s.text}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      {/* Portfolio */}
      <section className="py-20">
        <div className="container-x">
          <p className="eyebrow">Featured work</p>
          <h2 className="h2 mt-2">Our own products, in production</h2>
          <div className="mt-10 grid gap-5 md:grid-cols-3">
            {portfolio.map((p) => (
              <div key={p.title} className="card flex flex-col p-6">
                <span className="badge w-fit bg-emerald-50 text-emerald">{p.tag}</span>
                <h3 className="mt-3 text-lg font-semibold text-navy">{p.title}</h3>
                <p className="mt-2 flex-1 text-sm leading-6 text-slate-600">{p.text}</p>
                {p.link === "store" && <a href={storeUrl("/")} className="mt-4 text-sm font-semibold text-emerald">Visit the store →</a>}
                {p.link === "app" && <a href={appUrl("/login")} className="mt-4 text-sm font-semibold text-emerald">Client login →</a>}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Ecosystem */}
      <section className="bg-mist py-16">
        <div className="container-x text-center">
          <p className="eyebrow">Platform ecosystem</p>
          <h2 className="h2 mt-2">We work where you sell and source</h2>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            {["Shopify", "WooCommerce", "Amazon", "eBay", "AliExpress", "Alibaba.com", "Paystack", "Power BI", "Python"].map((p) => (
              <span key={p} className="rounded-full border border-slate-200 bg-white px-5 py-2 text-sm font-semibold text-navy">{p}</span>
            ))}
          </div>
          <p className="mt-4 text-xs text-slate-500">Platform names are trademarks of their respective owners and do not imply endorsement.</p>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20">
        <div className="container-x">
          <div className="flex flex-col items-start justify-between gap-6 rounded-2xl bg-emerald p-10 text-white md:flex-row md:items-center">
            <div>
              <h2 className="text-3xl font-bold">Ready to run your store better?</h2>
              <p className="mt-2 text-emerald-50">Tell us about your business. We reply within one business day.</p>
            </div>
            <Link href={siteHref("/contact")} className="btn bg-white px-6 py-3 text-emerald hover:bg-emerald-50">Send an enquiry</Link>
          </div>
        </div>
      </section>
    </>
  );
}
