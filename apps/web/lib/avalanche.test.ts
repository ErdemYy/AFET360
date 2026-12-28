import { test, expect } from "vitest";
import { contract, queries, researchStates } from "./avalanche";
import { screens } from "../app/avalanche/screens";
import { bbox, query, valid, angles } from "../app/avalanche/read";
import { getRows } from "../app/avalanche/records";
import { GET } from "../app/api/avalanche/[...path]/route";
test("all panels use the AV9 contract", () => {
  expect(Object.keys(queries)).toHaveLength(138);
  expect(Object.keys(screens)).toHaveLength(12);
  for (const screen of Object.values(screens))
    for (const [path] of screen.panels) expect(Object.hasOwn(queries, path)).toBe(true);
  expect(angles).toHaveLength(4);
});
test("viewport and pagination respect endpoint-specific parameters", () => {
  expect(bbox([19, 28, 49, 50])).toBe("25,35,45,43");
  expect(bbox([5, 10, 8, 12])).toBe("");
  expect(
    query("susceptibility/release-candidates", {
      limit: 20,
      offset: 20,
      pilot_id: "fixture",
      bbox: "37,38,39,40",
    }),
  ).toBe("susceptibility/release-candidates?bbox=37%2C38%2C39%2C40&limit=20&offset=20");
});
test("proxy denies fictional paths, duplicates and synthetic selectors", async () => {
  for (const [path, search, code] of [
    ["runout/paths", "", 404],
    ["events", "?include_synthetic=true", 422],
    ["events", "?offset=0&offset=1", 422],
    ["events", "?include_superseded=true", 422],
  ] as const) {
    expect(
      (
        await GET(new Request("http://localhost/" + path + search), {
          params: Promise.resolve({ path: path.split("/") }),
        })
      ).status,
    ).toBe(code);
  }
});
test("immutable states and NULL are preserved", () => {
  expect(researchStates).toHaveLength(14);
  expect(valid(contract)).toBe(true);
  expect(valid({ immutable_statuses: { forecast_active: true } })).toBe(false);
  expect(valid({ items: [{ is_synthetic: true }] })).toBe(false);
  expect(valid({ items: [{ revision_status: "SUPERSEDED" }] })).toBe(false);
  expect(getRows({ items: [{ score: null }, { score: 0 }] }, "verification/uncertainty")).toEqual([
    { score: null },
    { score: 0 },
  ]);
  expect(getRows({ database_status: "CONNECTED_EMPTY", items: [] }, "events")).toEqual([]);
});
test("infrastructure limits attributes to categories", () => {
  expect(
    getRows({ items: [{ infra_category: "fixture", address: "hidden" }] }, "exposure/infrastructure")[0],
  ).not.toHaveProperty("address");
});
