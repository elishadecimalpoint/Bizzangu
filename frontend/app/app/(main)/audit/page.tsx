"use client";
import { ResourcePage } from "@/components/app/ResourcePage";
import { dateTime } from "@/lib/api";

export default function Audit() {
  return (
    <ResourcePage title="Audit log" subtitle="Every administrative action. Entries cannot be edited or deleted." endpoint="/api/audit-logs/" needsClient={false}
      columns={[
        { key: "created_at", label: "When", render: (r) => dateTime(r.created_at) },
        { key: "actor_name", label: "Who", render: (r) => r.actor_name || "system" },
        { key: "action", label: "Action", render: (r) => <code className="text-xs">{r.action}</code> },
        { key: "summary", label: "Summary" }, { key: "ip_address", label: "IP" },
      ]} />
  );
}
