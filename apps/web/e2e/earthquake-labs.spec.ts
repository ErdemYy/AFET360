import { expect, test } from "@playwright/test";

const base = process.env.AFET360_EQ_E2E_URL;
test.skip(!base, "Set AFET360_EQ_E2E_URL to the local research frontend.");

test("live seismicity uses the selected run, cohort and scientific missing states", async ({ page }) => {
  await page.goto(`${base}/earthquake/seismicity`);
  await expect(page.getByRole("heading", { name: "Sismisite Laboratuvarı", exact: true })).toBeVisible();
  const mfd = page.locator("#magnitude-frequency");
  await expect(mfd.getByRole("img")).toBeVisible();
  await expect(page.locator("#gutenberg-richter")).toContainText("CENSORED_THRESHOLD_ONLY");
  await expect(page.locator("#completeness")).toContainText("LEFT_CENSORED");
  await expect(page.locator("#spatial-mc")).toContainText("UNCLASSIFIED_NO_VERIFIED_COASTLINE");
  await expect(page.locator("#depth")).toContainText("Sabitleme durumu bilinmeyen");
  await expect(page.locator("#rate").getByRole("img")).toBeVisible();
  await expect(page.locator("#intervals")).toContainText("Medyan");
  const run = page.getByLabel("Araştırma çalışması");
  await expect(run.locator("option")).toHaveCount(3);
  const old = await run.inputValue();
  await run.selectOption({ index: 1 });
  await expect(run).not.toHaveValue(old);
  await expect(mfd.getByRole("img")).toBeVisible();
  await expect(page.locator(".lab-run-summary")).toContainText("eq4-mugla-offshore-lowmag-v1");
  await page.getByRole("link", { name: "Mekânsal Kümelendirme", exact: true }).click();
  await expect(page).toHaveURL(/clustering\?snapshot=eq4-mugla-offshore-lowmag-v1/);
  await expect(page.getByText("Bu veri kesitinde yayımlanabilir kayıtlı çalışma yok.")).toBeVisible();
});

test("live clustering preserves selection, true membership pagination and scoped studies", async ({ page }) => {
  await page.goto(`${base}/earthquake/clustering`);
  await expect(page.locator("#cluster-method")).toContainText("ST_DBSCAN");
  await expect(page.locator("#scientific-clusters .maplibregl-canvas")).toBeVisible();
  await expect(page.locator("#stability")).toContainText("spatial_eps_km:25.0->27.5");
  await expect(page.locator("#density")).toContainText("0,007459");
  await expect(page.locator("#moran")).toContainText("0,1335");
  await expect(page.locator("#fault-association")).toContainText("SPATIALLY_RESTRICTED_RANDOMIZATION");
  await page.getByText("Küme üyeleri", { exact: true }).click();
  await expect(page.getByRole("table", { name: "Küme üye kayıtları" }).locator("tbody tr")).toHaveCount(25);
  const first = await page.getByRole("table", { name: "Küme üye kayıtları" }).locator("tbody tr").first().textContent();
  await page.getByRole("button", { name: "Sonraki üyeler" }).click();
  await expect(page.getByRole("table", { name: "Küme üye kayıtları" }).locator("tbody tr").first()).not.toHaveText(first ?? "");
  await expect(page.getByRole("button", { name: "Önceki üyeler" })).toBeVisible();
  await page.getByLabel("Araştırma çalışması").selectOption({ label: await page.getByLabel("Araştırma çalışması").locator("option").filter({ hasText: "Tam Prim HDBSCAN" }).innerText() });
  await expect(page.locator("#cluster-method")).toContainText("EXACT_PRIM_MST");
  await expect(page.locator("#stability")).toContainText("NOT_PERSISTED_IN_DB");
  await expect(page.locator("#fault-association")).toContainText("NOT_PERSISTED_IN_DB");
});

