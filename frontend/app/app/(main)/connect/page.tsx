"use client";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useApp } from "@/components/app/context";
import { ResourceForm } from "@/components/app/form";
import { Alert, Badge, DataTable, Modal, PageHeader, useList } from "@/components/app/ui";
import { useToast } from "@/components/toast";
import { api, dateTime } from "@/lib/api";

function Connect() {
  const { me, clientQs, clientId, clients } = useApp();
  const params = useSearchParams();
  const [platforms, setPlatforms] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ tone: "ok" | "error"; text: string } | null>(null);
  const [starting, setStarting] = useState<any>(null);
  const [busy, setBusy] = useState<number | null>(null);
  const [settings, setSettings] = useState<any>(null);
  const [importing, setImporting] = useState<any>(null);
  const conns = useList(`/api/connect/connections/?${clientQs}`);
  const errors = useList(`/api/connect/errors/?${clientQs}resolved=false`);
  const canManage = me && ["admin", "store_manager", "client_owner"].includes(me.role);

  useEffect(() => { api("/api/connect/platforms/").then(setPlatforms).catch(() => setPlatforms([])); }, []);
  useEffect(() => {
    const result = params.get("result");
    if (result === "success") setMsg({ tone: "ok", text: `${params.get("platform")} connected. Run a sync to import orders.` });
    if (result === "error") setMsg({ tone: "error", text: params.get("message") || "The connection was not completed." });
  }, [params]);

  async function sync(id: number, kind: string) {
    setBusy(id); setMsg(null);
    try {
      const r = await api(`/api/connect/connections/${id}/sync/`, { method: "POST", body: { kind } });
      setMsg({ tone: r.status === "failed" ? "error" : "ok", text: r.status === "failed" ? r.message : `Sync ${r.status}: ${r.created_count} new, ${r.updated_count} updated, ${r.error_count} errors.` });
      conns.reload(); errors.reload();
    } catch (e: any) { setMsg({ tone: "error", text: e.message }); }
    setBusy(null);
  }
  async function disconnect(id: number) {
    if (!confirm("Disconnect this account? Stored access tokens are deleted. Imported orders stay.")) return;
    await api(`/api/connect/connections/${id}/disconnect/`, { method: "POST" }).catch((e) => setMsg({ tone: "error", text: e.message }));
    conns.reload();
  }
  async function resolve(id: number) {
    await api(`/api/connect/errors/${id}/`, { method: "PATCH", body: { resolved: true } }).catch(() => null);
    errors.reload();
  }

  return (
    <>
      <PageHeader title="Bizzangu Connect" subtitle="Connect stores and marketplaces with each platform's official authorisation. No passwords are shared." />
      {msg && <div className="mb-4"><Alert tone={msg.tone}>{msg.text}</Alert></div>}

      {canManage && (
        <section className="mb-8">
          <h2 className="mb-3 font-semibold text-ink">Add a connection</h2>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {platforms.map((p) => (
              <div key={p.platform} className="card flex flex-col p-5">
                <div className="flex items-center justify-between"><h3 className="font-semibold text-ink">{p.label}</h3>
                  <span className={`badge ${p.auto_order ? "bg-royal-50 text-royal" : "bg-cloud text-slate-600"}`}>{p.auto_order ? "⚡ auto-ordering" : p.role}</span></div>
                <p className="mt-2 flex-1 text-xs text-slate-500">
                  {p.auto_order ? "Places and pays supplier orders automatically when customers pay, with profit and spend checks. Import products by ID."
                    : p.available ? [p.supports.orders && "orders", p.supports.listings && "listings", p.supports.tracking_push && "tracking updates"].filter(Boolean).join(" · ") : p.reason}
                </p>
                <button className="btn-primary btn-sm mt-4" disabled={!p.available} onClick={() => setStarting(p)}>{p.available ? "Connect" : "Not available"}</button>
              </div>
            ))}
          </div>
        </section>
      )}

      <h2 className="mb-3 font-semibold text-ink">Connected accounts</h2>
      <DataTable rows={conns.results} empty="Nothing connected yet."
        columns={[
          { key: "platform_label", label: "Platform", render: (r) => <>{r.platform_label}{r.is_demo && <span className="badge ml-2 bg-amber-100 text-amber-800">demo</span>}</> },
          { key: "display_name", label: "Account", render: (r) => <>{r.display_name}<p className="text-xs text-slate-500">{r.client_code}</p></> },
          { key: "status", label: "Status", render: (r) => <><Badge value={r.status} />{r.last_error && <p className="mt-1 max-w-xs text-xs text-red-600">{r.last_error}</p>}</> },
          { key: "last_synced_at", label: "Last sync", render: (r) => dateTime(r.last_synced_at) },
          { key: "actions", label: "", className: "text-right", render: (r) => canManage && r.status !== "disconnected" ? (
            <div className="flex justify-end gap-1">
              {r.is_supplier ? (<>
                <span className={`badge self-center ${r.auto_order ? "bg-royal text-white" : "bg-slate-100 text-slate-600"}`}>{r.auto_order ? "⚡ Auto-ordering on" : "Auto-ordering off"}</span>
                <button className="btn-outline btn-sm" onClick={() => setSettings(r)}>Settings</button>
                <button className="btn-ghost btn-sm" onClick={() => setImporting(r)}>Import product</button>
              </>) : (<>
              <button className="btn-outline btn-sm" disabled={busy === r.id} onClick={() => sync(r.id, "orders")}>{busy === r.id ? "Syncing…" : "Sync orders"}</button>
              <button className="btn-ghost btn-sm" disabled={busy === r.id} onClick={() => sync(r.id, "listings")}>Listings</button>
              </>)}
              <button className="btn-ghost btn-sm text-red-600" onClick={() => disconnect(r.id)}>Disconnect</button>
            </div>) : null },
        ]} />

      {errors.results.length > 0 && (
        <section className="mt-8">
          <h2 className="mb-3 font-semibold text-ink">Needs attention</h2>
          <DataTable rows={errors.results} columns={[
            { key: "created_at", label: "When", render: (r) => dateTime(r.created_at) },
            { key: "external_ref", label: "Reference" },
            { key: "message", label: "Issue", render: (r) => <span className="text-xs">{r.message}</span> },
            { key: "x", label: "", render: (r) => canManage && <button className="btn-ghost btn-sm" onClick={() => resolve(r.id)}>Mark resolved</button> },
          ]} />
        </section>
      )}

      {settings && <SupplierSettings conn={settings} onClose={() => setSettings(null)} onSaved={() => { setSettings(null); conns.reload(); }} />}
      {importing && <ImportModal conn={importing} onClose={() => setImporting(null)} />}
      {starting && <StartModal platform={starting} onClose={() => setStarting(null)} defaultClient={clientId || me?.client || null} clients={clients}
        staff={!!me?.is_bizzangu_staff} onDone={(text) => { setStarting(null); setMsg({ tone: "ok", text }); conns.reload(); }} />}
    </>
  );
}

