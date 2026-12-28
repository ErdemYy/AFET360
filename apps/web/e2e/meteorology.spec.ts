import { expect, test } from "@playwright/test";
import { mkdir } from "node:fs/promises";
import { join } from "node:path";
import { isolatedStack } from "./stack";
import { screens, screenHref, type ScreenId } from "../app/meteorology/screens";

const routes = (Object.keys(screens) as ScreenId[]).map((screen) => ({ screen, path: screenHref(screen) }));
let base = process.env.AFET360_METEOROLOGY_PREVIEW ?? "";
let stack: Awaited<ReturnType<typeof isolatedStack>> | undefined;

test.describe.configure({ timeout: 45_000 });

test.beforeAll(async () => {
  if (!base) {
    stack = await isolatedStack();
    base = stack.baseWeb;
  }
});
test.afterAll(async () => { await stack?.close(); });

test.beforeEach(async ({ page }) => {
  await page.route("https://tiles.openfreemap.org/**", (route) => route.abort());
});

test("all twelve Meteorology routes open with research scope", async ({ page }) => {
  await page.route("**/api/meteorology/**", (route) => route.fulfill({ status: 503, json: {} }));
  for (const { screen, path } of routes) {
    await test.step(path, async () => {
      await page.goto(base + path, { waitUntil: "domcontentloaded" });
      await expect(page.getByRole("heading", { name: screens[screen].title[0], exact: true })).toBeVisible();
      await expect(page.getByText("official_warning=false", { exact: true })).toBeVisible();
      await expect(page.getByText("strict_as_of_eligible=false", { exact: true })).toBeVisible();
    });
  }
});

const pageResult = (items: Record<string, unknown>[]) => ({
  items, database_status: items.length ? "CONNECTED_POPULATED" : "CONNECTED_EMPTY",
  offset: 0, limit: 24, total_count: items.length, next_offset: null,
});

