import { expect, test, type Page } from "@playwright/test";
import { isolatedStack } from "./stack";

async function refresh(page: Page) {
  const button = page.getByRole("button", { name: "Yenile" });
  await button.click();
  await expect(button).toBeEnabled();
}

test("real stack renders, reports outages, and recovers", async ({ page, request }) => {
  const stack = await isolatedStack();
  try {
    const browserErrors: string[] = [];
    page.on("pageerror", (error) => browserErrors.push(error.message));
    page.on("console", (message) => {
      if (message.type() === "error") browserErrors.push(message.text());
    });
    page.on("requestfailed", (request) => browserErrors.push(new URL(request.url()).pathname));
    page.on("response", (response) => {
      if (response.status() >= 400) browserErrors.push(String(response.status()));
    });

    let release!: () => void;
    const loading = new Promise<void>((resolve) => { release = resolve; });
    await page.route("**/api/platform", async (route) => {
      await loading;
      await route.continue();
    }, { times: 1 });
    try {
      await page.goto(stack.baseWeb + "/system", { waitUntil: "domcontentloaded" });
      await expect(page.getByRole("heading", { name: "Platform Foundation" })).toBeVisible();
      await expect(page.getByText("Bağlantılar kontrol ediliyor.")).toBeVisible();
    } finally {
      release();
    }
    await expect(page.getByText("Bağlantılar doğrulandı.")).toBeVisible();
    await expect(page.getByText("Geliştirilmedi", { exact: true })).toHaveCount(5);
    await expect(page.getByText("Devre dışı", { exact: true })).toHaveCount(1);
    await expect(page.getByText("Araştırma prototipi.", { exact: false })).toBeVisible();
    expect((await request.get(stack.baseWeb + "/favicon.ico")).status()).toBe(200);
    const unexpectedHost = await request.get(stack.baseWeb, { headers: { Host: "invalid.test" } });
    expect(unexpectedHost.status()).toBe(400);

    const timestamp = page.locator("time");
    const initial = await timestamp.getAttribute("datetime");
    expect(initial).toBeTruthy();
    await refresh(page);
    await expect(timestamp).not.toHaveAttribute("datetime", initial!);
    await page.screenshot({ path: test.info().outputPath("foundation.png"), fullPage: true });

    stack.dbRelay.setEnabled(false);
    try {
      const response = await request.get(stack.baseApi + "/health/ready");
      expect(response.status()).toBe(503);
      expect(await response.json()).toEqual({
        status: "DEGRADED", postgres: "UNAVAILABLE", postgis: "NOT_CHECKED",
      });
      expect((await request.get(stack.baseApi + "/health/live")).status()).toBe(200);
      await refresh(page);
      await expect(page.getByText("Veritabanı hizmeti kısıtlı.")).toBeVisible();
    } finally {
      stack.dbRelay.setEnabled(true);
    }
    await expect.poll(async () => (await request.get(stack.baseApi + "/health/ready")).status()).toBe(200);
    await refresh(page);
    await expect(page.getByText("Bağlantılar doğrulandı.")).toBeVisible();

    stack.apiRelay.setEnabled(false);
    try {
      await refresh(page);
      await expect(page.getByText("Backend bağlantısı kurulamadı.")).toBeVisible();
    } finally {
      stack.apiRelay.setEnabled(true);
    }
    await refresh(page);
    await expect(page.getByText("Bağlantılar doğrulandı.")).toBeVisible();
    expect(browserErrors).toEqual([]);
  } finally {
    await stack.close();
  }
});
