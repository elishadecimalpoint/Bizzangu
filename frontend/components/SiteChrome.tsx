"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { Logo } from "./Logo";
import { company, services } from "@/lib/content";
import { appUrl, siteHref, storeUrl } from "@/lib/urls";

const nav = [
  { label: "About", href: "/about" },
  { label: "Services", href: "/services" },
  { label: "Commerce", href: "/services/commerce" },
  { label: "Digital", href: "/services/digital-development" },
  { label: "Analytics", href: "/services/analytics" },
  { label: "Portfolio", href: "/portfolio" },
  { label: "Pricing", href: "/pricing" },
  { label: "Contact", href: "/contact" },
];

export function SiteHeader() {
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const path = usePathname();
  useEffect(() => {
    const on = () => setScrolled(window.scrollY > 12);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);
  return (
    <header className={`sticky top-0 z-40 transition-all duration-300 ${scrolled ? "border-b border-slate-200/70 bg-white/85 shadow-lg shadow-ink/5 backdrop-blur-xl" : "bg-white"}`}>
      <div className="container-x flex h-16 items-center justify-between">
        <Link href={siteHref("/")} aria-label="Bizzangu home"><Logo /></Link>
        <nav className="hidden items-center gap-1 lg:flex">
          {nav.map((n) => (
            <Link key={n.href} href={siteHref(n.href)}
              className={`group relative rounded-md px-3 py-2 text-sm font-medium transition ${path === siteHref(n.href) ? "text-royal" : "text-slate-600 hover:text-ink"}`}>
              {n.label}
              <span className={`absolute inset-x-3 -bottom-0.5 h-0.5 origin-left rounded-full bg-gradient-to-r from-royal to-skyb transition-transform duration-300 ${path === siteHref(n.href) ? "scale-x-100" : "scale-x-0 group-hover:scale-x-100"}`} />
            </Link>
          ))}
        </nav>
        <div className="hidden items-center gap-2 lg:flex">
          <a href={appUrl("/login")} className="btn-ghost btn-sm">Client Login</a>
          <Link href={siteHref("/contact")} className="btn-primary btn-sm">Work With Us</Link>
        </div>
        <button className="btn-ghost lg:hidden" onClick={() => setOpen(!open)} aria-expanded={open} aria-label="Menu">
          <svg className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2" viewBox="0 0 24 24">
            <path d={open ? "M6 6l12 12M18 6L6 18" : "M4 7h16M4 12h16M4 17h16"} />
          </svg>
        </button>
      </div>
      {open && (
        <div className="border-t border-slate-200 bg-white animate-fade-in lg:hidden">
          <div className="container-x flex flex-col py-3">
            {nav.map((n) => (
              <Link key={n.href} href={siteHref(n.href)} onClick={() => setOpen(false)} className="py-2 text-sm font-medium text-slate-700">
                {n.label}
              </Link>
            ))}
            <a href={appUrl("/login")} className="py-2 text-sm font-medium text-royal">Client Login</a>
          </div>
        </div>
      )}
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="relative overflow-hidden bg-ink text-slate-300">
      <div className="pointer-events-none absolute -right-32 -top-32 h-80 w-80 rounded-full bg-royal/30 blur-3xl" />
      <div className="pointer-events-none absolute -bottom-40 left-10 h-80 w-80 rounded-full bg-cocoa/25 blur-3xl" />
      <div className="relative">
      <div className="container-x grid gap-10 py-14 md:grid-cols-4">
        <div className="md:col-span-1">
          <Logo light />
          <p className="mt-4 text-sm leading-6 text-slate-400">Global commerce · Digital solutions · Technology. {company.tagline}</p>
          <p className="mt-4 text-sm text-slate-400">{company.location}</p>
        </div>
        <div>
          <h3 className="text-sm font-semibold text-white">Services</h3>
          <ul className="mt-4 space-y-2 text-sm">
            {services.slice(0, 6).map((s) => (
              <li key={s.slug}><Link href={siteHref(`/services/${s.slug}`)} className="transition hover:text-skyb">{s.title}</Link></li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-sm font-semibold text-white">Company</h3>
          <ul className="mt-4 space-y-2 text-sm">
            <li><Link href={siteHref("/about")} className="transition hover:text-skyb">About us</Link></li>
            <li><Link href={siteHref("/portfolio")} className="transition hover:text-skyb">Portfolio</Link></li>
            <li><Link href={siteHref("/pricing")} className="transition hover:text-skyb">Pricing</Link></li>
            <li><Link href={siteHref("/blog")} className="transition hover:text-skyb">Blog</Link></li>
            <li><Link href={siteHref("/faq")} className="transition hover:text-skyb">FAQ</Link></li>
            <li><a href={storeUrl("/")} className="transition hover:text-skyb">Bizzangu Store</a></li>
          </ul>
        </div>
        <div>
          <h3 className="text-sm font-semibold text-white">Get in touch</h3>
          <ul className="mt-4 space-y-2 text-sm">
            <li><a href={`mailto:${company.email}`} className="transition hover:text-skyb">{company.email}</a></li>
            {company.phone && <li>{company.phone}</li>}
            <li><Link href={siteHref("/contact")} className="transition hover:text-skyb">Send an enquiry</Link></li>
            <li><a href={appUrl("/login")} className="transition hover:text-skyb">Client login</a></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10">
        <div className="container-x flex flex-col gap-2 py-5 text-xs text-slate-500 sm:flex-row sm:justify-between">
          <p>© {new Date().getFullYear()} {company.legalName}. All rights reserved.</p>
          <p className="space-x-4">
            <Link href={siteHref("/privacy")} className="transition hover:text-skyb">Privacy policy</Link>
            <Link href={siteHref("/terms")} className="transition hover:text-skyb">Terms of service</Link>
          </p>
        </div>
      </div>
      </div>
    </footer>
  );
}
