"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { appHref, siteUrl, storeUrl } from "@/lib/urls";
import { LogoMark } from "../Logo";
import { ROLE_LABELS, useApp } from "./context";
import { Loading } from "./ui";

type NavItem = { href: string; label: string; staffOnly?: boolean; adminOnly?: boolean; roles?: string[] };
const ICONS: Record<string, string> = {
  "/": "M3 12l9-8 9 8M5 10v10h5v-6h4v6h5V10", "/orders": "M6 2h12l2 4H4l2-4zM4 6h16v14H4V6zm5 4h6",
  "/products": "M21 8l-9-5-9 5 9 5 9-5zM3 8v8l9 5 9-5V8", "/purchasing": "M3 3h2l2.5 12h11l2-8H6.2M9 20a1 1 0 100-2 1 1 0 000 2zm9 0a1 1 0 100-2 1 1 0 000 2zM14 3v6m-3-3h6", "/suppliers": "M3 21h18M5 21V8l7-5 7 5v13M9 21v-6h6v6",
  "/sourcing": "M11 4a7 7 0 100 14 7 7 0 000-14zm10 17l-5-5", "/customers": "M16 20v-2a4 4 0 00-8 0v2M12 11a3 3 0 100-6 3 3 0 000 6z",
  "/support": "M21 12a9 9 0 01-13.5 7.8L3 21l1.2-4.5A9 9 0 1121 12z", "/store": "M3 9l2-5h14l2 5M3 9h18v11H3V9zm6 11v-6h6v6",
  "/connect": "M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1",
  "/finance": "M4 20V10m6 10V4m6 16v-7m4 7H2", "/clients": "M17 20h5v-2a3 3 0 00-5-2M9 20H2v-2a4 4 0 017 0M9 11a3 3 0 100-6 3 3 0 000 6zm8 0a3 3 0 100-6",
  "/enquiries": "M4 4h16v12H5l-1 4V4zm4 5h8M8 12h5", "/content": "M4 4h16v16H4V4zm4 4h8M8 12h8M8 16h5",
  "/security": "M12 3l8 3v6c0 4.5-3.4 8.4-8 9-4.6-.6-8-4.5-8-9V6l8-3z", "/users": "M16 11a4 4 0 10-8 0 4 4 0 008 0zM4 21a8 8 0 0116 0",
  "/audit": "M9 5h10M9 12h10M9 19h10M5 5h.01M5 12h.01M5 19h.01",
};
const NAV: { group: string; items: NavItem[] }[] = [
  { group: "Overview", items: [{ href: "/", label: "Dashboard" }] },
  { group: "Operations", items: [
    { href: "/orders", label: "Orders" }, { href: "/purchasing", label: "Purchasing" }, { href: "/products", label: "Products" }, { href: "/suppliers", label: "Suppliers" },
    { href: "/sourcing", label: "Sourcing" }, { href: "/customers", label: "Customers" }, { href: "/support", label: "Support" },
  ] },
  { group: "Business", items: [
    { href: "/store", label: "Store settings", roles: ["admin", "store_manager", "marketing", "support_agent"] },
    { href: "/connect", label: "Connections" }, { href: "/finance", label: "Finance", roles: ["admin", "store_manager", "data_analyst", "client_owner"] },
    { href: "/clients", label: "Clients", staffOnly: true }, { href: "/enquiries", label: "Enquiries", staffOnly: true },
    { href: "/content", label: "Website content", roles: ["admin", "marketing", "store_manager"] },
  ] },
  { group: "Settings", items: [
    { href: "/security", label: "Security" },
    { href: "/users", label: "Users", roles: ["admin", "client_owner"] }, { href: "/audit", label: "Audit log", adminOnly: true },
  ] },
];

