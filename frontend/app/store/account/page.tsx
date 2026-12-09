"use client";
import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useToast } from "@/components/toast";
import { api, dateOnly, money } from "@/lib/api";
import { storeHref } from "@/lib/urls";

function Account() {
  const [me, setMe] = useState<any>(undefined);
  useEffect(() => { api("/api/store/account/me/").then(setMe).catch(() => setMe(null)); }, []);
  if (me === undefined) return <div className="container-x max-w-4xl py-16"><div className="skeleton h-72" /></div>;
  return me ? <Dashboard me={me} onLogout={() => setMe(null)} onUpdate={setMe} /> : <AuthForms onIn={setMe} />;
}

function AuthForms({ onIn }: { onIn: (m: any) => void }) {
  const params = useSearchParams();
  const [tab, setTab] = useState<"login" | "register" | "forgot">("login");
  const [error, setError] = useState("");
  const [info, setInfo] = useState("");
  const [busy, setBusy] = useState(false);
  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setBusy(true); setError(""); setInfo("");
    const body: any = Object.fromEntries(new FormData(e.currentTarget).entries());
    body.marketing_opt_in = body.marketing_opt_in === "on";
    try {
      if (tab === "forgot") { setInfo((await api("/api/store/account/password-reset/", { method: "POST", body })).message); }
      else {
        const me = await api(`/api/store/account/${tab}/`, { method: "POST", body });
        const next = params.get("next");
        if (next && next.startsWith("/") && !next.startsWith("//")) window.location.href = storeHref(next); else onIn(me);
      }
    } catch (err: any) { setError(err.message); }
    setBusy(false);
  }
  return (
    <div className="relative overflow-hidden bg-gradient-to-br from-cocoa-50 via-white to-skyb-100 py-16">
      <div className="container-x max-w-md">
        <div className="card p-8 shadow-xl animate-pop">
          {tab !== "forgot" && (
            <div className="mb-6 grid grid-cols-2 rounded-full bg-cocoa-50 p-1 text-sm font-semibold">
              {(["login", "register"] as const).map((t) => (
                <button key={t} onClick={() => { setTab(t); setError(""); }} className={`rounded-full py-2 transition ${tab === t ? "bg-espresso text-white shadow" : "text-espresso"}`}>
                  {t === "login" ? "Sign in" : "Create account"}
                </button>
              ))}
            </div>
          )}
          <h1 className="text-2xl font-extrabold text-espresso">{tab === "login" ? "Welcome back" : tab === "register" ? "Join Bizzangu Store" : "Reset your password"}</h1>
          <p className="mt-1 text-sm text-slate-500">{tab === "register" ? "Track orders, save your address and leave reviews." : tab === "forgot" ? "We'll email you a reset link." : "Sign in to see your orders."}</p>
          <form onSubmit={submit} className="mt-6 space-y-4" key={tab}>
            {tab === "register" && <div><label className="label" htmlFor="name">Full name</label><input id="name" name="name" required className="input" autoComplete="name" /></div>}
            <div><label className="label" htmlFor="email">Email</label><input id="email" name="email" type="email" required className="input" autoComplete="email" /></div>
            {tab !== "forgot" && <div><label className="label" htmlFor="password">Password</label><input id="password" name="password" type="password" required minLength={tab === "register" ? 10 : 1} className="input" autoComplete={tab === "login" ? "current-password" : "new-password"} />
              {tab === "register" && <p className="mt-1 text-xs text-slate-500">At least 10 characters.</p>}</div>}
            {tab === "register" && <label className="flex items-start gap-2 text-sm text-slate-600"><input type="checkbox" name="marketing_opt_in" className="mt-1 accent-cocoa" />Email me about new products and offers (optional)</label>}
            {error && <p className="rounded-lg bg-red-50 p-2.5 text-sm text-red-700">{error}</p>}
            {info && <p className="rounded-lg bg-skyb-100 p-2.5 text-sm text-ink">{info}</p>}
            <button className="btn-brown w-full py-3" disabled={busy}>{busy ? "Please wait…" : tab === "login" ? "Sign in" : tab === "register" ? "Create account" : "Send reset link"}</button>
          </form>
          <p className="mt-5 text-center text-sm">
            {tab === "forgot" ? <button className="font-semibold text-royal" onClick={() => setTab("login")}>← Back to sign in</button>
              : tab === "login" && <button className="font-semibold text-royal" onClick={() => setTab("forgot")}>Forgot your password?</button>}
          </p>
        </div>
      </div>
    </div>
  );
}

