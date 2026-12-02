import { expect, test } from "@playwright/test";

const base = process.env.AFET360_EQ_E2E_URL;
test.skip(!base, "Set AFET360_EQ_E2E_URL to a local frontend with the EQ-7R archive.");

test("real atlas loads catalogue pages, map, fault provenance and historical playback", async ({ page, request }, info) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  const problems: string[] = [];
  page.on("pageerror", (error) => problems.push(error.message));
  page.on("console", (entry) => { if (entry.type() === "error" && /MapLibre|style is not done|layers\.eq-atlas|WebGL/i.test(entry.text())) problems.push(entry.text()); });
  await page.goto(`${base}/earthquake?snapshot=eq4-mugla-offshore-lowmag-v2`);
  await page.getByRole("link", { name: "Deprem Atlasını Aç" }).click();
  await expect(page).toHaveURL(/earthquake\/atlas\?snapshot=eq4-mugla-offshore-lowmag-v2/);
  await expect(page.getByTestId("atlas-loaded")).toHaveText("100");
  await expect(page.locator(".maplibregl-canvas")).toBeVisible();
  await expect(page.locator(".atlas-stage")).toHaveAttribute("data-map-state", /ready|fallback/, { timeout: 18_000 });
  const terrain = await request.get(`${base}/api/research/terrain/display/manifest`);
  if (terrain.ok() && (await terrain.json()).status === "DISPLAY_READY") {
    await expect(page.getByRole("button", { name: "3B arazi" })).toBeEnabled();
  } else {
    await expect(page.getByRole("button", { name: "3B arazi" })).toBeDisabled();
  }
  await expect(page.getByText("48.934", { exact: true }).first()).toBeVisible();
  await page.getByRole("button", { name: "Sonraki 100 olayı yükle" }).click();
  await expect(page.getByTestId("atlas-loaded")).toHaveText("200");
  await expect(page.getByText("Kısmi katalog")).toBeVisible();
  await page.getByRole("checkbox", { name: "Görsel nokta kümeleri" }).uncheck();
  await expect(page.getByText("Görsel küme", { exact: true })).toHaveCount(0);
  await page.getByRole("combobox", { name: "Renklendir" }).selectOption("provider");
  await expect(page.locator(".atlas-legend")).toContainText("USGS");
  await page.getByRole("button", { name: "Araştırma alanına sığdır" }).click();
  await page.getByRole("button", { name: "Tarihsel oynat" }).click();
  await expect(page.getByTestId("atlas-time-cursor")).not.toHaveText("Tüm yüklenen dönem");
  await page.getByRole("button", { name: "Duraklat" }).click();
  await page.screenshot({ path: info.outputPath("atlas-timeline.png") });
  await page.getByRole("button", { name: "Sıfırla", exact: true }).click();
  const eventList = page.locator(".atlas-records").filter({ hasText: /Olay listesi/ });
  await eventList.locator("summary").click();
  await eventList.getByRole("button").first().click();
  const inspector = page.getByTestId("atlas-inspector");
  await expect(inspector.getByRole("heading", { name: "Olay inceleme" })).toBeVisible();
  await expect(inspector.getByText("En yakın mesafe")).toBeVisible({ timeout: 12_000 });
  await expect(inspector.getByText("Kanonik kimlik")).toBeVisible();
  await page.locator(".atlas-heading").scrollIntoViewIfNeeded();
  await page.screenshot({ path: info.outputPath("atlas-event.png") });
  await inspector.getByRole("button", { name: "İnceleyiciyi kapat" }).click();
  const faultList = page.locator(".atlas-records").filter({ hasText: /Fay segmentleri/ });
  await faultList.locator("summary").click();
  await faultList.getByRole("button").first().click();
  await expect(inspector.getByText("Segment kimliği")).toBeVisible();
  await expect(inspector.getByText("Kaynak ve geometri kökeni")).toBeVisible();
  await page.locator(".atlas-heading").scrollIntoViewIfNeeded();
  await page.screenshot({ path: info.outputPath("atlas-fault.png") });
  await page.getByRole("combobox", { name: "Katalog snapshot’ı" }).selectOption("eq2-aegean-v1");
  await expect(inspector).toHaveCount(0);
  await expect(page.getByTestId("atlas-loaded")).toHaveText("100");
  await expect(page.getByText("11.026", { exact: true }).first()).toBeVisible();
  await page.getByRole("spinbutton", { name: "Min. büyüklük" }).fill("15");
  await expect(page.getByText("Bu kapsamda gösterilecek olay bulunamadı.")).toBeVisible();
  await page.locator(".atlas-heading").scrollIntoViewIfNeeded();
  await page.screenshot({ path: info.outputPath("atlas-empty.png") });
  const denied = await request.get(`${base}/api/earthquake/atlas/fault-datasets`, { headers: { "Sec-Fetch-Site": "cross-site" } });
  expect(denied.status()).toBe(403);
  expect((await request.get(`${base}/api/earthquake/atlas/provider/isc/restricted`)).status()).toBe(422);
  expect(problems).toEqual([]);
});

