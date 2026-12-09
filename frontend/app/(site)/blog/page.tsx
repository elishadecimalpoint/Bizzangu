import Link from "next/link";
import { Reveal } from "@/components/motion";
import { PageHero } from "@/components/Section";
import { dateOnly, serverGet } from "@/lib/api";
import { siteHref } from "@/lib/urls";

export const dynamic = "force-dynamic";
export const metadata = { title: "Blog" };

export default async function Blog() {
  const posts = (await serverGet<any[]>("/api/public/blog/")) || [];
  return (
    <>
      <PageHero eyebrow="Resources" title="Articles and guides" text="Practical notes on running an online business." />
      <section className="py-20">
        <div className="container-x">
          {posts.length === 0 && <p className="text-slate-500">New articles are on the way.</p>}
          <div className="grid gap-6 md:grid-cols-3">
            {posts.map((p, i) => (
              <Reveal key={p.slug} delay={(i % 3) * 90}>
                <Link href={siteHref(`/blog/${p.slug}`)} className="card card-hover group flex h-full flex-col overflow-hidden">
                  <div className="relative h-44 overflow-hidden bg-gradient-to-br from-ink via-royal to-skyb">
                    {p.cover_url
                      // eslint-disable-next-line @next/next/no-img-element
                      ? <img src={p.cover_url} alt="" className="h-full w-full object-cover transition duration-500 group-hover:scale-105" />
                      : <div className="grid-bg absolute inset-0 opacity-70" />}
                  </div>
                  <div className="flex flex-1 flex-col p-6">
                    <p className="text-xs font-semibold text-cocoa">{dateOnly(p.published_at)}</p>
                    <h2 className="mt-2 text-lg font-bold text-ink group-hover:text-royal">{p.title}</h2>
                    <p className="mt-2 flex-1 text-sm leading-6 text-slate-600">{p.excerpt}</p>
                    <span className="mt-4 text-sm font-semibold text-royal">Read article →</span>
                  </div>
                </Link>
              </Reveal>
            ))}
          </div>
        </div>
      </section>
    </>
  );
}
