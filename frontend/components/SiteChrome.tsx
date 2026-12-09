"use client";
import Link from "next/link";
import { useState } from "react";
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
  return (
    <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur">
      <div className="container-x flex h-16 items-center justify-between">
        <Link href={siteHref("/")} aria-label="Bizzangu home"><Logo /></Link>
        <nav className="hidden items-center gap-1 lg:flex">
          {nav.map((n) => (
            <Link key={n.href} href={siteHref(n.href)} className="rounded-md px-3 py-2 text-sm font-medium text-slate-600 hover:text-navy">
              {n.label}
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
        <div className="border-t border-slate-200 bg-white lg:hidden">
          <div className="container-x flex flex-col py-3">
            {nav.map((n) => (
              <Link key={n.href} href={siteHref(n.href)} onClick={() => setOpen(false)} className="py-2 text-sm font-medium text-slate-700">
                {n.label}
              </Link>
            ))}
            <a href={appUrl("/login")} className="py-2 text-sm font-medium text-emerald">Client Login</a>
          </div>
        </div>
      )}
    </header>
  );
}

export function SiteFooter() {
  return (
    <footer className="bg-navy text-slate-300">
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
              <li key={s.slug}><Link href={siteHref(`/services/${s.slug}`)} className="hover:text-white">{s.title}</Link></li>
            ))}
          </ul>
        </div>
        <div>
          <h3 className="text-sm font-semibold text-white">Company</h3>
          <ul className="mt-4 space-y-2 text-sm">
            <li><Link href={siteHref("/about")} className="hover:text-white">About us</Link></li>
            <li><Link href={siteHref("/portfolio")} className="hover:text-white">Portfolio</Link></li>
            <li><Link href={siteHref("/pricing")} className="hover:text-white">Pricing</Link></li>
            <li><Link href={siteHref("/blog")} className="hover:text-white">Blog</Link></li>
            <li><Link href={siteHref("/faq")} className="hover:text-white">FAQ</Link></li>
            <li><a href={storeUrl("/")} className="hover:text-white">Bizzangu Store</a></li>
          </ul>
        </div>
        <div>
          <h3 className="text-sm font-semibold text-white">Get in touch</h3>
          <ul className="mt-4 space-y-2 text-sm">
            <li><a href={`mailto:${company.email}`} className="hover:text-white">{company.email}</a></li>
            {company.phone && <li>{company.phone}</li>}
            <li><Link href={siteHref("/contact")} className="hover:text-white">Send an enquiry</Link></li>
            <li><a href={appUrl("/login")} className="hover:text-white">Client login</a></li>
          </ul>
        </div>
      </div>
      <div className="border-t border-white/10">
        <div className="container-x flex flex-col gap-2 py-5 text-xs text-slate-500 sm:flex-row sm:justify-between">
          <p>© {new Date().getFullYear()} {company.legalName}. All rights reserved.</p>
          <p className="space-x-4">
            <Link href={siteHref("/privacy")} className="hover:text-white">Privacy policy</Link>
            <Link href={siteHref("/terms")} className="hover:text-white">Terms of service</Link>
          </p>
        </div>
      </div>
    </footer>
  );
}
