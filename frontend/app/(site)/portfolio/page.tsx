import { PageHero } from "@/components/Section";
import { portfolio } from "@/lib/content";
import { appUrl, storeUrl } from "@/lib/urls";

export const metadata = { title: "Portfolio" };

export default function Portfolio() {
  return (
    <>
      <PageHero eyebrow="Portfolio" title="Demonstration projects"
        text="We prove our workflows on our own products first. Client case studies are added here with each client's permission." />
      <section className="py-16">
        <div className="container-x grid gap-6 md:grid-cols-3">
          {portfolio.map((p) => (
            <article key={p.title} className="card overflow-hidden">
              <div className="flex h-40 items-center justify-center bg-gradient-to-br from-navy to-navy-500">
                <span className="text-2xl font-bold text-white/90">{p.title.replace("Bizzangu ", "")}</span>
              </div>
              <div className="p-6">
                <span className="badge bg-emerald-50 text-emerald">{p.tag}</span>
                <h2 className="mt-3 text-lg font-semibold text-navy">{p.title}</h2>
                <p className="mt-2 text-sm leading-6 text-slate-600">{p.text}</p>
                {p.link === "store" && <a className="mt-4 inline-block text-sm font-semibold text-emerald" href={storeUrl("/")}>Visit →</a>}
                {p.link === "app" && <a className="mt-4 inline-block text-sm font-semibold text-emerald" href={appUrl("/login")}>Client login →</a>}
              </div>
            </article>
          ))}
        </div>
      </section>
    </>
  );
}
