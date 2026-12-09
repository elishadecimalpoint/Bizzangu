export function LogoMark({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden="true">
      <rect width="64" height="64" rx="14" fill="#101D32" />
      <path d="M20 16h15c7 0 11 3.6 11 9 0 3.4-1.8 5.8-4.6 7 3.8 1.1 6.2 3.9 6.2 7.8 0 6-4.6 9.2-12 9.2H20V16zm9 13h5c2.4 0 3.7-1 3.7-2.9S36.4 23.3 34 23.3h-5V29zm0 13.6h6c2.6 0 4-1.1 4-3.1s-1.4-3.1-4-3.1h-6v6.2z" fill="#fff" />
      <circle cx="48" cy="48" r="5" fill="#087F5B" />
    </svg>
  );
}

export function Logo({ light = false, suffix }: { light?: boolean; suffix?: string }) {
  return (
    <span className="inline-flex items-center gap-2.5">
      <LogoMark />
      <span className={`text-lg font-bold tracking-tight ${light ? "text-white" : "text-navy"}`}>
        Bizzangu{suffix && <span className="ml-1.5 font-medium text-emerald">{suffix}</span>}
      </span>
    </span>
  );
}
