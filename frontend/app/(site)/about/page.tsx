import Link from "next/link";
import { PageHero } from "@/components/Section";
import { divisions } from "@/lib/content";
import { siteHref } from "@/lib/urls";

export const metadata = { title: "About Us" };

export default function About() {
  return (
    <>
      <PageHero eyebrow="About Bizzangu" title="A Kenyan digital commerce company serving international businesses"
        text="We help businesses establish, manage, automate and grow their digital commerce operations." />
      <section className="py-16">
        <div className="container-x grid gap-12 lg:grid-cols-3">
          <div className="lg:col-span-2 prose-b">
            <h2>Who we are</h2>
            <p>Bizzangu Technologies is a digital commerce company based in Kenya. We serve businesses in the USA, the UK, Canada,
              Australia and Europe with e-commerce management, online retail, supplier coordination, digital solutions, automation
              and data analytics.</p>
            <p>We are not just another dropshipping website. We run real operations for real businesses, and we built our own
              operations platform so that every product, supplier and order is tracked properly, and our clients can see it all.</p>
            <h2>How we work</h2>
            <p>Bizzangu has two business models, kept separate in our accounts and records:</p>
            <ul>
              <li><strong>E-commerce services.</strong> Monthly service contracts, fixed-price projects, store development,
                maintenance and analytics for client businesses.</li>
              <li><strong>Online retail.</strong> Our own stores, starting with home organisation and lifestyle accessories, where
                we source from approved suppliers and handle customer service ourselves.</li>
            </ul>
          </div>
          <aside className="space-y-5">
            <div className="card p-6">
              <p className="eyebrow">Vision</p>
              <p className="mt-2 text-sm leading-6 text-slate-700">To establish a Kenyan-based digital commerce company serving
                international businesses through e-commerce management, online retail, supplier coordination, digital solutions,
                automation and data analytics.</p>
            </div>
            <div className="card p-6">
              <p className="eyebrow">Mission</p>
              <p className="mt-2 text-sm leading-6 text-slate-700">To help businesses establish, manage, automate and grow their
                digital commerce operations through accessible technology, reliable operational support and data-driven solutions.</p>
            </div>
          </aside>
        </div>
      </section>
      <section className="bg-mist py-16">
        <div className="container-x">
          <h2 className="h2">Our divisions</h2>
          <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {divisions.map((d) => (
              <Link key={d.name} href={siteHref(`/services/${d.slug}`)} className="card p-6 hover:border-emerald">
                <h3 className="font-semibold text-navy">{d.name}</h3>
                <p className="mt-2 text-sm leading-6 text-slate-600">{d.text}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
