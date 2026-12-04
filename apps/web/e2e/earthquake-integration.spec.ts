import { expect, test, type APIRequestContext } from "@playwright/test";

const base = process.env.AFET360_EQ_E2E_URL;
test.skip(!base, "Requires the persistent local earthquake runtime and frontend.");
const snapshot = "eq4-mugla-offshore-lowmag-v2";
const a = "/api/earthquake/atlas/";
const l = "/api/earthquake/labs/";
const i = l + "integration/";

async function live(request: APIRequestContext, path: string) {
  const response = await request.get(base + path);
  expect(response.status(), path).toBe(200);
  expect(response.headers()["cache-control"], path).toBe("private, no-store");
  return response.json();
}

test("Atlas totals, keyset pages, temporal and spatial reconciliation and capped binary tiles", async ({ request, page }) => {
  const overview = await live(request, "/api/earthquake/overview");
  expect(overview.readOnlyEndpoints).toBe(82);
  const run = overview.runs.find((row: { snapshot_label: string }) => row.snapshot_label === snapshot);
  const scope = new URLSearchParams({ snapshot_label: snapshot, run_id: run.id });
  const first = await live(request, a + "events?" + scope);
  expect(first.total_filtered_count).toBe(run.canonical_event_count);
  const next = await live(request, a + "events?" + scope + "&cursor=" + first.next_cursor);
  const ids = new Set(first.items.map((row: { canonical_event_id: string }) => row.canonical_event_id));
  expect(next.items.every((row: { canonical_event_id: string }) => !ids.has(row.canonical_event_id))).toBe(true);
  const q = scope + "&bbox=27,36,29,38&provider=emsc&provider_scope=any_contributing&min_depth_km=2&max_depth_km=30";
  const filtered = await live(request, a + "events?" + q);
  expect(filtered.total_filtered_count).toBeGreaterThan(100);
  expect(filtered.total_filtered_count).toBeLessThan(first.total_filtered_count);
  const timeline = await live(request, a + "histogram?" + q + "&granularity=month");
  expect(timeline.reconciled).toBe(true);
  expect(timeline.buckets.reduce((sum: number, row: { event_count: number }) => sum + row.event_count, 0)).toBe(filtered.total_filtered_count);
  const density = await live(request, a + "density?" + q + "&cell_size_deg=0.25");
  expect(density.not_physical_hazard_map && density.reconciled).toBe(true);
  expect(density.sum_of_cells).toBe(filtered.total_filtered_count);
  const mvt = await request.get(base + a + "tiles/6/37/24.mvt?" + scope);
  expect(mvt.status()).toBe(200);
  expect(mvt.headers()["content-type"]).toBe("application/vnd.mapbox-vector-tile");
  expect(mvt.headers()["x-afet360-zoom-feature-cap"]).toBe("500");
  expect((await mvt.body()).length).toBeGreaterThan(0);
  await page.goto(base + "/earthquake/atlas?snapshot=" + snapshot);
  const layer = page.getByLabel("Harita katmanı", { exact: true });
  await layer.selectOption("density");
  await expect(page.locator(".atlas-legend")).toContainText("Olay / hücre");
  await Promise.all([
    page.waitForResponse(response => response.url().includes("/atlas/tiles/") && response.ok()),
    layer.selectOption("tiles"),
  ]);
  await expect(page.getByText(/Karolardan çizilen benzersiz olay/)).toHaveText(/benzersiz olay\s+[1-9]/);
});

