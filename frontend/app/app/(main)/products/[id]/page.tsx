"use client";
import Link from "next/link";
import { use, useCallback, useEffect, useState } from "react";
import { useApp } from "@/components/app/context";
import { ResourceForm } from "@/components/app/form";
import { Alert, Badge, Loading, Modal, PageHeader } from "@/components/app/ui";
import { api, money } from "@/lib/api";
import { appHref } from "@/lib/urls";

const STATUS: [string, string][] = [["research", "In research"], ["approved", "Approved"], ["active", "Active"], ["paused", "Paused"], ["discontinued", "Discontinued"]];
const CHANNELS: [string, string][] = [["bizzangu_store", "Bizzangu Store"], ["woocommerce", "WooCommerce"], ["shopify", "Shopify"], ["ebay", "eBay"], ["amazon", "Amazon"], ["manual", "Manual"]];

export default function ProductDetail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const { me } = useApp();
  const [p, setP] = useState<any>(null);
  const [error, setError] = useState("");
  const [modal, setModal] = useState<"edit" | "offer" | "listing" | null>(null);
  const [editRow, setEditRow] = useState<any>(null);
  const load = useCallback(() => api(`/api/products/${id}/`).then(setP).catch((e) => setError(e.message)), [id]);
  useEffect(() => { load(); }, [load]);
  const canWrite = me && ["admin", "store_manager", "product_researcher", "client_owner", "supplier_coordinator"].includes(me.role);
  if (!p) return error ? <Alert>{error}</Alert> : <Loading />;
  const close = () => { setModal(null); setEditRow(null); load(); };

  return (
    <>
      <Link href={appHref("/products")} className="text-sm text-slate-500 hover:text-navy">← Products</Link>
      <PageHeader title={p.name} subtitle={p.sku} actions={<>
        <Badge value={p.status} />{canWrite && <button className="btn-outline btn-sm" onClick={() => setModal("edit")}>Edit</button>}</>} />
      {p.is_demo && <div className="mb-4"><Alert tone="warn">Demonstration product. Figures are illustrative.</Alert></div>}
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="card p-5"><p className="label">Selling price</p><p className="text-2xl font-bold text-navy">{p.selling_price ? money(p.selling_price, p.currency) : "—"}</p></div>
        <div className="card p-5"><p className="label">Landed cost (primary supplier)</p><p className="text-2xl font-bold text-navy">{p.landed_cost ? money(p.landed_cost, p.currency) : "—"}</p></div>
        <div className="card p-5"><p className="label">Gross contribution</p><p className="text-2xl font-bold text-emerald">{p.gross_contribution ? money(p.gross_contribution, p.currency) : "—"}</p>
          <p className="text-xs text-slate-500">Before channel fees, advertising and refunds</p></div>
      </div>

      <section className="card mt-6 p-5">
        <div className="flex items-center justify-between"><h2 className="font-semibold text-navy">Where it's sourced</h2>
          {canWrite && <button className="btn-outline btn-sm" onClick={() => setModal("offer")}>Add supplier offer</button>}</div>
        <table className="mt-3 w-full text-sm">
          <thead className="text-left text-xs uppercase text-slate-500"><tr><th className="py-2">Supplier</th><th>Reference</th><th className="text-right">Cost</th>
            <th className="text-right">Shipping</th><th className="text-right">Landed</th><th className="text-right">MOQ</th><th /></tr></thead>
          <tbody className="divide-y divide-slate-100">
            {p.supplier_offers.map((o: any) => (
              <tr key={o.id}><td className="py-2">{o.supplier_name}{o.is_primary && <span className="badge ml-2 bg-emerald-50 text-emerald">primary</span>}</td>
                <td>{o.supplier_product_url ? <a href={o.supplier_product_url} target="_blank" rel="noreferrer" className="text-emerald">{o.supplier_product_ref || "link"}</a> : o.supplier_product_ref}</td>
                <td className="text-right">{money(o.purchase_cost, o.currency)}</td><td className="text-right">{money(o.shipping_cost, o.currency)}</td>
                <td className="text-right font-medium">{money(o.landed_cost, o.currency)}</td><td className="text-right">{o.minimum_order_qty}</td>
                <td className="text-right">{canWrite && <button className="btn-ghost btn-sm" onClick={() => { setEditRow(o); setModal("offer"); }}>Edit</button>}</td></tr>
            ))}
          </tbody>
        </table>
        {p.supplier_offers.length === 0 && <p className="mt-2 text-sm text-slate-500">No supplier offers yet.</p>}
      </section>

      <section className="card mt-6 p-5">
        <div className="flex items-center justify-between"><h2 className="font-semibold text-navy">Where it's sold</h2>
          {canWrite && <button className="btn-outline btn-sm" onClick={() => setModal("listing")}>Add listing</button>}</div>
        <table className="mt-3 w-full text-sm">
          <thead className="text-left text-xs uppercase text-slate-500"><tr><th className="py-2">Channel</th><th>External ID</th><th className="text-right">Price</th><th className="text-right">Qty</th><th>Status</th><th /></tr></thead>
          <tbody className="divide-y divide-slate-100">
            {p.listings.map((l: any) => (
              <tr key={l.id}><td className="py-2">{l.channel.replace("_", " ")}</td><td>{l.external_id || "—"}</td><td className="text-right">{money(l.price, l.currency)}</td>
                <td className="text-right">{l.quantity}</td><td><Badge value={l.status} />{l.sync_error && <p className="text-xs text-red-600">{l.sync_error}</p>}</td>
                <td className="text-right">{canWrite && <button className="btn-ghost btn-sm" onClick={() => { setEditRow(l); setModal("listing"); }}>Edit</button>}</td></tr>
            ))}
          </tbody>
        </table>
        {p.listings.length === 0 && <p className="mt-2 text-sm text-slate-500">Not listed anywhere yet. Add a "Bizzangu Store" listing with status Active to sell it in the store.</p>}
      </section>

      {p.description && <section className="card mt-6 p-5"><h2 className="font-semibold text-navy">Description</h2><p className="mt-2 whitespace-pre-line text-sm text-slate-700">{p.description}</p></section>}

      {modal === "edit" && (
        <Modal title="Edit product" onClose={() => setModal(null)} wide>
          <ResourceForm initial={p} onSubmit={(d) => api(`/api/products/${p.id}/`, { method: "PATCH", body: d })} onDone={close} fields={[
            { name: "name", label: "Name", required: true }, { name: "status", label: "Status", type: "select", required: true, options: STATUS },
            { name: "selling_price", label: "Selling price", type: "number" }, { name: "currency", label: "Currency" },
            { name: "delivery_estimate", label: "Delivery estimate" },
            { name: "category", label: "Category", ref: { endpoint: `/api/categories/?client=${p.client}`, label: (c) => c.name } },
            { name: "description", label: "Description", type: "textarea" },
            { name: "image_urls", label: "Image URLs (JSON list)", type: "json", help: 'e.g. ["https://…/1.jpg"]. Use images you have the right to use.' },
            { name: "specifications", label: "Specifications (JSON)", type: "json", help: '{"Material": "Bamboo", "Size": "30 × 20 cm"}' },
          ]} />
        </Modal>
      )}
      {modal === "offer" && (
        <Modal title={editRow ? "Edit supplier offer" : "Add supplier offer"} onClose={close} wide>
          <ResourceForm initial={editRow || { currency: p.currency, minimum_order_qty: 1 }}
            onSubmit={(d) => editRow ? api(`/api/supplier-offers/${editRow.id}/`, { method: "PATCH", body: d }) : api("/api/supplier-offers/", { method: "POST", body: { ...d, product: p.id } })}
            onDone={close} fields={[
              { name: "supplier", label: "Supplier", required: true, ref: { endpoint: `/api/suppliers/?client=${p.client}`, label: (s) => s.name } },
              { name: "supplier_product_ref", label: "Supplier product ref" }, { name: "supplier_product_url", label: "Supplier product URL", type: "url" },
              { name: "purchase_cost", label: "Purchase cost", type: "number", required: true }, { name: "shipping_cost", label: "Shipping cost per unit", type: "number" },
              { name: "currency", label: "Currency" }, { name: "minimum_order_qty", label: "Minimum order qty", type: "number", step: "1" },
              { name: "dispatch_days", label: "Dispatch days", type: "number", step: "1" }, { name: "shipping_method", label: "Shipping method" },
              { name: "is_primary", label: "Primary supplier (used for costs)", type: "checkbox" },
            ]} />
        </Modal>
      )}
      {modal === "listing" && (
        <Modal title={editRow ? "Edit listing" : "Add listing"} onClose={close} wide>
          <ResourceForm initial={editRow || { channel: "bizzangu_store", price: p.selling_price, currency: p.currency, status: "active", quantity: 0 }}
            onSubmit={(d) => editRow ? api(`/api/listings/${editRow.id}/`, { method: "PATCH", body: d }) : api("/api/listings/", { method: "POST", body: { ...d, product: p.id } })}
            onDone={close} fields={[
              { name: "channel", label: "Channel", type: "select", required: true, options: CHANNELS },
              { name: "external_id", label: "External ID (SKU / item ID on that channel)" }, { name: "title", label: "Channel title (optional)" },
              { name: "price", label: "Price", type: "number", required: true }, { name: "currency", label: "Currency" },
              { name: "quantity", label: "Quantity", type: "number", step: "1" },
              { name: "status", label: "Status", type: "select", required: true, options: [["draft", "Draft"], ["active", "Active"], ["paused", "Paused"], ["ended", "Ended"]] },
            ]} />
        </Modal>
      )}
    </>
  );
}