test("main map link and keyboard mobile navigation, theme and English", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 780 });
  await page.goto(base);
  await page.getByRole("button", { name: "Afetler" }).click();
  await page.getByRole("link", { name: "Meteoroloji Araştırmaları", exact: true }).click();
  await expect(page).toHaveURL(/\/meteorology$/);
  const toggle = page.getByRole("button", { name: /Araştırma alanları/ });
  await toggle.focus();
  await page.keyboard.press("Enter");
  await expect(toggle).toHaveAttribute("aria-expanded", "true");
  await page.keyboard.press("Escape");
  await expect(toggle).toBeFocused();
  await expect(toggle).toHaveAttribute("aria-expanded", "false");
  await toggle.click();
  await page.getByRole("navigation", { name: "Araştırma alanları" }).getByRole("link", { name: "Atmosferik toz" }).click();
  await page.getByRole("button", { name: "Dili İngilizceye değiştir" }).click();
  await expect(page.getByRole("heading", { name: "Atmospheric Dust", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Light theme", exact: true }).click();
  await expect(page.locator(".meteorology")).toHaveAttribute("data-theme", "light");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
});

test("fixture chart, filters, NULL and connected-empty plus 503 and retry", async ({ page }) => {
  let fail = true;
  await page.route("**/api/meteorology/verification/overview?*", (route) =>
    route.fulfill({ status: fail ? 503 : 200, json: { database_status: "CONNECTED_EMPTY" } }));
  await page.route("**/api/meteorology/verification/pairs?*", (route) => {
    const variable = new URL(route.request().url()).searchParams.get("variable_id");
    const row = { study_id: "QA-only", variable_id: "t2m", unit: "°C", match_eligible: true,
      forecast_lead_hours: 24, model_id: "QA-only", observation_source_id: "QA-only",
      valid_time_utc: "2024-01-01T12:00:00Z", observation_value: 4 };
    return route.fulfill({ json: pageResult(variable ? [] : [
      { ...row, match_id: "qa-1", forecast_value: 0 }, { ...row, match_id: "qa-2", forecast_value: null },
    ]) });
  });
  await page.goto(base + "/meteorology/verification");
  await expect(page.getByText("503 · UNAVAILABLE")).toBeVisible();
  fail = false;
  await page.getByRole("button", { name: "Yeniden dene" }).click();
  await expect(page.getByRole("status").filter({ hasText: "CONNECTED_EMPTY" })).toBeVisible();
  await page.getByLabel("Araştırma veri görünümü").selectOption({ label: "Tahmin–gözlem eşleşmeleri" });
  await expect(page.getByRole("img", { name: /Tahmin–gözlem saçılımı/ })).toBeVisible();
  await expect(page.locator(".met-chart circle")).toHaveCount(1);
  await page.getByText("Grafik değerleri", { exact: true }).click();
  const chartTable = page.locator(".met-chart table");
  await expect(chartTable.getByRole("cell", { name: "0", exact: true })).toBeVisible();
  await expect(chartTable.getByRole("cell", { name: "NULL", exact: true })).toBeVisible();
  await page.getByRole("textbox", { name: "Değişken", exact: true }).fill("missing");
  await page.getByRole("button", { name: "Filtrele" }).click();
  await expect(page.getByRole("status").filter({ hasText: "CONNECTED_EMPTY" })).toBeVisible();
});

test("station atlas fixture uses viewport, source, station detail and actual observation views", async ({ page }) => {
  const station = { station_uid: "isd:QA-PILOT", provider_station_id: "QA-PILOT",
    station_name: "QA only", source_dataset_id: "noaa_isd_global_hourly",
    latitude: 39, longitude: 35, elevation_m: 1001 };
  await page.route("**/api/meteorology/stations?*", (route) => route.fulfill({ json: pageResult([station]) }));
  await page.route(/\/api\/meteorology\/stations\/isd(?:%3A|:)QA-PILOT\?/, (route) => route.fulfill({ json: station }));
  await page.route(/\/api\/meteorology\/stations\/isd(?:%3A|:)QA-PILOT\/coverage\?/, (route) =>
    route.fulfill({ json: { database_status: "CONNECTED_POPULATED", variables: [{ variable_id: "t2m", longest_gap_days: null }] } }));
  await page.route(/\/api\/meteorology\/stations\/isd(?:%3A|:)QA-PILOT\/observations\?/, (route) =>
    route.fulfill({ json: pageResult([{ station_uid: station.station_uid, variable_id: "t2m", value: 2,
      unit: "°C", observation_time_utc: "2024-01-01T12:00:00Z", interval_hours: 1, quality_status: "QA" }]) }));
  await page.goto(base + "/meteorology/stations");
  const refreshed = page.waitForRequest((request) => {
    const target = new URL(request.url());
    return target.pathname === "/api/meteorology/stations" &&
      target.searchParams.get("source_dataset_id") === station.source_dataset_id &&
      Boolean(target.searchParams.get("bbox"));
  });
  await page.getByRole("combobox", { name: "Kaynak", exact: true }).selectOption(station.source_dataset_id);
  await refreshed;
  await page.getByRole("combobox", { name: "İstasyon seç", exact: true }).selectOption(station.station_uid);
  await expect(page.getByRole("heading", { name: "İstasyon ayrıntısı" })).toBeVisible();
  await expect(page.getByText("1.001", { exact: true })).toBeVisible();
  await expect(page.getByRole("img", { name: /Gözlem zaman serisi/ })).toBeVisible();
});

test("visual QA captures all routes at the requested widths", async ({ page }) => {
  const output = process.env.AFET360_METEOROLOGY_QA;
  test.skip(!output, "Local screenshot capture is opt-in.");
  test.setTimeout(420_000);
  await mkdir(output!, { recursive: true });
  for (const width of [320, 390, 768, 1024, 1440]) {
    const locale = width === 320 || width === 768 ? "en" : "tr";
    const theme = locale === "en" ? "light" : "dark";
    await page.setViewportSize({ width, height: width >= 768 ? 1000 : 840 });
    await page.goto(base + "/meteorology");
    await page.evaluate(({ locale, theme }) => localStorage.setItem("afet360-workspace-preferences-v1", JSON.stringify({ locale, theme, basemap: false })), { locale, theme });
    for (const { screen, path } of routes) {
      await page.goto(base + path);
      await expect(page.getByRole("heading", { name: screens[screen].title[locale === "tr" ? 0 : 1], exact: true })).toBeVisible();
      await expect(page.getByLabel(locale === "tr" ? "Araştırma veri görünümü" : "Research data view")).toBeVisible();
      if (screen === "overview" || screen === "stations") await expect(page.getByTestId("map-canvas")).toBeVisible();
      await expect(page.locator(".met-card [role=status]").filter({ hasText: /loading research|verileri yükleniyor/i })).toHaveCount(0, { timeout: 16000 });
      expect(await page.evaluate(() => document.documentElement.scrollWidth), `${path} at ${width}px`).toBeLessThanOrEqual(width);
      await page.screenshot({ path: join(output!, `${screen}-${width}.png`), fullPage: false, animations: "disabled" });
    }
  }
});
