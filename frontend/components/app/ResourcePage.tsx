"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { useApp } from "./context";
import { Field, ResourceForm } from "./form";
import { Alert, Column, DataTable, Modal, PageHeader, Pager, useList } from "./ui";

/** Generic list + create/edit page for simple tenant-scoped resources. */
export function ResourcePage({ title, subtitle, endpoint, columns, fields, writeRoles, rowHref, searchPlaceholder = "Search…",
  filters = [], needsClient = true, extraQuery = "", createLabel = "Add" }: {
  title: string; subtitle?: string; endpoint: string; columns: Column[]; fields?: Field[]; writeRoles?: string[];
  rowHref?: (r: any) => string; searchPlaceholder?: string; filters?: { name: string; label: string; options: [string, string][] }[];
  needsClient?: boolean; extraQuery?: string; createLabel?: string;
}) {
  const { clientQs, clientId, clients, me } = useApp();
  const [q, setQ] = useState("");
  const [f, setF] = useState<Record<string, string>>({});
  const [editing, setEditing] = useState<any>(null);
  const fq = Object.entries(f).filter(([, v]) => v).map(([k, v]) => `${k}=${encodeURIComponent(v)}&`).join("");
  const list = useList(`${endpoint}?${clientQs}${fq}${extraQuery}search=${encodeURIComponent(q)}`);
  const canWrite = !!fields && !!me && (me.role === "admin" || (writeRoles || []).includes(me.role));

  const staffNeedsClient = needsClient && me?.is_bizzangu_staff;
  const formFields: Field[] = [
    ...(staffNeedsClient ? [{ name: "client", label: "Client", type: "select", required: true,
      options: clients.map((c) => [String(c.id), c.business_name] as [string, string]) } as Field] : []),
    ...(fields || []),
  ];

  async function save(data: any) {
    if (data.client) data.client = Number(data.client);
    return editing?.id
      ? api(`${endpoint}${editing.id}/`, { method: "PATCH", body: data })
      : api(endpoint, { method: "POST", body: data });
  }

  const cols: Column[] = canWrite && !rowHref
    ? [...columns, { key: "_edit", label: "", className: "text-right", render: (r) => <button className="btn-ghost btn-sm" onClick={() => setEditing(r)}>Edit</button> }]
    : columns;

  return (
    <>
      <PageHeader title={title} subtitle={subtitle}
        actions={canWrite && <button className="btn-primary" onClick={() => setEditing({ client: clientId ? String(clientId) : "" })}>{createLabel}</button>} />
      <div className="mb-4 flex flex-wrap gap-2">
        <input className="input max-w-xs" placeholder={searchPlaceholder} value={q} onChange={(e) => setQ(e.target.value)} />
        {filters.map((fl) => (
          <select key={fl.name} className="input max-w-[200px]" value={f[fl.name] || ""} onChange={(e) => setF({ ...f, [fl.name]: e.target.value })}>
            <option value="">{fl.label}: all</option>{fl.options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        ))}
      </div>
      {list.error && <div className="mb-4"><Alert>{list.error}</Alert></div>}
      <DataTable rows={list.results} columns={cols} href={rowHref} empty={list.loading ? "Loading…" : "Nothing here yet."} />
      <Pager list={list} />
      {editing && (
        <Modal title={editing.id ? `Edit ${title.replace(/s$/, "").toLowerCase()}` : `${createLabel} ${title.replace(/s$/, "").toLowerCase()}`} onClose={() => setEditing(null)} wide>
          <ResourceForm fields={editing.id ? formFields.filter((x) => x.name !== "client") : formFields}
            initial={{ ...editing, client: editing.client ? String(editing.client) : "" }}
            onSubmit={save} onDone={() => { setEditing(null); list.reload(); }} />
        </Modal>
      )}
    </>
  );
}
