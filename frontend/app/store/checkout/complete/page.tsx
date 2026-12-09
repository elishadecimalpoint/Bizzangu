"use client";
import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Confetti } from "@/components/motion";
import { api, money } from "@/lib/api";
import { cart } from "@/lib/cart";
import { storeHref } from "@/lib/urls";

function Complete() {
  const params = useSearchParams();
  const reference = params.get("reference") || params.get("trxref") || "";
  const [order, setOrder] = useState<any>(null);
  const [error, setError] = useState("");
  const [tries, setTries] = useState(0);

  useEffect(() => {
    if (!reference) { setError("Missing payment reference."); return; }
    api(`/api/store/checkout/verify/?reference=${encodeURIComponent(reference)}`)
      .then((o) => {
        setOrder(o);
        if (o.status === "paid" || o.simulated) cart.clear();
        else if (tries < 5) setTimeout(() => setTries((t) => t + 1), 3000);
      })
      .catch((e) => (tries < 3 ? setTimeout(() => setTries((t) => t + 1), 3000) : setError(e.message)));
  }, [reference, tries]);

  if (error) return <Box title="We couldn't confirm your payment" tone="warn"><p>{error}</p><p className="mt-2">If money left your account, contact support with reference <strong>{reference}</strong>.</p></Box>;
  if (!order) return <Box title="Confirming your payment…"><p>This takes a few seconds.</p></Box>;
  const paid = order.status === "paid";
  return (
    <>
    {(paid || order.simulated) && <Confetti />}
    <Box title={paid ? "Thank you, your order is confirmed" : order.simulated ? "Test order placed (no payment taken)" : "Payment not completed yet"}
      tone={paid ? "ok" : "warn"}>
      <p>Order reference: <strong>{order.reference}</strong></p>
      {paid && <p className="mt-1">We've emailed your confirmation. We'll email again when it ships.</p>}
      {!paid && !order.simulated && <p className="mt-1">If you closed the payment page, you can return to your cart and try again.</p>}
      <ul className="mt-5 space-y-1 text-left text-sm">
        {order.items.map((i: any) => <li key={i.title} className="flex justify-between"><span>{i.quantity} × {i.title}</span><span>{money(i.line_total, order.currency)}</span></li>)}
        <li className="flex justify-between border-t pt-1 font-semibold"><span>Total</span><span>{money(order.total, order.currency)}</span></li>
      </ul>
      <div className="mt-6 flex justify-center gap-3">
        <Link href={storeHref(`/track?reference=${order.reference}`)} className="btn-brown">Track order</Link>
        <Link href={storeHref("/shop")} className="btn-outline">Keep shopping</Link>
      </div>
    </Box>
    </>
  );
}

function Box({ title, tone, children }: { title: string; tone?: "ok" | "warn"; children: React.ReactNode }) {
  return (
    <div className="container-x max-w-xl py-20 text-center">
      <div className={`card p-10 shadow-xl animate-pop ${tone === "ok" ? "border-cocoa" : tone === "warn" ? "border-amber-300" : ""}`}>
        {tone === "ok" && <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-cocoa to-espresso text-3xl text-white shadow-lg">✓</div>}
        <h1 className="text-2xl font-extrabold text-espresso">{title}</h1>
        <div className="mt-4 text-slate-700">{children}</div>
      </div>
    </div>
  );
}

export default function Page() {
  return <Suspense fallback={<div className="container-x py-16" />}><Complete /></Suspense>;
}
