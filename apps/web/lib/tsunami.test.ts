import { expect, it } from "vitest";
import { GET } from "../app/api/tsunami/[...path]/route";
import { parseResponse, queries, state, year, records } from "./tsunami";
import { screens } from "../app/tsunami/screens";
import { query } from "../app/tsunami/read";
import { observations } from "../app/tsunami/charts";
it("maps each TS9 endpoint exactly once", () => {
  const paths = Object.values(screens).flatMap((x) => x.panels.map((y) => y[0]));
  expect(Object.keys(screens)).toHaveLength(12);
  expect(paths).toHaveLength(60);
  expect(paths.sort()).toEqual(Object.keys(queries).sort());
});
it("keeps missing, zero and negative readings distinct", () => {
  const sample = {
    series_id: "test",
    observed_at_utc: "2000-01-01T00:00:00Z",
    raw_sea_level_m: -2,
    predicted_astronomical_tide_m: null,
    residual_sea_level_anomaly_m: null,
    missing_observation: false,
    quality_flag: null,
    station_datum: null,
  };
  expect(
    observations(
      [
        sample,
        { ...sample, missing_observation: true },
        { ...sample, raw_sea_level_m: null },
        { ...sample, raw_sea_level_m: 0 },
      ],
      "raw_sea_level_m",
    ).map((x) => x.v),
  ).toEqual([-2, 0]);
  expect(state(null)).toBe("NULL");
  expect(state(0)).toBeUndefined();
  expect(year(-300)).toBe("300 BCE");
  expect(year(42)).toBe("42 CE");
});
it("rejects conflicting flags and preserves non-persisted catalogue entries", () => {
  const data = {
    database_status: "CONNECTED_EMPTY",
    forecast_active: false,
    official_tsunami_warning: false,
    validated_inundation_prediction: false,
    items: [{ id: "test" }],
  };
  expect(records(parseResponse(data))).toEqual(data.items);
  expect(() => parseResponse({ ...data, forecast_active: true })).toThrow();
  expect(() => parseResponse({ ...data, items: [null] })).toThrow();
});
it("keeps geometry parameters scoped and blocks invalid proxy requests", async () => {
  expect(query("coastal-segments", 0, "25,35,45,43")).toContain("bbox=");
  expect(query("overview", 0, "25,35,45,43")).toBe("overview");
  for (const [path, search, status] of [
    ["overview", "?bbox=0", 422],
    ["constructor", "", 404],
    ["sources", "?limit=1&limit=2", 422],
  ] as const)
    expect(
      (
        await GET(new Request("http://localhost/" + path + search), {
          params: Promise.resolve({ path: [path] }),
        })
      ).status,
    ).toBe(status);
});
