import { afterEach, describe, expect, it, vi } from "vitest";
import { GET } from "../app/api/earthquake/labs/[...path]/route";
import { labEndpoint, labSchemas } from "./earthquake-labs";

const id = "f14fa591-02d9-46ef-bf62-d57b1b8322a0";
const envelope = { official_warning: false, official_early_warning: false, as_of_eligible: false };
const query = (input: string) => new URLSearchParams(input);

afterEach(() => vi.unstubAllEnvs());

describe("local earthquake laboratory boundary", () => {
  it("limits supported routes and requires explicit run or cohort identities", () => {
    expect(labEndpoint(["mfd"], query("run_id=" + id))?.path).toBe("/api/v1/earthquakes/analytics/magnitude-frequency?run_id=" + id);
    expect(labEndpoint(["mfd"], query(""))).toBeUndefined();
    expect(labEndpoint(["mfd"], query(`run_id=${id}&run_id=${id}`))).toBeUndefined();
    expect(labEndpoint(["mfd"], query(`run_id=${id}&limit=500`))).toBeUndefined();
    expect(labEndpoint(["density"], query("snapshot_label=eq2-aegean-v1"))).toBeUndefined();
    expect(labEndpoint(["members", id], query("offset=25"))?.path).toBe(`/api/v1/earthquakes/clustering/clusters/${id}/members?offset=25&limit=25`);
    expect(labEndpoint(["members", ".."], query("offset=25"))).toBeUndefined();
    expect(labEndpoint(["constructor"], query(""))).toBeUndefined();
  });

  it("preserves scientific null and rejects altered flags and invalid positions", () => {
    expect(labSchemas.mfd.parse({ ...envelope, run_id: id, snapshot_label: "snapshot", aoi_code: "area",
      magnitude_type_group: "ML_FAMILY", acquisition_magnitude_floor: null, mfd: null }).mfd).toBeNull();
    const feature = { type: "Feature", id, properties: { cluster_id: id, clustering_run_id: id, cluster_label: 1, event_count: 2 },
      geometry: { type: "Point", coordinates: [181, 38] } };
    const data = { ...envelope, type: "FeatureCollection", causal_attribution: "NOT_ESTABLISHED", count: 1, features: [feature] };
    expect(labSchemas.geo.safeParse(data).success).toBe(false);
    feature.geometry.coordinates[0] = 28;
    expect(labSchemas.geo.safeParse(data).success).toBe(true);
    expect(labSchemas.geo.safeParse({ ...data, official_warning: true }).success).toBe(false);
  });

  it("fails closed without explicit opt-in and for public or forwarded requests", async () => {
    const params = { params: Promise.resolve({ path: ["analysisRuns"] }) };
    const request = (host: string, extra: Record<string, string> = {}) =>
      new Request("http://127.0.0.1:3019/api/earthquake/labs/analysisRuns", { headers: { host, ...extra } });
    vi.stubEnv("AFET360_EARTHQUAKE_LOCAL_RESEARCH", "");
    expect((await GET(request("127.0.0.1:3019"), params)).status).toBe(403);
    vi.stubEnv("AFET360_EARTHQUAKE_LOCAL_RESEARCH", "1");
    expect((await GET(request("example.org"), params)).status).toBe(403);
    expect((await GET(request("127.0.0.1:3019", { "x-forwarded-for": "192.0.2.1" }), params)).status).toBe(403);
    expect((await GET(request("127.0.0.1:3019", { "sec-fetch-site": "cross-site" }), params)).status).toBe(403);
  });
});
