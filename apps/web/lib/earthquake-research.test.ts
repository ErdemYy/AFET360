import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { plottablePga, researchEndpoint, researchSchemas } from "./earthquake-research";

const flags = { research_only: true, official_warning: false, official_early_warning: false,
  as_of_eligible: false, deterministic_earthquake_prediction: false } as const;
const id = "03b79be5-d25f-4b83-8f38-92367f170d14";
const checksum = "c".repeat(64);
const estimate = {
  site_label: "Fixture reference", distance_km: 15, distance_metric: "R_JB_KM", vs30_m_s: 800,
  site_condition_label: "Fixture", median_pga_g: .12, p16_pga_g: null, p84_pga_g: null, tau_ln: null, phi_ln: null,
  sigma_total_ln: null, unit: "g", applicability_status: "APPLICABLE", note: "Fixture",
};
const scenario = {
  ...flags, scenario_id: id, scenario_key: "fixture", reference_event_label: "Fixture scenario",
  source_provenance: "Fixture snapshot", gmm_version: "fixture", moment_magnitude_mw: 6,
  style_of_faulting: "NORMAL", rupture_geometry_verified: false, is_illustrative_parametric_distances: true,
  distance_metric_required: "R_JB_KM", reference_vs30_m_s: 800, estimates: [estimate],
  scientific_status: "ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO", input_checksum: checksum, disclaimer: "Fixture",
};
const response = (record: typeof scenario) => ({
  ...flags, count: 1, scenarios: [{ id, record_key: record.scenario_key, input_checksum: checksum, scientific_status: record.scientific_status,
    record_payload: record, created_at: "2026-12-01T00:00:00Z" }],
});

describe("ground-motion frozen contract", () => {
  it("uses only contracted GET endpoints and rejects arbitrary routes, queries and limits", () => {
    const openapi = JSON.parse(readFileSync(new URL("../../../docs/earthquake/contracts/earthquake_openapi_eq7.json", import.meta.url), "utf8"));
    for (const name of Object.keys(researchSchemas)) {
      const target = researchEndpoint([name], new URLSearchParams());
      expect(openapi.paths[target?.path.split("?")[0] ?? ""]?.get).toBeDefined();
    }
    expect(researchEndpoint(["scenarios"], new URLSearchParams("limit=900"))).toBeUndefined();
    expect(researchEndpoint(["datasets", "export"], new URLSearchParams())).toBeUndefined();
    expect(researchEndpoint(["toString"], new URLSearchParams())).toBeUndefined();
  });

  it("admits recorded scenario and missing uncertainty while rejecting mismatched or invalid predictions", () => {
    const record = researchSchemas.scenarios.parse(response(scenario));
    const points = plottablePga(record.scenarios[0].record_payload);
    expect(points.map((site) => site.median_pga_g)).toEqual([.12]);
    expect(points[0].sigma_total_ln).toBeNull();
    for (const patch of [{ vs30_m_s: 760 }, { distance_metric: "R_EPI_KM" }, { median_pga_g: 0 }, { unit: "m/s2" }]) {
      expect(researchSchemas.scenarios.safeParse(response({ ...scenario, estimates: [{ ...estimate, ...patch }] })).success).toBe(false);
    }
    expect(researchSchemas.scenarios.safeParse(response({ ...scenario, scientific_status: "OUT_OF_APPLICABILITY_RANGE" })).success).toBe(false);
    expect(researchSchemas.scenarios.safeParse(response({ ...scenario, is_illustrative_parametric_distances: false })).success).toBe(false);
  });

  it("keeps 50-year exceedance metadata distinct from numeric hazard points", () => {
    const curve = { ...flags, curve_id: id, dataset_key: "known", aoi_code: "reference", intensity_measure_type: "PGA",
      unit: "g", reference_vs30_m_s: 800, return_period_years: 475, exceedance_probability_50yr: .1,
      data_status: "METADATA_CONTRACT_ONLY_NO_FABRICATED_PSHA", concept_separation_note: "Fixture" };
    const row = researchSchemas.curves.parse({ ...flags, count: 1, curves: [curve] });
    expect(row.curves[0]).toMatchObject({ exceedance_probability_50yr: .1, return_period_years: 475 });
    expect(row.curves[0]).not.toHaveProperty("points");
    expect(researchSchemas.curves.safeParse({ ...flags, count: 1, curves: [{ ...curve, exceedance_probability_50yr: 1.4 }] }).success).toBe(false);
  });
});
