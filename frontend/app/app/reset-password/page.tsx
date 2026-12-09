"use client";
import Link from "next/link";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Logo } from "@/components/Logo";
import { Blobs } from "@/components/motion";
import { api } from "@/lib/api";
import { appHref } from "@/lib/urls";

function Reset() {
  const p = useSearchParams();
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setError("");
    const f = new FormData(e.currentTarget);
    if (f.get("password") !== f.get("confirm")) { setError("The passwords don't match."); return; }
    try { await api("/api/auth/password-reset/confirm/", { method: "POST", body: { uid: p.get("uid"), token: p.get("token"), password: f.get("password") } }); setDone(true); }
    catch (err: any) { setError(err.message); }
  }
  return (
    <div className="relative flex min-h-screen items-center justify-center overflow-hidden bg-ink p-4">
      <Blobs />
      <div className="relative w-full max-w-sm">
        <div className="mb-8 flex justify-center"><Logo light suffix="Operations" /></div>
        <div className="card p-8 shadow-2xl animate-pop">
          <h1 className="text-2xl font-extrabold text-ink">Choose a new password</h1>
          {done ? (<><p className="mt-3 text-sm text-slate-600">Password changed. You can sign in now.</p><Link href={appHref("/login")} className="btn-primary mt-6 w-full">Sign in</Link></>) : (
            <form onSubmit={submit} className="mt-6 space-y-4">
              <div><label className="label" htmlFor="password">New password</label><input id="password" name="password" type="password" required minLength={10} autoComplete="new-password" className="input" /></div>
              <div><label className="label" htmlFor="confirm">Confirm password</label><input id="confirm" name="confirm" type="password" required minLength={10} autoComplete="new-password" className="input" /></div>
              {error && <p className="rounded-xl bg-red-50 p-2.5 text-sm text-red-700">{error}</p>}
              <button className="btn-primary w-full">Save password</button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
export default function Page() { return <Suspense><Reset /></Suspense>; }
