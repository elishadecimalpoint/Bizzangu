import { EnquiryForm } from "@/components/EnquiryForm";
import { PageHero } from "@/components/Section";
import { company } from "@/lib/content";

export const metadata = { title: "Contact" };

export default async function Contact({ searchParams }: { searchParams: Promise<{ service?: string; package?: string }> }) {
  const sp = await searchParams;
  return (
    <>
      <PageHero eyebrow="Contact" title="Let's talk about your business" text="Tell us what you need. We reply within one business day." />
      <section className="py-16">
        <div className="container-x grid gap-10 lg:grid-cols-3">
          <div className="lg:col-span-2"><EnquiryForm initialService={sp.service} initialPackage={sp.package} /></div>
          <aside className="space-y-4 text-sm">
            <div className="card p-6">
              <h2 className="font-semibold text-ink">Email</h2>
              <a href={`mailto:${company.email}`} className="mt-1 block text-royal">{company.email}</a>
            </div>
            {company.phone && <div className="card p-6"><h2 className="font-semibold text-ink">Phone / WhatsApp</h2><p className="mt-1">{company.phone}</p></div>}
            <div className="card p-6"><h2 className="font-semibold text-ink">Location</h2><p className="mt-1 text-slate-600">{company.location}</p></div>
            <div className="card p-6"><h2 className="font-semibold text-ink">Hours</h2><p className="mt-1 text-slate-600">Monday–Friday, with cover across UK, EU and US business hours.</p></div>
          </aside>
        </div>
      </section>
    </>
  );
}
