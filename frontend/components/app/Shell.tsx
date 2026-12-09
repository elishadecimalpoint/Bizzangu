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
const NAV: { group: string; items: NavItem[] }[] = [
  { group: "Overview", items: [{ href: "/", label: "Dashboard" }] },
  { group: "Operations", items: [
    { href: "/orders", label: "Orders" }, { href: "/products", label: "Products" }, { href: "/suppliers", label: "Suppliers" },
    { href: "/sourcing", label: "Sourcing" }, { href: "/customers", label: "Customers" }, { href: "/support", label: "Support" },
  ] },
  { group: "Business", items: [
    { href: "/connect", label: "Connections" }, { href: "/finance", label: "Finance", roles: ["admin", "store_manager", "data_analyst", "client_owner"] },
    { href: "/clients", label: "Clients", staffOnly: true }, { href: "/enquiries", label: "Enquiries", staffOnly: true },
  ] },
  { group: "Settings", items: [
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
      <Link href={appHref("/")} className="flex items-center gap-2 px-2"><LogoMark /><span className="font-bold text-white">Bizzangu</span></Link>
      {NAV.map((g) => {
        const items = g.items.filter(visible);
        if (!items.length) return null;
        return (
          <div key={g.group}>
            <p className="px-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">{g.group}</p>
            <ul className="mt-2 space-y-0.5">
              {items.map((i) => {
                const active = i.href === "/" ? local === "/" : local.startsWith(i.href);
                return (
                  <li key={i.href}>
                    <Link href={appHref(i.href)} onClick={() => setOpen(false)}
                      className={`block rounded-md px-2 py-1.5 text-sm ${active ? "bg-white/10 font-semibold text-white" : "text-slate-300 hover:bg-white/5 hover:text-white"}`}>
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
        <a href={storeUrl("/")} className="block px-2 text-slate-400 hover:text-white">View store ↗</a>
        <a href={siteUrl("/")} className="block px-2 text-slate-400 hover:text-white">Company site ↗</a>
        {me.is_bizzangu_staff && <a href="/admin/" className="block px-2 text-slate-400 hover:text-white">Django admin ↗</a>}
      </div>
    </nav>
  );

  return (
    <div className="min-h-screen bg-mist">
      <aside className="fixed inset-y-0 left-0 hidden w-60 bg-navy lg:block">{sidebar}</aside>
      {open && <div className="fixed inset-0 z-40 bg-navy/50 lg:hidden" onClick={() => setOpen(false)}><aside className="h-full w-64 bg-navy" onClick={(e) => e.stopPropagation()}>{sidebar}</aside></div>}
      <div className="lg:pl-60">
        <header className="sticky top-0 z-30 flex h-14 items-center gap-3 border-b border-slate-200 bg-white px-4 sm:px-6">
          <button className="btn-ghost btn-sm lg:hidden" onClick={() => setOpen(true)} aria-label="Menu">☰</button>
          {me.is_bizzangu_staff ? (
            <select className="input max-w-xs py-1.5" value={clientId ?? ""} onChange={(e) => setClientId(e.target.value ? Number(e.target.value) : null)} aria-label="Client">
              <option value="">All my clients</option>
              {clients.map((c) => <option key={c.id} value={c.id}>{c.code} · {c.business_name}</option>)}
            </select>
          ) : (
            <span className="text-sm font-semibold text-navy">{clients[0]?.business_name}</span>
          )}
          <div className="ml-auto flex items-center gap-3">
            <div className="hidden text-right sm:block">
              <p className="text-sm font-medium text-navy">{me.first_name || me.username}</p>
              <p className="text-xs text-slate-500">{ROLE_LABELS[me.role] || me.role}</p>
            </div>
            <button onClick={logout} className="btn-outline btn-sm">Log out</button>
          </div>
        </header>
        <main className="p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
