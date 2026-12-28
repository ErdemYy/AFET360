import { expect, test, type Page } from "@playwright/test";
import { isolatedStack } from "./stack";

test.use({ launchOptions: { args: ["--enable-unsafe-swiftshader"] } });
let stack: Awaited<ReturnType<typeof isolatedStack>> | undefined;
let base: string;
test.beforeAll(async () => {
  if (process.env.AFET360_FLOOD_FIXTURE_WEB) base = process.env.AFET360_FLOOD_FIXTURE_WEB;
  else { stack = await isolatedStack(); base = stack.baseWeb; }
});
test.afterAll(async () => { await stack?.close(); });

const record = {
  event_uid: "fixture-flood-01", event_name: "Fixture flood", event_type: "RIVERINE_FLOOD",
  start_time: null, activation_time: "2024-02-05T00:00:00Z",
  spatial_precision: "APPROXIMATE_POINT", geometry_role: "ACTIVATION_CENTROID", verification_status: "SOURCE_VERIFIED",
  has_geometry: true, provinces: [], basins: [], rivers: [],
};
const point = { type: "Feature", id: record.event_uid, geometry: { type: "Point", coordinates: [35.24, 38.95] }, properties: record };
const empty = { items: [], total: 0, offset: 0, limit: 25 };
const pack = (data: unknown) => ({
  module: "flood", api_version: "1.0", phase: "FL-3R", capability_state: "AVAILABLE",
  output_class: "HISTORICAL_OBSERVATION", data_origin: "OBSERVED", is_official_warning: false,
  generated_at: "2026-12-15T09:00:00Z", provenance: { data_source: "TEST_FIXTURE" }, limitations: [], data,
});
const analysis = {
  total_records_in_requested_scope: 2010, analyzed_records: 2000, unanalyzed_records: 10, analysis_row_limit: 2000,
  is_truncated: true, analysis_status: "CLUSTERING_NOT_RUN", analysis_scope: "TEST_FIXTURE",
  temporal_scope: { missing_event_time_count: 260 }, annual_counts: { 2022: 240, 2023: 415, 2024: 660, 2025: 425 },
  monthly_seasonality: { 1: 235, 2: 295, 3: 240, 4: 315, 5: 245, 6: 410 },
  exploratory_clustering: { exact_point_cohort: {}, approximate_point_cohort: {} },
};
async function fixtures(page: Page, options: { empty?: boolean; unavailable?: boolean; oversized?: boolean } = {}) {
  await page.route("https://tiles.openfreemap.org/**", (route) => route.abort());
  await page.route("**/api/flood/**", (route) => {
    const url = new URL(route.request().url());
    const key = url.pathname.replace("/api/flood/", "");
    if (options.unavailable) return route.fulfill({ status: 503 });
    if (key.startsWith("map/tiles/")) return route.fulfill({ status: 204, contentType: "application/vnd.mapbox-vector-tile" });
    if (key === "events/geojson") return options.oversized ? route.fulfill({ status: 413 }) :
      route.fulfill({ json: { type: "FeatureCollection", features: options.empty ? [] : [point], metadata: { total: options.empty ? 0 : 1 } } });
    if (key === "events/" + record.event_uid + "/geometry") return route.fulfill({ json: point });
    const values: Record<string, unknown> = {
      "geography/overview": { provinces: 81, official_basins: 25, official_basin_geometry_count: 0, hybas_l6: 785, hybas_l8: 1412, rivers: 14500, terrain_assets: 10 },
      "capabilities": { capabilities: [{ capability: "flood_raster_serving", state: "NOT_AVAILABLE", limitations: [] }] },
      "events/statistics": { persisted_production_source_records: options.empty ? 0 : 2, persisted_historical_event_rows: options.empty ? 0 : 1, confirmed_independent_physical_event_count: null, canonical_assessment_status: "UNASSESSED" },
      "events": options.empty ? empty : { ...empty, total: 1, items: [record] },
      ["events/" + record.event_uid]: record,
      ["events/" + record.event_uid + "/sources"]: { sources: [{ dataset_name: "Fixture source" }], evidence: [] },
      ["events/" + record.event_uid + "/impacts"]: { impacts: [{ metric_type: "FATALITIES", metric_value: null }] },
      "analysis/spatiotemporal": analysis,
      "analysis/model-status": { model_status: "MODEL_NOT_TRAINED", forecast_active: false, blocking_prerequisites: ["Validated holdout"] },
      "analysis/adequacy": { criteria: [{ description: "Verified independent events", required_threshold: "200", observed_value: "0", passed: false }] },
      "sources": { ...empty, total: 1, items: [{ source_id: "fixture", dataset_name: "Fixture source", ingestion_status: "METADATA_VERIFIED_ONLY", license: "TEST_FIXTURE" }] },
      "geography/subbasins": { ...empty, total: 1, items: [{ hybas_id: 1001, approx_official_basin_code: "01", sub_area_km2: 42.25 }] },
      "data-quality": { quality_rules: [], deduplication_decisions: {} },
      "map/layers": { layers: [] },
    };
    return route.fulfill({ json: pack(values[key] ?? empty) });
  });
}

