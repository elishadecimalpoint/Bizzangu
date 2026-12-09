import { notFound } from "next/navigation";
import { PageHero } from "@/components/Section";
import { posts } from "@/lib/content";
import { dateOnly } from "@/lib/api";

export function generateStaticParams() {
  return posts.map((p) => ({ slug: p.slug }));
}

export async function generateMetadata({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const p = posts.find((x) => x.slug === slug);
  return { title: p?.title, description: p?.excerpt };
}

export default async function Post({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const p = posts.find((x) => x.slug === slug);
  if (!p) notFound();
  return (
    <>
      <PageHero eyebrow={dateOnly(p.date)} title={p.title} />
      <article className="container-x max-w-3xl py-14 prose-b">
        {p.body.map((para, i) => <p key={i}>{para}</p>)}
      </article>
    </>
  );
}
