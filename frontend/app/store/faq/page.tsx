export const metadata = { title: "Store FAQ" };

const faqs = [
  ["How long does delivery take?", "Each product shows an estimated delivery time. Most orders arrive within 7–15 business days, with tracking."],
  ["Where do you ship from?", "Products ship directly from our approved suppliers. Some orders may arrive in more than one parcel."],
  ["Is payment secure?", "Yes. You pay on Paystack's secure page. We never see or store your card details."],
  ["Will I pay import duties?", "Low-value parcels usually don't attract duties, but rules vary by country. Any charges set by your country's customs are your responsibility."],
  ["How do I return something?", "Contact support within 30 days of delivery with your order reference. See our returns policy for details."],
];

export default function StoreFaq() {
  return (
    <div className="container-x max-w-3xl py-12">
      <h1 className="h2">Frequently asked questions</h1>
      <div className="mt-6 space-y-3">
        {faqs.map(([q, a]) => (
          <details key={q} className="card p-5"><summary className="cursor-pointer font-semibold text-navy">{q}</summary><p className="mt-2 text-sm text-slate-600">{a}</p></details>
        ))}
      </div>
    </div>
  );
}
