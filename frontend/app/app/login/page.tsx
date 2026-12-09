"use client";
import Link from "next/link";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Logo } from "@/components/Logo";
import { Blobs } from "@/components/motion";
import { api } from "@/lib/api";
import { appHref, siteUrl } from "@/lib/urls";

function Login() {
  const params = useSearchParams();
  const [step, setStep] = useState<"password" | "code">("password");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const go = () => {
    const next = params.get("next");
    window.location.href = appHref(next && next.startsWith("/") && !next.startsWith("//") ? next : "/");
  };
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setBusy(true); setError("");
    const body = Object.fromEntries(new FormData(e.currentTarget).entries());
    try {
      if (step === "password") {
        const r = await api("/api/auth/login/", { method: "POST", body });
        if (r.two_factor_required) { setStep("code"); setBusy(false); return; }
      } else {
        await api("/api/auth/login/verify/", { method: "POST", body });
      }
      go();
    } catch (err: any) {
      setError(err.status === 429 ? "Too many attempts. Please wait a minute and try again." : err.message);
      setBusy(false);
    }
  }
  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-ink p-4">
      <Blobs />
      <div className="grid-bg pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_at_center,black,transparent_70%)]" />
      <div className="relative w-full max-w-sm">
        <div className="mb-8 flex justify-center animate-fade-up"><Logo light suffix="Operations" /></div>
        <form onSubmit={submit} className="card space-y-5 p-8 shadow-2xl animate-pop" key={step}>
          {step === "password" ? (
            <>
              <div><h1 className="text-2xl font-extrabold text-ink">Welcome back</h1><p className="mt-1 text-sm text-slate-500">Sign in to the Bizzangu platform</p></div>
              <div><label className="label" htmlFor="username">Username</label><input id="username" name="username" required autoComplete="username" autoFocus className="input" /></div>
              <div>
                <div className="flex items-center justify-between"><label className="label" htmlFor="password">Password</label>
                  <Link href={appHref("/forgot-password")} className="mb-1.5 text-xs font-semibold text-royal hover:underline">Forgot?</Link></div>
                <input id="password" name="password" type="password" required autoComplete="current-password" className="input" />
              </div>
            </>
          ) : (
            <>
              <div className="flex items-center gap-3">
                <span className="flex h-11 w-11 items-center justify-center rounded-2xl bg-gradient-to-br from-royal to-skyb text-xl text-white shadow-lg">🔐</span>
                <div><h1 className="text-xl font-extrabold text-ink">Two-factor check</h1><p className="text-sm text-slate-500">Enter the 6-digit code from your authenticator app.</p></div>
              </div>
              <input name="code" required autoFocus inputMode="numeric" autoComplete="one-time-code" maxLength={11} placeholder="123 456"
                className="input text-center font-mono text-2xl tracking-[0.4em]" aria-label="Authentication code" />
              <p className="text-xs text-slate-500">Lost your phone? Enter one of your recovery codes instead.</p>
            </>
          )}
          {error && <p className="rounded-xl bg-red-50 p-2.5 text-sm text-red-700 animate-fade-in">{error}</p>}
          <button className="btn-primary w-full py-3" disabled={busy}>{busy ? "Checking…" : step === "password" ? "Sign in" : "Verify"}</button>
          {step === "code" && <button type="button" onClick={() => { setStep("password"); setError(""); }} className="w-full text-center text-sm text-slate-500 hover:text-ink">← Use a different account</button>}
          {step === "password" && <p className="text-center text-xs text-slate-500">Need an account? Ask your Bizzangu account manager.</p>}
        </form>
        <p className="mt-6 text-center text-xs text-slate-400"><a href={siteUrl("/")} className="transition hover:text-skyb">← Back to the Bizzangu website</a></p>
      </div>
    </div>
  );
}

export default function Page() { return <Suspense><Login /></Suspense>; }
