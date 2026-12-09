"use client";
import { useEffect, useState } from "react";
import { useApp } from "@/components/app/context";
import { ResourcePage } from "@/components/app/ResourcePage";
import { Alert, Badge, PageHeader, Tabs } from "@/components/app/ui";
import { useToast } from "@/components/toast";
import { api, dateOnly, money } from "@/lib/api";
import { Stars } from "@/components/motion";

export default function StoreSettings() {
  const [tab, setTab] = useState("discounts");
  const { me } = useApp();
  return (
    <>
      <PageHeader title="Store settings" subtitle="Discount codes, shipping, tax and customer reviews for the Bizzangu Store." />
      <Tabs value={tab} onChange={setTab} tabs={[["discounts", "Discount codes"], ["shipping", "Shipping zones"], ["tax", "Tax / VAT"], ["reviews", "Reviews"]]} />
      <div key={tab} className="animate-fade-in">
        {tab === "discounts" && (
          <ResourcePage embedded title="Discount codes" subtitle="Codes customers enter at checkout. Each paid order using a code counts as one use."
            endpoint="/api/discounts/" createLabel="New code" writeRoles={["store_manager", "marketing"]}
            columns={[
              { key: "code", label: "Code", render: (r) => <code className="rounded-lg bg-royal-50 px-2 py-1 font-bold text-royal">{r.code}</code> },
              { key: "kind", label: "Offer", render: (r) => r.kind === "percent" ? `${Number(r.value)}% off` : r.kind === "fixed" ? `${Number(r.value)} off` : "Free shipping" },
              { key: "min_subtotal", label: "Min. spend", render: (r) => Number(r.min_subtotal) ? r.min_subtotal : "—" },
              { key: "uses", label: "Used", render: (r) => `${r.uses}${r.max_uses ? ` / ${r.max_uses}` : ""}` },
              { key: "ends_at", label: "Ends", render: (r) => dateOnly(r.ends_at) },
              { key: "is_active", label: "Status", render: (r) => <Badge value={r.is_active ? "active" : "paused"} label={r.is_active ? "active" : "off"} /> },
            ]}
            fields={[
              { name: "code", label: "Code", required: true, placeholder: "WELCOME10" },
              { name: "kind", label: "Type", type: "select", required: true, options: [["percent", "Percentage off"], ["fixed", "Fixed amount off"], ["free_shipping", "Free shipping"]] },
              { name: "value", label: "Value", type: "number", help: "10 = 10% for percentage codes; an amount for fixed codes; 0 for free shipping" },
              { name: "min_subtotal", label: "Minimum spend", type: "number" },
              { name: "max_uses", label: "Maximum uses", type: "number", step: "1", help: "Leave empty for unlimited" },
              { name: "starts_at", label: "Starts", type: "date" }, { name: "ends_at", label: "Ends", type: "date" },
              { name: "description", label: "Internal note", full: true },
              { name: "once_per_customer", label: "Once per customer", type: "checkbox" }, { name: "is_active", label: "Active", type: "checkbox" },
            ]} />
        )}
        {tab === "shipping" && (
          <>
            <div className="mb-4"><Alert tone="info">Customers are charged the first matching zone for their country. Add a zone with <code>*</code> to cover everywhere else. With no zones, the flat rate from the server settings is used.</Alert></div>
            <ResourcePage embedded title="Shipping zones" endpoint="/api/shipping-zones/" createLabel="New zone" writeRoles={["store_manager", "marketing"]}
              columns={[
                { key: "name", label: "Zone" }, { key: "countries", label: "Countries", render: (r) => r.countries.join(", ") },
                { key: "rate", label: "Rate" }, { key: "free_over", label: "Free over", render: (r) => r.free_over ?? "—" },
                { key: "delivery_estimate", label: "Delivery" },
                { key: "is_active", label: "Status", render: (r) => <Badge value={r.is_active ? "active" : "paused"} /> },
              ]}
              fields={[
                { name: "name", label: "Name", required: true, placeholder: "United Kingdom" },
                { name: "countries", label: "Countries (JSON list)", type: "json", required: true, help: '["GB"]  ·  ["US","CA"]  ·  ["*"] for rest of world' },
                { name: "rate", label: "Shipping rate", type: "number", required: true }, { name: "free_over", label: "Free shipping over", type: "number" },
                { name: "delivery_estimate", label: "Delivery estimate", placeholder: "5–8 business days" },
                { name: "sort_order", label: "Order", type: "number", step: "1" }, { name: "is_active", label: "Active", type: "checkbox" },
              ]} />
          </>
        )}
        {tab === "tax" && (
          <>
            <div className="mb-4"><Alert tone="warn">Only add rates you are legally required to collect (for example UK VAT or EU VAT under IOSS) and take advice from an accountant first. Tax is added at checkout for the delivery country.</Alert></div>
            <ResourcePage embedded title="Tax rates" endpoint="/api/tax-rates/" createLabel="New rate" writeRoles={["store_manager"]}
              columns={[
                { key: "country", label: "Country" }, { key: "name", label: "Name" }, { key: "rate", label: "Rate", render: (r) => `${Number(r.rate)}%` },
                { key: "applies_to_shipping", label: "On shipping", render: (r) => (r.applies_to_shipping ? "Yes" : "No") },
                { key: "registration_number", label: "Registration no." },
                { key: "is_active", label: "Status", render: (r) => <Badge value={r.is_active ? "active" : "paused"} /> },
              ]}
              fields={[
                { name: "country", label: "Country (ISO code)", required: true, placeholder: "GB" }, { name: "name", label: "Name", placeholder: "VAT" },
                { name: "rate", label: "Rate (%)", type: "number", required: true }, { name: "registration_number", label: "Registration number" },
                { name: "applies_to_shipping", label: "Also charge on shipping", type: "checkbox" }, { name: "is_active", label: "Active", type: "checkbox" },
              ]} />
          </>
        )}
        {tab === "reviews" && <ReviewModeration canWrite={!!me && ["admin", "store_manager", "marketing", "support_agent"].includes(me.role)} />}
      </div>
    </>
  );
}

