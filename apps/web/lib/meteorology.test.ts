import { afterEach, describe, expect, it, vi } from "vitest";
import { GET } from "../app/api/meteorology/[...path]/route";
import { parseResult } from "./meteorology";

const request = (path: string) => new Request("http://127.0.0.1:3437/api/meteorology/" + path);
const context = (...path: string[]) => ({ params: Promise.resolve({ path }) });

afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

describe("meteorology API boundary", () => {
  it("encodes a namespaced station UID and keeps synthetic observations excluded", async () => {
    vi.stubEnv("AFET360_WEB_API_BASE_URL", "http://127.0.0.1:8437");
    const upstream = vi.fn(async () => Response.json({
      database_status: "CONNECTED_EMPTY", items: [], next_offset: null, offset: 0, limit: 12, total_count: 0,
    }));
    vi.stubGlobal("fetch", upstream);
    const result = await GET(request("stations/ghcn%3ATUM00017060/observations?include_synthetic=true&limit=12"),
      context("stations", "ghcn:TUM00017060", "observations"));
    expect(result.status).toBe(200);
    expect(upstream).toHaveBeenCalledWith(new URL("http://127.0.0.1:8437/api/v1/meteorology/stations/ghcn%3ATUM00017060/observations?include_synthetic=false&limit=12"),
      expect.objectContaining({ redirect: "error" }));
    expect(await result.json()).toMatchObject({ database_status: "CONNECTED_EMPTY", items: [] });
  });

  it("rejects unregistered paths, path traversal and duplicate query fields", async () => {
    const upstream = vi.fn();
    vi.stubGlobal("fetch", upstream);
    expect((await GET(request("convective/overview"), context("convective", "overview"))).status).toBe(404);
    expect((await GET(request("stations"), context("stations", ".."))).status).toBe(404);
    expect((await GET(request("stations?limit=12&limit=24"), context("stations"))).status).toBe(422);
    expect(upstream).not.toHaveBeenCalled();
  });

  it("preserves numeric zero and NULL in API records", () => {
    const data = { database_status: "CONNECTED_POPULATED", items: [{ value: 0 }, { value: null }],
      next_offset: null, offset: 0, limit: 12, total_count: 2 };
    expect(parseResult("verification/pairs", data)).toEqual(data);
  });
});
