import type { NextConfig } from "next";

const backend = process.env.INTERNAL_API_URL || "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  skipTrailingSlashRedirect: true,
  eslint: { ignoreDuringBuilds: true },
  // Fallback proxy to Django. In production Caddy routes /api, /admin and /static
  // to Django before requests reach Next.js; locally these rewrites do the job.
  async rewrites() {
    return true
      ? [
          { source: "/api/:path*", destination: `${backend}/api/:path*/` },
          { source: "/admin/:path*", destination: `${backend}/admin/:path*/` },
          { source: "/static/:path*", destination: `${backend}/static/:path*` },
          { source: "/media/:path*", destination: `${backend}/media/:path*` },
        ]
      : [];
  },
  async headers() {
    return [{
      source: "/:path*",
      headers: [
        { key: "X-Content-Type-Options", value: "nosniff" },
        { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
        { key: "X-Frame-Options", value: "DENY" },
        { key: "Permissions-Policy", value: "camera=(), microphone=(), geolocation=()" },
      ],
    }];
  },
};

export default nextConfig;
