import { expect, test } from "@playwright/test";
import { uid } from "./helpers";

test("shopper registers, uses a discount, sees UK VAT and places an order", async ({ page }) => {
  const email = `shopper-${uid()}@example.com`;
  await page.goto("/store/account");
  await page.getByRole("button", { name: "Create account" }).first().click();
  await page.fill("#name", "Jane Buyer");
  await page.fill("#email", email);
  await page.fill("#password", "Shopper-pass-2026");
  await page.locator("form").getByRole("button", { name: "Create account" }).click();
  await expect(page.getByText("Hello, Jane")).toBeVisible();

  await page.goto("/store/product/BIZ-0001");
  await page.getByRole("button", { name: "Add to cart" }).click();
  await expect(page.getByRole("dialog", { name: "Your cart" })).toBeVisible();
  await page.getByRole("dialog").getByRole("link", { name: "Checkout →" }).click();

  await page.selectOption("#country", "GB");
  await page.fill("input[aria-label='Discount code']", "welcome10");
  await page.getByRole("button", { name: "Apply" }).click();
  await expect(page.getByText("Discount (WELCOME10)")).toBeVisible();
  await expect(page.getByText("VAT 20%")).toBeVisible();
  await expect(page.getByText("Shipping · United Kingdom")).toBeVisible();

  await page.fill("#line1", "1 High Street");
  await page.fill("#city", "Leeds");
  await page.check("input[name=accept_terms]");
  await page.getByRole("button", { name: /^Pay / }).click();
  await page.waitForURL("**/checkout/complete**");
  await expect(page.getByText("Order reference")).toBeVisible();

  await page.goto("/store/account");
  await expect(page.getByText(/BZ-\d{6}-/).first()).toBeVisible();
});

test("stock limit is enforced", async ({ page, request }) => {
  const r = await request.post("/api/store/quote/", { data: { items: [{ sku: "BIZ-0007", quantity: 5 }] } });
  expect(r.status()).toBe(400);
  expect((await r.json()).detail).toContain("Only 3");
  await page.goto("/store/product/BIZ-0007");
  await expect(page.getByText("Only 3 left").first()).toBeVisible();
});
