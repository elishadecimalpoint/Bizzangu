"use client";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useApp } from "@/components/app/context";
import { Alert, Badge, DataTable, Modal, PageHeader, useList } from "@/components/app/ui";
import { api, dateTime } from "@/lib/api";

function Connect() {
  const { me, clientQs, clientId, clients } = useApp();
  const params = useSearchParams();
  const [platforms, setPlatforms] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ tone: "ok" | "error"; text: string } | null>(null);
  const [starting, setStarting] = useState<any>(null);
  const [busy, setBusy] = useState<number | null>(null);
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
          <h2 className="mb-3 font-semibold text-navy">Add a connection</h2>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {platforms.map((p) => (
              <div key={p.platform} className="card flex flex-col p-5">
                <div className="flex items-center justify-between"><h3 className="font-semibold text-navy">{p.label}</h3>
                  <span className="badge bg-mist text-slate-600">{p.role}</span></div>
                <p className="mt-2 flex-1 text-xs text-slate-500">
                  {p.available ? [p.supports.orders && "orders", p.supports.listings && "listings", p.supports.tracking_push && "tracking updates"].filter(Boolean).join(" · ") : p.reason}
                </p>
                <button className="btn-primary btn-sm mt-4" disabled={!p.available} onClick={() => setStarting(p)}>{p.available ? "Connect" : "Not available"}</button>
              </div>
            ))}
          </div>
        </section>
      )}

      <h2 className="mb-3 font-semibold text-navy">Connected accounts</h2>
      <DataTable rows={conns.results} empty="Nothing connected yet."
        columns={[
          { key: "platform_label", label: "Platform", render: (r) => <>{r.platform_label}{r.is_demo && <span className="badge ml-2 bg-amber-100 text-amber-800">demo</span>}</> },
          { key: "display_name", label: "Account", render: (r) => <>{r.display_name}<p className="text-xs text-slate-500">{r.client_code}</p></> },
          { key: "status", label: "Status", render: (r) => <><Badge value={r.status} />{r.last_error && <p className="mt-1 max-w-xs text-xs text-red-600">{r.last_error}</p>}</> },
          { key: "last_synced_at", label: "Last sync", render: (r) => dateTime(r.last_synced_at) },
          { key: "actions", label: "", className: "text-right", render: (r) => canManage && r.status !== "disconnected" ? (
            <div className="flex justify-end gap-1">
              <button className="btn-outline btn-sm" disabled={busy === r.id} onClick={() => sync(r.id, "orders")}>{busy === r.id ? "Syncing…" : "Sync orders"}</button>
              <button className="btn-ghost btn-sm" disabled={busy === r.id} onClick={() => sync(r.id, "listings")}>Listings</button>
              <button className="btn-ghost btn-sm text-red-600" onClick={() => disconnect(r.id)}>Disconnect</button>
            </div>) : null },
        ]} />

      {errors.results.length > 0 && (
        <section className="mt-8">
          <h2 className="mb-3 font-semibold text-navy">Needs attention</h2>
          <DataTable rows={errors.results} columns={[
            { key: "created_at", label: "When", render: (r) => dateTime(r.created_at) },
            { key: "external_ref", label: "Reference" },
            { key: "message", label: "Issue", render: (r) => <span className="text-xs">{r.message}</span> },
            { key: "x", label: "", render: (r) => canManage && <button className="btn-ghost btn-sm" onClick={() => resolve(r.id)}>Mark resolved</button> },
          ]} />
        </section>
      )}

      {starting && <StartModal platform={starting} onClose={() => setStarting(null)} defaultClient={clientId || me?.client || null} clients={clients}
        staff={!!me?.is_bizzangu_staff} onDone={(text) => { setStarting(null); setMsg({ tone: "ok", text }); conns.reload(); }} />}
    </>
  );
}

function StartModal({ platform, onClose, onDone, defaultClient, clients, staff }: any) {
  const [client, setClient] = useState<number | null>(defaultClient);
  const [store, setStore] = useState("");
  const [error, setError] = useState("");
  const needsUrl = platform.platform === "woocommerce" || platform.platform === "shopify";
  async function go(e: React.FormEvent) {
    e.preventDefault(); setError("");
    try {
      const r = await api("/api/connect/start/", { method: "POST", body: { platform: platform.platform, client, store_url: store } });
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
        <p className="text-sm text-slate-600">
          {platform.auth_type === "instant" ? "Creates a test connection with sample orders. Everything it imports is marked as demo data."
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
