"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Alert } from "./ui";

export type Field = {
  name: string; label: string; type?: "text" | "email" | "number" | "textarea" | "select" | "checkbox" | "date" | "url" | "password" | "json";
  required?: boolean; options?: [string, string][]; ref?: { endpoint: string; label: (r: any) => string };
  help?: string; placeholder?: string; full?: boolean; step?: string;
};

function RefSelect({ field, value, onChange }: { field: Field; value: any; onChange: (v: any) => void }) {
  const [opts, setOpts] = useState<any[]>([]);
  useEffect(() => {
    const sep = field.ref!.endpoint.includes("?") ? "&" : "?";
    api<any>(`${field.ref!.endpoint}${sep}page_size=200`).then((d) => setOpts(d.results || d)).catch(() => setOpts([]));
  }, [field.ref]);
  return (
    <select id={field.name} className="input" value={value ?? ""} required={field.required}
      onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value))}>
      <option value="">{field.required ? "Choose…" : "— None —"}</option>
      {opts.map((o) => <option key={o.id} value={o.id}>{field.ref!.label(o)}</option>)}
    </select>
  );
}

export function ResourceForm({ fields, initial = {}, submitLabel = "Save", onSubmit, onDone }: {
  fields: Field[]; initial?: any; submitLabel?: string; onSubmit: (data: any) => Promise<any>; onDone?: (r: any) => void;
}) {
  const [values, setValues] = useState<any>(() => {
    const v: any = { ...initial };
    fields.forEach((f) => {
      if (v[f.name] === undefined) v[f.name] = f.type === "checkbox" ? false : "";
      if (f.type === "select" && f.required && !v[f.name] && f.options?.length) v[f.name] = f.options[0][0];
      if (f.type === "json" && typeof v[f.name] !== "string") v[f.name] = JSON.stringify(v[f.name] ?? {}, null, 2);
    });
    return v;
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const set = (k: string, val: any) => setValues((s: any) => ({ ...s, [k]: val }));

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError("");
    const out: any = {};
    try {
      for (const f of fields) {
        let v = values[f.name];
        if (f.type === "json") v = v ? JSON.parse(v) : {};
        if ((f.type === "number" || f.type === "date" || f.type === "select") && v === "") v = null;
        if (f.type === "number" && v !== null) v = String(v);
        if (v === null && !f.required && f.type !== "select" && !f.ref) continue;
        // Leave untouched empty optional fields out so the server applies its defaults.
        if (v === "" && !f.required && (initial[f.name] ?? "") === "") continue;
        out[f.name] = v;
      }
    } catch {
      setError("One of the JSON fields isn't valid JSON."); setBusy(false); return;
    }
    try {
      const r = await onSubmit(out);
      onDone?.(r);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4">
      <div className="grid gap-4 sm:grid-cols-2">
        {fields.map((f) => (
          <div key={f.name} className={f.full || f.type === "textarea" || f.type === "json" ? "sm:col-span-2" : ""}>
            {f.type === "checkbox" ? (
              <label className="flex items-center gap-2 text-sm text-slate-700">
                <input type="checkbox" checked={!!values[f.name]} onChange={(e) => set(f.name, e.target.checked)} />{f.label}
              </label>
            ) : (
              <>
                <label className="label" htmlFor={f.name}>{f.label}{f.required && " *"}</label>
                {f.ref ? <RefSelect field={f} value={values[f.name]} onChange={(v) => set(f.name, v)} />
                  : f.type === "select" ? (
                    <select id={f.name} className="input" value={values[f.name] ?? ""} required={f.required} onChange={(e) => set(f.name, e.target.value)}>
                      {!f.required && <option value="">—</option>}
                      {f.options!.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
                    </select>
                  ) : f.type === "textarea" || f.type === "json" ? (
                    <textarea id={f.name} className={`input ${f.type === "json" ? "font-mono text-xs" : ""}`} rows={f.type === "json" ? 5 : 3}
                      value={values[f.name] ?? ""} required={f.required} placeholder={f.placeholder} onChange={(e) => set(f.name, e.target.value)} />
                  ) : (
                    <input id={f.name} className="input" type={f.type || "text"} step={f.step || (f.type === "number" ? "0.01" : undefined)}
                      value={values[f.name] ?? ""} required={f.required} placeholder={f.placeholder} onChange={(e) => set(f.name, e.target.value)} />
                  )}
              </>
            )}
            {f.help && <p className="mt-1 text-xs text-slate-500">{f.help}</p>}
          </div>
        ))}
      </div>
      {error && <Alert>{error}</Alert>}
      <div className="flex justify-end"><button className="btn-primary" disabled={busy}>{busy ? "Saving…" : submitLabel}</button></div>
    </form>
  );
}
