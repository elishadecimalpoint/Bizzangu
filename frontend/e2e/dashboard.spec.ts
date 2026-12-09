import path from "path";
import { expect, test } from "@playwright/test";
import { staffLogin, totp, uid } from "./helpers";

test("dashboard shows charts and stats", async ({ page }) => {
  await staffLogin(page);
  await page.getByLabel("Include demo data").check();
  await expect(page.getByRole("img", { name: "Revenue per day" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Orders by channel" })).toBeVisible();
});

test("order goes through payment verification and gets a supplier reference", async ({ page }) => {
  await staffLogin(page);
  // Create a fresh manual order through the API so this test stands alone.
  await page.request.get("/api/auth/csrf/");
  const csrf = (await page.context().cookies()).find((c) => c.name === "csrftoken")!.value;
  const product = (await (await page.request.get("/api/products/?page_size=1")).json()).results[0];
  const res = await page.request.post("/api/orders/", {
    headers: { "X-CSRFToken": csrf },
    data: { client: product.client, is_demo: true, items: [{ product: product.id, title: product.name, quantity: 1, unit_price: "15.00" }] },
  });
  expect(res.status()).toBe(201);
  await page.goto(`/app/orders/${(await res.json()).id}`);
  await page.getByRole("button", { name: "Mark paid" }).click();
  await page.fill("input[placeholder*='reference']", `TEST-${uid()}`);
  await page.getByRole("dialog").locator("select").selectOption("demo");
  await page.getByRole("button", { name: "Confirm" }).click();
  await expect(page.getByRole("button", { name: "Start processing" })).toBeVisible();
  await page.getByRole("button", { name: "+ Add" }).first().click();
  await page.fill("input[placeholder='e.g. AE-81234']", "AE-81234");
  await page.getByRole("button", { name: "Save", exact: true }).click();
  await expect(page.getByText("AE-81234")).toBeVisible();
});

test("product image upload", async ({ page }) => {
  await staffLogin(page);
  await page.goto("/app/products");
  await page.locator("tbody tr a").first().click();
  await expect(page.getByText("Where it's sourced")).toBeVisible();
  await page.setInputFiles("input[type=file]", path.join(__dirname, "fixtures", "product.png"));
  await expect(page.locator("section").filter({ hasText: "Images" }).locator("img").first()).toBeVisible();
  await expect(page.locator("section").filter({ hasText: "Images" }).getByText("Main", { exact: true })).toBeVisible();
});

test("store settings: create a discount code", async ({ page }) => {
  await staffLogin(page);
  await page.goto("/app/store");
  await page.getByRole("button", { name: "+ New code" }).click();
  const code = `SPRING${uid().toUpperCase()}`;
  await page.fill("#code", code);
  await page.fill("#value", "15");
  await page.getByRole("button", { name: "Save" }).click();
  await expect(page.getByText(code)).toBeVisible();
});

test("client owner sees only their business", async ({ page }) => {
  await staffLogin(page, "maple", "Client-pass-2026!");
  await page.goto("/app/orders");
  await expect(page.getByText("No orders match.")).toBeVisible();
  await page.goto("/app/clients");
  await expect(page.locator("tbody").getByText("Maple Home Goods")).toBeVisible();
  await expect(page.getByText("Bizzangu Store (own retail)")).toHaveCount(0);
});

test("invoice can be viewed by its secret link and downloaded as PDF", async ({ page, request }) => {
  await staffLogin(page);
  await page.goto("/app/finance");
  await expect(page.getByText("INV-2026-0001")).toBeVisible();
  const list = await page.evaluate(async () => (await fetch("/api/invoices/")).json());
  const url = new URL(list.results[0].public_url);
  await page.goto(url.pathname);
  await expect(page.getByRole("heading", { name: "INV-2026-0001" })).toBeVisible();
  const pdf = await request.get(`/api/public/invoices/${url.pathname.split("/").pop()}/pdf/`);
  expect(pdf.headers()["content-type"]).toBe("application/pdf");
});

test("two-factor setup, sign-in with code, then turn it off", async ({ browser }) => {
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  await staffLogin(page);
  await page.goto("/app/security");
  await page.getByRole("button", { name: "Set up two-factor" }).click();
  const secret = (await page.locator("code").first().innerText()).trim();
  await page.fill("input[name=code]", totp(secret));
  await page.getByRole("button", { name: "Turn on" }).click();
  await expect(page.getByText("Save your recovery codes now")).toBeVisible();

  const fresh = await (await browser.newContext()).newPage();
  await fresh.goto("/app/login");
  await fresh.fill("#username", "wesley");
  await fresh.fill("#password", "Demo-pass-2026!");
  await fresh.click("button:has-text('Sign in')");
  await expect(fresh.getByText("Two-factor check")).toBeVisible();
  await fresh.fill("input[name=code]", totp(secret));
  await fresh.click("button:has-text('Verify')");
  await expect(fresh.getByText("Here's how the business is doing")).toBeVisible();

  // Turn it off again so other tests can sign in with a password only.
  await fresh.goto("/app/security");
  await fresh.fill("input[name=password]", "Demo-pass-2026!");
  await fresh.locator("form").filter({ hasText: "recovery code" }).locator("input[name=code]").fill(totp(secret));
  await fresh.getByRole("button", { name: "Turn off two-factor" }).click();
  await expect(fresh.getByText("Off", { exact: true })).toBeVisible();
});
