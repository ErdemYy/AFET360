import { describe, expect, it, vi } from "vitest";
import { GET } from "../app/api/live/[...path]/route";
import { translator } from "../app/workspace/strings";
import {
  LiveApiError,
  buildLiveUrl,
  downsampleMinMax,
  formatBytes,
  formatDurationSeconds,
  liveErrorMessage,
  liveStatusLabel,
  statusTone,
} from "./live";

describe("live client helpers", () => {
  it("builds query URLs omitting empty values", () => {
    expect(buildLiveUrl("earthquakes", { min_magnitude: 2.5, offset: 0, source_id: "" })).toBe(
      "/api/live/earthquakes?min_magnitude=2.5&offset=0",
    );
    expect(buildLiveUrl("/status")).toBe("/api/live/status");
  });

  it("preserves exact global minimum and maximum when downsampling large series", () => {
    const points = Array.from({ length: 500 }, (_, i) => ({
      ts: 1_700_000_000_000 + i * 60_000,
      iso: new Date(1_700_000_000_000 + i * 60_000).toISOString(),
      value: i === 123 ? -9.876 : i === 387 ? 42.123 : Math.sin(i / 10),
    }));
    const ds = downsampleMinMax(points, 80);
    expect(ds.length).toBeLessThanOrEqual(82);
    expect(Math.min(...ds.map((p) => p.value))).toBe(-9.876);
    expect(Math.max(...ds.map((p) => p.value))).toBe(42.123);
    expect(ds[0].ts).toBe(points[0].ts);
    expect(ds[ds.length - 1].ts).toBe(points[points.length - 1].ts);
  });

  it("formats TR/EN status labels, tones, bytes, durations, and HTTP errors", () => {
    const tr = translator("tr");
    const en = translator("en");
    expect(liveStatusLabel(tr, "BLOCKED_FAIL_CLOSED")).toContain("Kilitli");
    expect(liveStatusLabel(en, "STOPPED_CONFIG_DISABLED")).toContain("Config Disabled");
    expect(statusTone("FRESH")).toBe("good");
    expect(statusTone("STALE")).toBe("limited");
    expect(statusTone("EXPIRED")).toBe("danger");
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2048)).toBe("2.0 KiB");
    expect(formatDurationSeconds(90, en)).toBe("2 min");
    expect(liveErrorMessage(en, new LiveApiError(404, "not found"))).toContain("404");
    expect(liveErrorMessage(en, new LiveApiError(422, "bad param"))).toContain("422");
    expect(liveErrorMessage(en, new LiveApiError(503, "db down"))).toContain("503");
  });
});

describe("live BFF proxy allowlist and redaction", () => {
  it("rejects non-allowlisted routes with 404 and unknown query params with 422", async () => {
    const r404 = await GET(new Request("http://127.0.0.1:3000/api/live/admin/trigger"), {
      params: Promise.resolve({ path: ["admin", "trigger"] }),
    });
    expect(r404.status).toBe(404);

    const r422 = await GET(new Request("http://127.0.0.1:3000/api/live/status?inject=1"), {
      params: Promise.resolve({ path: ["status"] }),
    });
    expect(r422.status).toBe(422);
  });

  it("allows observation revisions dynamic route and strips private fields", async () => {
    const prevBase = process.env.AFET360_WEB_API_BASE_URL;
    process.env.AFET360_WEB_API_BASE_URL = "http://127.0.0.1:18082";
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          data_status: "CONNECTED_POPULATED",
          observation_id: 42,
          raw_payload: { secret: "must-strip" },
          file_path: "/tmp/private",
          items: [],
        }),
        { status: 200, headers: { "content-type": "application/json" } },
      ),
    );
    try {
      const res = await GET(new Request("http://127.0.0.1:3000/api/live/observations/42/revisions?limit=10"), {
        params: Promise.resolve({ path: ["observations", "42", "revisions"] }),
      });
      expect(res.status).toBe(200);
      const body = (await res.json()) as Record<string, unknown>;
      expect(body.observation_id).toBe(42);
      expect(body.raw_payload).toBeUndefined();
      expect(body.file_path).toBeUndefined();
    } finally {
      fetchMock.mockRestore();
      if (prevBase === undefined) delete process.env.AFET360_WEB_API_BASE_URL;
      else process.env.AFET360_WEB_API_BASE_URL = prevBase;
    }
  });
});
