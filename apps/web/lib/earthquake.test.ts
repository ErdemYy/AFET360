import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { endpoints, overviewSchema, selectSnapshot } from "./earthquake";

const flags = { official_warning: false, official_early_warning: false,
  as_of_eligible: false, automatic_collection_enabled: false };

describe("EQ-8A contract", () => {
  it("uses only frozen OpenAPI GET paths and their declared query parameters", () => {
    const spec = JSON.parse(readFileSync(new URL("../../../docs/earthquake/contracts/earthquake_openapi_eq7.json", import.meta.url), "utf8"));
    expect(spec.openapi).toMatch(/^3\.1\./);
    for (const name of Object.keys(endpoints)) {
      const path = spec.paths[`/api/v1/earthquakes/${name}`];
      expect(Object.keys(path)).toEqual(["get"]);
      expect(path.get.responses["200"].content["application/json"].schema.type).toBe("object");
    }
    for (const endpoint of ["reconciliation/runs", "analytics/runs"]) {
      const params = spec.paths[`/api/v1/earthquakes/${endpoint}`].get.parameters.map(({ name }: { name: string }) => name);
      expect(params).toEqual(expect.arrayContaining(["snapshot_label", "limit"]));
    }
    expect(spec.paths["/api/v1/earthquakes/analytics/completeness"].get.parameters[0].name).toBe("run_id");
  });

  it("fails closed on missing or untrue scientific guarantees", () => {
    expect(endpoints.aois.safeParse({ ...flags, items: [] }).success).toBe(true);
    for (const flag of Object.keys(flags)) {
      expect(endpoints.aois.safeParse({ ...flags, items: [], [flag]: true }).success).toBe(false);
    }
    expect(overviewSchema.safeParse({ checkedAt: "2026-11-27", runs: [] }).success).toBe(false);
  });

  it("rejects an invalid extent and validates the distinct Phase 2D status envelope", () => {
    const area = { key: "sample", version: "test", name: "Sample", crs: "EPSG:4326",
      parent_aoi_key: null, provenance_ref: "test", valid_from: "2026-01-01T00:00:00Z",
      valid_to: null, west: 29, east: 30, north: 38, south: 37 };
    expect(endpoints.aois.safeParse({ ...flags, items: [area] }).success).toBe(true);
    expect(endpoints.aois.safeParse({ ...flags, items: [{ ...area, east: 28 }] }).success).toBe(false);
    expect(endpoints.status.safeParse({ official_warning: false, as_of_eligible: false,
      automatic_collection_enabled: false, afad_record_access: "BLOCKED_RIGHTS_UNKNOWN", last_retrieved_at: null }).success).toBe(true);
  });

  it("keeps explicit selection stable and never fills a missing snapshot from another one", () => {
    const overview = overviewSchema.parse({
      checkedAt: "2026-01-01T00:00:00Z",
      capabilities: { ...flags, phase: "test", capabilities: {
        earthquake_catalogue: { status: "RESEARCH_ONLY", snapshots: ["sample-v1", "sample-v2"], default_frontend_snapshot: "sample-v2" },
      }, source_gates: {}, mandatory_disclaimers: { tr: ["Test"], en: ["Test"] } },
      status: { ...flags, afad_record_access: "BLOCKED_RIGHTS_UNKNOWN", last_retrieved_at: null },
      aois: { ...flags, items: [] }, history: { ...flags, reconciliation_runs: 0, latest_reconciliation_at: null, completeness_analysis_status: "test" },
      acquisitions: { ...flags, items: [], next_offset: null }, providers: { ...flags, items: [] },
      faults: { ...flags, readiness: { sources: [] }, persisted_datasets: 0, persisted_segments: 0 },
      hazard: { ...flags, research_only: true, deterministic_earthquake_prediction: false, psha_status: "test", gmm_version: "test", source_gates: {} },
      runs: [], analyses: [], completeness: [],
    });
    expect(selectSnapshot(overview, "sample-v1")).toMatchObject({ label: "sample-v1", run: undefined, cutoff: null });
    expect(selectSnapshot(overview, "unknown").label).toBe("sample-v2");

    const label = "eq2-aegean-v1";
    const area = { key: "eq-aoi-aegean-v1", version: "test", name: "Aegean", crs: "EPSG:4326" as const,
      parent_aoi_key: null, provenance_ref: "test", valid_from: "2026-01-01T00:00:00Z",
      valid_to: null, west: 25, east: 31.5, north: 41.5, south: 34 };
    overview.capabilities.capabilities.earthquake_catalogue.snapshots = [label];
    overview.aois.items = [area];
    expect(selectSnapshot(overview, label).area).toBeUndefined();
    overview.runs = [{ id: "a6fb645c-5f52-42eb-8b3c-520a73ac7710", snapshot_label: label, canonical_event_count: 10,
      multi_source_canonical_count: 1, ambiguous_pair_count: 0, algorithm_version: "test",
      source_preference_version: "test", output_checksum: "f".repeat(64), provenance_ref: "test", created_at: overview.checkedAt }];
    expect(selectSnapshot(overview, label)).toMatchObject({ area, analysis: undefined, completeness: undefined });
  });
});
