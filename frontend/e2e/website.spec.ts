import { expect, test } from "@playwright/test";

test("home page, services and blog render", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Powering Businesses");
  await page.getByRole("link", { name: "Explore Our Services →" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("Everything your online business needs");
  await page.goto("/blog");
  await page.getByText("Work out your landed cost").click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("landed cost");
});

test("enquiry form reaches the dashboard", async ({ page }) => {
  await page.goto("/contact");
  await page.fill("#name", "Sam Carter");
  await page.fill("#email", "sam@example.co.uk");
  await page.selectOption("#service_interest", "shopify");
  await page.fill("#message", "We need help running our Shopify store and sourcing suppliers.");
  await page.check("input[name=consent]");
  await page.click("text=Send enquiry");
  await expect(page.getByText("Enquiry received")).toBeVisible();
});
