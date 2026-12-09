"use client";
import { ResourcePage } from "@/components/app/ResourcePage";
import { Badge } from "@/components/app/ui";
import { money } from "@/lib/api";
import { appHref } from "@/lib/urls";

const PRODUCT_STATUS: [string, string][] = [["research", "In research"], ["approved", "Approved"], ["active", "Active"], ["paused", "Paused"], ["discontinued", "Discontinued"]];

export default function Products() {
  return (
    <ResourcePage exportKind="products" title="Products" subtitle="Central catalogue: where each product is sourced and where it is sold." endpoint="/api/products/"
      writeRoles={["store_manager", "product_researcher", "client_owner"]} createLabel="Add product" rowHref={(r) => appHref(`/products/${r.id}`)}
      searchPlaceholder="SKU, name…" filters={[{ name: "status", label: "Status", options: PRODUCT_STATUS }]}
      columns={[
        { key: "sku", label: "SKU", render: (r) => <>{r.sku}{r.is_demo && <span className="badge ml-2 bg-amber-100 text-amber-800">demo</span>}</> },
        { key: "name", label: "Name" },
        { key: "selling_price", label: "Price", render: (r) => (r.selling_price ? money(r.selling_price, r.currency) : "—") },
        { key: "landed_cost", label: "Landed cost", render: (r) => (r.landed_cost ? money(r.landed_cost, r.currency) : "—") },
        { key: "gross_contribution", label: "Contribution", render: (r) => (r.gross_contribution ? money(r.gross_contribution, r.currency) : "—") },
        { key: "listings", label: "Channels", render: (r) => r.listings.map((l: any) => l.channel.replace("_", " ")).join(", ") || "—" },
        { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> },
      ]}
      fields={[
        { name: "sku", label: "SKU", required: true, placeholder: "BIZ-0001" }, { name: "name", label: "Name", required: true },
        { name: "selling_price", label: "Selling price", type: "number" }, { name: "currency", label: "Currency", placeholder: "USD" },
        { name: "status", label: "Status", type: "select", required: true, options: PRODUCT_STATUS },
        { name: "delivery_estimate", label: "Delivery estimate", placeholder: "7–15 business days" },
        { name: "description", label: "Description", type: "textarea" },
      ]} />
  );
}
