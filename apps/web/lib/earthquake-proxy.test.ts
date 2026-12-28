import { afterEach, expect, it, vi } from "vitest";
import { apiBaseUrl } from "./api";
import { localResearchRequest, proxyResearchTile, tileCoordinates } from "./earthquake-proxy";

const loopback = "http://127.0.0.1:3021";
const request = (headers = {}) => new Request(loopback, { headers: { Host: "127.0.0.1:3021", ...headers } });
afterEach(() => { vi.unstubAllEnvs(); vi.unstubAllGlobals(); });

it("requires an enabled same-origin local research request and a loopback API", () => {
  vi.stubEnv("AFET360_EARTHQUAKE_LOCAL_RESEARCH", "0");
  expect(localResearchRequest(request())).toBe(false);
  vi.stubEnv("AFET360_EARTHQUAKE_LOCAL_RESEARCH", "1");
  expect(localResearchRequest(request({ Origin: loopback }))).toBe(true);
  expect(localResearchRequest(request({ Origin: "https://example.invalid" }))).toBe(false);
  expect(localResearchRequest(request({ "Sec-Fetch-Site": "same-site" }))).toBe(false);
  expect(() => apiBaseUrl("https://example.invalid:18087/")).toThrow();
});

it("validates XYZ coordinates and rejects non-tile paths", () => {
  expect(tileCoordinates(["6", "37", "24.mvt"], "mvt", 4, 14)).toBe("6/37/24.mvt");
  expect(tileCoordinates(["3", "4", "3.mvt"], "mvt", 4, 14)).toBeUndefined();
  expect(tileCoordinates(["6", "64", "24.png"], "png", 4, 11)).toBeUndefined();
  expect(tileCoordinates(["6", "37", "sample.json"], "png", 4, 11)).toBeUndefined();
});

it("forwards only bounded binary bodies under private no-store", async () => {
  const bytes = Uint8Array.from([137, 80, 78, 71]);
  const options = { headers: { "Content-Type": "image/png" } };
  const fetchTile = vi.fn()
    .mockResolvedValueOnce(new Response(bytes, options))
    .mockResolvedValueOnce(new Response(new Uint8Array(1024 * 1024 + 1), options))
    .mockResolvedValueOnce(Response.json({}));
  vi.stubGlobal("fetch", fetchTile);
  const base = new URL("http://127.0.0.1:18087");
  const signal = new AbortController().signal;
  const path = "/api/v1/earthquakes/hazard/rasters/00000000-0000-0000-0000-000000000000/tiles/6/37/24.png";
  const tile = await proxyResearchTile(base, path, "image/png", signal);
  expect(tile.headers.get("cache-control")).toBe("private, no-store");
  expect(new Uint8Array(await tile.arrayBuffer())).toEqual(bytes);
  expect(fetchTile).toHaveBeenCalledWith(new URL(path, base), expect.objectContaining({ redirect: "error", signal }));
  expect((await proxyResearchTile(base, path, "image/png", signal)).status).toBe(502);
  expect((await proxyResearchTile(base, path, "image/png", signal)).status).toBe(502);
});
