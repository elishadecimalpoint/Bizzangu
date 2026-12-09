import { PageHero } from "@/components/Section";
import { faqs } from "@/lib/content";

export const metadata = { title: "FAQ" };

export default function Faq() {
  return (
    <>
      <PageHero eyebrow="FAQ" title="Frequently asked questions" />
      <section className="py-16">
        <div className="container-x max-w-3xl space-y-3">
          {faqs.map((f) => (
            <details key={f.q} className="card group p-5">
              <summary className="cursor-pointer list-none font-semibold text-navy">
                <span className="flex items-center justify-between">{f.q}<span className="text-emerald group-open:rotate-45 transition">+</span></span>
              </summary>
              <p className="mt-3 text-sm leading-6 text-slate-600">{f.a}</p>
            </details>
          ))}
        </div>
      </section>
    </>
  );
}
