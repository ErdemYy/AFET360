import { ZodError, type ZodType } from "zod";
import { apiBaseUrl, request, UpstreamStatusError } from "../../../../lib/api";
import { endpoints, overviewSchema } from "../../../../lib/earthquake";
import { localResearchRequest } from "../../../../lib/earthquake-proxy";
import contract from "../../../../../../docs/earthquake/contracts/earthquake_openapi_eq_be4.json";

const headers = { "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff" };
const readOnlyEndpoints = Object.entries(contract.paths)
  .filter(([path, methods]) => path.startsWith("/api/v1/earthquakes/") && "get" in methods).length;

export async function GET(incoming: Request) {
  if (!localResearchRequest(incoming)) {
    return Response.json({ error: "unavailable" }, { status: 403, headers });
  }
  const timeout = AbortSignal.timeout(7_000);
  const pending = new AbortController();
  const signal = AbortSignal.any([incoming.signal, timeout, pending.signal]);
  try {
    const base = apiBaseUrl(process.env.AFET360_EARTHQUAKE_API_URL);
    const read = <T>(endpoint: keyof typeof endpoints, schema: ZodType<T>, params?: URLSearchParams) =>
      request(base, `/api/v1/earthquakes/${endpoint}${params ? `?${params}` : ""}`, schema, signal)
        .then(({ data }) => data);
    const [capabilities, status, aois, history, acquisitions, providers, faults, hazard] = await Promise.all([
      read("capabilities", endpoints.capabilities),
      read("status", endpoints.status),
      read("aois", endpoints.aois),
      read("historical/readiness", endpoints["historical/readiness"]),
      read("historical/snapshots", endpoints["historical/snapshots"], new URLSearchParams({ limit: "100" })),
      read("providers/readiness", endpoints["providers/readiness"]),
      read("faults/readiness", endpoints["faults/readiness"]),
      read("hazard/readiness", endpoints["hazard/readiness"]),
    ]);
    const labels = capabilities.capabilities.earthquake_catalogue.snapshots;
    if (labels.length > 10) return Response.json({ error: "invalid" }, { status: 502, headers });
    const snapshots = await Promise.all(labels.map(async (label) => {
      const params = new URLSearchParams({ snapshot_label: label, limit: "1" });
      // Each frozen label resolves to the newest persisted immutable run.
      const [reconciliation, analytics] = await Promise.all([
        read("reconciliation/runs", endpoints["reconciliation/runs"], params),
        read("analytics/runs", endpoints["analytics/runs"], params),
      ]);
      const run = reconciliation.items[0];
      const analysis = analytics.items[0];
      if ([run, analysis].some((entry) => entry && entry.snapshot_label !== label)) {
        throw new TypeError("Snapshot label mismatch");
      }
      if (!analysis) return { run, analysis };
      const result = await read("analytics/completeness", endpoints["analytics/completeness"],
        new URLSearchParams({ run_id: analysis.id }));
      if (result.run_id !== analysis.id || result.snapshot_label !== label ||
          result.aoi_code !== analysis.aoi_code || result.magnitude_type_group !== analysis.magnitude_type_group) {
        throw new TypeError("Completeness identity mismatch");
      }
      return { run, analysis, result };
    }));
    const data = overviewSchema.parse({
      checkedAt: new Date().toISOString(), readOnlyEndpoints, capabilities, status, aois, history, acquisitions, providers, faults, hazard,
      runs: snapshots.flatMap(({ run }) => run ? [run] : []),
      analyses: snapshots.flatMap(({ analysis }) => analysis ? [analysis] : []),
      completeness: snapshots.flatMap(({ result }) => result ? [result] : []),
    });
    return Response.json(data, { headers });
  } catch (error) {
    if (timeout.aborted) return Response.json({ error: "timeout" }, { status: 504, headers });
    if (error instanceof ZodError || error instanceof SyntaxError ||
        (error instanceof TypeError && error.message.endsWith("mismatch"))) {
      return Response.json({ error: "invalid" }, { status: 502, headers });
    }
    if (error instanceof UpstreamStatusError && error.status < 500 && error.status !== 429) {
      return Response.json({ error: "upstream" }, { status: 502, headers });
    }
    return Response.json({ error: "unavailable" }, { status: 503, headers });
  } finally {
    pending.abort();
  }
}
