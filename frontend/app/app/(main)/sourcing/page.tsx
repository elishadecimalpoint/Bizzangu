"use client";
import { ResourcePage } from "@/components/app/ResourcePage";
import { Badge } from "@/components/app/ui";
import { dateOnly } from "@/lib/api";
import { appHref } from "@/lib/urls";

const STATUS: [string, string][] = [["open", "Open"], ["quoting", "Collecting quotes"], ["negotiating", "Negotiating"], ["approved", "Approved"], ["ordered", "Ordered"], ["cancelled", "Cancelled"]];

export default function Sourcing() {
  return (
    <ResourcePage title="Sourcing requests" subtitle="Find suppliers, compare quotations and approve one." endpoint="/api/sourcing-requests/"
      writeRoles={["supplier_coordinator", "product_researcher", "store_manager", "client_owner"]} createLabel="New request"
      rowHref={(r) => appHref(`/sourcing/${r.id}`)} filters={[{ name: "status", label: "Status", options: STATUS }]}
      columns={[
        { key: "title", label: "Request" }, { key: "target_quantity", label: "Target qty" },
        { key: "target_unit_price", label: "Target price", render: (r) => (r.target_unit_price ? `${r.currency} ${r.target_unit_price}` : "—") },
        { key: "quotations", label: "Quotes", render: (r) => r.quotations.length },
        { key: "needed_by", label: "Needed by", render: (r) => dateOnly(r.needed_by) },
        { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> },
      ]}
      fields={[
        { name: "title", label: "What do you need?", required: true, full: true, placeholder: "500 adjustable drawer organisers" },
        { name: "target_quantity", label: "Target quantity", type: "number", step: "1", required: true },
        { name: "target_unit_price", label: "Target unit price", type: "number" }, { name: "currency", label: "Currency", placeholder: "USD" },
        { name: "destination_country", label: "Destination country (ISO)" }, { name: "needed_by", label: "Needed by", type: "date" },
        { name: "status", label: "Status", type: "select", required: true, options: STATUS },
        { name: "specifications", label: "Specifications", type: "textarea" },
      ]} />
  );
}
