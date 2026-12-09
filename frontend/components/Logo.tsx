export function LogoMark({ className = "h-9 w-9" }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" className={className} aria-hidden="true">
      <defs>
        <linearGradient id="bzg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stopColor="#2346D8" /><stop offset="1" stopColor="#0B0F19" /></linearGradient>
      </defs>
      <rect width="64" height="64" rx="16" fill="url(#bzg)" />
      <path d="M20 16h15c7 0 11 3.6 11 9 0 3.4-1.8 5.8-4.6 7 3.8 1.1 6.2 3.9 6.2 7.8 0 6-4.6 9.2-12 9.2H20V16zm9 13h5c2.4 0 3.7-1 3.7-2.9S36.4 23.3 34 23.3h-5V29zm0 13.6h6c2.6 0 4-1.1 4-3.1s-1.4-3.1-4-3.1h-6v6.2z" fill="#fff" />
      <circle cx="48" cy="48" r="5" fill="#38BDF8" />
    </svg>
  );
}

export function Logo({ light = false, suffix, warm = false }: { light?: boolean; suffix?: string; warm?: boolean }) {
  return (
    <span className="group inline-flex items-center gap-2.5">
      <span className="transition duration-300 group-hover:rotate-[-6deg] group-hover:scale-110"><LogoMark /></span>
      <span className={`text-lg font-extrabold tracking-tight ${light ? "text-white" : "text-ink"}`}>
        Bizzangu{suffix && <span className={`ml-1.5 font-semibold ${warm ? "text-cocoa" : "text-royal"} ${light ? "!text-skyb" : ""}`}>{suffix}</span>}
      </span>
    </span>
  );
}
