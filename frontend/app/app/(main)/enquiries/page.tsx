"use client";
import { ResourcePage } from "@/components/app/ResourcePage";
import { Badge } from "@/components/app/ui";
import { dateTime } from "@/lib/api";

const STATUS: [string, string][] = [["new", "New"], ["contacted", "Contacted"], ["proposal", "Proposal sent"], ["won", "Won"], ["lost", "Lost"], ["spam", "Spam"]];

export default function Enquiries() {
  return (
    <ResourcePage title="Enquiries" subtitle="Leads from the company website contact form." endpoint="/api/enquiries/" needsClient={false}
      writeRoles={["store_manager", "marketing", "support_agent"]} filters={[{ name: "status", label: "Status", options: STATUS }]}
      columns={[
        { key: "created_at", label: "Received", render: (r) => dateTime(r.created_at) },
        { key: "name", label: "From", render: (r) => <><p className="font-medium">{r.name}</p><a href={`mailto:${r.email}`} className="text-xs text-emerald">{r.email}</a></> },
        { key: "company", label: "Company", render: (r) => <>{r.company || "—"}<p className="text-xs text-slate-500">{r.country}</p></> },
        { key: "service_label", label: "Interest" },
        { key: "message", label: "Message", render: (r) => <p className="max-w-md whitespace-pre-line text-xs text-slate-600">{r.message}</p> },
        { key: "status", label: "Status", render: (r) => <Badge value={r.status} /> },
      ]}
      fields={[
        { name: "status", label: "Status", type: "select", required: true, options: STATUS },
        { name: "internal_notes", label: "Internal notes", type: "textarea" },
      ]} />
  );
}
