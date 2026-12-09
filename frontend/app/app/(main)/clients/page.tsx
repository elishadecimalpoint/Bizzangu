"use client";
import { ResourcePage } from "@/components/app/ResourcePage";
import { Badge } from "@/components/app/ui";
import { money } from "@/lib/api";

const STATUS: [string, string][] = [["prospect", "Prospect"], ["active", "Active"], ["paused", "Paused"], ["ended", "Ended"]];

export default function Clients() {
  return (
    <ResourcePage title="Clients" subtitle="Businesses Bizzangu serves, plus Bizzangu's own store." endpoint="/api/clients/" needsClient={false}
      writeRoles={[]} createLabel="Add client" filters={[{ name: "status", label: "Status", options: STATUS }]}
      columns={[
        { key: "code", label: "Code" }, { key: "business_name", label: "Business", render: (r) => <>{r.business_name}{r.is_internal && <span className="badge ml-2 bg-navy text-white">internal</span>}</> },
        { key: "country", label: "Country" }, { key: "contact_person", label: "Contact" },
        { key: "service_package_name", label: "Package" },
        { key: "monthly_fee", label: "Monthly fee", render: (r) => (r.monthly_fee ? money(r.monthly_fee, r.currency) : "—") },
        { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> },
      ]}
      fields={[
        { name: "code", label: "Client code", required: true, placeholder: "CL-0001" }, { name: "business_name", label: "Business name", required: true },
        { name: "contact_person", label: "Contact person" }, { name: "email", label: "Email", type: "email" }, { name: "phone", label: "Phone" },
        { name: "country", label: "Country (ISO code)", placeholder: "US" },
        { name: "service_package", label: "Service package", ref: { endpoint: "/api/clients/", label: () => "" } as any },
        { name: "monthly_fee", label: "Monthly fee", type: "number" }, { name: "currency", label: "Currency", placeholder: "USD" },
        { name: "contract_start", label: "Contract start", type: "date" }, { name: "contract_end", label: "Contract end", type: "date" },
        { name: "status", label: "Status", type: "select", required: true, options: STATUS },
        { name: "notes", label: "Internal notes", type: "textarea" },
      ].filter((f) => f.name !== "service_package") as any} />
  );
}
