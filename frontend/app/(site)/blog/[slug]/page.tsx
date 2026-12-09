import Link from "next/link";
import { notFound } from "next/navigation";
import { PageHero } from "@/components/Section";
import { dateOnly, serverGet } from "@/lib/api";
import { siteHref } from "@/lib/urls";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const p = await serverGet<any>(`/api/public/blog/${encodeURIComponent(slug)}/`);
  return { title: p?.title || "Article", description: p?.excerpt };
}

export default async function Post({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const p = await serverGet<any>(`/api/public/blog/${encodeURIComponent(slug)}/`);
  if (!p) notFound();
  const blocks: string[] = String(p.body || "").split(/\n\s*\n/).map((b: string) => b.trim()).filter(Boolean);
  return (
    <>
      <PageHero eyebrow={`${dateOnly(p.published_at)} · ${p.author_name}`} title={p.title} text={p.excerpt} />
      <article className="container-x max-w-3xl py-16 prose-b">
        {p.cover_url && (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={p.cover_url} alt="" className="mb-10 w-full rounded-2xl object-cover shadow-xl" />
        )}
        {blocks.map((b, i) => (b.startsWith("## ") ? <h2 key={i}>{b.slice(3)}</h2> : <p key={i}>{b}</p>))}
        <Link href={siteHref("/blog")} className="mt-8 inline-block font-semibold text-royal">← All articles</Link>
      </article>
    </>
  );
}
