"use client";
import { useMemo, useState } from "react";

const fmt = (n: number) => (n >= 1000 ? `${(n / 1000).toFixed(n >= 10000 ? 0 : 1)}k` : `${Math.round(n)}`);

/** Smooth area chart with hover tooltip. */
export function AreaChart({ data, valueKey, label, currency, height = 220 }: { data: any[]; valueKey: string; label: string; currency?: string; height?: number }) {
  const [hover, setHover] = useState<number | null>(null);
  const W = 720, H = height, P = { l: 44, r: 12, t: 16, b: 28 };
  const vals = data.map((d) => Number(d[valueKey]) || 0);
  const max = Math.max(1, ...vals) * 1.15;
  const x = (i: number) => P.l + (i * (W - P.l - P.r)) / Math.max(1, data.length - 1);
  const y = (v: number) => P.t + (1 - v / max) * (H - P.t - P.b);
  const path = useMemo(() => {
    if (!vals.length) return "";
    let d = `M ${x(0)} ${y(vals[0])}`;
    for (let i = 1; i < vals.length; i++) {
      const cx = (x(i - 1) + x(i)) / 2;
      d += ` C ${cx} ${y(vals[i - 1])}, ${cx} ${y(vals[i])}, ${x(i)} ${y(vals[i])}`;
    }
    return d;
  }, [data]); // eslint-disable-line react-hooks/exhaustive-deps
  const ticks = [0, 0.25, 0.5, 0.75, 1].map((t) => max * t);
  const every = Math.ceil(data.length / 7);
  return (
    <div className="relative">
      <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label={label} onMouseLeave={() => setHover(null)}>
        <defs>
          <linearGradient id={`fill-${valueKey}`} x1="0" y1="0" x2="0" y2="1"><stop offset="0" stopColor="#2346D8" stopOpacity="0.35" /><stop offset="1" stopColor="#38BDF8" stopOpacity="0" /></linearGradient>
          <linearGradient id={`line-${valueKey}`} x1="0" y1="0" x2="1" y2="0"><stop offset="0" stopColor="#2346D8" /><stop offset="1" stopColor="#38BDF8" /></linearGradient>
        </defs>
        {ticks.map((t, i) => (
          <g key={i}><line x1={P.l} x2={W - P.r} y1={y(t)} y2={y(t)} stroke="#E2E8F0" strokeDasharray={i ? "3 4" : ""} />
            <text x={P.l - 8} y={y(t) + 4} textAnchor="end" className="fill-slate-400 text-[10px]">{fmt(t)}</text></g>
        ))}
        {path && <path d={`${path} L ${x(vals.length - 1)} ${H - P.b} L ${x(0)} ${H - P.b} Z`} fill={`url(#fill-${valueKey})`} className="animate-fade-in" />}
        {path && <path d={path} fill="none" stroke={`url(#line-${valueKey})`} strokeWidth="3" strokeLinecap="round"
          style={{ strokeDasharray: 2000, strokeDashoffset: 2000, animation: "draw 1.4s ease-out forwards" }} />}
        {data.map((d, i) => (
          <g key={i}>
            {i % every === 0 && <text x={x(i)} y={H - 8} textAnchor="middle" className="fill-slate-400 text-[10px]">{new Date(d.date).toLocaleDateString("en-GB", { day: "numeric", month: "short" })}</text>}
            <rect x={x(i) - (W / data.length) / 2} y={P.t} width={W / data.length} height={H - P.t - P.b} fill="transparent" onMouseEnter={() => setHover(i)} />
          </g>
        ))}
        {hover !== null && (
          <g><line x1={x(hover)} x2={x(hover)} y1={P.t} y2={H - P.b} stroke="#94A3B8" strokeDasharray="3 3" />
            <circle cx={x(hover)} cy={y(vals[hover])} r="6" fill="#fff" stroke="#2346D8" strokeWidth="3" /></g>
        )}
        <style>{`@keyframes draw { to { stroke-dashoffset: 0; } }`}</style>
      </svg>
      {hover !== null && (
        <div className="pointer-events-none absolute top-0 rounded-xl bg-ink px-3 py-2 text-xs text-white shadow-xl"
          style={{ left: `${(x(hover) / W) * 100}%`, transform: `translateX(${hover > data.length / 2 ? "-110%" : "10%"})` }}>
          <p className="text-slate-400">{new Date(data[hover].date).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" })}</p>
          <p className="text-sm font-bold">{currency ? `${currency} ` : ""}{vals[hover].toLocaleString("en-US", { maximumFractionDigits: 2 })}</p>
          <p className="text-skyb-300">{data[hover].orders} order{data[hover].orders === 1 ? "" : "s"}</p>
        </div>
      )}
    </div>
  );
}

const PALETTE = ["#2346D8", "#38BDF8", "#8B5A2B", "#2563EB", "#0B0F19", "#B07A45", "#7DD3FC", "#3B2416"];

export function Donut({ data, labelKey, valueKey, title }: { data: any[]; labelKey: string; valueKey: string; title: string }) {
  const total = data.reduce((s, d) => s + Number(d[valueKey]), 0) || 1;
  let acc = 0;
  const R = 54, C = 2 * Math.PI * R;
  return (
    <div className="flex items-center gap-6">
      <svg viewBox="0 0 140 140" className="h-36 w-36 shrink-0 -rotate-90" role="img" aria-label={title}>
        <circle cx="70" cy="70" r={R} fill="none" stroke="#F1F5F9" strokeWidth="18" />
        {data.map((d, i) => {
          const frac = Number(d[valueKey]) / total;
          const el = (
            <circle key={i} cx="70" cy="70" r={R} fill="none" stroke={PALETTE[i % PALETTE.length]} strokeWidth="18"
              strokeDasharray={`${frac * C} ${C}`} strokeDashoffset={-acc * C} className="transition-all duration-700 hover:opacity-80"
              style={{ animation: `fade-in .6s ${i * 120}ms both` }} />
          );
          acc += frac;
          return el;
        })}
      </svg>
      <ul className="flex-1 space-y-1.5 text-sm">
        {data.map((d, i) => (
          <li key={i} className="flex items-center gap-2">
            <span className="h-2.5 w-2.5 rounded-full" style={{ background: PALETTE[i % PALETTE.length] }} />
            <span className="flex-1 capitalize text-slate-600">{String(d[labelKey]).replace(/_/g, " ")}</span>
            <span className="font-semibold text-ink">{d[valueKey]}</span>
          </li>
        ))}
        {data.length === 0 && <li className="text-slate-400">No data yet</li>}
      </ul>
    </div>
  );
}

export function BarList({ data, label, value, format = (v: any) => v }: { data: any[]; label: (d: any) => string; value: (d: any) => number; format?: (v: number) => string }) {
  const max = Math.max(1, ...data.map(value));
  return (
    <ul className="space-y-3">
      {data.map((d, i) => (
        <li key={i}>
          <div className="mb-1 flex justify-between text-sm"><span className="truncate text-slate-700">{label(d)}</span><span className="font-semibold text-ink">{format(value(d))}</span></div>
          <div className="h-2 overflow-hidden rounded-full bg-cloud">
            <div className="h-full rounded-full bg-gradient-to-r from-cocoa to-cocoa-400 transition-all duration-1000" style={{ width: `${(value(d) / max) * 100}%`, animation: `fade-in .8s ${i * 100}ms both` }} />
          </div>
        </li>
      ))}
      {data.length === 0 && <li className="text-sm text-slate-400">No sales in this period yet.</li>}
    </ul>
  );
}
