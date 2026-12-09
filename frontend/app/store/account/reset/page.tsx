"use client";
import Link from "next/link";
import { Suspense, useState } from "react";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { storeHref } from "@/lib/urls";

function Reset() {
  const token = useSearchParams().get("token") || "";
  const [done, setDone] = useState(false);
  const [error, setError] = useState("");
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setError("");
    const password = String(new FormData(e.currentTarget).get("password"));
    try { await api("/api/store/account/password-reset/confirm/", { method: "POST", body: { token, password } }); setDone(true); }
    catch (err: any) { setError(err.message); }
  }
  return (
    <div className="container-x max-w-md py-20">
      <div className="card p-8 shadow-xl animate-pop">
        <h1 className="text-2xl font-extrabold text-espresso">Choose a new password</h1>
        {done ? (<><p className="mt-3 text-slate-600">Your password has been changed and you're signed in.</p><Link href={storeHref("/account")} className="btn-brown mt-6">Go to my account</Link></>) : (
          <form onSubmit={submit} className="mt-6 space-y-4">
            <div><label className="label" htmlFor="password">New password</label><input id="password" name="password" type="password" required minLength={10} className="input" autoComplete="new-password" /></div>
            {error && <p className="rounded-lg bg-red-50 p-2.5 text-sm text-red-700">{error}</p>}
            <button className="btn-brown w-full">Save password</button>
          </form>
        )}
      </div>
    </div>
  );
}
export default function Page() { return <Suspense><Reset /></Suspense>; }
