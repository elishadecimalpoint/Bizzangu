"use client";
import { createContext, useCallback, useContext, useState } from "react";

type Toast = { id: number; text: string; tone: "ok" | "error" | "info"; action?: { label: string; href: string } };
const Ctx = createContext<(t: Omit<Toast, "id">) => void>(() => {});
export const useToast = () => useContext(Ctx);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [toasts, setToasts] = useState<Toast[]>([]);
  const push = useCallback((t: Omit<Toast, "id">) => {
    const id = Date.now() + Math.random();
    setToasts((s) => [...s.slice(-3), { ...t, id }]);
    setTimeout(() => setToasts((s) => s.filter((x) => x.id !== id)), 4200);
  }, []);
  return (
    <Ctx.Provider value={push}>
      {children}
      <div className="pointer-events-none fixed bottom-5 right-5 z-[60] flex w-[min(92vw,380px)] flex-col gap-2" aria-live="polite">
        {toasts.map((t) => (
          <div key={t.id} className={`pointer-events-auto flex items-start gap-3 rounded-2xl px-4 py-3 text-sm shadow-2xl animate-pop ${
            t.tone === "error" ? "bg-red-600 text-white" : t.tone === "info" ? "bg-ink text-white" : "bg-gradient-to-r from-royal to-azure text-white"}`}>
            <span className="mt-0.5 text-base">{t.tone === "error" ? "⚠️" : t.tone === "info" ? "ℹ️" : "✓"}</span>
            <span className="flex-1">{t.text}</span>
            {t.action && <a href={t.action.href} className="font-semibold text-skyb-300 underline-offset-2 hover:underline">{t.action.label}</a>}
          </div>
        ))}
      </div>
    </Ctx.Provider>
  );
}
