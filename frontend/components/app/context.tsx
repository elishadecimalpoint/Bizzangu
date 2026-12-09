"use client";
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";

export type Me = {
  id: number; username: string; email: string; first_name: string; last_name: string; role: string; client: number | null;
  is_bizzangu_staff: boolean; accessible_clients: number[]; totp_enabled?: boolean; recovery_codes_left?: number;
};
type Client = { id: number; code: string; business_name: string; is_internal?: boolean };
type Ctx = {
  me: Me | null; loading: boolean; clients: Client[]; clientId: number | null;
  setClientId: (id: number | null) => void; refreshMe: () => Promise<void>; isAdmin: boolean;
  /** Query-string fragment for list endpoints, e.g. "client=3&" */
  clientQs: string;
};
const AppCtx = createContext<Ctx>(null as any);
export const useApp = () => useContext(AppCtx);

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [loading, setLoading] = useState(true);
  const [clients, setClients] = useState<Client[]>([]);
  const [clientId, setClientIdState] = useState<number | null>(null);

  const refreshMe = useCallback(async () => {
    try {
      const m = await api<Me>("/api/auth/me/");
      setMe(m);
      const cl = await api<any>("/api/clients/?page_size=200");
      setClients(cl.results || cl);
      const saved = Number(localStorage.getItem("bz_client") || "");
      if (m.client) setClientIdState(m.client);
      else if (saved && m.accessible_clients.includes(saved)) setClientIdState(saved);
    } catch {
      setMe(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { refreshMe(); }, [refreshMe]);

  const setClientId = (id: number | null) => {
    setClientIdState(id);
    try { id ? localStorage.setItem("bz_client", String(id)) : localStorage.removeItem("bz_client"); } catch { /* ignore */ }
  };

  return (
    <AppCtx.Provider value={{
      me, loading, clients, clientId, setClientId, refreshMe,
      isAdmin: !!me && me.role === "admin",
      clientQs: clientId && me?.is_bizzangu_staff ? `client=${clientId}&` : "",
    }}>
      {children}
    </AppCtx.Provider>
  );
}

export const ROLE_LABELS: Record<string, string> = {
  admin: "Administrator", store_manager: "Store manager", product_researcher: "Product researcher",
  supplier_coordinator: "Supplier coordinator", order_officer: "Order officer", support_agent: "Support agent",
  data_analyst: "Data analyst", developer: "Developer", marketing: "Marketing", client_owner: "Client owner", client_staff: "Client staff",
};
