import { Blobs } from "./motion";

export function PageHero({ eyebrow, title, text, tone = "cool", children }: { eyebrow?: string; title: string; text?: string; tone?: "cool" | "warm"; children?: React.ReactNode }) {
  return (
    <section className={`relative overflow-hidden ${tone === "warm" ? "bg-espresso" : "bg-ink"}`}>
      <Blobs tone={tone} />
      <div className="grid-bg pointer-events-none absolute inset-0 [mask-image:radial-gradient(ellipse_at_center,black,transparent_75%)]" />
      <div className="container-x relative py-20 sm:py-24">
        {eyebrow && <p className="text-xs font-bold uppercase tracking-[0.2em] text-skyb animate-fade-up">{eyebrow}</p>}
        <h1 className="mt-3 max-w-3xl text-4xl font-extrabold tracking-tight text-white animate-fade-up [animation-delay:80ms] sm:text-5xl">{title}</h1>
        {text && <p className="mt-5 max-w-2xl text-lg leading-8 text-slate-300 animate-fade-up [animation-delay:160ms]">{text}</p>}
        {children && <div className="animate-fade-up [animation-delay:240ms]">{children}</div>}
      </div>
    </section>
  );
}

export function Icon({ name, className = "h-6 w-6" }: { name: string; className?: string }) {
  const paths: Record<string, string> = {
    cart: "M3 4h2l2.4 10.2a2 2 0 002 1.6h7.7a2 2 0 002-1.5L21 8H6.2M10 20a1 1 0 100-2 1 1 0 000 2zm8 0a1 1 0 100-2 1 1 0 000 2z",
    code: "M8 9l-4 3 4 3m8-6l4 3-4 3M14 5l-4 14",
    chart: "M4 20V10m6 10V4m6 16v-7m4 7H2",
    cog: "M12 15a3 3 0 100-6 3 3 0 000 6zm7.4-3a7.4 7.4 0 00-.1-1.2l2-1.6-2-3.4-2.4 1a7.6 7.6 0 00-2-1.2L14.5 2h-4l-.4 2.6a7.6 7.6 0 00-2 1.2l-2.4-1-2 3.4 2 1.6a7.4 7.4 0 000 2.4l-2 1.6 2 3.4 2.4-1a7.6 7.6 0 002 1.2l.4 2.6h4l.4-2.6a7.6 7.6 0 002-1.2l2.4 1 2-3.4-2-1.6c.1-.4.1-.8.1-1.2z",
    shield: "M12 3l8 3v6c0 4.5-3.4 8.4-8 9-4.6-.6-8-4.5-8-9V6l8-3zm-3 9l2 2 4-4",
    lock: "M6 11h12v10H6V11zm2 0V7a4 4 0 118 0v4",
    globe: "M12 21a9 9 0 100-18 9 9 0 000 18zm0 0c2.5-2.4 3.8-5.4 3.8-9S14.5 5.4 12 3m0 18c-2.5-2.4-3.8-5.4-3.8-9S9.5 5.4 12 3M3.5 9h17M3.5 15h17",
    check: "M5 12.5l4.5 4.5L19 7.5",
    truck: "M3 6h11v9H3V6zm11 3h4l3 3v3h-7V9zM7 19a2 2 0 100-4 2 2 0 000 4zm10 0a2 2 0 100-4 2 2 0 000 4z",
    link: "M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1",
  };
  return (
    <svg viewBox="0 0 24 24" className={className} fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={paths[name] || paths.check} />
    </svg>
  );
}
