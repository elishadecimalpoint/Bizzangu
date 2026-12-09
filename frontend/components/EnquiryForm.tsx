"use client";
import { useState } from "react";
import { api } from "@/lib/api";
import { services } from "@/lib/content";

const options = [
  ["commerce", "E-commerce & dropshipping management"], ["shopify", "Shopify management"],
  ["woocommerce", "WooCommerce management"], ["marketplace", "Amazon / eBay management"],
  ["research", "Product research"], ["suppliers", "Supplier management & sourcing"], ["orders", "Order management"],
  ["digital", "Website & software development"], ["analytics", "Analytics & reporting"],
  ["automation", "Business process automation"], ["platform", "Bizzangu platform subscription"], ["other", "Something else"],
];
const slugToOption: Record<string, string> = {
  "commerce": "commerce", "shopify-management": "shopify", "woocommerce-management": "woocommerce",
  "marketplace-management": "marketplace", "product-research": "research", "supplier-management": "suppliers",
  "order-management": "orders", "digital-development": "digital", "analytics": "analytics", "automation": "automation",
};

export function EnquiryForm({ initialService, initialPackage }: { initialService?: string; initialPackage?: string }) {
  const [state, setState] = useState<"idle" | "sending" | "done">("idle");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setError("");
    setState("sending");
    const f = new FormData(e.currentTarget);
    const body: any = Object.fromEntries(f.entries());
    body.consent = f.get("consent") === "on";
    body.source_page = typeof window !== "undefined" ? window.location.pathname : "";
    if (initialPackage) body.message = `[Package: ${initialPackage}]\n${body.message}`;
    try {
      const r = await api("/api/public/enquiries/", { method: "POST", body });
      setMessage(r.message);
      setState("done");
    } catch (err: any) {
      setError(err.message || "Something went wrong. Please email us instead.");
      setState("idle");
    }
  }

  if (state === "done") {
    return (
      <div className="card border-emerald bg-emerald-50 p-8 text-center">
        <h3 className="text-xl font-bold text-navy">Enquiry received</h3>
        <p className="mt-2 text-slate-700">{message}</p>
      </div>
    );
  }

  return (
    <form onSubmit={submit} className="card space-y-4 p-6 sm:p-8">
      <div className="grid gap-4 sm:grid-cols-2">
        <div><label className="label" htmlFor="name">Your name *</label><input id="name" name="name" required maxLength={150} className="input" /></div>
        <div><label className="label" htmlFor="email">Work email *</label><input id="email" name="email" type="email" required className="input" /></div>
        <div><label className="label" htmlFor="company">Company</label><input id="company" name="company" maxLength={200} className="input" /></div>
        <div><label className="label" htmlFor="country">Country</label><input id="country" name="country" maxLength={60} className="input" placeholder="e.g. United Kingdom" /></div>
        <div><label className="label" htmlFor="phone">Phone</label><input id="phone" name="phone" maxLength={40} className="input" /></div>
        <div><label className="label" htmlFor="budget">Monthly budget</label>
          <select id="budget" name="budget" className="input" defaultValue="">
            <option value="">Prefer not to say</option><option>Under $500</option><option>$500 – $1,500</option>
            <option>$1,500 – $5,000</option><option>Over $5,000</option>
          </select>
        </div>
      </div>
      <div><label className="label" htmlFor="service_interest">I'm interested in</label>
        <select id="service_interest" name="service_interest" className="input"
          defaultValue={slugToOption[initialService || ""] || (initialPackage ? "commerce" : "other")}>
          {options.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
        </select>
      </div>
      <div><label className="label" htmlFor="message">How can we help? *</label>
        <textarea id="message" name="message" required minLength={10} maxLength={5000} rows={5} className="input"
          placeholder="Tell us about your store, channels and what you'd like to improve." />
      </div>
      {/* Honeypot: hidden from people, filled by bots */}
      <input type="text" name="website" tabIndex={-1} autoComplete="off" className="hidden" aria-hidden="true" />
      <label className="flex items-start gap-2 text-sm text-slate-600">
        <input type="checkbox" name="consent" required className="mt-1" />
        <span>I agree that Bizzangu may contact me about this enquiry, as described in the privacy policy.</span>
      </label>
      {error && <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
      <button className="btn-primary w-full sm:w-auto" disabled={state === "sending"}>
        {state === "sending" ? "Sending…" : "Send enquiry"}
      </button>
    </form>
  );
}
void services;
