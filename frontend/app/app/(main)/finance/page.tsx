"use client";
import { useEffect, useState } from "react";
import { useApp } from "@/components/app/context";
import { ResourceForm } from "@/components/app/form";
import { Alert, Badge, DataTable, ExportButton, Modal, PageHeader, Stat, useList } from "@/components/app/ui";
import { useToast } from "@/components/toast";
import { api, dateOnly, money } from "@/lib/api";

const today = () => new Date().toISOString().slice(0, 10);
const monthStart = () => today().slice(0, 8) + "01";
const EXP: [string, string][] = [["advertising", "Advertising"], ["software", "Software & apps"], ["platform_fees", "Platform fees"], ["samples", "Samples"],
  ["shipping", "Shipping"], ["staff", "Staff"], ["hosting", "Hosting"], ["refunds", "Refund losses"], ["other", "Other"]];

export default function Finance() {
  const { clientQs, clientId, clients, me } = useApp();
  const [start, setStart] = useState(monthStart());
  const [end, setEnd] = useState(today());
  const [summary, setSummary] = useState<any>(null);
  const [error, setError] = useState("");
  const [modal, setModal] = useState<"expense" | "invoice" | null>(null);
  const expenses = useList(`/api/expenses/?${clientQs}`);
  const invoices = useList(`/api/invoices/?${clientQs}`);
  const canWrite = me && ["admin", "store_manager"].includes(me.role);
  const toast = useToast();

  useEffect(() => {
    api(`/api/finance/summary/?${clientQs}start=${start}&end=${end}`).then(setSummary).catch((e) => setError(e.message));
  }, [clientQs, start, end, expenses.count, invoices.count]);

  async function markPaid(inv: any) {
    const ref = prompt("Payment reference for this invoice:");
    if (!ref) return;
    await api(`/api/invoices/${inv.id}/`, { method: "PATCH", body: { status: "paid", paid_at: today(), payment_reference: ref } }).catch((e) => setError(e.message));
    invoices.reload();
  }

  return (
    <>
      <PageHeader title="Finance" subtitle="Profit and loss from real orders, costs, expenses and invoices. Demo data excluded."
        actions={<>
          <ExportButton kind="invoices" label="Invoices CSV" /><ExportButton kind="expenses" label="Expenses CSV" />
          <input type="date" className="input w-auto" value={start} onChange={(e) => setStart(e.target.value)} />
          <input type="date" className="input w-auto" value={end} onChange={(e) => setEnd(e.target.value)} />
        </>} />
      {error && <div className="mb-4"><Alert>{error}</Alert></div>}
      {summary?.by_currency.length === 0 && <Alert tone="info">No financial activity in this period.</Alert>}
      {summary?.by_currency.map((r: any) => (
        <div key={r.currency} className="mb-6">
          <h2 className="mb-2 text-sm font-semibold text-slate-500">{r.currency}</h2>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
            <Stat label="Sales revenue" value={money(r.revenue, r.currency)} hint="Excluding tax" />
            <Stat label="Cost of goods" value={money(r.cost_of_goods, r.currency)} hint={`Fees ${money(r.fees, r.currency)} · refunds ${money(r.refunds, r.currency)}`} />
            <Stat label="Gross profit" value={money(r.gross_profit, r.currency)} />
            <Stat label="Agency invoices paid" value={money(r.invoice_paid, r.currency)} hint={`${money(r.invoiced, r.currency)} invoiced`} />
            <Stat label="Net after expenses" value={money(r.net_after_expenses, r.currency)} hint={`Expenses ${money(r.expenses, r.currency)}`} />
          </div>
        </div>
      ))}

      <div className="mt-8 grid gap-8 xl:grid-cols-2">
        <section>
          <div className="mb-3 flex items-center justify-between"><h2 className="font-semibold text-ink">Invoices</h2>
            {canWrite && <button className="btn-outline btn-sm" onClick={() => setModal("invoice")}>New invoice</button>}</div>
          <DataTable rows={invoices.results} empty="No invoices." columns={[
            { key: "number", label: "Number" }, { key: "client_name", label: "Client" },
            { key: "due_date", label: "Due", render: (r) => dateOnly(r.due_date) },
            { key: "total", label: "Total", render: (r) => money(r.total, r.currency) },
            { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> },
            { key: "x", label: "", render: (r) => (
              <div className="flex justify-end gap-1">
                <a href={`/api/invoices/${r.id}/pdf/`} target="_blank" rel="noreferrer" className="btn-ghost btn-sm">PDF</a>
                {["sent", "overdue", "paid"].includes(r.status) && <button className="btn-ghost btn-sm" onClick={() => { navigator.clipboard?.writeText(r.public_url); toast({ tone: "ok", text: "Payment link copied — send it to the client" }); }}>Copy pay link</button>}
                {canWrite && r.status === "draft" && <button className="btn-ghost btn-sm" onClick={async () => { await api(`/api/invoices/${r.id}/`, { method: "PATCH", body: { status: "sent" } }); invoices.reload(); }}>Mark sent</button>}
                {canWrite && ["sent", "overdue"].includes(r.status) && <button className="btn-ghost btn-sm" onClick={() => markPaid(r)}>Mark paid</button>}
              </div>) },
          ]} />
        </section>
        <section>
          <div className="mb-3 flex items-center justify-between"><h2 className="font-semibold text-ink">Expenses</h2>
            {canWrite && <button className="btn-outline btn-sm" onClick={() => setModal("expense")}>Add expense</button>}</div>
          <DataTable rows={expenses.results} empty="No expenses recorded." columns={[
            { key: "date", label: "Date", render: (r) => dateOnly(r.date) }, { key: "category", label: "Category" },
            { key: "description", label: "Description" }, { key: "amount", label: "Amount", render: (r) => money(r.amount, r.currency), className: "text-right" },
          ]} />
        </section>
      </div>

      {modal === "expense" && (
        <Modal title="Add expense" onClose={() => setModal(null)}>
          <ResourceForm initial={{ date: today(), currency: "USD", client: clientId ? String(clientId) : "" }}
            onSubmit={(d) => api("/api/expenses/", { method: "POST", body: { ...d, client: d.client ? Number(d.client) : undefined } })}
            onDone={() => { setModal(null); expenses.reload(); }} fields={[
              ...(me?.is_bizzangu_staff ? [{ name: "client", label: "Client", type: "select" as const, required: true, options: clients.map((c) => [String(c.id), c.business_name] as [string, string]) }] : []),
              { name: "date", label: "Date", type: "date", required: true }, { name: "category", label: "Category", type: "select", required: true, options: EXP },
              { name: "description", label: "Description", required: true, full: true }, { name: "amount", label: "Amount", type: "number", required: true },
              { name: "currency", label: "Currency" }, { name: "vendor", label: "Vendor" }, { name: "receipt_reference", label: "Receipt reference" },
            ]} />
        </Modal>
      )}
      {modal === "invoice" && <InvoiceModal onClose={() => setModal(null)} onDone={() => { setModal(null); invoices.reload(); }} />}
    </>
  );
}

