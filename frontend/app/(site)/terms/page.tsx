import { PageHero } from "@/components/Section";
import { company } from "@/lib/content";

export const metadata = { title: "Terms of Service" };

export default function Terms() {
  return (
    <>
      <PageHero eyebrow="Legal" title="Terms of service" text="Last updated: December 2026" />
      <article className="container-x max-w-3xl py-14 prose-b">
        <p className="rounded-lg bg-amber-50 p-4 text-sm text-amber-900">Template for review: have these terms checked by a qualified
          lawyer, including consumer-law requirements in the countries you sell to (e.g. UK and EU cancellation rights), before launch.</p>
        <h2>1. About us</h2>
        <p>These terms apply to the websites and services of {company.legalName}, a company based in Kenya.</p>
        <h2>2. Store purchases</h2>
        <ul>
          <li>Prices are shown in the store currency and include the shipping charge displayed at checkout.</li>
          <li>Your order is confirmed only after payment is verified. You will receive an order reference by email.</li>
          <li>Delivery estimates are estimates. Products ship from our suppliers, and we will tell you if there is a delay.</li>
          <li>Import duties or taxes in your country, if any, are your responsibility unless stated otherwise.</li>
        </ul>
        <h2>3. Returns and refunds</h2>
        <p>You may request a return within 30 days of delivery for unused items in their original condition. Faulty or incorrect items
          are refunded or replaced at no cost to you. Where the law in your country gives you additional rights, those rights apply.
          Contact support with your order reference to start a return.</p>
        <h2>4. Services for businesses</h2>
        <p>Agency services are provided under a separate proposal or service agreement, which takes priority over these terms where they
          differ. Clients remain the owners of their stores, marketplace accounts and data, and may revoke Bizzangu's access at any time.</p>
        <h2>5. Acceptable use</h2>
        <p>You must not misuse our websites, attempt to access other users' data, or interfere with our systems.</p>
        <h2>6. Liability</h2>
        <p>Nothing in these terms limits liability that cannot be limited by law. Otherwise, our liability for a store order is limited
          to the amount you paid for that order.</p>
        <h2>7. Contact</h2>
        <p>Questions about these terms: <a className="text-emerald" href={`mailto:${company.email}`}>{company.email}</a>.</p>
      </article>
    </>
  );
}
