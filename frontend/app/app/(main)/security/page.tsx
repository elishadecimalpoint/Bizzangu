"use client";
import { useState } from "react";
import { useApp } from "@/components/app/context";
import { Alert, PageHeader } from "@/components/app/ui";
import { useToast } from "@/components/toast";
import { api } from "@/lib/api";

export default function Security() {
  const { me, refreshMe } = useApp();
  const toast = useToast();
  const [setup, setSetup] = useState<any>(null);
  const [codes, setCodes] = useState<string[] | null>(null);
  const [error, setError] = useState("");

  async function start() { setError(""); try { setSetup(await api("/api/auth/2fa/setup/", { method: "POST" })); } catch (e: any) { setError(e.message); } }
  async function enable(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setError("");
    try { const r = await api("/api/auth/2fa/enable/", { method: "POST", body: { code: new FormData(e.currentTarget).get("code") } }); setCodes(r.recovery_codes); setSetup(null); refreshMe(); toast({ tone: "ok", text: "Two-factor sign-in is on" }); }
    catch (err: any) { setError(err.message); }
  }
  async function disable(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setError("");
    try { await api("/api/auth/2fa/disable/", { method: "POST", body: Object.fromEntries(new FormData(e.currentTarget).entries()) }); refreshMe(); toast({ tone: "info", text: "Two-factor sign-in turned off" }); }
    catch (err: any) { setError(err.message); }
  }
  async function changePw(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault(); setError("");
    const form = e.currentTarget;
    try { await api("/api/auth/change-password/", { method: "POST", body: Object.fromEntries(new FormData(form).entries()) }); form.reset(); toast({ tone: "ok", text: "Password changed" }); }
    catch (err: any) { setError(err.message); }
  }
  if (!me) return null;
  return (
    <>
      <PageHeader title="Security" subtitle="Protect your account with a strong password and two-factor sign-in." />
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}
      <div className="grid gap-6 xl:grid-cols-2">
        <section className="card p-6">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-ink">Two-factor sign-in</h2>
            <span className={`badge ${me.totp_enabled ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"}`}>{me.totp_enabled ? "On" : "Off"}</span>
          </div>
          <p className="mt-2 text-sm text-slate-600">After your password, you'll enter a 6-digit code from an authenticator app (Google Authenticator, Microsoft Authenticator or Authy).</p>
          {codes && (
            <div className="mt-5 rounded-2xl border border-amber-200 bg-amber-50 p-5 animate-pop">
              <p className="font-semibold text-espresso">Save your recovery codes now</p>
              <p className="mt-1 text-sm text-slate-600">Each works once if you lose your phone. They won't be shown again.</p>
              <div className="mt-3 grid grid-cols-2 gap-2 font-mono text-sm">{codes.map((c) => <span key={c} className="rounded-lg bg-white px-3 py-1.5 text-center shadow-sm">{c}</span>)}</div>
              <button className="btn-outline btn-sm mt-4" onClick={() => { navigator.clipboard?.writeText(codes.join("\n")); toast({ tone: "ok", text: "Copied" }); }}>Copy codes</button>
            </div>
          )}
          {!me.totp_enabled && !setup && <button className="btn-primary mt-5" onClick={start}>Set up two-factor</button>}
          {setup && (
            <div className="mt-5 grid gap-5 sm:grid-cols-[auto_1fr] animate-fade-up">
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img src={setup.qr} alt="QR code for your authenticator app" className="h-44 w-44 rounded-2xl border border-slate-200 bg-white p-2" />
              <div>
                <p className="text-sm text-slate-600"><strong>1.</strong> Scan this QR code with your authenticator app.</p>
                <p className="mt-1 text-xs text-slate-500">Can't scan? Enter this key: <code className="break-all rounded bg-cloud px-1.5 py-0.5">{setup.secret}</code></p>
                <form onSubmit={enable} className="mt-4 space-y-3">
                  <p className="text-sm text-slate-600"><strong>2.</strong> Enter the 6-digit code it shows.</p>
                  <input name="code" required inputMode="numeric" maxLength={7} placeholder="123456" className="input max-w-[200px] font-mono text-lg tracking-[0.3em]" aria-label="Code" />
                  <button className="btn-primary">Turn on</button>
                </form>
              </div>
            </div>
          )}
          {me.totp_enabled && (
            <form onSubmit={disable} className="mt-5 space-y-3 border-t border-slate-100 pt-5">
              <p className="text-sm text-slate-600">{me.recovery_codes_left} recovery code(s) left. To turn two-factor off, confirm your password and a current code.</p>
              <div className="grid gap-3 sm:grid-cols-2">
                <input name="password" type="password" required placeholder="Password" className="input" autoComplete="current-password" />
                <input name="code" required inputMode="numeric" placeholder="6-digit code" className="input" />
              </div>
              <button className="btn-outline">Turn off two-factor</button>
            </form>
          )}
        </section>
        <section className="card p-6">
          <h2 className="text-lg font-bold text-ink">Change password</h2>
          <form onSubmit={changePw} className="mt-4 space-y-4">
            <div><label className="label">Current password</label><input name="old_password" type="password" required className="input" autoComplete="current-password" /></div>
            <div><label className="label">New password</label><input name="new_password" type="password" required minLength={10} className="input" autoComplete="new-password" />
              <p className="mt-1 text-xs text-slate-500">At least 10 characters; avoid common words.</p></div>
            <button className="btn-primary">Update password</button>
          </form>
        </section>
      </div>
    </>
  );
}
