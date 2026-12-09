"use client";
import { useEffect, useState } from "react";

export type CartLine = { sku: string; quantity: number; name: string; price: string; currency: string; image?: string | null };
const KEY = "bizzangu_cart_v1";
const EVENT = "bizzangu-cart";

function read(): CartLine[] {
  try { return JSON.parse(localStorage.getItem(KEY) || "[]"); } catch { return []; }
}
function write(lines: CartLine[]) {
  try { localStorage.setItem(KEY, JSON.stringify(lines)); } catch { /* storage unavailable */ }
  window.dispatchEvent(new Event(EVENT));
}

export const openCartDrawer = () => window.dispatchEvent(new Event("bizzangu-cart-open"));

export const cart = {
  add(line: CartLine, openDrawer = true) {
    const lines = read();
    const found = lines.find((l) => l.sku === line.sku);
    if (found) found.quantity = Math.min(20, found.quantity + line.quantity);
    else lines.push({ ...line, quantity: Math.min(20, line.quantity) });
    write(lines);
    if (openDrawer) openCartDrawer();
  },
  set(sku: string, quantity: number) {
    write(read().map((l) => (l.sku === sku ? { ...l, quantity: Math.max(1, Math.min(20, quantity)) } : l)));
  },
  remove(sku: string) { write(read().filter((l) => l.sku !== sku)); },
  clear() { write([]); },
};

export function useCart() {
  const [lines, setLines] = useState<CartLine[]>([]);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    const sync = () => setLines(read());
    sync();
    setReady(true);
    window.addEventListener(EVENT, sync);
    window.addEventListener("storage", sync);
    return () => { window.removeEventListener(EVENT, sync); window.removeEventListener("storage", sync); };
  }, []);
  return { lines, ready, count: lines.reduce((n, l) => n + l.quantity, 0) };
}

const PROMO_KEY = "bizzangu_promo";
export const promo = {
  get(): string { try { return localStorage.getItem(PROMO_KEY) || ""; } catch { return ""; } },
  set(code: string) { try { code ? localStorage.setItem(PROMO_KEY, code) : localStorage.removeItem(PROMO_KEY); } catch { /* ignore */ } },
};
