import { expect, test } from "@playwright/test";
import { payload, researchSchemas } from "../lib/earthquake-research";

const base = process.env.AFET360_EQ_E2E_URL;
const api = `${base}/api/earthquake/labs/research`;
test.skip(!base, "Set AFET360_EQ_E2E_URL for the isolated production frontend.");

test("live hazard metadata preserves units, site conditions, exceedance and portal gate", async ({ page, request }) => {
  const data = researchSchemas.datasets.parse(await (await request.get(`${api}/datasets`)).json());
  const dataset = payload(data.datasets[0]);
  await page.goto(`${base}/earthquake/ground-motion`);
  await expect(page.getByRole("heading", { name: dataset.title })).toBeVisible();
  await expect(page.getByText(dataset.reference_site_condition, { exact: true })).toBeVisible();
  await expect(page.locator('[data-scientific-status="BLOCKED_TLS_CHAIN"]')).toContainText("Sertifika zinciri doğrulanamadı");
  await page.getByText("Veri kökeni ve erişim", { exact: true }).click();
  await expect(page.getByText("BLOCKED_TLS_CHAIN", { exact: true })).toBeVisible();
  const metadata = page.getByRole("table", { name: "Kayıtlı aşılma tanımları" });
  await expect(metadata.getByText("PGA · g").first()).toBeVisible();
  await expect(metadata.getByText("50 yılda aşılma olasılığı")).toBeVisible();
  await page.getByLabel("Yer hareketi ölçütü").selectOption("SA_0_2S");
  await expect(page.getByText("Bu ölçüt için kayıtlı aşılma tanımı yok.")).toBeVisible();
  await expect(page.locator("#hazard-dataset .lab-chart")).toHaveCount(0);
  const scenarios = researchSchemas.scenarios.parse(await (await request.get(`${api}/scenarios`)).json());
  if (scenarios.count === 0) await expect(page.locator("#ground-scenarios")).toContainText("ARCHIVE_SUMMARY_ONLY");
});

test("live source rights, provenance and evidence filters", async ({ page, request }) => {
  const sources = researchSchemas.capabilities.parse(await (await request.get(`${api}/capabilities`)).json());
  await page.goto(`${base}/earthquake/sources`);
  const inventory = page.locator("#source-registry");
  await expect(inventory.locator("details")).toHaveCount(Object.keys(sources.source_gates).length + 1);
  await page.getByLabel("Hak ve erişim filtresi").selectOption("local");
  await expect(inventory.locator("details")).toHaveCount(1);
  await inventory.locator("summary").focus();
  await page.keyboard.press("Enter");
  await expect(inventory.locator("summary")).toBeFocused();
  await expect(inventory.getByText(/LOCAL_RESEARCH_ONLY.*PUBLIC_SERVING_FAIL_CLOSED_REQUIRED/)).toBeVisible();
  await expect(page.locator("#research-lineage")).toContainText("Kanonik olay");
  await page.getByLabel("Kanıt kapsamı").selectOption("LIVE_PERSISTED");
  await expect(page.locator("#research-availability")).toContainText("ESHM20 sayısal eğriler");
  await expect(page.locator("#research-availability")).toContainText("ESHM20 haritalar");
  await expect(page.locator("#hypothesis-evidence")).toContainText("RESEARCH_SCENARIO_ONLY");
});

test("live research BFF enforces local read boundary", async ({ request }) => {
  const result = await request.get(`${api}/methodology`);
  expect(result.ok()).toBe(true);
  expect(result.headers()["cache-control"]).toContain("private, no-store");
  expect((await request.get(`${api}/datasets`, { headers: { Origin: "https://forbidden.invalid" } })).status()).toBe(403);
  expect((await request.get(`${api}/datasets`, { headers: { "Sec-Fetch-Site": "cross-site" } })).status()).toBe(403);
  expect((await request.post(`${api}/datasets`)).status()).toBe(405);
  expect((await request.get(`${api}/datasets?target=https://forbidden.invalid`)).status()).toBe(422);
});

test("live routes fit six viewport sizes and preserve language, theme and keyboard controls", async ({ page }, info) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const [width, height] of [[1920, 1080], [1440, 900], [1280, 800], [768, 900], [390, 844], [320, 760]]) {
    await page.setViewportSize({ width, height });
    for (const [route, selector] of [["ground-motion", "Tehlike veri seti"], ["sources", "Hak ve erişim filtresi"]]) {
      await page.goto(`${base}/earthquake/${route}`);
      await expect(page.getByLabel(selector, { exact: true })).toBeVisible();
      await expect(page.locator("html")).toHaveAttribute("lang", "tr");
      await expect(page.locator(".eq-research-workspace")).toHaveAttribute("data-theme", "dark");
      expect(await page.locator(".eq-actions button").first().evaluate((button) => getComputedStyle(button).transitionDuration)).toBe("0s");
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      await page.screenshot({ path: info.outputPath(`${route}-tr-dark-${width}.png`) });
      if (width === 390 || width === 1440) {
        await page.getByRole("button", { name: "Dili İngilizceye değiştir" }).click();
        await page.getByRole("button", { name: "Light theme" }).click();
        await expect(page.locator("html")).toHaveAttribute("lang", "en");
        await expect(page.locator(".eq-research-workspace")).toHaveAttribute("data-theme", "light");
        expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
        await page.screenshot({ path: info.outputPath(`${route}-en-light-${width}.png`) });
        await page.getByRole("button", { name: "Dark theme" }).click();
        await page.getByRole("button", { name: "Switch language to Turkish" }).click();
      }
    }
  }
  expect(errors).toEqual([]);
});

