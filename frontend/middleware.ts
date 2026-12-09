import { NextRequest, NextResponse } from "next/server";

/**
 * Host-based routing for production: store.example.com/* → /store/*,
 * app.example.com/* → /app/*. In development all three share one host,
 * so nothing is rewritten and the /store and /app prefixes are used directly.
 */
function host(u?: string) {
  try { return u ? new URL(u).host : ""; } catch { return ""; }
}
function proto(u?: string) {
  try { return u ? new URL(u).protocol : "https:"; } catch { return "https:"; }
}

const SITE_HOST = host(process.env.NEXT_PUBLIC_SITE_URL);
const STORE_HOST = host(process.env.NEXT_PUBLIC_STORE_URL);
const APP_HOST = host(process.env.NEXT_PUBLIC_APP_URL);

export function middleware(req: NextRequest) {
  const reqHost = req.headers.get("x-forwarded-host") || req.headers.get("host") || "";
  const { pathname } = req.nextUrl;
  const rewriteTo = (prefix: string) => {
    if (pathname === prefix || pathname.startsWith(prefix + "/")) return NextResponse.next();
    const url = req.nextUrl.clone();
    url.pathname = `${prefix}${pathname === "/" ? "" : pathname}`;
    return NextResponse.rewrite(url);
  };
  if (STORE_HOST && STORE_HOST !== SITE_HOST && reqHost === STORE_HOST) return rewriteTo("/store");
  if (APP_HOST && APP_HOST !== SITE_HOST && reqHost === APP_HOST) return rewriteTo("/app");
  // Keep the store and dashboard off the corporate host in production.
  if (SITE_HOST && reqHost === SITE_HOST && STORE_HOST !== SITE_HOST) {
    if (pathname.startsWith("/store")) {
      return NextResponse.redirect(`${proto(process.env.NEXT_PUBLIC_STORE_URL)}//${STORE_HOST}${pathname.slice(6) || "/"}${req.nextUrl.search}`);
    }
    if (pathname.startsWith("/app")) {
      return NextResponse.redirect(`${proto(process.env.NEXT_PUBLIC_APP_URL)}//${APP_HOST}${pathname.slice(4) || "/"}${req.nextUrl.search}`);
    }
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!_next/|api/|admin/|static/|favicon.ico|robots.txt|sitemap.xml|.*\\.(?:svg|png|jpg|ico|webp)$).*)"],
};
