import { z } from "zod";
import { apiBaseUrl, request, UpstreamStatusError } from "./api";

const state = z.enum(["CONNECTED_POPULATED", "CONNECTED_EMPTY", "DB_UNAVAILABLE",
  "METADATA_ONLY", "NOT_AVAILABLE", "INSUFFICIENT_DATA"]);
const count = z.number().int().nonnegative();
const coordinate = z.number().finite();
const registry = z.object({
  data_status: state, national_province_count: count,
  turkey_wgs84_bbox: z.tuple([coordinate, coordinate, coordinate, coordinate]),
  profiles: z.array(z.object({ module: z.string(), valid_data_scope: z.string() })),
});
const readiness = z.object({
  data_status: state,
  hazards: z.array(z.object({
    hazard: z.string(), model_readiness: z.string(), calibration_status: z.string(),
    forecast_active: z.literal(false), official_warning: z.literal(false),
  })),
});

export async function integrationSummary(signal: AbortSignal) {
  async function read<T>(path: string, schema: z.ZodType<T>) {
    try {
      const base = apiBaseUrl(process.env.AFET360_WEB_API_BASE_URL);
      const { data } = await request(base, "/api/v1/integration/" + path, schema, signal);
      return { data };
    } catch (error) {
      return { error: error instanceof UpstreamStatusError && error.status === 503
        ? "DB_UNAVAILABLE" : "NOT_AVAILABLE" };
    }
  }
  // Only expose counts. Import journal and quarantine details stay on the server.
  const [status, geography, models, contracts, audit] = await Promise.all([
    read("status", z.object({ database_status: state, phase: z.string() })),
    read("geography/registry", registry),
    read("model-readiness", readiness),
    read("cross-hazard/contracts", z.object({ data_status: state, count, causal_claim_prohibited: z.literal(true) })),
    read("import-audit?limit=1", z.object({ database_status: state, total_audit_records: count })),
  ]);
  return { status, geography, models, contracts, audit, checked: new Date().toISOString() };
}
