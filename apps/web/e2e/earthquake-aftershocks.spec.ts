import { expect, test } from "@playwright/test";
import { aftershockSchemas } from "../lib/earthquake-aftershocks";

const base = process.env.AFET360_EQ_E2E_URL;
const prefix = `${base}/api/earthquake/labs/aftershocks`;
const pageUrl = `${base}/earthquake/aftershocks`;
test.skip(!base, "Set AFET360_EQ_E2E_URL to the local research frontend.");

test("live model and cohort selection shows persisted scope and research boundaries", async ({ page, request }) => {
  const list = aftershockSchemas.sequences.parse(await (await request.get(`${prefix}/sequences`)).json());
  expect(list.count).toBeGreaterThan(0);
  await page.goto(pageUrl);
  const selector = page.getByLabel("Artçı deprem dizisi ve kohort");
  await expect(selector.locator("option")).toHaveCount(list.count);
  const models = page.locator("#aftershock-models");
  await expect(models.getByRole("img", { name: /Tarihsel Omori–Utsu uyumu/ })).toBeVisible();
  await expect(models.getByText("Kayıtlı yöntem notu")).toBeVisible();
  await expect(page.locator(".aftershock-identity")).toContainText("UTC");
  await expect(page.getByText("Gözlenen artçı zaman serisi", { exact: true })).toBeVisible();
  await expect(page.locator("#aftershock-boundaries")).toContainText("PUBLIC_SERVING_FAIL_CLOSED_REQUIRED");
  await expect(page.locator("#aftershock-boundaries")).toContainText("ISC 2023–2026 bülten gecikmesi");

  const observed = new Set<string>();
  for (const row of list.sequences) {
    await selector.selectOption(row.id);
    await models.getByRole("button", { name: /^ETAS/ }).click();
    const query = new URLSearchParams({ sequence_key: row.sequence_key });
    const etas = aftershockSchemas.etas.parse(await (await request.get(`${prefix}/etas?${query}`)).json());
    const run = etas.runs.find((run) => run.snapshot_label === row.snapshot_label);
    if (!run) continue;
    observed.add(run.scientific_status);
    await expect(models.locator(`[data-scientific-status="${run.scientific_status}"]`)).toBeVisible();
    if (run.scientific_status === "REJECTED_SUPERCRITICAL") {
      await expect(models.getByText(/Süperkritik uyum reddedildi/)).toBeVisible();
      await expect(page.getByRole("table", { name: "Ayrıştırma çalışmaları" })).toBeVisible();
    }
    await models.getByRole("button", { name: /^Poisson/ }).click();
    await expect(models.getByRole("heading", { name: "Homojen Poisson tabanı" })).toBeVisible();
    await models.getByRole("button", { name: /^Båth/ }).click();
    await expect(models.getByText("Büyüklük farkı ΔM")).toBeVisible();
  }
  expect([...observed]).toEqual(expect.arrayContaining(["VALID_SUBCRITICAL", "REJECTED_SUPERCRITICAL", "INSUFFICIENT_SAMPLE"]));
  const map = page.getByRole("region", { name: "Dizi haritası" });
  await map.scrollIntoViewIfNeeded();
  await expect(map.locator(".maplibregl-canvas")).toBeVisible();
  await map.getByRole("checkbox", { name: "GEM yüzey fay izleri" }).check();
  await expect(map.getByText(/CC-BY-SA-4.0/)).toBeVisible({ timeout: 15_000 });
});

test("live localhost BFF restricts scope, methods and origin", async ({ request }) => {
  const response = await request.get(`${prefix}/sequences`);
  expect(response.ok()).toBe(true);
  expect(response.headers()["cache-control"]).toContain("no-store");
  expect((await request.get(`${prefix}/sequences`, { headers: { "Sec-Fetch-Site": "cross-site" } })).status()).toBe(403);
  expect((await request.get(`${prefix}/sequences`, { headers: { "X-Forwarded-For": "192.0.2.1" } })).status()).toBe(403);
  expect((await request.post(`${prefix}/sequences`)).status()).toBe(405);
  expect((await request.get(`${prefix}/omori?sequence_key=a&limit=9000`)).status()).toBe(422);
  expect((await request.get(`${prefix}/export`)).status()).toBe(422);
});

