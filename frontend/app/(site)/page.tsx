import Link from "next/link";
import { Blobs, CountUp, Marquee, Reveal } from "@/components/motion";
import { Icon } from "@/components/Section";
import { serverGet } from "@/lib/api";
import { divisions, portfolio, reasons, services, steps } from "@/lib/content";
import { appUrl, siteHref, storeUrl } from "@/lib/urls";

export const dynamic = "force-dynamic";

const divisionStyle = [
  { icon: "cart", tint: "from-royal to-azure" },
  { icon: "code", tint: "from-skyb to-royal" },
  { icon: "chart", tint: "from-ink-700 to-royal" },
  { icon: "cog", tint: "from-cocoa to-espresso" },
];

export default async function Home() {
  const testimonials = (await serverGet<any[]>("/api/public/testimonials/")) || [];
  return (
    <>
      {/* ---------------------------------------------------------------- Hero */}
      <section className="relative overflow-hidden bg-ink">
        <Blobs />
        <div className="grid-bg pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_at_top,black,transparent_70%)]" />
        <div className="container-x relative grid items-center gap-14 py-20 lg:grid-cols-[1.1fr_1fr] lg:py-28">
          <div>
            <p className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/5 px-3.5 py-1.5 text-xs font-semibold text-skyb-300 backdrop-blur animate-fade-up">
              <span className="h-2 w-2 rounded-full bg-skyb animate-pulse-ring" /> Global commerce · Digital solutions · Technology
            </p>
            <h1 className="mt-6 text-4xl font-extrabold leading-[1.08] tracking-tight text-white animate-fade-up [animation-delay:80ms] sm:text-5xl lg:text-6xl">
              Powering Businesses Through <span className="text-gradient">Digital Commerce</span> and Technology.
            </h1>
            <p className="mt-6 max-w-xl text-lg leading-8 text-slate-300 animate-fade-up [animation-delay:160ms]">
              At Bizzangu, we help businesses establish, manage and grow their digital commerce operations through
              e-commerce management, technology, automation and data-driven solutions.
            </p>
            <div className="mt-9 flex flex-wrap gap-3 animate-fade-up [animation-delay:240ms]">
              <Link href={siteHref("/services")} className="btn-primary px-7 py-3.5 text-base">Explore Our Services →</Link>
              <Link href={siteHref("/contact")} className="btn border border-white/25 px-7 py-3.5 text-base text-white backdrop-blur hover:-translate-y-0.5 hover:bg-white/10">Work With Us</Link>
            </div>
            <dl className="mt-12 grid max-w-lg grid-cols-3 gap-6 animate-fade-up [animation-delay:320ms]">
              {[{ n: 4, s: "", l: "Business divisions" }, { n: 10, s: "", l: "Core services" }, { n: 5, s: "+", l: "Platforms connected" }].map((x) => (
                <div key={x.l}>
                  <dt className="text-3xl font-extrabold text-white"><CountUp to={x.n} suffix={x.s} /></dt>
                  <dd className="mt-1 text-xs text-slate-400">{x.l}</dd>
                </div>
              ))}
            </dl>
          </div>

          {/* Floating product mock */}
          <div className="relative hidden lg:block animate-fade-up [animation-delay:200ms]">
            <div className="absolute -inset-6 rounded-[2rem] bg-gradient-to-tr from-royal/40 via-skyb/20 to-cocoa/30 blur-2xl" />
            <div className="glass relative rounded-3xl p-6 shadow-2xl">
              <div className="flex items-center justify-between">
                <p className="text-sm font-semibold text-white">Operations overview</p>
                <span className="badge bg-skyb/20 text-skyb-300">Illustrative</span>
              </div>
              <div className="mt-5 grid grid-cols-3 gap-3">
                {[["Orders today", "128", "from-royal/40"], ["Shipped", "94", "from-skyb/30"], ["Margin", "38%", "from-cocoa/40"]].map(([k, v, g]) => (
                  <div key={k} className={`rounded-xl bg-gradient-to-br ${g} to-transparent p-3 ring-1 ring-white/10`}>
                    <p className="text-[11px] text-slate-300">{k}</p>
                    <p className="mt-1 text-2xl font-bold text-white">{v}</p>
                  </div>
                ))}
              </div>
              <div className="mt-4 flex h-36 items-end gap-1.5 rounded-xl bg-ink/40 p-3 ring-1 ring-white/10">
                {[38, 52, 45, 66, 58, 80, 72, 88, 84, 96, 90, 104, 98, 112].map((h, i) => (
                  <div key={i} className="flex-1 rounded-t-md bg-gradient-to-t from-royal to-skyb opacity-90 transition-all duration-700 hover:opacity-100"
                    style={{ height: `${h * 0.72}%`, animation: `fade-up .6s ${i * 50}ms both` }} />
                ))}
              </div>
              <div className="mt-4 space-y-2">
                {[["Shopify", "42 orders synced", "bg-skyb"], ["Amazon", "tracking sent for 18 orders", "bg-royal-400"], ["eBay", "7 new orders", "bg-cocoa-400"]].map(([p, t, c]) => (
                  <div key={p} className="flex items-center gap-2 rounded-lg bg-white/5 px-3 py-2 text-xs text-slate-200 ring-1 ring-white/5">
                    <span className={`h-2 w-2 rounded-full ${c}`} /><strong className="text-white">{p}</strong> · {t}
                  </div>
                ))}
              </div>
            </div>
            <div className="glass absolute -right-6 -top-8 rounded-2xl bg-ink/60 px-4 py-3 shadow-xl animate-float">
              <p className="text-[11px] text-slate-300">Paystack payment</p>
              <p className="text-sm font-bold text-white">✓ Verified · $47.40</p>
            </div>
          </div>
        </div>
      </section>

      {/* ---------------------------------------------------------------- Ecosystem marquee */}
      <section className="border-b border-slate-100 bg-cloud py-8">
        <div className="container-x">
          <p className="mb-4 text-center text-xs font-semibold uppercase tracking-[0.2em] text-slate-400">We work where you sell and source</p>
          <Marquee items={["Shopify", "WooCommerce", "Amazon", "eBay", "AliExpress", "Alibaba.com", "Paystack", "Power BI", "Python", "Next.js", "PostgreSQL"]} />
        </div>
      </section>

      {/* ---------------------------------------------------------------- Divisions */}
      <section className="py-24">
        <div className="container-x">
          <Reveal>
            <p className="eyebrow">What we do</p>
            <h2 className="h2 mt-2 max-w-2xl">One partner for running and growing your online business</h2>
          </Reveal>
          <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {divisions.map((d, i) => (
              <Reveal key={d.name} delay={i * 90}>
                <Link href={siteHref(`/services/${d.slug}`)} className="card card-hover group flex h-full flex-col p-7">
                  <span className={`inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br ${divisionStyle[i].tint} text-white shadow-lg transition duration-300 group-hover:rotate-6 group-hover:scale-110`}>
                    <Icon name={divisionStyle[i].icon} />
                  </span>
                  <h3 className="mt-5 text-lg font-bold text-ink">{d.name}</h3>
                  <p className="mt-2 flex-1 text-sm leading-6 text-slate-600">{d.text}</p>
                  <span className="mt-5 inline-flex items-center gap-1 text-sm font-semibold text-royal">Learn more <span className="transition group-hover:translate-x-1">→</span></span>
                </Link>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* ---------------------------------------------------------------- Services */}
      <section className="relative overflow-hidden bg-cloud py-24">
        <div className="container-x">
          <Reveal className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="eyebrow">Services</p>
              <h2 className="h2 mt-2">Built around e-commerce operations</h2>
            </div>
            <Link href={siteHref("/services")} className="btn-outline">All services →</Link>
          </Reveal>
          <div className="mt-12 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {services.slice(0, 6).map((s, i) => (
              <Reveal key={s.slug} delay={(i % 3) * 80}>
                <Link href={siteHref(`/services/${s.slug}`)} className="card card-hover group relative block h-full overflow-hidden p-7">
                  <span className="absolute inset-x-0 top-0 h-1 origin-left scale-x-0 bg-gradient-to-r from-royal via-skyb to-cocoa transition-transform duration-500 group-hover:scale-x-100" />
                  <p className={`text-xs font-bold uppercase tracking-wide ${s.division === "Solutions" ? "text-cocoa" : "text-royal"}`}>Bizzangu {s.division}</p>
                  <h3 className="mt-2 text-lg font-bold text-ink">{s.title}</h3>
                  <p className="mt-2 text-sm leading-6 text-slate-600">{s.short}</p>
                </Link>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* ---------------------------------------------------------------- Why */}
      <section className="py-24">
        <div className="container-x grid gap-14 lg:grid-cols-2">
          <Reveal>
            <p className="eyebrow">Why Bizzangu</p>
            <h2 className="h2 mt-2">Professional operations, built on secure technology</h2>
            <p className="mt-5 text-lg leading-8 text-slate-600">
              We combine an experienced operations team with our own platform, so every product, supplier and order is tracked in one
              place, and you can see all of it from your own login.
            </p>
            <a href={appUrl("/login")} className="btn-dark mt-8">See the client platform →</a>
          </Reveal>
          <div className="grid gap-6 sm:grid-cols-2">
            {reasons.map((r, i) => (
              <Reveal key={r.title} delay={i * 90} className="card card-hover p-6">
                <span className={`inline-flex h-11 w-11 items-center justify-center rounded-xl text-white ${["bg-royal", "bg-ink", "bg-azure", "bg-cocoa"][i]}`}>
                  <Icon name={["link", "lock", "chart", "globe"][i]} className="h-5 w-5" />
                </span>
                <h3 className="mt-4 font-bold text-ink">{r.title}</h3>
                <p className="mt-1.5 text-sm leading-6 text-slate-600">{r.text}</p>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* ---------------------------------------------------------------- How it works */}
      <section className="relative overflow-hidden bg-ink py-24 text-white">
        <Blobs />
        <div className="container-x relative">
          <Reveal>
            <p className="text-xs font-bold uppercase tracking-[0.2em] text-skyb">How it works</p>
            <h2 className="mt-2 text-3xl font-extrabold sm:text-4xl">From first call to running operations</h2>
          </Reveal>
          <ol className="relative mt-14 grid gap-6 md:grid-cols-4">
            <div className="absolute left-0 right-0 top-6 hidden h-px bg-gradient-to-r from-royal via-skyb to-cocoa md:block" />
            {steps.map((s, i) => (
              <Reveal as="li" key={s.title} delay={i * 120} className="relative">
                <span className="relative z-10 flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-royal to-skyb text-lg font-extrabold shadow-lg shadow-royal/40">{i + 1}</span>
                <h3 className="mt-5 text-lg font-bold">{s.title}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-300">{s.text}</p>
              </Reveal>
            ))}
          </ol>
        </div>
      </section>

      {/* ---------------------------------------------------------------- Portfolio */}
      <section className="py-24">
        <div className="container-x">
          <Reveal>
            <p className="eyebrow">Featured work</p>
            <h2 className="h2 mt-2">Our own products, in production</h2>
          </Reveal>
          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {portfolio.map((p, i) => (
              <Reveal key={p.title} delay={i * 100}>
                <div className="card card-hover flex h-full flex-col overflow-hidden">
                  <div className={`relative h-40 overflow-hidden bg-gradient-to-br ${["from-espresso to-cocoa", "from-ink to-royal", "from-royal to-skyb"][i]}`}>
                    <div className="grid-bg absolute inset-0 opacity-60" />
                    <span className="absolute bottom-4 left-5 text-2xl font-extrabold text-white">{p.title.replace("Bizzangu ", "")}</span>
                  </div>
                  <div className="flex flex-1 flex-col p-6">
                    <span className={`badge w-fit ${i === 0 ? "bg-cocoa-100 text-cocoa-600" : "bg-royal-50 text-royal"}`}>{p.tag}</span>
                    <p className="mt-3 flex-1 text-sm leading-6 text-slate-600">{p.text}</p>
                    {p.link === "store" && <a href={storeUrl("/")} className="mt-5 text-sm font-semibold text-cocoa hover:underline">Visit the store →</a>}
                    {p.link === "app" && <a href={appUrl("/login")} className="mt-5 text-sm font-semibold text-royal hover:underline">Client login →</a>}
                  </div>
                </div>
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      {/* ---------------------------------------------------------------- Testimonials (only real ones, added in the dashboard) */}
      {testimonials.length > 0 && (
        <section className="bg-cocoa-50 py-24">
          <div className="container-x">
            <Reveal><p className="eyebrow !text-cocoa">Clients</p><h2 className="h2 mt-2">What our clients say</h2></Reveal>
            <div className="mt-12 grid gap-6 md:grid-cols-3">
              {testimonials.slice(0, 3).map((t, i) => (
                <Reveal key={t.id} delay={i * 100} className="card p-7">
                  <p className="font-serif text-4xl leading-none text-cocoa-400">“</p>
                  <p className="mt-2 leading-7 text-slate-700">{t.quote}</p>
                  <p className="mt-5 font-bold text-ink">{t.name}</p>
                  {t.role && <p className="text-sm text-slate-500">{t.role}</p>}
                </Reveal>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* ---------------------------------------------------------------- CTA */}
      <section className="py-24">
        <div className="container-x">
          <Reveal>
            <div className="relative overflow-hidden rounded-[2rem] bg-gradient-to-br from-royal via-azure to-ink p-10 text-white shadow-2xl shadow-royal/30 sm:p-14">
              <div className="absolute -right-20 -top-20 h-72 w-72 rounded-full bg-skyb/30 blur-3xl animate-float" />
              <div className="absolute -bottom-24 left-1/3 h-72 w-72 rounded-full bg-cocoa/40 blur-3xl animate-float-slow" />
              <div className="relative flex flex-col items-start justify-between gap-8 md:flex-row md:items-center">
                <div>
                  <h2 className="text-3xl font-extrabold sm:text-4xl">Ready to run your store better?</h2>
                  <p className="mt-3 text-lg text-skyb-100">Tell us about your business. We reply within one business day.</p>
                </div>
                <Link href={siteHref("/contact")} className="btn bg-white px-8 py-4 text-base text-royal shadow-xl hover:-translate-y-0.5 hover:bg-skyb-100">Send an enquiry →</Link>
              </div>
            </div>
          </Reveal>
        </div>
      </section>
    </>
  );
}