function InvoiceModal({ onClose, onDone }: { onClose: () => void; onDone: () => void }) {
  const { clients, clientId } = useApp();
  const [client, setClient] = useState<number | null>(clientId);
  const [lines, setLines] = useState([{ description: "Monthly store management", quantity: "1", unit_price: "" }]);
  const [due, setDue] = useState(new Date(Date.now() + 14 * 864e5).toISOString().slice(0, 10));
  const [currency, setCurrency] = useState("USD");
  const [status, setStatus] = useState("draft");
  const [error, setError] = useState("");
  async function go(e: React.FormEvent) {
    e.preventDefault();
    try {
      await api("/api/invoices/", { method: "POST", body: { client, issue_date: today(), due_date: due, currency, status, lines: lines.filter((l) => l.unit_price) } });
      onDone();
    } catch (err: any) { setError(err.message); }
  }
  return (
    <Modal title="New invoice" onClose={onClose} wide>
      <form onSubmit={go} className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-4">
          <div className="sm:col-span-2"><label className="label">Client *</label>
            <select className="input" required value={client ?? ""} onChange={(e) => setClient(Number(e.target.value) || null)}>
              <option value="">Choose…</option>{clients.filter((c) => !c.is_internal).map((c) => <option key={c.id} value={c.id}>{c.business_name}</option>)}
            </select></div>
          <div><label className="label">Due date</label><input type="date" className="input" value={due} onChange={(e) => setDue(e.target.value)} /></div>
          <div><label className="label">Currency</label><input className="input" value={currency} onChange={(e) => setCurrency(e.target.value.toUpperCase())} /></div>
        </div>
        {lines.map((l, i) => (
          <div key={i} className="grid grid-cols-[1fr_70px_110px] gap-2">
            <input className="input" value={l.description} placeholder="Description" onChange={(e) => setLines(lines.map((x, j) => j === i ? { ...x, description: e.target.value } : x))} />
            <input className="input" type="number" step="0.01" value={l.quantity} onChange={(e) => setLines(lines.map((x, j) => j === i ? { ...x, quantity: e.target.value } : x))} />
            <input className="input" type="number" step="0.01" placeholder="Price" value={l.unit_price} onChange={(e) => setLines(lines.map((x, j) => j === i ? { ...x, unit_price: e.target.value } : x))} />
          </div>
        ))}
        <button type="button" className="btn-outline btn-sm" onClick={() => setLines([...lines, { description: "", quantity: "1", unit_price: "" }])}>+ Line</button>
        <div><label className="label">Status</label>
          <select className="input w-48" value={status} onChange={(e) => setStatus(e.target.value)}><option value="draft">Draft</option><option value="sent">Sent</option></select></div>
        {error && <Alert>{error}</Alert>}
        <div className="flex justify-end"><button className="btn-primary">Create invoice</button></div>
      </form>
    </Modal>
  );
}
