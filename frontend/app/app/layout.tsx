import { AppProvider } from "@/components/app/context";

export const metadata = { title: { absolute: "Bizzangu Operations", template: "%s · Bizzangu Operations" }, robots: { index: false, follow: false } };

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return <AppProvider>{children}</AppProvider>;
}
