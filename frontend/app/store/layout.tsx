import { StoreFooter, StoreHeader } from "@/components/StoreChrome";

export const metadata = { title: { absolute: "Bizzangu Store — Home organisation & lifestyle", template: "%s · Bizzangu Store" } };

export default function StoreLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col">
      <StoreHeader />
      <main className="flex-1">{children}</main>
      <StoreFooter />
    </div>
  );
}
