/**
 * The three systems live on separate hosts in production
 * (www., store., app.) and under path prefixes in development
 * (/, /store, /app). Every link is built from these env URLs so both work.
 */
const SITE = process.env.NEXT_PUBLIC_SITE_URL || "http://localhost:3000";
const STORE = process.env.NEXT_PUBLIC_STORE_URL || "http://localhost:3000/store";
const APP = process.env.NEXT_PUBLIC_APP_URL || "http://localhost:3000/app";

function parts(u: string) {
  const url = new URL(u);
  return { origin: url.origin, host: url.host, prefix: url.pathname.replace(/\/$/, "") };
}

export const site = parts(SITE);
export const store = parts(STORE);
export const app = parts(APP);

/** Link inside the store (relative, so it stays on the current host). */
export const storeHref = (p = "/") => `${store.prefix}${p === "/" && store.prefix ? "" : p}` || "/";
/** Link inside the dashboard. */
export const appHref = (p = "/") => `${app.prefix}${p === "/" && app.prefix ? "" : p}` || "/";
/** Link inside the corporate site. */
export const siteHref = (p = "/") => `${site.prefix}${p}` || "/";

/** Absolute links used to jump between systems. */
export const storeUrl = (p = "/") => `${store.origin}${storeHref(p)}`;
export const appUrl = (p = "/") => `${app.origin}${appHref(p)}`;
export const siteUrl = (p = "/") => `${site.origin}${siteHref(p)}`;
