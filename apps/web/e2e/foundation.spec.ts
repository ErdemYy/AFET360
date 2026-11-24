import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { expect, test, type Page } from "@playwright/test";

const root = fileURLToPath(new URL("../../../", import.meta.url));
const screenshot = fileURLToPath(new URL("../../../docs/qa/phase-1a/foundation.png", import.meta.url));

function service(action: "dev" | "stop", target: "db" | "api") {
  execFileSync(process.env.AFET360_POWERSHELL ?? "pwsh.exe",
    ["-NoProfile", "-File", "scripts/afet360.ps1", action, "-Service", target],
    { cwd: root, timeout: 95_000, stdio: "ignore", windowsHide: true });
}

async function refresh(page: Page) {
  await page.getByRole("button", { name: "Yenile" }).click();
  await expect(page.getByRole("button", { name: "Yenile" })).toBeEnabled();
}

test("real stack renders, reports outages, and recovers", async ({ page, request }) => {
  const browserErrors: string[] = [];
  let initialLoad = true;
  let cancelledInitialPolls = 0;
  page.on("pageerror", (error) => browserErrors.push(error.message));
  page.on("console", (message) => {
    if (message.type() === "error") browserErrors.push(message.text());
  });
  page.on("requestfailed", (request) => {
    const failure = request.failure()?.errorText ?? "request failed";
    // The development Strict Mode remount cleans up its first status poll.
    if (initialLoad && new URL(request.url()).pathname === "/api/platform" && failure === "net::ERR_ABORTED") {
      cancelledInitialPolls += 1;
      return;
    }
    browserErrors.push(`${request.url()} ${failure}`);
  });
  page.on("response", (response) => {
    if (response.status() >= 400) browserErrors.push(String(response.status()));
  });

  let release!: () => void;
  const gate = new Promise<void>((resolve) => { release = resolve; });
  await page.route("**/api/platform", async (route) => {
    await gate;
    await route.continue();
  }, { times: 1 });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Platform Foundation" })).toBeVisible();
  try {
    await expect(page.getByText("Bağlantılar kontrol ediliyor.")).toBeVisible();
  } finally {
    release();
  }
  await expect(page.getByText("Bağlantılar doğrulandı.")).toBeVisible();
  await expect(page.getByText("Geliştirilmedi", { exact: true })).toHaveCount(5);
  initialLoad = false;
  expect(cancelledInitialPolls).toBeLessThanOrEqual(1);
  await page.screenshot({ path: screenshot, fullPage: true });

  service("stop", "db");
  try {
    const response = await request.get("http://127.0.0.1:8000/health/ready");
    expect(response.status()).toBe(503);
    expect(await response.json()).toEqual({
      status: "DEGRADED", postgres: "UNAVAILABLE", postgis: "NOT_CHECKED",
    });
    expect((await request.get("http://127.0.0.1:8000/health/live")).ok()).toBeTruthy();
    await refresh(page);
    await expect(page.getByText("Veritabanı hizmeti kısıtlı.")).toBeVisible();
  } finally {
    service("dev", "db");
  }
  await expect.poll(async () => (await request.get("http://127.0.0.1:8000/health/ready")).status()).toBe(200);
  await refresh(page);
  await expect(page.getByText("Bağlantılar doğrulandı.")).toBeVisible();

  service("stop", "api");
  try {
    await refresh(page);
    await expect(page.getByText("Backend bağlantısı kurulamadı.")).toBeVisible();
  } finally {
    service("dev", "api");
  }
  await refresh(page);
  await expect(page.getByText("Bağlantılar doğrulandı.")).toBeVisible();
  expect(browserErrors).toEqual([]);
  console.log(`Expected Strict Mode poll cancellations: ${cancelledInitialPolls}`);
});
