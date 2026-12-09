"use client";
import Link from "next/link";
import { useState } from "react";
import { Logo } from "@/components/Logo";
import { Blobs } from "@/components/motion";
import { api } from "@/lib/api";
import { appHref } from "@/lib/urls";

export default function Forgot() {
  const [msg, setMsg] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setBusy(true);
    try { setMsg((await api("/api/auth/password-reset/", { method: "POST", body: { email: new FormData(e.currentTarget).get("email") } })).message); }
    catch (err: any) { setMsg(err.status === 429 ? "Too many requests. Try again later." : err.message); }
    setBusy(false);
  }
  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-ink p-4">
      <Blobs />
      <div className="relative w-full max-w-sm">
        <div className="mb-8 flex justify-center"><Logo light suffix="Operations" /></div>
        <div className="card p-8 shadow-2xl animate-pop">
          <h1 className="text-2xl font-extrabold text-ink">Reset your password</h1>
          <p className="mt-1 text-sm text-slate-500">Enter your account email and we'll send a reset link.</p>
          {msg ? <p className="mt-6 rounded-xl bg-skyb-100 p-3 text-sm text-ink">{msg}</p> : (
            <form onSubmit={submit} className="mt-6 space-y-4">
              <input name="email" type="email" required autoComplete="email" className="input" placeholder="you@company.com" aria-label="Email" />
              <button className="btn-primary w-full" disabled={busy}>{busy ? "Sending…" : "Send reset link"}</button>
            </form>
          )}
          <Link href={appHref("/login")} className="mt-6 block text-center text-sm font-semibold text-royal">← Back to sign in</Link>
        </div>
      </div>
    </div>
  );
}