function Dashboard({ me, onLogout, onUpdate }: { me: any; onLogout: () => void; onUpdate: (m: any) => void }) {
  const [tab, setTab] = useState<"orders" | "profile" | "password">("orders");
  const [orders, setOrders] = useState<any[] | null>(null);
  const toast = useToast();
  useEffect(() => { api("/api/store/account/orders/").then(setOrders).catch(() => setOrders([])); }, []);
  async function logout() { await api("/api/store/account/logout/", { method: "POST" }).catch(() => null); onLogout(); }
  async function saveProfile(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f: any = Object.fromEntries(new FormData(e.currentTarget).entries());
    try {
      onUpdate(await api("/api/store/account/me/", { method: "PATCH", body: { name: f.name, phone: f.phone, marketing_opt_in: f.marketing_opt_in === "on",
        address: { line1: f.line1, line2: f.line2, city: f.city, region: f.region, postcode: f.postcode, country: f.country } } }));
      toast({ tone: "ok", text: "Profile saved" });
    } catch (err: any) { toast({ tone: "error", text: err.message }); }
  }
  async function changePw(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    try { await api("/api/store/account/change-password/", { method: "POST", body: Object.fromEntries(new FormData(form).entries()) }); form.reset(); toast({ tone: "ok", text: "Password changed" }); }
    catch (err: any) { toast({ tone: "error", text: err.message }); }
  }
  const a = me.address || {};
  return (
    <div className="container-x max-w-5xl py-12">
      <div className="relative overflow-hidden rounded-3xl bg-gradient-to-r from-espresso to-cocoa p-8 text-white shadow-xl animate-fade-up">
        <div className="absolute -right-10 -top-10 h-48 w-48 rounded-full bg-skyb/30 blur-2xl" />
        <p className="relative text-sm text-cocoa-100">My account</p>
        <h1 className="relative text-3xl font-extrabold">Hello, {me.name.split(" ")[0]} 👋</h1>
        <p className="relative mt-1 text-sm text-cocoa-100">{me.email} · member since {dateOnly(me.since)}</p>
        <button onClick={logout} className="btn relative mt-5 border border-white/30 text-white hover:bg-white/10">Sign out</button>
      </div>
      <div className="mt-8 flex gap-2 border-b border-cocoa-100">
        {([["orders", "Orders"], ["profile", "Profile & address"], ["password", "Password"]] as const).map(([k, l]) => (
          <button key={k} onClick={() => setTab(k)} className={`-mb-px border-b-2 px-4 py-2.5 text-sm font-semibold transition ${tab === k ? "border-cocoa text-espresso" : "border-transparent text-slate-500 hover:text-espresso"}`}>{l}</button>
        ))}
      </div>
      <div className="mt-6 animate-fade-in" key={tab}>
        {tab === "orders" && (orders === null ? <div className="skeleton h-40" /> : orders.length === 0 ? (
          <div className="rounded-2xl bg-cocoa-50 p-10 text-center"><p className="text-slate-600">No orders yet.</p><Link href={storeHref("/shop")} className="btn-brown mt-4">Start shopping</Link></div>
        ) : (
          <div className="space-y-4">{orders.map((o) => (
            <div key={o.reference} className="card card-hover p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div><p className="font-bold text-espresso">{o.reference}</p><p className="text-xs text-slate-500">{dateOnly(o.placed_at)}</p></div>
                <span className="badge bg-skyb-100 text-ink">{o.status_label}</span>
                <p className="font-bold">{money(o.total, o.currency)}</p>
                <Link href={storeHref(`/track?reference=${o.reference}`)} className="btn-outline btn-sm">Track</Link>
              </div>
              <p className="mt-3 text-sm text-slate-600">{o.items.map((i: any) => `${i.quantity} × ${i.title}`).join(" · ")}</p>
              {o.shipments.length > 0 && <p className="mt-1 text-xs text-royal">Tracking: {o.shipments.map((s: any) => s.tracking_number).filter(Boolean).join(", ")}</p>}
            </div>))}
          </div>
        ))}
        {tab === "profile" && (
          <form onSubmit={saveProfile} className="card grid gap-4 p-6 sm:grid-cols-2">
            <div><label className="label">Full name</label><input name="name" defaultValue={me.name} required className="input" /></div>
            <div><label className="label">Phone</label><input name="phone" defaultValue={me.phone} className="input" /></div>
            <div className="sm:col-span-2"><label className="label">Address line 1</label><input name="line1" defaultValue={a.line1} className="input" /></div>
            <div className="sm:col-span-2"><label className="label">Address line 2</label><input name="line2" defaultValue={a.line2} className="input" /></div>
            <div><label className="label">City</label><input name="city" defaultValue={a.city} className="input" /></div>
            <div><label className="label">State / county</label><input name="region" defaultValue={a.region} className="input" /></div>
            <div><label className="label">Postcode</label><input name="postcode" defaultValue={a.postcode} className="input" /></div>
            <div><label className="label">Country code</label><input name="country" defaultValue={a.country} maxLength={2} className="input uppercase" placeholder="US" /></div>
            <label className="flex items-center gap-2 text-sm sm:col-span-2"><input type="checkbox" name="marketing_opt_in" defaultChecked={me.marketing_opt_in} className="accent-cocoa" />Email me about new products and offers</label>
            <div className="sm:col-span-2"><button className="btn-brown">Save changes</button></div>
          </form>
        )}
        {tab === "password" && (
          <form onSubmit={changePw} className="card max-w-md space-y-4 p-6">
            <div><label className="label">Current password</label><input name="old_password" type="password" required className="input" autoComplete="current-password" /></div>
            <div><label className="label">New password</label><input name="new_password" type="password" required minLength={10} className="input" autoComplete="new-password" /></div>
            <button className="btn-brown">Change password</button>
          </form>
        )}
      </div>
    </div>
  );
}

export default function Page() { return <Suspense><Account /></Suspense>; }
