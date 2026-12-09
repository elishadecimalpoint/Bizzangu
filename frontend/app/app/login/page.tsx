"use client";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Logo } from "@/components/Logo";
import { api } from "@/lib/api";
import { appHref, siteUrl } from "@/lib/urls";

function Login() {
  const params = useSearchParams();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      await api("/api/auth/login/", { method: "POST", body: Object.fromEntries(new FormData(e.currentTarget).entries()) });
      const next = params.get("next");
      window.location.href = appHref(next && next.startsWith("/") && !next.startsWith("//") ? next : "/");
    } catch (err: any) {
      setError(err.status === 429 ? "Too many attempts. Please wait a minute and try again." : err.message);
      setBusy(false);
    }
  }
  return (
    <div className="flex min-h-screen items-center justify-center bg-navy p-4">
      <div className="w-full max-w-sm">
        <div className="mb-6 flex justify-center"><Logo light /></div>
        <form onSubmit={submit} className="card space-y-4 p-7">
          <div><h1 className="text-xl font-bold text-navy">Sign in</h1><p className="text-sm text-slate-500">Bizzangu Operations Platform</p></div>
          <div><label className="label" htmlFor="username">Username</label><input id="username" name="username" required autoComplete="username" className="input" /></div>
          <div><label className="label" htmlFor="password">Password</label><input id="password" name="password" type="password" required autoComplete="current-password" className="input" /></div>
          {error && <p className="rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}
          <button className="btn-primary w-full" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
          <p className="text-center text-xs text-slate-500">Need an account? Ask your Bizzangu account manager.</p>
        </form>
        <p className="mt-4 text-center text-xs text-slate-400"><a href={siteUrl("/")} className="hover:text-white">← Back to bizzangu.com</a></p>
      </div>
    </div>
  );
}

export default function Page() {
  return <Suspense><Login /></Suspense>;
}
