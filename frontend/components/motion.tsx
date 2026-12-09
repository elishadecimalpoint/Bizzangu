"use client";
import { useEffect, useRef, useState } from "react";

/** Fades children up as they scroll into view. */
export function Reveal({ children, delay = 0, className = "", as: Tag = "div" }: { children: React.ReactNode; delay?: number; className?: string; as?: any }) {
  const ref = useRef<HTMLElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (typeof IntersectionObserver === "undefined") { el.classList.add("in"); return; }
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { el.classList.add("in"); io.disconnect(); } }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return <Tag ref={ref} className={`reveal ${className}`} style={{ transitionDelay: `${delay}ms` }}>{children}</Tag>;
}

/** Counts up to a number when visible. */
export function CountUp({ to, prefix = "", suffix = "", duration = 1400, decimals = 0 }: { to: number; prefix?: string; suffix?: string; duration?: number; decimals?: number }) {
  const [v, setV] = useState(0);
  const ref = useRef<HTMLSpanElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    let raf = 0;
    const run = () => {
      const start = performance.now();
      const tick = (t: number) => {
        const p = Math.min(1, (t - start) / duration);
        setV(to * (1 - Math.pow(1 - p, 3)));
        if (p < 1) raf = requestAnimationFrame(tick);
      };
      raf = requestAnimationFrame(tick);
    };
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { run(); io.disconnect(); } });
    io.observe(el);
    return () => { io.disconnect(); cancelAnimationFrame(raf); };
  }, [to, duration]);
  return <span ref={ref}>{prefix}{v.toLocaleString("en-US", { minimumFractionDigits: decimals, maximumFractionDigits: decimals })}{suffix}</span>;
}

/** Soft animated colour blobs for hero backgrounds. */
export function Blobs({ tone = "cool" }: { tone?: "cool" | "warm" }) {
  const c = tone === "warm" ? ["#B07A45", "#38BDF8", "#8B5A2B"] : ["#2346D8", "#38BDF8", "#2563EB"];
  return (
    <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden="true">
      <div className="absolute -left-24 -top-24 h-96 w-96 rounded-full opacity-40 blur-3xl animate-float" style={{ background: c[0] }} />
      <div className="absolute right-[-6rem] top-10 h-[28rem] w-[28rem] rounded-full opacity-30 blur-3xl animate-float-slow" style={{ background: c[1] }} />
      <div className="absolute bottom-[-8rem] left-1/3 h-96 w-96 rounded-full opacity-25 blur-3xl animate-float" style={{ background: c[2], animationDelay: "-4s" }} />
    </div>
  );
}

export function Marquee({ items }: { items: string[] }) {
  const row = [...items, ...items];
  return (
    <div className="relative overflow-hidden [mask-image:linear-gradient(90deg,transparent,black_12%,black_88%,transparent)]">
      <div className="flex w-max gap-4 animate-marquee hover:[animation-play-state:paused]">
        {row.map((t, i) => (
          <span key={i} className="whitespace-nowrap rounded-full border border-slate-200 bg-white px-6 py-2.5 text-sm font-semibold text-ink shadow-sm">{t}</span>
        ))}
      </div>
    </div>
  );
}

export function Confetti({ count = 60 }: { count?: number }) {
  const colors = ["#2346D8", "#38BDF8", "#8B5A2B", "#2563EB", "#0B0F19", "#B07A45"];
  const [pieces] = useState(() => Array.from({ length: count }, (_, i) => ({
    left: Math.random() * 100, dx: `${(Math.random() - 0.5) * 240}px`, rot: `${Math.random() * 720 - 360}deg`,
    delay: Math.random() * 0.4, size: 6 + Math.random() * 6, color: colors[i % colors.length], round: Math.random() > 0.6,
  })));
  return (
    <div className="pointer-events-none fixed inset-x-0 top-0 z-50 h-0" aria-hidden="true">
      {pieces.map((p, i) => (
        <span key={i} className="absolute top-0 block animate-confetti"
          style={{ left: `${p.left}%`, width: p.size, height: p.size * (p.round ? 1 : 0.5), background: p.color, borderRadius: p.round ? 999 : 2,
            animationDelay: `${p.delay}s`, ["--dx" as any]: p.dx, ["--rot" as any]: p.rot }} />
      ))}
    </div>
  );
}

export function Stars({ value, size = "h-4 w-4", className = "" }: { value: number; size?: string; className?: string }) {
  return (
    <span className={`inline-flex items-center gap-0.5 ${className}`} aria-label={`${value} out of 5 stars`}>
      {[1, 2, 3, 4, 5].map((i) => (
        <svg key={i} viewBox="0 0 20 20" className={`${size} ${i <= Math.round(value) ? "fill-amber-400" : "fill-slate-200"}`}>
          <path d="M10 1.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L10 14.9l-5.2 2.7 1-5.8L1.5 7.7l5.9-.9L10 1.5z" />
        </svg>
      ))}
    </span>
  );
}

export function StarInput({ value, onChange }: { value: number; onChange: (v: number) => void }) {
  const [hover, setHover] = useState(0);
  return (
    <div className="flex gap-1" role="radiogroup" aria-label="Rating">
      {[1, 2, 3, 4, 5].map((i) => (
        <button key={i} type="button" role="radio" aria-checked={value === i} aria-label={`${i} star${i > 1 ? "s" : ""}`}
          onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(0)} onClick={() => onChange(i)}
          className="transition hover:scale-125">
          <svg viewBox="0 0 20 20" className={`h-7 w-7 ${i <= (hover || value) ? "fill-amber-400" : "fill-slate-200"}`}>
            <path d="M10 1.5l2.6 5.3 5.9.9-4.3 4.1 1 5.8L10 14.9l-5.2 2.7 1-5.8L1.5 7.7l5.9-.9L10 1.5z" />
          </svg>
        </button>
      ))}
    </div>
  );
}
