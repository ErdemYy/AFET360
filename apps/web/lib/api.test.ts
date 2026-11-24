import { afterEach, describe, expect, it, vi } from "vitest";
import { getStatus } from "./api";

const localUrl = "http://127.0.0.1:8000";
const systemInfo = {
  name: "AFET360", version: "0.1.0", api_version: "v1",
  environment: "test", checked_at: "2026-01-01T00:00:00Z",
};

function syntheticBackend(status: number, readiness: unknown) {
  vi.stubGlobal("fetch", vi.fn(async (url: URL) => {
    if (url.pathname === "/health/ready") return Response.json(readiness, { status });
    if (url.pathname.endsWith("/info")) return Response.json(systemInfo);
    return Response.json([{ id: "wildfire_forecasting", status: "NOT_IMPLEMENTED" }]);
  }));
}

afterEach(() => vi.unstubAllGlobals());

describe("backend status adapter using synthetic test responses", () => {
  it("validates a healthy response", async () => {
    syntheticBackend(200, { status: "AVAILABLE", postgres: "AVAILABLE", postgis: "AVAILABLE" });
    await expect(getStatus(localUrl)).resolves.toMatchObject({
      backend: "AVAILABLE", readiness: { postgres: "AVAILABLE" },
    });
  });

  it("keeps the backend available when its database is down", async () => {
    syntheticBackend(503, { status: "DEGRADED", postgres: "UNAVAILABLE", postgis: "NOT_CHECKED" });
    await expect(getStatus(localUrl)).resolves.toMatchObject({
      backend: "AVAILABLE", readiness: { status: "DEGRADED" },
    });
  });

  it("rejects malformed readiness", async () => {
    syntheticBackend(200, { status: "AVAILABLE", postgres: "UNAVAILABLE", postgis: "AVAILABLE" });
    await expect(getStatus(localUrl)).resolves.toMatchObject({ backend: "UNAVAILABLE" });
  });

  it("masks connectivity errors", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new Error("private connection details")));
    const status = await getStatus(localUrl);
    expect(status.backend).toBe("UNAVAILABLE");
    expect(JSON.stringify(status)).not.toContain("private connection details");
  });

  it("rejects a non-loopback address without making a request", async () => {
    const mock = vi.fn();
    vi.stubGlobal("fetch", mock);
    await expect(getStatus("https://example.com")).resolves.toMatchObject({ backend: "UNAVAILABLE" });
    expect(mock).not.toHaveBeenCalled();
  });
});
