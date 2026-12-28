import { afterEach, describe, expect, it, vi } from "vitest";
import { analysis, envelope, eventSymbol, floodRead, floodUrl, statistics } from "./flood";
import { floodTarget } from "./flood-proxy";

afterEach(() => vi.unstubAllGlobals());

describe("Flood read contracts", () => {
  it("keeps persisted rows, source records and unassessed canonical count distinct", () => {
    const data = { persisted_historical_event_rows: 2, persisted_production_source_records: 3,
      confirmed_independent_physical_event_count: null, canonical_assessment_status: "UNVERIFIED_CANONICAL_INDEPENDENCE" };
    expect(statistics.parse(data)).toEqual(data);
    expect(statistics.safeParse({ ...data, persisted_production_source_records: "3" }).success).toBe(false);
  });

  it("validates truncation accounting", () => {
    const data = { total_records_in_requested_scope: 2001, analyzed_records: 2000, unanalyzed_records: 1,
      analysis_row_limit: 2000, is_truncated: true, analysis_scope: "LIVE", analysis_status: "CLUSTERING_NOT_RUN",
      annual_counts: {}, monthly_seasonality: {}, temporal_scope: { missing_event_time_count: 1 } };
    expect(analysis.safeParse(data).success).toBe(true);
    expect(analysis.safeParse({ ...data, unanalyzed_records: 0 }).success).toBe(false);
    expect(analysis.safeParse({ ...data, is_truncated: false }).success).toBe(false);
  });

  it("keeps uncertainty visible in event symbology", () => {
    expect(eventSymbol({ geometry_role: "COARSE_REGION_POLYGON" })).toBe("context");
    expect(eventSymbol({ spatial_precision: "APPROXIMATE_POINT" })).toBe("approximate");
    expect(eventSymbol({ spatial_precision: "EXACT_POINT" })).toBe("exact");
    expect(eventSymbol({ spatial_precision: null })).toBe("context");
  });

  it("does not render a warning payload as a research envelope", () => {
    expect(envelope(statistics).safeParse({ module: "flood", is_official_warning: true }).success).toBe(false);
  });

  it("retains status and passes a cancellable signal to each read", async () => {
    const controller = new AbortController();
    const request = vi.fn().mockResolvedValue(new Response(null, { status: 413 }));
    vi.stubGlobal("fetch", request);
    const path = floodUrl("events", { source_id: "abc&x=other" });
    await expect(floodRead(path, envelope(statistics), controller.signal)).rejects.toMatchObject({ status: 413 });
    expect(request).toHaveBeenCalledWith("/api/flood/events?source_id=abc%26x%3Dother", { signal: controller.signal, cache: "no-store" });
    const cancel = vi.fn();
    controller.signal.addEventListener("abort", cancel);
    controller.abort();
    expect(cancel).toHaveBeenCalledOnce();
  });
});

describe("Flood proxy allowlist", () => {
  it("permits supported query keys and bounded map endpoints", () => {
    expect(floodTarget(["events"], new URLSearchParams("offset=25&source_id=cems"))).toBe("events");
    expect(floodTarget(["map", "tiles", "hydrorivers", "5", "20", "12.mvt"], new URLSearchParams())).toBe("map/tiles/hydrorivers/5/20/12.mvt");
    expect(floodTarget(["map", "geojson", "hydrorivers"], new URLSearchParams("bbox=26,36,44,42"))).toBe("map/geojson/hydrorivers");
  });

  it("rejects unsupported resources, duplicate parameters and unbounded large geometry", () => {
    const emptyQuery = new URLSearchParams();
    expect(floodTarget(["map", "tiles", "hydrorivers", "15", "20", "12.mvt"], emptyQuery)).toBe(404);
    expect(floodTarget(["events", "offline-raw"], new URLSearchParams("raw=true"))).toBe(422);
    expect(floodTarget(["sources", "../secrets"], emptyQuery)).toBe(404);
    expect(floodTarget(["raw", "dfo"], emptyQuery)).toBe(404);
    expect(floodTarget(["events"], new URLSearchParams("limit=1&limit=2"))).toBe(422);
    expect(floodTarget(["map", "geojson", "hydrorivers"], emptyQuery)).toBe(422);
  });
});