test("a delayed laboratory result cannot replace an active run", async ({ page, request }) => {
  const { items } = await (await request.get(`${base}/api/earthquake/labs/analysisRuns`)).json();
  const previous = items[0].id as string;
  const next = items[1].id as string;
  const nextResult = await (await request.get(`${base}/api/earthquake/labs/mfd?run_id=${next}`)).json();
  let release!: () => void;
  const delayed = new Promise<void>((resolve) => { release = resolve; });
  const previousPath = (url: URL) => url.pathname.endsWith("/labs/mfd") && url.searchParams.get("run_id") === previous;
  await page.route(previousPath, async (route) => {
    await delayed;
    await route.continue().catch(() => undefined);
  });
  try {
    const started = page.waitForRequest((candidate) => previousPath(new URL(candidate.url())));
    await page.goto(`${base}/earthquake/seismicity`);
    await started;
    await page.getByLabel("Araştırma çalışması").selectOption(next);
    const panel = page.locator("#magnitude-frequency");
    await expect(panel.getByRole("img")).toBeVisible();
    const sample = new Intl.NumberFormat("tr").format(nextResult.mfd.sample_count);
    const sampleMetric = panel.locator(".lab-metrics dd").getByText(sample, { exact: true });
    await expect(sampleMetric).toBeVisible();
    release();
    await expect(sampleMetric).toBeVisible();
    await expect(page.getByLabel("Araştırma çalışması")).toHaveValue(next);
  } finally {
    release();
  }
});

test("live labs remain responsive in both languages and themes", async ({ page }, info) => {
  test.setTimeout(145_000);
  const sizes = [[1920, 1080], [1440, 900], [1280, 800], [768, 900], [390, 844], [320, 760]];
  const problems: string[] = [];
  page.on("pageerror", (error) => problems.push(error.message));
  await page.emulateMedia({ reducedMotion: "reduce" });
  for (const name of ["seismicity", "clustering"]) {
    for (const [width, height] of sizes) {
      await page.setViewportSize({ width, height });
      await page.goto(`${base}/earthquake/${name}`);
      await expect(page.locator(name === "seismicity" ? "#magnitude-frequency figure" : "#scientific-clusters .maplibregl-canvas")).toBeVisible();
      await expect(page.locator("html")).toHaveAttribute("lang", "tr");
      await expect(page.locator(".eq-lab")).toHaveAttribute("data-theme", "dark");
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(width);
      if (name === "clustering") {
        await expect(page.locator("#scientific-clusters .lab-map-frame")).toHaveAttribute("data-map-status", /ready|fallback/, { timeout: 16_000 });
      }
      if (name === "clustering" && width < 1280) await page.locator("#scientific-clusters").scrollIntoViewIfNeeded();
      await page.screenshot({ path: info.outputPath(`${name}-tr-dark-${width}.png`) });
      if (width === 1440 || width === 390) {
        await page.getByRole("button", { name: "Dili İngilizceye değiştir" }).click();
        await page.getByRole("button", { name: "Light theme" }).click();
        await expect(page.locator("html")).toHaveAttribute("lang", "en");
        await expect(page.locator(".eq-lab")).toHaveAttribute("data-theme", "light");
        await page.screenshot({ path: info.outputPath(`${name}-en-light-${width}.png`) });
        await page.getByRole("button", { name: "Dark theme" }).click();
        await page.getByRole("button", { name: "Switch language to Turkish" }).click();
      }
    }
  }
  expect(problems).toEqual([]);
});

test("live Atlas renders approved Copernicus Terrarium tiles in 3D", async ({ page, request }, info) => {
  const manifest = await request.get(`${base}/api/research/terrain/display/manifest`);
  expect(manifest.ok()).toBe(true);
  test.skip((await manifest.json()).status !== "DISPLAY_READY", "Approved real terrain catalog is unavailable.");
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto(`${base}/earthquake/atlas?snapshot=eq4-mugla-offshore-lowmag-v2`);
  const mode = page.getByRole("button", { name: "3B arazi" });
  await expect(mode).toBeEnabled();
  await expect(page.locator(".atlas-stage")).toHaveAttribute("data-map-state", /ready|fallback/);
  const tile = page.waitForResponse((response) => response.url().includes("/terrain/tiles/dem-terrarium/") && response.ok());
  await mode.click();
  const response = await tile;
  expect(response.headers()["content-type"]).toContain("image/png");
  expect((await response.body()).length).toBeGreaterThan(200);
  await expect(mode).toHaveAttribute("aria-pressed", "true");
  await expect(page.getByText("3B arazi · Muğla pilotu")).toBeVisible();
  await expect(page.locator(".atlas-attribution")).toContainText("Copernicus");
  await page.locator(".atlas-stage").screenshot({ path: info.outputPath("atlas-mugla-terrain-3d.png") });
});
