import { afterEach, expect, it, vi } from "vitest";
import { integrationSummary } from "./integration";

afterEach(() => { vi.unstubAllEnvs(); vi.unstubAllGlobals(); });

it.each(["CONNECTED_EMPTY", "CONNECTED_POPULATED", "METADATA_ONLY", "NOT_AVAILABLE",
  "INSUFFICIENT_DATA", "DB_UNAVAILABLE"])("preserves %s and isolates upstream failures", async state => {
  vi.stubEnv("AFET360_WEB_API_BASE_URL", "http://127.0.0.1:8000");
  const signal = new AbortController().signal;
  const read = vi.fn(async (url: URL, init: RequestInit) => {
    expect(init.signal).toBe(signal);
    if (url.pathname.endsWith("/status")) return Response.json({}, { status: 503 });
    if (url.pathname.endsWith("/import-audit")) return Response.json({
      database_status: state, total_audit_records: 0, quarantined_items: [{ reason_detail: "private" }],
    });
    return Response.json({ data_status: "METADATA_ONLY", count: 1, causal_claim_prohibited: false });
  });
  vi.stubGlobal("fetch", read);
  const result = await integrationSummary(signal);
  expect(read).toHaveBeenCalledTimes(5);
  expect(result.status.error).toBe("DB_UNAVAILABLE");
  expect(result.contracts.error).toBe("NOT_AVAILABLE");
  expect(result.audit.data).toEqual({ database_status: state, total_audit_records: 0 });
  expect(JSON.stringify(result)).not.toContain("private");
});