test("TEST_FIXTURE · overview preserves count semantics and platform entry", async ({ page }) => {
  await fixtures(page);
  await page.goto(base);
  await page.getByRole("button", { name: "Afetler" }).click();
  await expect(page.getByRole("link", { name: "Sel ve Taşkın", exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Sel ve Taşkın", exact: true }).click();
  await expect(page.getByText("Tarihsel olay satırları")).toBeVisible();
  await expect(page.getByText("Üretim kaynak kayıtları")).toBeVisible();
  await expect(page.getByText("Bilinmiyor", { exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Ana Harita", exact: true })).toHaveAttribute("href", "/");
});

test("TEST_FIXTURE · catalogue query and inspector preserve unknown event time", async ({ page }) => {
  await fixtures(page);
  await page.goto(base + "/flood/history");
  await page.getByLabel("Olay türü").selectOption("RIVERINE_FLOOD");
  const filtered = page.waitForRequest((request) => request.url().includes("event_type=RIVERINE_FLOOD"));
  await page.getByRole("button", { name: "Uygula", exact: true }).click();
  await filtered;
  await page.getByRole("button", { name: "Fixture flood" }).click();
  const inspector = page.locator("#flood-record-heading");
  await expect(inspector.getByText("Olay zamanı", { exact: true })).toBeVisible();
  await expect(inspector.getByText("Bilinmiyor", { exact: true }).first()).toBeVisible();
  await expect(inspector.getByText("Aktivasyon zamanı", { exact: true })).toBeVisible();
  await expect(inspector.getByText("APPROXIMATE_POINT", { exact: true })).toBeVisible();
});

test("EMPTY_STATE and ERROR_STATE · empty catalogue, 503 and bounded payload refusal", async ({ page }, info) => {
  await fixtures(page, { empty: true, oversized: true });
  await page.goto(base + "/flood/history");
  await expect(page.getByText("Bu kapsamda kayıtlı üretim olayı yok.")).toBeVisible();
  await page.screenshot({ path: info.outputPath("history-EMPTY_STATE.png") });
  await page.goto(base + "/flood/atlas");
  await expect(page.getByText("HTTP 413", { exact: true })).toBeVisible();
  await page.unroute("**/api/flood/**");
  await fixtures(page, { unavailable: true });
  await page.goto(base + "/flood");
  await expect(page.getByText("HTTP 503", { exact: true }).first()).toBeVisible();
  await expect(page.getByRole("button", { name: "Yeniden dene", exact: true }).first()).toBeVisible();
  await page.screenshot({ path: info.outputPath("overview-ERROR_STATE.png") });
});

test("TEST_FIXTURE · bounded Atlas geometry, layer controls and point inspection", async ({ page }) => {
  await fixtures(page);
  await page.setViewportSize({ width: 1440, height: 900 });
  const request = page.waitForRequest((entry) => entry.url().includes("/events/geojson?"));
  await page.goto(base + "/flood/atlas");
  expect(new URL((await request).url()).searchParams.get("bbox")).toBeTruthy();
  await expect(page.getByRole("button", { name: "Yakınlaştır", exact: true })).toBeEnabled();
  await expect(page.getByText("Görünümde yüklenen tarihsel kayıt")).toBeVisible();
  await page.getByLabel("Nehir").count();
  await page.getByRole("checkbox", { name: "HydroRIVERS" }).check();
  await expect(page.locator(".atlas-legend")).toContainText("HydroRIVERS");
  await page.getByRole("checkbox", { name: "HydroRIVERS" }).uncheck();
  const canvas = page.locator(".maplibregl-canvas");
  await expect(page.locator(".atlas-map-controls")).toHaveAttribute("data-map-status", "fallback");
  const box = (await canvas.boundingBox())!;
  await expect(async () => {
    await canvas.click({ position: { x: Math.round(box.width / 2), y: Math.round(box.height / 2 - 29) } });
    await expect(page.getByRole("heading", { name: "Harita denetçisi" })).toBeVisible({ timeout: 250 });
  }).toPass({ timeout: 5000 });
  await expect(page.getByRole("heading", { name: "Harita denetçisi" })).toBeVisible();
  await expect(page.getByText("APPROXIMATE_POINT", { exact: true })).toBeVisible();
});

test("TEST_FIXTURE · partial analysis, model gates, theme, language and keyboard", async ({ page }) => {
  await fixtures(page);
  await page.setViewportSize({ width: 390, height: 844 });
  await page.emulateMedia({ colorScheme: "dark" });
  await page.goto(base + "/flood/analysis");
  await expect(page.getByText("Kısmi analiz")).toBeVisible();
  await expect(page.getByText("MODEL_NOT_TRAINED", { exact: true })).toBeVisible();
  await expect(page.getByText("CLUSTERING_NOT_RUN", { exact: true })).toBeVisible();
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "İçeriğe geç" })).toBeFocused();
  await page.getByRole("button", { name: "Dili İngilizceye değiştir" }).click();
  if (await page.getByRole("button", { name: "Light theme" }).isVisible()) await page.getByRole("button", { name: "Light theme" }).click();
  await expect(page.locator(".flood")).toHaveAttribute("data-theme", "light");
  await expect(page.getByRole("heading", { name: "Scientific Analysis Laboratory" })).toBeVisible();
  const menu = page.locator(".eq-rail-toggle");
  await menu.click();
  await expect(menu).toHaveAttribute("aria-expanded", "true");
  await page.keyboard.press("Escape");
  await expect(menu).toBeFocused();
  await expect(menu).toHaveAttribute("aria-expanded", "false");
  await page.goto(base + "/flood/atlas");
  const filters = page.getByRole("button", { name: "Layers and filters", exact: true });
  await filters.click();
  await expect(page.getByRole("dialog", { name: "Layers and filters" })).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(filters).toBeFocused();
});

test("TEST_FIXTURE · the hydrology table renders the API-reported subbasin area", async ({ page }) => {
  await fixtures(page);
  await page.goto(base + "/flood/hydrology");
  const table = page.getByRole("table", { name: "Alternatif alt havzalar" });
  await expect(table.getByRole("cell", { name: "42,25", exact: true })).toBeVisible();
});

test("TEST_FIXTURE · six screens with matching reference viewports and themes", async ({ page }, info) => {
  await fixtures(page);
  const paths = ["overview", "atlas", "history", "hydrology", "analysis", "sources"];
  const settings = [
    { width: 1440, height: 900, theme: "dark", locale: "tr" },
    { width: 1440, height: 900, theme: "light", locale: "tr" },
    { width: 768, height: 900, theme: "dark", locale: "tr" },
    { width: 390, height: 844, theme: "light", locale: "en" },
  ];
  await page.addInitScript((key) => { const preference = sessionStorage.getItem("flood-qa-view"); if (preference) localStorage.setItem(key, preference); }, "afet360-workspace-preferences-v1");
  for (const { width, height, theme, locale } of settings) {
    await page.setViewportSize({ width, height });
    await page.goto(base + "/flood");
    await page.evaluate(({ theme, locale }) => sessionStorage.setItem("flood-qa-view", JSON.stringify({ theme, locale })), { theme, locale });
    for (const screen of paths) {
      await page.goto(base + "/flood" + (screen === "overview" ? "" : "/" + screen));
      await expect(page.locator("h1")).toBeVisible();
      await expect(page.locator(".flood")).toHaveAttribute("data-theme", theme);
      await expect(page.locator(".flood")).toHaveAttribute("lang", locale);
      await expect(page.getByText("Loading research data…", { exact: true }).or(page.getByText("Araştırma verileri yükleniyor…", { exact: true })).first()).toHaveCount(0);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
      await expect(page.locator(".eq-header")).toHaveCSS("display", "flex");
      if (screen === "atlas") await expect(page.locator(".atlas-map-controls")).toHaveAttribute("data-map-status", "fallback");
      if (width !== 768) await page.screenshot({ path: info.outputPath(screen + "-" + width + "-" + theme + "-" + locale + "-TEST_FIXTURE.png") });
    }
  }
});
