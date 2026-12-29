import { expect, test } from "@playwright/test";
import { isolatedStack } from "./stack";

test.use({ launchOptions: { args: ["--enable-unsafe-swiftshader"] } });

test("live monitoring control center renders all views, enforces scientific boundaries, and passes responsive checks", async ({
  page,
}) => {
  const stack = await isolatedStack();
  try {
    const errors: string[] = [];
    page.on("pageerror", (error) => errors.push(error.message));

    await page.addInitScript(() =>
      localStorage.setItem(
        "afet360-workspace-preferences-v1",
        JSON.stringify({ basemap: false, locale: "tr", theme: "dark" }),
      ),
    );

    await page.goto(stack.baseWeb + "/live");
    await page.setViewportSize({ width: 1440, height: 900 });

    await expect(page.getByTestId("live-workspace")).toBeVisible();
    await expect(page.locator("h1")).toContainText("Canlı İzleme");
    await expect(page.getByText("MODEL_NOT_TRAINED").first()).toBeVisible();
    await expect(page.getByText(/official_warning=false/).first()).toBeVisible();

    // Switch through key tabs (scoped to left rail navigation)
    const rail = page.locator(".eq-rail");
    await rail.getByRole("button", { name: "Canlı Depremler (USGS)" }).click();
    await expect(page.getByText(/earthquake_prediction_active=false/).first()).toBeVisible();

    await rail.getByRole("button", { name: "Meteoroloji (5 Pilot)" }).click();
    await expect(page.getByText(/strict_as_of_eligible=false/).first()).toBeVisible();

    await rail.getByRole("button", { name: "Deniz Seviyesi (IOC)" }).click();
    await expect(page.getByText(/İstasyon kataloğu gerçek deniz seviyesi ölçümü değildir/).first()).toBeVisible();

    await rail.getByRole("button", { name: "Kaynak Sağlığı & Tazelik (30)" }).click();
    await expect(page.locator("table.live-table tbody tr").first()).toBeVisible();

    await rail.getByRole("button", { name: "Zamanlayıcı & Edinim Geçmişi" }).click();
    await expect(page.getByText("1. Zamanlayıcı Yazılımı Mevcut").first()).toBeVisible();
    await expect(page.getByText("2. Yapılandırma Etkin (Varsayılan Kapalı)").first()).toBeVisible();

    // Theme & language toggle
    await page.getByRole("button", { name: "Dili değiştir" }).click();
    await expect(page.locator("html")).toHaveAttribute("lang", "en");
    await expect(page.locator("h1")).toContainText("Live Monitoring");

    await page.getByRole("button", { name: "Light theme" }).click();
    await expect(page.getByTestId("live-workspace")).toHaveAttribute("data-theme", "light");

    // Responsive overflow check at 320, 390, 768, 1024, 1440 px
    for (const width of [320, 390, 768, 1024, 1440]) {
      await page.setViewportSize({ width, height: 844 });
      const overflow = await page.evaluate(
        () => document.documentElement.scrollWidth - document.documentElement.clientWidth,
      );
      expect(overflow, `Horizontal overflow at ${width}px`).toBeLessThanOrEqual(2);
    }

    // BFF security and error contracts
    expect((await page.request.get(stack.baseWeb + "/api/live/not-a-route")).status()).toBe(404);
    expect((await page.request.get(stack.baseWeb + "/api/live/status?bad=1")).status()).toBe(422);
    expect((await page.request.get(stack.baseWeb + "/api/live/status")).status()).toBe(200);

    // Offline DB returns honest 503 on DB-backed live endpoint
    await stack.dbRelay.setEnabled(false);
    expect((await page.request.get(stack.baseWeb + "/api/live/earthquakes")).status()).toBe(503);

    expect(errors).toEqual([]);
  } finally {
    await stack.close();
  }
});