test("live responsive review with keyboard, language and theme", async ({ page }, info) => {
  test.setTimeout(145_000);
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const [width, height] of [[1920, 1080], [1440, 900], [1280, 800], [768, 900], [390, 844], [320, 760]]) {
    await page.setViewportSize({ width, height });
    await page.goto(pageUrl);
    const selector = page.getByLabel("Artçı deprem dizisi ve kohort");
    const chart = page.getByRole("img", { name: /Tarihsel Omori–Utsu uyumu/ });
    await expect(chart).toBeVisible();
    await expect(page.locator("html")).toHaveAttribute("lang", "tr");
    await expect(page.locator(".eq-aftershock")).toHaveAttribute("data-theme", "dark");
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
    await page.screenshot({ path: info.outputPath(`aftershocks-tr-dark-${width}.png`) });
    if (width === 390 || width === 1440) {
      const model = page.getByRole("button", { name: /^ETAS/ });
      await model.focus();
      await page.keyboard.press("Enter");
      await expect(model).toBeFocused();
      await expect(model).toHaveAttribute("aria-pressed", "true");
      await selector.focus();
      await page.keyboard.press("ArrowDown");
      await expect(selector).toBeFocused();
      await expect(chart).toBeVisible();
      await page.getByRole("button", { name: "Dili İngilizceye değiştir" }).click();
      await page.getByRole("button", { name: "Light theme" }).click();
      await expect(page.locator("html")).toHaveAttribute("lang", "en");
      await expect(page.locator(".eq-aftershock")).toHaveAttribute("data-theme", "light");
      await expect(page.getByRole("img", { name: /Historical Omori–Utsu fit/ })).toBeVisible();
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      await page.screenshot({ path: info.outputPath(`aftershocks-en-light-${width}.png`) });
      await page.getByRole("button", { name: "Dark theme" }).click();
      await page.getByRole("button", { name: "Switch language to Turkish" }).click();
    }
  }
  expect(errors).toEqual([]);
});

test("fixture states distinguish unavailable, invalid and empty inventory", async ({ page }) => {
  const path = "**/labs/aftershocks/sequences";
  await page.route(path, (route) => route.fulfill({ status: 503, json: { error: "unavailable" } }));
  await page.goto(pageUrl);
  await expect(page.getByText("Yerel araştırma API’sine erişilemiyor.")).toBeVisible();
  await page.unroute(path);
  await page.route(path, (route) => route.fulfill({ json: { count: 0, sequences: [] } }));
  await page.getByRole("button", { name: "Tekrar dene" }).click();
  await expect(page.getByText(/Bilimsel veri sözleşmesi veya kayıt kimliği geçersiz/)).toBeVisible();
  await page.unroute(path);
  await page.route(path, async (route) => {
    const response = await route.fetch();
    const data = aftershockSchemas.sequences.parse(await response.json());
    await route.fulfill({ json: { ...data, count: 0, sequences: [] } });
  });
  await page.getByRole("button", { name: "Tekrar dene" }).click();
  await expect(page.getByText(/Seçili veri kesitinde kayıtlı dizi yok/)).toBeVisible();
});

test("fixture delays a previous cohort response without replacing the active comparison", async ({ page, request }) => {
  const data = aftershockSchemas.sequences.parse(await (await request.get(`${prefix}/sequences`)).json());
  const [previous, next] = [...data.sequences].sort((a, b) => b.eligible_aftershock_count - a.eligible_aftershock_count);
  let release!: () => void;
  const held = new Promise<void>((resolve) => { release = resolve; });
  const previousOmori = (url: URL) => url.pathname.endsWith("/aftershocks/omori") && url.searchParams.get("sequence_key") === previous.sequence_key;
  await page.route(previousOmori, async (route) => {
    await held;
    await route.continue().catch(() => undefined);
  });
  await page.route("**/labs/aftershocks/evaluations?**", async (route) => {
    const key = new URL(route.request().url()).searchParams.get("sequence_key");
    if (key !== next.sequence_key) return route.continue();
    const id = "e5b47a9a-eaac-49ff-95bd-02099466872c";
    const flags = {
      research_only: true, official_warning: false, official_early_warning: false,
      as_of_eligible: false, deterministic_earthquake_prediction: false,
    };
    const shared = { sequence_key: key, snapshot_label: next.snapshot_label, algorithm_version: "fixture", train_event_count: 12,
      eval_event_count: 8, best_model_by_ll: "OMORI_UTSU", input_checksum: "f".repeat(64) };
    await route.fulfill({ json: { ...flags, count: 1, evaluations: [{ ...shared, id, created_at: "2026-11-30T09:00:00Z",
      evaluation_payload: { ...shared, ...flags, evaluation_id: id, mc_threshold: next.mc_threshold,
        evaluation_mode: "RETROSPECTIVE_CHRONOLOGICAL_HOLDOUT", fixed_origin_multistep_forecast: false,
        etas_evaluation_semantics: "CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD", train_window_days: [0.1, 30], eval_window_days: [30, 90],
        poisson_eval_ll: -40, omori_eval_ll: -24, etas_eval_ll: null, omori_igpe_vs_poisson: 2, etas_igpe_vs_poisson: null,
        limitations: "Fixture only" } }] } });
  });
  try {
    const oldRequest = page.waitForRequest((candidate) => previousOmori(new URL(candidate.url())));
    await page.goto(pageUrl);
    await oldRequest;
    const select = page.getByLabel("Artçı deprem dizisi ve kohort");
    await select.selectOption(next.id);
    const comparison = page.locator("#aftershock-evaluation");
    await expect(comparison.getByText("(30; 90] gün", { exact: true })).toBeVisible();
    await expect(comparison.getByRole("row", { name: /Poisson -40 0/ })).toBeVisible();
    await expect(comparison.getByRole("row", { name: /ETAS — — Geçerli/ })).toBeVisible();
    release();
    await expect(select).toHaveValue(next.id);
    await expect(comparison.getByText("Fixture only")).toBeVisible();
  } finally {
    release();
  }
});
