import { defineConfig } from "@playwright/test";

/** End-to-end tests against a running stack (Django on :8000, Next.js on :3000)
 *  seeded with `python manage.py seed_e2e`. See README → Testing. */
export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  fullyParallel: false,
  workers: 1,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  use: {
    baseURL: process.env.E2E_BASE_URL || "http://localhost:3000",
    channel: process.env.PW_CHANNEL || undefined,
    screenshot: "only-on-failure",
    trace: "retain-on-failure",
    viewport: { width: 1366, height: 860 },
  },
});
