import type { Metadata, Viewport } from "next";
import "./globals.css";
import { ToastProvider } from "@/components/toast";
import { site } from "@/lib/urls";

export const metadata: Metadata = {
  metadataBase: new URL(site.origin),
  title: { default: "Bizzangu — Digital Commerce & Technology", template: "%s · Bizzangu" },
  description: "Bizzangu helps businesses establish, manage and grow their digital commerce operations through e-commerce management, technology, automation and data-driven solutions.",
  icons: { icon: "/favicon.svg" },
  openGraph: { type: "website", siteName: "Bizzangu" },
};

export const viewport: Viewport = { themeColor: "#0B0F19" };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body><ToastProvider>{children}</ToastProvider></body>
    </html>
  );
}
