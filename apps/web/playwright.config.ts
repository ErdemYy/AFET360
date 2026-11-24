import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  workers: 1,
  timeout: 120_000,
  reportSlowTests: null,
  use: {
    ...devices["Desktop Chrome"],
    channel: process.env.AFET360_PLAYWRIGHT_CHANNEL || undefined,
    baseURL: "http://127.0.0.1:3000",
    viewport: { width: 1100, height: 900 },
  },
});
