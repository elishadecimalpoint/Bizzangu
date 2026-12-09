"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useApp } from "@/components/app/context";
import { Alert, Badge, DataTable, Loading, PageHeader, Stat, useList } from "@/components/app/ui";
import { api, dateTime, money } from "@/lib/api";
import { appHref } from "@/lib/urls";

export default function Dashboard() {
  const { me, clientQs } = useApp();
  const [demo, setDemo] = useState(false);
  const [d, setD] = useState<any>(null);
  const [error, setError] = useState("");
  const recent = useList(`/api/orders/?${clientQs}ordering=-placed_at&page_size=8${demo ? "" : "&is_demo=false"}`, [demo]);
  const conns = useList(`/api/connect/connections/?${clientQs}page_size=20`);

  useEffect(() => {
    api(`/api/dashboard/?${clientQs}${demo ? "include_demo=1" : ""}`).then(setD).catch((e) => setError(e.message));
  }, [clientQs, demo]);

  if (error) return <Alert>{error}</Alert>;
  if (!d) return <Loading />;
  const demoAvailable = Object.values(d.demo_records_available as Record<string, number>).some((n) => n > 0);
  return (
    <>
      <PageHeader title={`Welcome${me?.first_name ? `, ${me.first_name}` : ""}`} subtitle="Business overview, calculated from your actual records."
        actions={demoAvailable ? (
          <label className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-sm">
            <input type="checkbox" checked={demo} onChange={(e) => setDemo(e.target.checked)} /> Include demo data
          </label>
        ) : null} />
      {demo && <div className="mb-4"><Alert tone="warn">Showing demonstration data. These figures are not real sales.</Alert></div>}

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {d.revenue_by_currency.length ? d.revenue_by_currency.map((r: any) => (
          <Stat key={r.currency} label={`Revenue (${r.currency})`} value={money(r.revenue, r.currency)}
            hint={`Gross contribution ${money(r.gross_contribution, r.currency)}`} />
        )) : <Stat label="Revenue" value="—" hint="No paid orders yet" />}
        <Stat label="Total orders" value={d.orders.total} hint={`${d.orders.pending} awaiting payment`} />
        <Stat label="In progress" value={d.orders.processing} hint={`${d.orders.shipped} shipped · ${d.orders.delivered} delivered`} />
        <Stat label="Refunds" value={d.orders.refund_pending + d.orders.refunded} hint={`${d.orders.refund_pending} pending`} />
      </div>
      <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Stat label="Customers" value={d.customers} />
        <Stat label="Active suppliers" value={d.active_suppliers} />
        <Stat label="Products" value={d.products} />
        {d.client_contracts ? <Stat label="Client contracts" value={d.client_contracts.active} hint={`${d.client_contracts.total} clients in total`} />
          : <Stat label="Connections" value={conns.count} />}
      </div>

      <div className="mt-8 grid gap-6 xl:grid-cols-3">
        <section className="xl:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-semibold text-navy">Recent orders</h2>
            <Link href={appHref("/orders")} className="text-sm font-semibold text-emerald">All orders →</Link>
          </div>
          <DataTable rows={recent.results} href={(r) => appHref(`/orders/${r.id}`)} empty="No orders yet."
            columns={[
              { key: "reference", label: "Reference" },
              { key: "customer_name", label: "Customer", render: (r) => r.customer_name || "—" },
              { key: "channel", label: "Channel", render: (r) => r.channel.replace("_", " ") },
              { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> },
              { key: "total", label: "Total", render: (r) => money(r.total, r.currency), className: "text-right" },
            ]} />
        </section>
        <section>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-semibold text-navy">Connections</h2>
            <Link href={appHref("/connect")} className="text-sm font-semibold text-emerald">Manage →</Link>
          </div>
          <div className="card divide-y divide-slate-100">
            {conns.results.length === 0 && <p className="p-5 text-sm text-slate-500">No stores or marketplaces connected yet.</p>}
            {conns.results.map((c: any) => (
              <div key={c.id} className="flex items-center justify-between p-4">
                <div><p className="text-sm font-medium text-navy">{c.platform_label}</p><p className="text-xs text-slate-500">{c.display_name} · synced {dateTime(c.last_synced_at)}</p></div>
                <Badge value={c.status} />
              </div>
            ))}
          </div>
        </section>
      </div>
    </>
  );
}
