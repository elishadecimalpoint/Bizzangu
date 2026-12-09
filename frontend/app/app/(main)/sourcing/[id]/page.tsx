"use client";
import Link from "next/link";
import { use, useCallback, useEffect, useState } from "react";
import { ResourceForm } from "@/components/app/form";
import { Alert, Badge, Loading, Modal, PageHeader } from "@/components/app/ui";
import { api, dateOnly, money } from "@/lib/api";
import { appHref } from "@/lib/urls";

export default function SourcingDetail({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const [r, setR] = useState<any>(null);
  const [error, setError] = useState("");
  const [adding, setAdding] = useState(false);
  const load = useCallback(() => api(`/api/sourcing-requests/${id}/`).then(setR).catch((e) => setError(e.message)), [id]);
  useEffect(() => { load(); }, [load]);
  async function select(qid: number) {
    try { setR(await api(`/api/quotations/${qid}/select/`, { method: "POST" })); } catch (e: any) { setError(e.message); }
  }
  if (!r) return error ? <Alert>{error}</Alert> : <Loading />;
  const best = r.quotations.reduce((m: any, q: any) => (q.landed_unit_cost && (!m || Number(q.landed_unit_cost) < Number(m.landed_unit_cost)) ? q : m), null);
  return (
    <>
      <Link href={appHref("/sourcing")} className="text-sm text-slate-500 hover:text-navy">← Sourcing</Link>
      <PageHeader title={r.title} subtitle={`Target ${r.target_quantity} units${r.target_unit_price ? ` at ${money(r.target_unit_price, r.currency)}` : ""}${r.needed_by ? ` · needed by ${dateOnly(r.needed_by)}` : ""}`}
        actions={<><Badge value={r.status} /><button className="btn-primary btn-sm" onClick={() => setAdding(true)}>Add quotation</button></>} />
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}
      {r.specifications && <div className="card mb-6 p-5 text-sm"><h2 className="font-semibold text-navy">Specifications</h2><p className="mt-2 whitespace-pre-line">{r.specifications}</p></div>}
      <div className="card overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-mist text-left text-xs uppercase text-slate-500"><tr>
            <th className="px-4 py-2">Supplier</th><th className="px-4 py-2 text-right">Unit price</th><th className="px-4 py-2 text-right">Shipping (total)</th>
            <th className="px-4 py-2 text-right">Landed / unit</th><th className="px-4 py-2 text-right">MOQ</th><th className="px-4 py-2">Lead time</th><th className="px-4 py-2">Terms</th><th /></tr></thead>
          <tbody className="divide-y divide-slate-100">
            {r.quotations.map((q: any) => (
              <tr key={q.id} className={q.is_selected ? "bg-emerald-50" : ""}>
                <td className="px-4 py-2 font-medium">{q.supplier_name}{q.sample_available && <span className="badge ml-2 bg-sky-100 text-sky-800">sample</span>}</td>
                <td className="px-4 py-2 text-right">{money(q.unit_price, q.currency)}</td>
                <td className="px-4 py-2 text-right">{q.shipping_estimate ? money(q.shipping_estimate, q.currency) : "—"}</td>
                <td className="px-4 py-2 text-right font-semibold">{q.landed_unit_cost ? money(q.landed_unit_cost, q.currency) : "—"}{best?.id === q.id && <span className="badge ml-2 bg-emerald text-white">lowest</span>}</td>
                <td className="px-4 py-2 text-right">{q.minimum_order_qty}</td><td className="px-4 py-2">{q.lead_time_days ? `${q.lead_time_days} days` : "—"}</td>
                <td className="px-4 py-2 text-xs text-slate-600">{q.terms}</td>
                <td className="px-4 py-2 text-right">{q.is_selected ? <span className="font-semibold text-emerald">Approved</span> : <button className="btn-outline btn-sm" onClick={() => select(q.id)}>Approve</button>}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {r.quotations.length === 0 && <p className="p-6 text-center text-sm text-slate-500">No quotations yet.</p>}
      </div>
      {adding && (
        <Modal title="Add quotation" onClose={() => setAdding(false)} wide>
          <ResourceForm initial={{ currency: r.currency, minimum_order_qty: 1 }}
            onSubmit={(d) => api("/api/quotations/", { method: "POST", body: { ...d, request: r.id } })}
            onDone={() => { setAdding(false); load(); }} fields={[
              { name: "supplier", label: "Supplier", required: true, ref: { endpoint: `/api/suppliers/?client=${r.client}`, label: (s) => s.name } },
              { name: "unit_price", label: "Unit price", type: "number", required: true }, { name: "currency", label: "Currency" },
              { name: "minimum_order_qty", label: "MOQ", type: "number", step: "1" }, { name: "shipping_estimate", label: "Shipping for the full quantity", type: "number" },
              { name: "lead_time_days", label: "Lead time (days)", type: "number", step: "1" }, { name: "valid_until", label: "Valid until", type: "date" },
              { name: "terms", label: "Terms", placeholder: "30% deposit, FOB Shenzhen" }, { name: "sample_available", label: "Sample available", type: "checkbox" },
              { name: "notes", label: "Notes", type: "textarea" },
            ]} />
        </Modal>
      )}
    </>
  );
}
