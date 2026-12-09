"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { AreaChart, BarList, Donut } from "@/components/app/charts";
import { useApp } from "@/components/app/context";
import { Alert, Badge, DataTable, ExportButton, Loading, Stat, useList } from "@/components/app/ui";
import { api, dateTime, money } from "@/lib/api";
import { appHref } from "@/lib/urls";

const greeting = () => { const h = new Date().getHours(); return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening"; };

export default function Dashboard() {
  const { me, clientQs } = useApp();
  const [demo, setDemo] = useState(false);
  const [days, setDays] = useState(30);
  const [d, setD] = useState<any>(null);
  const [charts, setCharts] = useState<any>(null);
  const [error, setError] = useState("");
  const recent = useList(`/api/orders/?${clientQs}ordering=-placed_at&page_size=6${demo ? "" : "&is_demo=false"}`, [demo]);
  const conns = useList(`/api/connect/connections/?${clientQs}page_size=20`);

  useEffect(() => { api(`/api/dashboard/?${clientQs}${demo ? "include_demo=1" : ""}`).then(setD).catch((e) => setError(e.message)); }, [clientQs, demo]);
  useEffect(() => { setCharts(null); api(`/api/dashboard/charts/?${clientQs}days=${days}${demo ? "&include_demo=1" : ""}`).then(setCharts).catch(() => setCharts(null)); }, [clientQs, demo, days]);

  if (error) return <Alert>{error}</Alert>;
  if (!d) return <Loading />;
  const demoAvailable = Object.values(d.demo_records_available as Record<string, number>).some((n) => n > 0);
  const rev = d.revenue_by_currency[0];
  return (
    <>
      <div className="relative mb-8 overflow-hidden rounded-3xl bg-ink p-7 text-white shadow-xl sm:p-9">
        <div className="absolute -right-16 -top-16 h-64 w-64 rounded-full bg-royal/50 blur-3xl animate-float" />
        <div className="absolute -bottom-20 right-1/3 h-56 w-56 rounded-full bg-cocoa/40 blur-3xl animate-float-slow" />
        <div className="grid-bg absolute inset-0 opacity-40" />
        <div className="relative flex flex-wrap items-end justify-between gap-4">
          <div>
            <p className="text-sm text-skyb-300">{greeting()}, {me?.first_name || me?.username} 👋</p>
            <h1 className="mt-1 text-3xl font-extrabold tracking-tight">Here's how the business is doing</h1>
            <p className="mt-1 text-sm text-slate-400">Every figure is calculated from your actual records.</p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            {demoAvailable && (
              <label className="flex cursor-pointer items-center gap-2 rounded-xl bg-white/10 px-3 py-2 text-sm backdrop-blur transition hover:bg-white/15">
                <input type="checkbox" checked={demo} onChange={(e) => setDemo(e.target.checked)} className="accent-skyb" /> Include demo data
              </label>
            )}
            <Link href={appHref("/orders")} className="btn-sky btn-sm">View orders →</Link>
          </div>
        </div>
      </div>
      {demo && <div className="mb-4"><Alert tone="warn">Showing demonstration data. These figures are not real sales.</Alert></div>}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label={`Revenue${rev ? ` (${rev.currency})` : ""}`} value={rev ? money(rev.revenue, rev.currency) : "—"} hint={rev ? `Gross contribution ${money(rev.gross_contribution, rev.currency)}` : "No paid orders yet"} icon="$" accent="royal" />
        <Stat label="Total orders" value={d.orders.total} hint={`${d.orders.pending} awaiting payment`} icon="#" accent="sky" />
        <Stat label="In progress" value={d.orders.processing} hint={`${d.orders.shipped} shipped · ${d.orders.delivered} delivered`} icon="↻" accent="ink" />
        <Stat label="Customers" value={d.customers} hint={`${d.products} products · ${d.active_suppliers} suppliers`} icon="♥" accent="brown" />
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-3">
        <section className="card p-6 xl:col-span-2">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div><h2 className="font-bold text-ink">Revenue</h2><p className="text-xs text-slate-500">Paid orders, excluding tax{charts ? ` · ${charts.currency}` : ""}</p></div>
            <div className="inline-flex rounded-xl bg-cloud p-1 text-xs font-semibold">
              {[7, 30, 90].map((n) => (
                <button key={n} onClick={() => setDays(n)} className={`rounded-lg px-3 py-1.5 transition ${days === n ? "bg-white text-royal shadow" : "text-slate-500 hover:text-ink"}`}>{n} days</button>
              ))}
            </div>
          </div>
          <div className="mt-4">{charts ? <AreaChart data={charts.series} valueKey="revenue" label="Revenue per day" currency={charts.currency} /> : <div className="skeleton h-56" />}</div>
        </section>
        <section className="card p-6">
          <h2 className="font-bold text-ink">Orders by channel</h2>
          <p className="mb-5 text-xs text-slate-500">Last {days} days</p>
          {charts ? <Donut data={charts.by_channel} labelKey="channel" valueKey="n" title="Orders by channel" /> : <div className="skeleton h-36" />}
        </section>
      </div>

      <div className="mt-6 grid gap-6 xl:grid-cols-3">
        <section className="xl:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-bold text-ink">Recent orders</h2>
            <div className="flex gap-2"><ExportButton kind="orders" /><Link href={appHref("/orders")} className="btn-ghost btn-sm text-royal">All orders →</Link></div>
          </div>
          <DataTable rows={recent.results} href={(r) => appHref(`/orders/${r.id}`)} empty={recent.loading ? "Loading…" : "No orders yet."}
            columns={[
              { key: "reference", label: "Reference" },
              { key: "customer_name", label: "Customer", render: (r) => r.customer_name || "—" },
              { key: "channel", label: "Channel", render: (r) => <span className="capitalize">{r.channel.replace("_", " ")}</span> },
              { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> },
              { key: "total", label: "Total", render: (r) => <span className="font-semibold">{money(r.total, r.currency)}</span>, className: "text-right" },
            ]} />
        </section>
        <div className="space-y-6">
          <section className="card p-6">
            <h2 className="mb-4 font-bold text-ink">Top products</h2>
            {charts ? <BarList data={charts.top_products} label={(p) => p.name} value={(p) => Number(p.revenue)} format={(v) => money(v, charts.currency)} /> : <div className="skeleton h-32" />}
          </section>
          <section className="card p-6">
            <div className="mb-3 flex items-center justify-between"><h2 className="font-bold text-ink">Connections</h2><Link href={appHref("/connect")} className="text-sm font-semibold text-royal">Manage →</Link></div>
            {conns.results.length === 0 && <p className="text-sm text-slate-500">No stores or marketplaces connected yet.</p>}
            <ul className="space-y-3">
              {conns.results.map((c: any) => (
                <li key={c.id} className="flex items-center justify-between">
                  <div><p className="text-sm font-semibold text-ink">{c.platform_label}</p><p className="text-xs text-slate-500">Synced {dateTime(c.last_synced_at)}</p></div>
                  <Badge value={c.status} />
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </>
  );
}