test("fixture delayed curves remain scoped to the selected dataset", async ({ page, request }) => {
  const live = researchSchemas.datasets.parse(await (await request.get(`${api}/datasets`)).json());
  const another = "46f800ee-acc1-4fdb-a009-ec26b2d0d744";
  await page.route("**/research/datasets", (route) => route.fulfill({ json: {
    ...live, count: 2, datasets: [live.datasets[0], { ...payload(live.datasets[0]), dataset_id: another, dataset_key: "fixture", title: "Fixture dataset" }],
  } }));
  let release!: () => void;
  const held = new Promise<void>((resolve) => { release = resolve; });
  await page.route("**/research/curves", async (route) => {
    await held;
    await route.continue().catch(() => undefined);
  });
  try {
    await page.goto(`${base}/earthquake/ground-motion`);
    await page.getByLabel("Tehlike veri seti", { exact: true }).selectOption(another);
    release();
    await expect(page.getByRole("heading", { name: "Fixture dataset" })).toBeVisible();
    await expect(page.getByText("Bu ölçüt için kayıtlı aşılma tanımı yok.")).toBeVisible();
  } finally { release(); }
});

test("fixture distinguishes unavailable, invalid and empty dataset responses", async ({ page, request }) => {
  const live = researchSchemas.datasets.parse(await (await request.get(`${api}/datasets`)).json());
  const target = "**/research/datasets";
  await page.route(target, (route) => route.fulfill({ status: 503, json: { error: "unavailable" } }));
  await page.goto(`${base}/earthquake/ground-motion`);
  const panel = page.locator("#hazard-dataset");
  await expect(panel.getByText("Yerel araştırma API’sine erişilemiyor.")).toBeVisible();
  await page.unroute(target);
  await page.route(target, (route) => route.fulfill({ json: { count: 0, datasets: [] } }));
  await panel.getByRole("button", { name: "Tekrar dene" }).click();
  await expect(panel.getByText("Bilimsel veri sözleşmesi doğrulanamadı.")).toBeVisible();
  await page.unroute(target);
  await page.route(target, (route) => route.fulfill({ json: { ...live, count: 0, datasets: [] } }));
  await panel.getByRole("button", { name: "Tekrar dene" }).click();
  await expect(panel.getByText("Tehlike veri seti kaydı yok.")).toBeVisible();
  await expect(panel.getByRole("img")).toHaveCount(0);
});

test("fixture scenario displays a scoped PGA chart and leaves the out-of-domain model empty", async ({ page }, info) => {
  const flags = { research_only: true, official_warning: false, official_early_warning: false, as_of_eligible: false, deterministic_earthquake_prediction: false };
  const hash = "c".repeat(64);
  const valid = "14dd16d4-5ae6-4ee3-8b67-f0ed619916e8";
  const outside = "ddac3fe4-8e38-4cd5-8da6-7aea12b2d3bb";
  const estimate = { site_label: "Fixture", distance_km: 15, distance_metric: "R_JB_KM", vs30_m_s: 800,
    site_condition_label: "Fixture science", median_pga_g: .12, p16_pga_g: null, p84_pga_g: null, sigma_total_ln: null,
    tau_ln: null, phi_ln: null, unit: "g", applicability_status: "APPLICABLE", note: "Fixture" };
  const rows = [valid, outside].map((id, i) => {
    const status = i ? "OUT_OF_APPLICABILITY_RANGE" : "ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO";
    return { id, record_key: id, scientific_status: status, input_checksum: hash, created_at: "2026-12-01T00:00:00Z",
      record_payload: { ...flags, scientific_status: status, input_checksum: hash, scenario_id: id,
        scenario_key: id, reference_event_label: i ? "Outside fixture" : "Valid fixture", source_provenance: "Fixture",
        gmm_version: "fixture", moment_magnitude_mw: 6, style_of_faulting: "NORMAL", rupture_geometry_verified: false,
        is_illustrative_parametric_distances: true, distance_metric_required: "R_JB_KM", reference_vs30_m_s: 800,
        estimates: i ? [{ ...estimate, applicability_status: status, median_pga_g: null }] : [estimate], disclaimer: "Fixture" } };
  });
  await page.route("**/research/scenarios", (route) => route.fulfill({ json: { ...flags, count: 2, scenarios: rows } }));
  await page.goto(`${base}/earthquake/ground-motion`);
  const panel = page.locator("#ground-scenarios");
  await expect(panel.getByRole("img", { name: /Kayıtlı senaryo medyan PGA/ })).toBeVisible();
  await expect(panel.getByText("R_JB_KM", { exact: true })).toBeVisible();
  await panel.screenshot({ path: info.outputPath("pga-scenario-fixture-only.png") });
  await page.getByLabel("Senaryo kaydı", { exact: true }).selectOption(outside);
  await expect(panel.getByText("OUT_OF_APPLICABILITY_RANGE", { exact: true }).first()).toBeVisible();
  await expect(panel.getByRole("img")).toHaveCount(0);
});
