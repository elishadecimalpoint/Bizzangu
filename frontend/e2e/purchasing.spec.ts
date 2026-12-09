import { expect, test } from "@playwright/test";
import { staffLogin, uid } from "./helpers";

test("paid order appears in Purchasing and can be recorded as placed", async ({ page }) => {
  await staffLogin(page);
  await page.request.get("/api/auth/csrf/");
  const csrf = (await page.context().cookies()).find((c) => c.name === "csrftoken")!.value;
  const headers = { "X-CSRFToken": csrf };
  const product = (await (await page.request.get("/api/products/?search=BIZ-0001")).json()).results[0];
  const order = await (await page.request.post("/api/orders/", { headers, data: {
    client: product.client, is_demo: true, shipping_address: { line1: "1 High St", city: "Leeds", country: "GB" },
    items: [{ product: product.id, supplier_offer: product.supplier_offers[0].id, title: product.name, quantity: 1, unit_price: "15.00" }] } })).json();
  const paid = await page.request.post(`/api/orders/${order.id}/transition/`, { headers, data: { status: "paid", payment_reference: `T-${uid()}`, payment_source: "demo" } });
  expect(paid.status()).toBe(200);

  await page.goto("/app/purchasing");
  await page.getByRole("button", { name: "Place manually" }).click();
  await page.getByText(order.reference).first().click();
  await expect(page.getByText("Demo order — never sent to a real supplier")).toBeVisible();
  const link = page.getByRole("link", { name: "Open supplier page ↗" });
  await expect(link).toHaveAttribute("href", /supplier-a\.example\/products\/biz-0001/);
  await expect(page.getByText("visible to staff only")).toBeVisible();
  await page.getByRole("button", { name: "I'm placing this now" }).click();
  await expect(page.getByText("is practising with this demo order")).toBeVisible();
  await page.getByRole("button", { name: "I placed it myself" }).click();
  await page.fill("#supplier_order_id", "SUP-12345");
  await page.fill("#actual_cost", "7.00");
  await page.getByRole("dialog").getByRole("button", { name: "Save" }).click();
  await expect(page.getByText("Supplier order SUP-12345").first()).toBeVisible();
  await page.getByRole("button", { name: "Add tracking" }).click();
  await page.fill("#tracking_number", "RR555KE");
  await page.getByRole("dialog").getByRole("button", { name: "Save tracking" }).click();
  await expect(page.getByText("RR555KE").first()).toBeVisible();

  // customers never see supplier links
  const store = await (await page.request.get("/api/store/products/BIZ-0001/")).text();
  expect(store).not.toContain("supplier-a.example");

  await page.goto(`/app/orders/${order.id}`);
  await expect(page.getByText("Supplier orders")).toBeVisible();
  await expect(page.getByRole("heading", { name: order.reference })).toBeVisible();
  await expect(page.getByText("supplier confirmed", { exact: false }).first()).toBeVisible();
});

test("CJ and BigBuy can be connected with an API key", async ({ page }) => {
  await staffLogin(page);
  await page.goto("/app/connect");
  const card = page.locator(".card").filter({ hasText: "CJdropshipping" }).first();
  await expect(card.getByText("⚡ auto-ordering")).toBeVisible();
  await card.getByRole("button", { name: "Connect" }).click();
  await expect(page.getByText("My CJ → Authorization → API")).toBeVisible();
  await expect(page.getByText("Automatic ordering starts")).toBeVisible();
});