function StartModal({ platform, onClose, onDone, defaultClient, clients, staff }: any) {
  const [client, setClient] = useState<number | null>(defaultClient);
  const [store, setStore] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [sandbox, setSandbox] = useState(false);
  const [error, setError] = useState("");
  const needsUrl = platform.platform === "woocommerce" || platform.platform === "shopify";
  const needsKey = platform.auth_type === "api_key";
  async function go(e: React.FormEvent) {
    e.preventDefault(); setError("");
    try {
      const r = await api("/api/connect/start/", { method: "POST", body: { platform: platform.platform, client, store_url: store, api_key: apiKey, is_sandbox: sandbox } });
      if (r.authorization_url) window.location.href = r.authorization_url;
      else onDone(`${platform.label} connected.`);
    } catch (err: any) { setError(err.message); }
  }
  return (
    <Modal title={`Connect ${platform.label}`} onClose={onClose}>
      <form onSubmit={go} className="space-y-4">
        {staff && (
          <div><label className="label">For client *</label>
            <select className="input" required value={client ?? ""} onChange={(e) => setClient(Number(e.target.value) || null)}>
              <option value="">Choose…</option>{clients.map((c: any) => <option key={c.id} value={c.id}>{c.business_name}</option>)}
            </select></div>
        )}
        {needsUrl && (
          <div><label className="label">Store address *</label>
            <input className="input" required value={store} onChange={(e) => setStore(e.target.value)}
              placeholder={platform.platform === "shopify" ? "your-store.myshopify.com" : "https://shop.example.com"} /></div>
        )}
        {needsKey && (
          <>
            <div><label className="label">API key *</label>
              <input className="input font-mono" required type="password" autoComplete="off" value={apiKey} onChange={(e) => setApiKey(e.target.value)}
                placeholder={platform.platform === "cjdropshipping" ? "CJ… @api@ …" : "Your BigBuy API key"} />
              <p className="mt-1 text-xs text-slate-500">{platform.platform === "cjdropshipping" ? "In CJ: My CJ → Authorization → API → Add API." : "In BigBuy: My account → Synchronise with BigBuy → API key."} Stored encrypted; never shown again.</p></div>
            <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={sandbox} onChange={(e) => setSandbox(e.target.checked)} />Use the supplier's sandbox / test mode</label>
            <Alert tone="info">Automatic ordering starts <strong>switched off</strong>. Turn it on in Settings once you've checked a test order.</Alert>
          </>
        )}
        <p className="text-sm text-slate-600">
          {needsKey ? "" : platform.auth_type === "instant" ? "Creates a test connection with sample orders. Everything it imports is marked as demo data."
            : `You'll be sent to ${platform.label} to sign in and approve access for Bizzangu. You can revoke it there at any time.`}
        </p>
        {error && <Alert>{error}</Alert>}
        <div className="flex justify-end"><button className="btn-primary">Continue</button></div>
      </form>
    </Modal>
  );
}

