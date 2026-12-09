"use client";
import { useState } from "react";
import { ResourcePage } from "@/components/app/ResourcePage";
import { Badge, PageHeader, Tabs } from "@/components/app/ui";
import { dateOnly } from "@/lib/api";
import { siteUrl } from "@/lib/urls";

export default function Content() {
  const [tab, setTab] = useState("blog");
  return (
    <>
      <PageHeader title="Website content" subtitle="Blog articles and client testimonials shown on the company website." />
      <Tabs value={tab} onChange={setTab} tabs={[["blog", "Blog articles"], ["testimonials", "Testimonials"]]} />
      <div key={tab} className="animate-fade-in">
        {tab === "blog" ? (
          <ResourcePage embedded needsClient={false} title="Articles" endpoint="/api/blog-posts/" createLabel="New article" writeRoles={["marketing", "store_manager"]}
            subtitle="Write in plain text. Leave a blank line between paragraphs; start a line with ## for a heading."
            columns={[
              { key: "title", label: "Title", render: (r) => <><p className="font-semibold text-ink">{r.title}</p><p className="text-xs text-slate-500">/{r.slug}</p></> },
              { key: "status", label: "Status", render: (r) => <Badge value={r.status === "published" ? "active" : "draft"} label={r.status} /> },
              { key: "published_at", label: "Published", render: (r) => dateOnly(r.published_at) },
              { key: "view", label: "", render: (r) => r.status === "published" && <a href={siteUrl(`/blog/${r.slug}`)} target="_blank" rel="noreferrer" className="text-sm font-semibold text-royal">View ↗</a> },
            ]}
            fields={[
              { name: "title", label: "Title", required: true, full: true }, { name: "excerpt", label: "Summary (shown on cards)", full: true },
              { name: "status", label: "Status", type: "select", required: true, options: [["draft", "Draft"], ["published", "Published"]] },
              { name: "body", label: "Article", type: "textarea", required: true },
            ]} />
        ) : (
          <ResourcePage embedded needsClient={false} title="Testimonials" endpoint="/api/testimonials/" createLabel="New testimonial" writeRoles={["marketing", "store_manager"]}
            subtitle="Only publish real quotes from clients who have given permission."
            columns={[
              { key: "quote", label: "Quote", render: (r) => <p className="max-w-lg text-sm italic text-slate-700">“{r.quote}”</p> },
              { key: "name", label: "Client", render: (r) => <><p className="font-semibold">{r.name}</p><p className="text-xs text-slate-500">{r.role}</p></> },
              { key: "is_published", label: "Status", render: (r) => <Badge value={r.is_published ? "active" : "draft"} label={r.is_published ? "published" : "hidden"} /> },
            ]}
            fields={[
              { name: "quote", label: "Quote", type: "textarea", required: true }, { name: "name", label: "Name", required: true },
              { name: "role", label: "Role & company" }, { name: "sort_order", label: "Order", type: "number", step: "1" },
              { name: "is_published", label: "Show on website", type: "checkbox" },
            ]} />
        )}
      </div>
    </>
  );
}
