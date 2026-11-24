import { defineConfig, devices } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  outputDir: process.env.AFET360_PLAYWRIGHT_OUTPUT ?? "test-results",
  reporter: [["line"], ["junit", { outputFile: process.env.AFET360_PLAYWRIGHT_JUNIT ?? "test-results/playwright.xml" }]],
  workers: 1,
  timeout: 90_000,
  use: {
    ...devices["Desktop Chrome"],
    channel: process.env.AFET360_PLAYWRIGHT_CHANNEL || undefined,
    viewport: { width: 1100, height: 900 },
    timezoneId: "Europe/Istanbul",
  },
});