export function Shell({ children }: { children: React.ReactNode }) {
  const { me, loading, clients, clientId, setClientId } = useApp();
  const path = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const local = path.replace(/^\/app(?=\/|$)/, "") || "/";

  useEffect(() => {
    if (!loading && !me) router.replace(appHref(`/login?next=${encodeURIComponent(local)}`));
  }, [loading, me, router, local]);

  if (loading || !me) return <div className="flex min-h-screen items-center justify-center"><Loading /></div>;

  const visible = (i: NavItem) =>
    (!i.staffOnly || me.is_bizzangu_staff) && (!i.adminOnly || me.role === "admin") && (!i.roles || i.roles.includes(me.role));

  async function logout() {
    await api("/api/auth/logout/", { method: "POST" }).catch(() => null);
    window.location.href = appHref("/login");
  }

  const sidebar = (
    <nav className="flex h-full flex-col gap-6 overflow-y-auto p-4">
      <Link href={appHref("/")} className="group flex items-center gap-2.5 px-2"><span className="transition group-hover:rotate-[-6deg]"><LogoMark /></span>
        <span><span className="block font-extrabold text-white">Bizzangu</span><span className="block text-[10px] font-semibold uppercase tracking-[0.2em] text-skyb">Operations</span></span></Link>
      {NAV.map((g) => {
        const items = g.items.filter(visible);
        if (!items.length) return null;
        return (
          <div key={g.group}>
            <p className="px-2.5 text-[10px] font-bold uppercase tracking-[0.18em] text-slate-500">{g.group}</p>
            <ul className="mt-2 space-y-0.5">
              {items.map((i) => {
                const active = i.href === "/" ? local === "/" : local.startsWith(i.href);
                return (
                  <li key={i.href}>
                    <Link href={appHref(i.href)} onClick={() => setOpen(false)}
                      className={`group relative flex items-center gap-2.5 rounded-xl px-2.5 py-2 text-sm transition ${active ? "bg-gradient-to-r from-royal to-royal/60 font-semibold text-white shadow-lg shadow-royal/30" : "text-slate-300 hover:bg-white/5 hover:text-white"}`}>
                      {active && <span className="absolute -left-4 top-1/2 h-6 w-1 -translate-y-1/2 rounded-r-full bg-skyb" />}
                      <svg viewBox="0 0 24 24" className={`h-[18px] w-[18px] shrink-0 transition ${active ? "text-skyb-300" : "text-slate-500 group-hover:text-skyb"}`} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d={ICONS[i.href] || ICONS["/"]} /></svg>
                      {i.label}
                    </Link>
                  </li>
                );
              })}
            </ul>
          </div>
        );
      })}
      <div className="mt-auto space-y-1 border-t border-white/10 pt-4 text-xs">
        <a href={storeUrl("/")} className="block px-2.5 py-0.5 text-slate-400 transition hover:text-skyb">View store ↗</a>
        <a href={siteUrl("/")} className="block px-2.5 py-0.5 text-slate-400 transition hover:text-skyb">Company site ↗</a>
        {me.is_bizzangu_staff && <a href="/admin/" className="block px-2.5 py-0.5 text-slate-400 transition hover:text-skyb">Django admin ↗</a>}
      </div>
    </nav>
  );

  return (
    <div className="min-h-screen bg-cloud">
      <aside className="fixed inset-y-0 left-0 hidden w-64 overflow-hidden bg-ink lg:block">
        <div className="pointer-events-none absolute -left-20 top-1/3 h-64 w-64 rounded-full bg-royal/25 blur-3xl" />
        <div className="pointer-events-none absolute -bottom-20 -right-16 h-56 w-56 rounded-full bg-cocoa/25 blur-3xl" />
        <div className="relative h-full">{sidebar}</div>
      </aside>
      {open && <div className="fixed inset-0 z-40 bg-ink/50 backdrop-blur-sm animate-fade-in lg:hidden" onClick={() => setOpen(false)}><aside className="h-full w-72 bg-ink " onClick={(e) => e.stopPropagation()}>{sidebar}</aside></div>}
      <div className="lg:pl-64">
        <header className="sticky top-0 z-30 flex h-16 items-center gap-3 border-b border-slate-200/70 bg-white/95 px-4 backdrop-blur-xl sm:px-6">
          <button className="btn-ghost btn-sm lg:hidden" onClick={() => setOpen(true)} aria-label="Menu">☰</button>
          {me.is_bizzangu_staff ? (
            <select className="input max-w-xs py-1.5" value={clientId ?? ""} onChange={(e) => setClientId(e.target.value ? Number(e.target.value) : null)} aria-label="Client">
              <option value="">All my clients</option>
              {clients.map((c) => <option key={c.id} value={c.id}>{c.code} · {c.business_name}</option>)}
            </select>
          ) : (
            <span className="text-sm font-semibold text-ink">{clients[0]?.business_name}</span>
          )}
          <div className="ml-auto flex items-center gap-3">
            <div className="hidden text-right sm:block">
              <p className="text-sm font-semibold text-ink">{me.first_name || me.username}</p>
              <p className="text-xs text-slate-500">{ROLE_LABELS[me.role] || me.role}</p>
            </div>
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-gradient-to-br from-royal to-skyb text-sm font-bold text-white shadow-md">
              {(me.first_name || me.username).slice(0, 1).toUpperCase()}
            </span>
            <button onClick={logout} className="btn-outline btn-sm">Log out</button>
          </div>
        </header>
        <main key={local} className="p-4 animate-fade-up sm:p-6 lg:p-8">
          {me.is_bizzangu_staff && !(me as any).totp_enabled && local !== "/security" && (
            <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-amber-200 bg-gradient-to-r from-amber-50 to-cocoa-50 px-5 py-3.5 text-sm">
              <span><strong className="text-espresso">Protect your account:</strong> turn on two-factor sign-in. Staff accounts can see client data.</span>
              <Link href={appHref("/security")} className="btn-brown btn-sm">Set up now</Link>
            </div>
          )}
          {children}
        </main>
      </div>
    </div>
  );
}
