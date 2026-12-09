import Link from "next/link";
import { Icon, PageHero } from "@/components/Section";
import { packages } from "@/lib/content";
import { siteHref } from "@/lib/urls";

export const metadata = { title: "Pricing" };

export default function Pricing() {
  return (
    <>
      <PageHero eyebrow="Pricing" title="Simple monthly packages"
        text="Prices are a starting guide in US dollars. Every proposal is tailored to your channels, product count and order volume." />
      <section className="py-16">
        <div className="container-x grid gap-6 md:grid-cols-3">
          {packages.map((p) => (
            <div key={p.name} className={`card flex flex-col p-7 ${p.featured ? "border-2 border-emerald shadow-xl" : ""}`}>
              {p.featured && <span className="badge mb-3 w-fit bg-emerald text-white">Most popular</span>}
              <h2 className="text-xl font-bold text-navy">{p.name}</h2>
              <p className="text-sm text-slate-500">{p.for}</p>
              <p className="mt-5"><span className="text-4xl font-bold text-navy">{p.price}</span><span className="text-slate-500">{p.period}</span></p>
              <ul className="mt-6 flex-1 space-y-3">
                {p.features.map((f) => (
                  <li key={f} className="flex gap-2 text-sm text-slate-700"><Icon name="check" className="h-5 w-5 shrink-0 text-emerald" />{f}</li>
                ))}
              </ul>
              <Link href={siteHref(`/contact?package=${p.name}`)} className={`${p.featured ? "btn-primary" : "btn-outline"} mt-8`}>Get a proposal</Link>
            </div>
          ))}
        </div>
        <div className="container-x mt-12 grid gap-4 text-sm text-slate-600 md:grid-cols-3">
          <div className="card p-5"><strong className="text-navy">Fixed-price projects</strong><p className="mt-1">Store builds, migrations and integrations, quoted per project.</p></div>
          <div className="card p-5"><strong className="text-navy">Hourly services</strong><p className="mt-1">Ad-hoc research, data work and fixes, billed monthly.</p></div>
          <div className="card p-5"><strong className="text-navy">Platform subscription</strong><p className="mt-1">Use the Bizzangu platform with your own team. Ask for early access.</p></div>
        </div>
      </section>
    </>
  );
}