export default function Page() {
  return <Suspense><Connect /></Suspense>;
}


function SupplierSettings({ conn, onClose, onSaved }: { conn: any; onClose: () => void; onSaved: () => void }) {
  const toast = useToast();
  return (
    <Modal title={`${conn.platform_label} — automatic ordering`} onClose={onClose} wide>
      <div className="mb-4 grid gap-3 sm:grid-cols-2">
        <div className="rounded-2xl bg-cloud p-4 text-sm"><p className="text-slate-500">Spent automatically today</p><p className="text-xl font-bold text-ink">{conn.spent_today}</p></div>
        <div className="rounded-2xl bg-royal-50 p-4 text-sm text-ink">Orders are placed only if the customer has paid, the profit stays above your minimum, and today's limit isn't exceeded. Everything else waits in Purchasing.</div>
      </div>
      <ResourceForm initial={conn} submitLabel="Save settings"
        onSubmit={(d) => api(`/api/connect/connections/${conn.id}/`, { method: "PATCH", body: d })}
        onDone={() => { toast({ tone: "ok", text: "Settings saved" }); onSaved(); }}
        fields={[
          { name: "auto_order", label: "Place and pay supplier orders automatically", type: "checkbox", full: true },
          { name: "daily_spend_limit", label: "Daily spending limit", type: "number", required: true, help: "Automatic orders pause once this much is spent in a day." },
          { name: "ship_from_country", label: "Ship from warehouse (country code)", placeholder: conn.platform === "cjdropshipping" ? "CN, US, DE…" : "ES" },
          { name: "preferred_logistic", label: "Preferred shipping method", help: "Leave empty to use the cheapest available." },
          ...(conn.platform === "bigbuy" ? [{ name: "payment_method", label: "BigBuy payment method", placeholder: "moneybox" } as any] : []),
        ]} />
    </Modal>
  );
}

function ImportModal({ conn, onClose }: { conn: any; onClose: () => void }) {
  const [result, setResult] = useState<any[] | null>(null);
  return (
    <Modal title={`Import from ${conn.platform_label}`} onClose={onClose}>
      {result ? (
        <div className="space-y-3">
          <Alert tone="ok">{result.length} product{result.length === 1 ? "" : "s"} imported with supplier costs and variant IDs.</Alert>
          <ul className="space-y-1 text-sm">{result.map((p) => <li key={p.id}><a className="font-semibold text-royal" href={`/app/products/${p.id}`}>{p.sku}</a> · {p.name} · {p.selling_price}</li>)}</ul>
          <p className="text-xs text-slate-500">Check each product's price, photos and description before selling it.</p>
        </div>
      ) : (
        <ResourceForm submitLabel="Import"
          initial={{ markup: "2.5", publish: false }}
          onSubmit={(d) => api(`/api/connect/connections/${conn.id}/import-product/`, { method: "POST", body: d })}
          onDone={(r) => setResult(r.created)}
          fields={[
            { name: "product_id", label: conn.platform === "cjdropshipping" ? "CJ product ID (pid)" : "BigBuy SKU", required: true, full: true },
            { name: "markup", label: "Price markup", type: "number", help: "Selling price = supplier cost × markup (2.5 means $4 → $9.99)" },
            { name: "publish", label: "Publish in the Bizzangu Store straight away", type: "checkbox" },
          ]} />
      )}
    </Modal>
  );
}
