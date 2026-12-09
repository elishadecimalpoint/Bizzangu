import { CartDrawer, StoreFooter, StoreHeader } from "@/components/StoreChrome";

export const metadata = { title: { absolute: "Bizzangu Store — Home organisation & lifestyle", template: "%s · Bizzangu Store" } };

export default function StoreLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-white">
      <StoreHeader />
      <main className="flex-1 animate-fade-in">{children}</main>
      <StoreFooter />
      <CartDrawer />
    </div>
  );
}
