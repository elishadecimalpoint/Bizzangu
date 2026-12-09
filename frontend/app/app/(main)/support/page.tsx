"use client";
import { ResourcePage } from "@/components/app/ResourcePage";
import { Badge } from "@/components/app/ui";
import { dateTime } from "@/lib/api";
import { appHref } from "@/lib/urls";

const STATUS: [string, string][] = [["open", "Open"], ["pending", "Waiting on customer"], ["resolved", "Resolved"], ["closed", "Closed"]];
const CATS: [string, string][] = [["order", "Order / delivery"], ["return", "Return or refund"], ["product", "Product question"], ["account", "Account / billing"], ["technical", "Technical / integration"], ["other", "Other"]];

export default function Support() {
  return (
    <ResourcePage title="Support" subtitle="Customer and client support requests." endpoint="/api/tickets/" createLabel="New ticket"
      writeRoles={["support_agent", "store_manager", "order_officer", "client_owner", "client_staff"]} rowHref={(r) => appHref(`/support/${r.id}`)}
      filters={[{ name: "status", label: "Status", options: STATUS }, { name: "category", label: "Topic", options: CATS }]}
      columns={[
        { key: "subject", label: "Subject", render: (r) => <>#{r.id} {r.subject}</> },
        { key: "requester", label: "From", render: (r) => r.requester_name || r.requester_email || "—" },
        { key: "category", label: "Topic", render: (r) => r.category },
        { key: "priority", label: "Priority", render: (r) => <Badge value={r.priority} /> },
        { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> },
        { key: "updated_at", label: "Updated", render: (r) => dateTime(r.updated_at) },
      ]}
      fields={[
        { name: "subject", label: "Subject", required: true, full: true },
        { name: "category", label: "Topic", type: "select", required: true, options: CATS },
        { name: "body", label: "Describe the issue", type: "textarea", required: true },
      ]} />
  );
}
