import { createHmac } from "crypto";
import { expect, Page } from "@playwright/test";

/** RFC 6238 TOTP, so tests can complete two-factor setup like an authenticator app. */
export function totp(secret: string, offset = 0) {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  let bits = "";
  for (const c of secret.replace(/=+$/, "").toUpperCase()) bits += alphabet.indexOf(c).toString(2).padStart(5, "0");
  const bytes = Buffer.from(bits.match(/.{8}/g)!.map((b) => parseInt(b, 2)));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000) + offset));
  const h = createHmac("sha1", bytes).update(counter).digest();
  const o = h[h.length - 1] & 0xf;
  return (((h.readUInt32BE(o) & 0x7fffffff) % 1_000_000) + "").padStart(6, "0");
}

export async function staffLogin(page: Page, username = "wesley", password = "Demo-pass-2026!") {
  await page.goto("/app/login");
  await page.fill("#username", username);
  await page.fill("#password", password);
  await page.click("button:has-text('Sign in')");
  await expect(page.getByText("Here's how the business is doing")).toBeVisible();
}

export const uid = () => Math.random().toString(36).slice(2, 8);