test("Persisted seismicity, clustering, aftershock cohort and lineage contracts", async ({ request }) => {
  const overview = await live(request, "/api/earthquake/overview");
  const runs = await live(request, l + "clusterRuns?include_approximate=true");
  const approximate = runs.runs.find((row: { configuration_payload: { approximation_status: string } }) =>
    row.configuration_payload.approximation_status === "APPROXIMATE_SPARSE_KNN_MST");
  expect(approximate.event_count).toBe(11026);
  const noise = await live(request, i + "clusterPoints/" + approximate.id + "?only_noise=true");
  expect(noise.total_matched).toBe(approximate.noise_count);
  expect(noise.features).toHaveLength(250);
  expect(noise.next_offset).toBe(250);
  const clusterList = await live(request, l + "clusters?run_id=" + approximate.id);
  const detail = await live(request, i + "clusterDetails/" + clusterList.clusters[0].id);
  expect(detail.clustering_run_id).toBe(approximate.id);
  const models = await live(request, l + "faults?snapshot_label=eq2-aegean-v1&aoi_code=eq-aoi-aegean-v1");
  expect(models.studies.map((row: { study_payload: { null_model_type: string } }) => row.study_payload.null_model_type))
    .toContain("HOMOGENEOUS_SPATIAL_POISSON");
  for (const analysis of overview.analyses) {
    const query = new URLSearchParams({ analysis_run_id: analysis.id, snapshot_label: analysis.snapshot_label });
    const estimate = await live(request, i + "tinti?" + query);
    expect(estimate.estimates).toHaveLength(1);
    expect(estimate.estimates[0].analysis_run_id).toBe(analysis.id);
    const windows = await live(request, i + "temporalMc?" + query);
    expect(windows.windows.every((window: { is_overlapping: boolean }) => !window.is_overlapping)).toBe(true);
  }
  const sequences = (await live(request, l + "aftershocks/sequences")).sequences;
  expect(sequences).toHaveLength(5);
  expect(new Set(sequences.map((row: { mainshock_event_id: string }) => row.mainshock_event_id)).size).toBe(4);
  const samos = sequences.find((row: { sequence_key: string }) => row.sequence_key === "2020_Samos_Izmir_M3.5_R70km_v2");
  const members = await live(request, i + "afterMembers/" + samos.id + "?eligibility=all");
  expect(members.total_eligible_count).toBe(186);
  for (const bin of ["DAILY_1D", "THREE_DAY_3D", "SIX_HOUR_6H"]) {
    const observed = await live(request, i + "observed/" + samos.id + "?bin_granularity=" + bin);
    expect(observed.total_eligible_events).toBeLessThanOrEqual(186);
    expect(observed.bins.reduce((sum: number, row: { event_count: number }) => sum + row.event_count, 0)).toBe(observed.total_eligible_events);
    expect(observed.window_end_days).toBe(bin === "SIX_HOUR_6H" ? 14 : 90);
  }
  const diagnostic = await live(request, i + "stai/" + samos.id);
  expect(diagnostic.study.validity_status).toBe("EMPIRICAL_DIAGNOSTIC_ONLY");
  const modelsSamos = await live(request, i + "uncertainty/" + samos.id);
  expect(modelsSamos.studies.find((row: { study_type: string }) => row.study_type === "OMORI_JOINT_UNCERTAINTY").result_payload.curve_band).toHaveLength(25);
  const lineage = await live(request, i + "lineage?snapshot_label=" + snapshot);
  expect(lineage.lineage[0].lineage_status).toBe("VERIFIED_LINK");
  expect(lineage.lineage[0].restricted_sources[0].redistribution_scope).toMatch(/LOCAL_RESEARCH_ONLY|FAIL_CLOSED/);
});

test("ESHM20 product separation, binary PNG and selected cell contracts", async ({ request, page }) => {
  const products = await live(request, i + "products");
  expect(products.products).toHaveLength(6);
  const catalogue = await live(request, i + "curves");
  expect(catalogue.total_count).toBe(252);
  expect(catalogue.curves).toHaveLength(24);
  const sa = await live(request, i + "curves?imt=SA_1_0S&aggregation_type=ordinal");
  expect(sa.curves[0].intensity_measure_type).toBe("SA_1_0S");
  const { curve } = await live(request, i + "curve/" + sa.curves[0].id);
  expect(curve.curve_points).toHaveLength(25);
  expect(curve.derived_poisson_points).toHaveLength(25);
  const { rasters } = await live(request, i + "rasters");
  expect(rasters).toHaveLength(8);
  const raster = rasters[0];
  const tilejson = await live(request, i + "tilejson/" + raster.id);
  expect(tilejson.legend.stops).toHaveLength(5);
  const tile = await request.get(base + i + "hazard-tile/" + raster.id + "/6/37/24.png");
  expect(tile.status()).toBe(200);
  expect(tile.headers()["content-type"]).toBe("image/png");
  expect((await tile.body()).subarray(0, 8).toString("hex")).toBe("89504e470d0a1a0a");
  const sample = await live(request, i + "sample/" + raster.id + "?lat=0&lon=0");
  expect(sample.sample.is_nodata).toBe(true);
  expect(sample.sample.value).toBeNull();
  await Promise.all([
    page.waitForResponse(response => response.url().includes("/integration/hazard-tile/") && response.ok()),
    page.goto(base + "/earthquake/ground-motion"),
  ]);
  await page.getByLabel(/Yer hareketi ölçüsü|Intensity measure/).selectOption("SA_1_0S");
  await expect(page.getByRole("status").filter({ hasText: /SA\[1\.00s\]/ })).toBeVisible();
  await expect(page.locator("#eshm20-products figure")).toBeVisible();
});

test("Research responses reject disallowed methods, sites and invalid tile parameters", async ({ request }) => {
  expect((await request.post(base + i + "products")).status()).toBe(405);
  expect((await request.get(base + i + "products", { headers: { Origin: "https://example.invalid" } })).status()).toBe(403);
  expect((await request.get(base + i + "products?" + "q".repeat(2100))).status()).toBe(422);
  expect((await request.get(base + i + "sample/not-a-uuid?lat=91&lon=0")).status()).toBe(422);
  expect((await request.get(base + i + "curves?imt=unsupported")).status()).toBe(422);
});
