import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { eventPage, eventQuery, faultQuery, proximity } from "./earthquake-atlas";

const identity = "21d78722-8d7c-5dd4-9c81-c1f533e7f239";
const scientific = {
  official_warning: false, official_early_warning: false, as_of_eligible: false, automatic_collection_enabled: false,
};

describe("atlas contracts", () => {
  it("uses the frozen event query and bounds only where supported", () => {
    const contract = JSON.parse(readFileSync(new URL("../../../docs/earthquake/contracts/earthquake_openapi_eq_be4.json", import.meta.url), "utf8"));
    const names = (path: string) => contract.paths[`/api/v1/earthquakes/${path}`].get.parameters.map(({ name }: { name: string }) => name);
    expect(names("canonical-events")).toEqual(expect.arrayContaining([...Object.keys(eventQuery.shape), "limit"]));
    expect(names("faults/geojson")).toEqual(expect.arrayContaining([...Object.keys(faultQuery.shape), "geometry_mode", "limit"]));
    const query = { snapshot_label: "test-v1", run_id: identity, offset: "0" };
    expect(eventQuery.safeParse(query).success).toBe(true);
    expect(eventQuery.safeParse({ ...query, cursor: "a_b-1", bbox: "25.2,35,28,38", min_depth_km: "2", provider_scope: "any_contributing" }).success).toBe(true);
    for (const extra of [{ west: "25" }, { bbox: "179,35,-179,38" }, { offset: "10001" }, { cursor: "invalid/value" },
      { min_depth_km: "12", max_depth_km: "3" }, { min_magnitude: "6", max_magnitude: "5" },
      { start: "2026-11-26T00:00:00Z", end: "2026-11-25T00:00:00Z" }]) {
      expect(eventQuery.safeParse({ ...query, ...extra }).success).toBe(false);
    }
    expect(faultQuery.safeParse({ dataset_id: identity, west: "28", east: "25", south: "35", north: "38" }).success).toBe(false);
  });

  it("keeps empty pagination and unknown proximity explicit", () => {
    expect(eventPage.parse({ ...scientific, items: [], next_offset: null }).items).toEqual([]);
    expect(proximity.safeParse({ ...scientific, source: "PERSISTED", proximity: null }).success).toBe(true);
    expect(eventPage.safeParse({ ...scientific, official_warning: true, items: [], next_offset: null }).success).toBe(false);
    expect(eventPage.safeParse({ ...scientific, items: [], next_offset: 10001 }).success).toBe(false);
  });
});
