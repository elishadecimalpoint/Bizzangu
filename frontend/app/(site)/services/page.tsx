import Link from "next/link";
import { PageHero } from "@/components/Section";
import { services } from "@/lib/content";
import { siteHref } from "@/lib/urls";

export const metadata = { title: "Services" };

export default function Services() {
  const groups = ["Commerce", "Solutions", "Digital", "Analytics"] as const;
  return (
    <>
      <PageHero eyebrow="Services" title="Everything your online business needs to run smoothly"
        text="Pick a single service or combine them in a monthly package. Every engagement runs on the Bizzangu platform, with your own client login." />
      <section className="py-16">
        <div className="container-x space-y-14">
          {groups.map((g) => (
            <div key={g}>
              <h2 className="text-xl font-bold text-ink">Bizzangu {g}</h2>
              <div className="mt-5 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {services.filter((s) => s.division === g).map((s) => (
                  <Link key={s.slug} href={siteHref(`/services/${s.slug}`)} className="card p-6 hover:border-royal">
                    <h3 className="font-semibold text-ink">{s.title}</h3>
                    <p className="mt-2 text-sm leading-6 text-slate-600">{s.short}</p>
                    <span className="mt-3 inline-block text-sm font-semibold text-royal">Details →</span>
                  </Link>
                ))}
              </div>
            </div>
          ))}
        </div>
      </section>
    </>
  );
}
