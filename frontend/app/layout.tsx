import type { Metadata } from "next";
import "./globals.css";
import { site } from "@/lib/urls";

export const metadata: Metadata = {
  metadataBase: new URL(site.origin),
  title: { default: "Bizzangu — Digital Commerce & Technology", template: "%s · Bizzangu" },
  description: "Bizzangu helps businesses establish, manage and grow their digital commerce operations through e-commerce management, technology, automation and data-driven solutions.",
  icons: { icon: "/favicon.svg" },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
