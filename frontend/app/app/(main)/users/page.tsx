"use client";
import { useApp, ROLE_LABELS } from "@/components/app/context";
import { ResourcePage } from "@/components/app/ResourcePage";
import { dateTime } from "@/lib/api";

export default function Users() {
  const { me, clients } = useApp();
  const roles = Object.entries(ROLE_LABELS) as [string, string][];
  const admin = me?.role === "admin";
  return (
    <ResourcePage title="Users" subtitle={admin ? "Bizzangu staff and client accounts." : "People in your business who can sign in."} endpoint="/api/users/"
      needsClient={false} writeRoles={["client_owner"]} createLabel="Add user" searchPlaceholder="Name, username, email…"
      columns={[
        { key: "username", label: "Username" }, { key: "name", label: "Name", render: (r) => `${r.first_name} ${r.last_name}`.trim() || "—" },
        { key: "email", label: "Email" }, { key: "role", label: "Role", render: (r) => ROLE_LABELS[r.role] || r.role },
        { key: "client", label: "Client", render: (r) => clients.find((c) => c.id === r.client)?.business_name || (r.client ? r.client : "Bizzangu staff") },
        { key: "is_active", label: "Active", render: (r) => (r.is_active ? "Yes" : "No") },
        { key: "last_login", label: "Last login", render: (r) => dateTime(r.last_login) },
      ]}
      fields={[
        { name: "username", label: "Username", required: true }, { name: "email", label: "Email", type: "email", required: true },
        { name: "first_name", label: "First name" }, { name: "last_name", label: "Last name" },
        { name: "role", label: "Role", type: "select", required: true, options: admin ? roles : [["client_staff", "Client staff"]] },
        ...(admin ? [{ name: "client", label: "Client (client users only)", type: "select" as const, options: clients.map((c) => [String(c.id), c.business_name] as [string, string]) }] : []),
        { name: "password", label: "Password (min 10 characters)", type: "password", help: "Leave empty when editing to keep the current password." },
        { name: "is_active", label: "Active", type: "checkbox" },
      ]} />
  );
}
