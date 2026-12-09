import { PageHero } from "@/components/Section";
import { company } from "@/lib/content";

export const metadata = { title: "Privacy Policy" };

export default function Privacy() {
  return (
    <>
      <PageHero eyebrow="Legal" title="Privacy policy" text="Last updated: December 2026" />
      <article className="container-x max-w-3xl py-14 prose-b">
        <p className="rounded-lg bg-amber-50 p-4 text-sm text-amber-900">Template for review: have this policy checked by a qualified lawyer
          for Kenya's Data Protection Act 2019 and for the GDPR/UK GDPR before launch, and register with the Office of the Data
          Protection Commissioner if required.</p>
        <p>{company.legalName} ("Bizzangu", "we") respects your privacy. This policy explains what personal data we collect through our
          website, online store and operations platform, why we collect it, and your rights.</p>
        <h2>Data we collect</h2>
        <ul>
          <li><strong>Enquiries:</strong> name, email, company, country, phone and your message.</li>
          <li><strong>Store orders:</strong> name, email, phone, delivery address and order details. Card payments are processed by
            Paystack on its own secure page; we never see or store your card number.</li>
          <li><strong>Client platform users:</strong> account details and activity logs needed to keep the platform secure.</li>
          <li><strong>Marketplace data:</strong> when a client connects a store or marketplace, we process the order and customer data
            that the client authorises, on the client's behalf and under their instructions.</li>
          <li><strong>Technical data:</strong> IP address and basic logs used for security and fraud prevention.</li>
        </ul>
        <h2>How we use it</h2>
        <ul>
          <li>To reply to enquiries and provide our services (contract or legitimate interest).</li>
          <li>To process, ship and support store orders (contract).</li>
          <li>To keep our systems secure and prevent fraud (legitimate interest).</li>
          <li>To meet legal, tax and accounting obligations (legal obligation).</li>
        </ul>
        <p>We do not sell personal data.</p>
        <h2>Sharing</h2>
        <p>We share data only with providers that help us operate: payment processing (Paystack), suppliers and couriers who fulfil
          your order, email delivery, and hosting. Each receives only what it needs.</p>
        <h2>International transfers</h2>
        <p>We are based in Kenya and serve customers internationally. Where data moves between countries we use appropriate safeguards.</p>
        <h2>Retention</h2>
        <p>Order and accounting records are kept for as long as tax law requires. Enquiries that do not lead to a contract are deleted
          after 24 months. Marketplace buyers' data is deleted when the marketplace notifies us of a deletion request.</p>
        <h2>Your rights</h2>
        <p>You may ask to access, correct or delete your personal data, object to processing, or request a copy. Email{" "}
          <a className="text-emerald" href={`mailto:${company.email}`}>{company.email}</a>. You may also complain to your data protection
          authority.</p>
        <h2>Security</h2>
        <p>We use encrypted connections, encrypt stored marketplace credentials, separate each client's data, and log administrative
          activity.</p>
      </article>
    </>
  );
}