function ReviewModeration({ canWrite }: { canWrite: boolean }) {
  const [status, setStatus] = useState("pending");
  const [rows, setRows] = useState<any[] | null>(null);
  const toast = useToast();
  const load = (s = status) => api(`/api/reviews/?status=${s}`).then((d) => setRows(d.results)).catch(() => setRows([]));
  useEffect(() => { load(status); }, [status]); // eslint-disable-line react-hooks/exhaustive-deps
  async function update(r: any, data: any) {
    try { await api(`/api/reviews/${r.id}/`, { method: "PATCH", body: data }); toast({ tone: "ok", text: "Review updated" }); load(); }
    catch (e: any) { toast({ tone: "error", text: e.message }); }
  }
  return (
    <div>
      <div className="mb-4 flex gap-2">
        {["pending", "approved", "rejected"].map((s) => (
          <button key={s} onClick={() => { setRows(null); setStatus(s); }}
            className={`rounded-full px-4 py-1.5 text-sm font-semibold capitalize transition ${status === s ? "bg-ink text-white" : "bg-white text-slate-600 ring-1 ring-slate-200"}`}>{s}</button>
        ))}
      </div>
      {rows === null ? <div className="skeleton h-40" /> : rows.length === 0 ? <div className="card p-10 text-center text-sm text-slate-500">No {status} reviews.</div> : (
        <div className="space-y-3">
          {rows.map((r) => (
            <div key={r.id} className="card p-5 animate-fade-up">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-3"><Stars value={r.rating} /><strong className="text-ink">{r.title || "(no headline)"}</strong></div>
                <span className="text-xs text-slate-500">{r.product_name} · {dateOnly(r.created_at)}</span>
              </div>
              <p className="mt-2 text-sm text-slate-700">{r.body}</p>
              <p className="mt-2 text-xs text-slate-500">{r.author} · {r.author_email} · verified order</p>
              {canWrite && (
                <div className="mt-4 flex flex-wrap items-center gap-2">
                  {r.status !== "approved" && <button className="btn-primary btn-sm" onClick={() => update(r, { status: "approved" })}>Publish</button>}
                  {r.status !== "rejected" && <button className="btn-outline btn-sm" onClick={() => update(r, { status: "rejected" })}>Reject</button>}
                  <button className="btn-ghost btn-sm" onClick={() => { const reply = prompt("Public reply:", r.reply || ""); if (reply !== null) update(r, { reply }); }}>{r.reply ? "Edit reply" : "Reply"}</button>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
void money;
