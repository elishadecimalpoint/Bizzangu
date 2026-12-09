"use client";
import { ResourcePage } from "@/components/app/ResourcePage";
import { dateOnly } from "@/lib/api";

export default function Customers() {
  return (
    <ResourcePage exportKind="customers" title="Customers" subtitle="End customers from your store and connected channels." endpoint="/api/customers/"
      writeRoles={["order_officer", "store_manager", "support_agent"]} createLabel="Add customer" searchPlaceholder="Name, email, phone…"
      columns={[
        { key: "name", label: "Name" }, { key: "email", label: "Email" }, { key: "phone", label: "Phone" },
        { key: "country", label: "Country" }, { key: "channel", label: "Channel", render: (r) => r.channel.replace("_", " ") },
        { key: "created_at", label: "Since", render: (r) => dateOnly(r.created_at) },
      ]}
      fields={[
        { name: "name", label: "Name", required: true }, { name: "email", label: "Email", type: "email" },
        { name: "phone", label: "Phone" }, { name: "country", label: "Country (ISO code)" },
        { name: "address", label: "Address (JSON)", type: "json", help: '{"line1": "", "city": "", "postcode": "", "country": ""}' },
      ]} />
  );
}
