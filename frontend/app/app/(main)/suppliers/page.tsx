"use client";
import { ResourcePage } from "@/components/app/ResourcePage";
import { Badge } from "@/components/app/ui";

const SOURCES: [string, string][] = [["aliexpress", "AliExpress"], ["alibaba", "Alibaba.com"], ["direct", "Direct manufacturer"], ["other", "Other"]];
const VERIF: [string, string][] = [["unverified", "Unverified"], ["in_review", "In review"], ["verified", "Verified"], ["rejected", "Rejected"]];

export default function Suppliers() {
  return (
    <ResourcePage exportKind="suppliers" title="Suppliers" subtitle="Supplier directory, verification and contacts." endpoint="/api/suppliers/"
      writeRoles={["supplier_coordinator", "product_researcher", "store_manager"]} createLabel="Add supplier"
      filters={[{ name: "source", label: "Source", options: SOURCES }, { name: "verification_status", label: "Verification", options: VERIF }]}
      columns={[
        { key: "name", label: "Supplier", render: (r) => <>{r.name}{r.is_demo && <span className="badge ml-2 bg-amber-100 text-amber-800">demo</span>}</> },
        { key: "source", label: "Source" }, { key: "country", label: "Country" },
        { key: "typical_dispatch_days", label: "Dispatch (days)" },
        { key: "verification_status", label: "Verification", render: (r) => <Badge value={r.verification_status} /> },
        { key: "is_active", label: "Active", render: (r) => (r.is_active ? "Yes" : "No") },
      ]}
      fields={[
        { name: "name", label: "Name", required: true }, { name: "source", label: "Source", type: "select", required: true, options: SOURCES },
        { name: "store_url", label: "Store URL", type: "url" }, { name: "external_supplier_id", label: "Supplier ID on platform" },
        { name: "country", label: "Country (ISO code)", placeholder: "CN" }, { name: "typical_dispatch_days", label: "Typical dispatch days", type: "number", step: "1" },
        { name: "contact_name", label: "Contact name" }, { name: "contact_email", label: "Contact email", type: "email" },
        { name: "contact_phone", label: "Contact phone" }, { name: "shipping_methods", label: "Shipping methods" },
        { name: "verification_status", label: "Verification", type: "select", required: true, options: VERIF },
        { name: "is_active", label: "Active", type: "checkbox" }, { name: "verification_notes", label: "Verification notes", type: "textarea" },
      ]} />
  );
}
