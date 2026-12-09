"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { StarInput, Stars } from "@/components/motion";
import { api, dateOnly } from "@/lib/api";
import { storeHref } from "@/lib/urls";

export function Reviews({ sku }: { sku: string }) {
  const [data, setData] = useState<any>(null);
  const [rating, setRating] = useState(5);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");
  const load = () => api(`/api/store/products/${encodeURIComponent(sku)}/reviews/`).then(setData).catch(() => setData({ reviews: [] }));
  useEffect(() => { load(); }, [sku]); // eslint-disable-line react-hooks/exhaustive-deps

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setError("");
    try { setMsg((await api(`/api/store/products/${encodeURIComponent(sku)}/reviews/`, { method: "POST", body: { rating, title, body } })).message); load(); }
    catch (err: any) { setError(err.message); }
  }
  if (!data) return null;
  const avg = data.reviews.length ? data.reviews.reduce((s: number, r: any) => s + r.rating, 0) / data.reviews.length : 0;
  return (
    <section id="reviews" className="mt-20 scroll-mt-28">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="text-2xl font-extrabold text-espresso">Customer reviews</h2>
          {data.reviews.length > 0 && <p className="mt-2 flex items-center gap-2 text-sm text-slate-600"><Stars value={avg} /> {avg.toFixed(1)} out of 5 · {data.reviews.length} verified review{data.reviews.length === 1 ? "" : "s"}</p>}
        </div>
      </div>
      <div className="mt-6 grid gap-8 lg:grid-cols-[1fr_380px]">
        <div className="space-y-4">
          {data.reviews.length === 0 && <p className="rounded-2xl bg-cocoa-50 p-6 text-sm text-slate-600">No reviews yet. Bought this? Be the first to share what you think.</p>}
          {data.reviews.map((r: any, i: number) => (
            <article key={i} className="card p-5 animate-fade-up">
              <div className="flex items-center justify-between"><Stars value={r.rating} /><span className="text-xs text-slate-500">{dateOnly(r.created_at)}</span></div>
              {r.title && <h3 className="mt-2 font-bold text-espresso">{r.title}</h3>}
              <p className="mt-1 text-sm leading-6 text-slate-700">{r.body}</p>
              <p className="mt-3 text-xs font-semibold text-slate-500">{r.author} · <span className="text-royal">✓ Verified purchase</span></p>
              {r.reply && <div className="mt-3 rounded-xl bg-cocoa-50 p-3 text-sm"><strong className="text-cocoa">Bizzangu replied:</strong> {r.reply}</div>}
            </article>
          ))}
        </div>
        <aside className="card h-fit p-6">
          {msg ? <p className="text-sm font-semibold text-royal">{msg}</p> : data.can_review ? (
            <form onSubmit={submit} className="space-y-4">
              <h3 className="font-bold text-espresso">Write a review</h3>
              <StarInput value={rating} onChange={setRating} />
              <input className="input" placeholder="Headline (optional)" maxLength={120} value={title} onChange={(e) => setTitle(e.target.value)} />
              <textarea className="input" rows={4} required minLength={10} placeholder="What did you like or dislike?" value={body} onChange={(e) => setBody(e.target.value)} />
              {error && <p className="text-sm text-red-600">{error}</p>}
              <button className="btn-brown w-full">Submit review</button>
            </form>
          ) : (
            <div className="text-sm text-slate-600">
              <h3 className="font-bold text-espresso">Reviews are from verified buyers</h3>
              <p className="mt-2">{data.signed_in ? "You can review this product once you've bought it." : "Sign in to your account after buying to leave a review."}</p>
              {!data.signed_in && <Link href={storeHref("/account")} className="btn-outline btn-sm mt-4">Sign in</Link>}
            </div>
          )}
        </aside>
      </div>
    </section>
  );
}
