import Link from "next/link";
import { PageHero } from "@/components/Section";
import { posts } from "@/lib/content";
import { dateOnly } from "@/lib/api";
import { siteHref } from "@/lib/urls";

export const metadata = { title: "Blog" };

export default function Blog() {
  return (
    <>
      <PageHero eyebrow="Resources" title="Articles and guides" text="Practical notes on running an online business." />
      <section className="py-16">
        <div className="container-x grid gap-6 md:grid-cols-3">
          {posts.map((p) => (
            <Link key={p.slug} href={siteHref(`/blog/${p.slug}`)} className="card p-6 hover:border-emerald">
              <p className="text-xs text-slate-500">{dateOnly(p.date)}</p>
              <h2 className="mt-2 font-semibold text-navy">{p.title}</h2>
              <p className="mt-2 text-sm leading-6 text-slate-600">{p.excerpt}</p>
            </Link>
          ))}
        </div>
      </section>
    </>
  );
}
