import Link from "next/link";
import { notFound } from "next/navigation";
import { Icon, PageHero } from "@/components/Section";
import { services } from "@/lib/content";
import { siteHref } from "@/lib/urls";

export function generateStaticParams() {
  return services.map((s) => ({ slug: s.slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const s = services.find((x) => x.slug === slug);
  return { title: s?.title || "Service", description: s?.short };
}

export default async function ServicePage({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const s = services.find((x) => x.slug === slug);
  if (!s) notFound();
  const related = services.filter((x) => x.division === s.division && x.slug !== s.slug).slice(0, 3);
  return (
    <>
      <PageHero eyebrow={`Bizzangu ${s.division}`} title={s.title} text={s.intro} />
      <section className="py-16">
        <div className="container-x grid gap-10 lg:grid-cols-3">
          <div className="lg:col-span-2 grid gap-8 sm:grid-cols-2">
            <div>
              <h2 className="text-lg font-bold text-navy">What's included</h2>
              <ul className="mt-4 space-y-3">
                {s.includes.map((i) => (
                  <li key={i} className="flex gap-3 text-sm text-slate-700"><Icon name="check" className="h-5 w-5 shrink-0 text-emerald" />{i}</li>
                ))}
              </ul>
            </div>
            <div>
              <h2 className="text-lg font-bold text-navy">What you get</h2>
              <ul className="mt-4 space-y-3">
                {s.outcomes.map((i) => (
                  <li key={i} className="flex gap-3 text-sm text-slate-700"><Icon name="check" className="h-5 w-5 shrink-0 text-emerald" />{i}</li>
                ))}
              </ul>
            </div>
          </div>
          <aside className="card h-fit bg-mist p-6">
            <h3 className="font-semibold text-navy">Talk to us about {s.title.toLowerCase()}</h3>
            <p className="mt-2 text-sm text-slate-600">Monthly packages, fixed-price projects or hourly work.</p>
            <Link href={siteHref(`/contact?service=${s.slug}`)} className="btn-primary mt-5 w-full">Send an enquiry</Link>
            <Link href={siteHref("/pricing")} className="btn-outline mt-2 w-full">See pricing</Link>
          </aside>
        </div>
      </section>
      {related.length > 0 && (
        <section className="bg-mist py-14">
          <div className="container-x">
            <h2 className="text-xl font-bold text-navy">Related services</h2>
            <div className="mt-5 grid gap-4 md:grid-cols-3">
              {related.map((r) => (
                <Link key={r.slug} href={siteHref(`/services/${r.slug}`)} className="card p-5 hover:border-emerald">
                  <h3 className="font-semibold text-navy">{r.title}</h3>
                  <p className="mt-1 text-sm text-slate-600">{r.short}</p>
                </Link>
              ))}
            </div>
          </div>
        </section>
      )}
    </>
  );
}