test("responsive atlas retains the platform theme and mobile keyboard sheets", async ({ page }, info) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(`${base}/earthquake/atlas`);
  await expect(page.getByTestId("atlas-loaded")).toHaveText("100");
  await expect(page.locator(".atlas-stage")).toHaveAttribute("data-map-state", /ready|fallback/, { timeout: 18_000 });
  const sizes = [{ width: 1920, height: 1080 }, { width: 1440, height: 900 },
    { width: 1280, height: 800 }, { width: 768, height: 1024 }, { width: 390, height: 844 }, { width: 320, height: 800 }];
  for (const size of sizes) {
    await page.setViewportSize(size);
    if (size.width === 1280) {
      await page.getByRole("button", { name: "Dili İngilizceye değiştir" }).click();
      await page.getByRole("button", { name: "Light theme" }).click();
      await expect(page.locator(".atlas-stage")).toHaveAttribute("data-map-state", /ready|fallback/, { timeout: 18_000 });
    }
    await expect(page.locator("canvas.maplibregl-canvas")).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
    await page.screenshot({ path: info.outputPath(`atlas-${size.width}.png`) });
  }
  await expect(page.getByRole("heading", { name: "Earthquake Atlas" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Play history" })).toBeDisabled();
  const filters = page.getByRole("button", { name: "Layers and filters" });
  await filters.click();
  const dialog = page.getByRole("dialog", { name: "Layers and filters" });
  await expect(dialog).toBeVisible();
  await dialog.getByRole("checkbox", { name: "Map viewport only" }).check();
  await page.screenshot({ path: info.outputPath("atlas-mobile-filters.png") });
  await page.keyboard.press("Escape");
  await expect(dialog).toHaveCount(0);
  await expect(filters).toBeFocused();
  const eventList = page.locator(".atlas-records").filter({ hasText: /Event list/ });
  await eventList.locator("summary").click();
  const first = eventList.getByRole("button").first();
  await first.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog", { name: "Scientific inspector" })).toBeVisible();
  await page.screenshot({ path: info.outputPath("atlas-mobile-inspector.png") });
  await page.keyboard.press("Escape");
  await expect(first).toBeFocused();
});

test("network fixture shows outage and keeps the archive count empty", async ({ page }, info) => {
  await page.route("**/api/earthquake/atlas/events?**", (route) => route.fulfill({ status: 503, json: { error: "unavailable" } }));
  await page.route(/\/api\/research\/terrain\/display\/manifest(?:\?|$)/, (route) => route.fulfill({ status: 503, json: {} }));
  await page.goto(`${base}/earthquake/atlas`);
  await expect(page.getByText("Katalog verisi alınamadı.")).toBeVisible();
  await expect(page.getByText("Arazi servisi kullanılamıyor")).toBeVisible();
  await expect(page.getByTestId("atlas-loaded")).toHaveText("—");
  await page.screenshot({ path: info.outputPath("atlas-api-unavailable.png") });
});

test("an aborted snapshot response cannot replace the new catalogue", async ({ page }) => {
  let finish!: () => void;
  const wait = new Promise<void>((resolve) => { finish = resolve; });
  let intercepted = false;
  await page.route("**/api/earthquake/atlas/events?**", async (route) => {
    const tag = new URL(route.request().url()).searchParams.get("snapshot_label");
    if (tag === "eq4-mugla-offshore-lowmag-v2") {
      intercepted = true;
      await wait;
    }
    await route.continue().catch(() => { /* Cancelling the old request is expected. */ });
  });
  try {
    await page.goto(`${base}/earthquake/atlas`);
    await expect.poll(() => intercepted).toBe(true);
    await page.getByRole("combobox", { name: "Katalog snapshot’ı" }).selectOption("eq2-aegean-v1");
    await expect(page.getByTestId("atlas-loaded")).toHaveText("100");
  } finally { finish(); }
  await expect(page.getByText("11.026", { exact: true }).first()).toBeVisible();
  await expect(page.getByText("Katalog verisi alınamadı.")).toHaveCount(0);
});
