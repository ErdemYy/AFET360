import { z } from "zod";

export const tileLayers = ["provinces", "hydrobasins_l6", "hydrobasins_l8", "hydrorivers"] as const;
export const row = z.record(z.string(), z.unknown());
export const rows = z.array(row);
export const number = z.number().int().nonnegative();
export const page = z.object({ total: number, items: rows });
export const statistics = row.and(z.object({
  persisted_production_source_records: number,
  persisted_historical_event_rows: number,
  confirmed_independent_physical_event_count: number.nullable(),
  canonical_assessment_status: z.string(),
}));
export const analysis = row.and(z.object({
  total_records_in_requested_scope: number,
  analyzed_records: number, unanalyzed_records: number, analysis_row_limit: number,
  is_truncated: z.boolean(), analysis_scope: z.string(), analysis_status: z.string(),
  annual_counts: z.record(z.string(), number), monthly_seasonality: z.record(z.string(), number),
  temporal_scope: z.object({ missing_event_time_count: number }),
}).refine((value) => value.total_records_in_requested_scope === value.analyzed_records + value.unanalyzed_records &&
  value.is_truncated === (value.unanalyzed_records > 0), "Inconsistent analysis scope"));

export const envelope = <T extends z.ZodType>(data: T) => z.object({
  module: z.literal("flood"), api_version: z.string(), phase: z.string(), capability_state: z.string(),
  output_class: z.string(), data_origin: z.string(), generated_at: z.iso.datetime({ offset: true }),
  is_official_warning: z.literal(false), provenance: row, limitations: z.array(z.string()), data,
});
export type Envelope<T> = z.infer<ReturnType<typeof envelope<z.ZodType<T>>>>;
export type Row = z.infer<typeof row>;

const position = z.array(z.number()).min(2);
const geometry = z.discriminatedUnion("type", [
  z.object({ type: z.literal("Point"), coordinates: position }),
  z.object({ type: z.literal("MultiPoint"), coordinates: z.array(position) }),
  z.object({ type: z.literal("LineString"), coordinates: z.array(position) }),
  z.object({ type: z.literal("MultiLineString"), coordinates: z.array(z.array(position)) }),
  z.object({ type: z.literal("Polygon"), coordinates: z.array(z.array(position)) }),
  z.object({ type: z.literal("MultiPolygon"), coordinates: z.array(z.array(z.array(position))) }),
]);
export const feature = z.object({
  type: z.literal("Feature"), id: z.union([z.string(), z.number()]).optional(),
  geometry: geometry.nullable(), properties: row,
});
export const features = z.object({
  type: z.literal("FeatureCollection"), features: z.array(feature), metadata: row.optional(),
});

export function floodUrl(path: string, query: Record<string, string | number> = {}) {
  const search = new URLSearchParams(Object.entries(query).map(([key, value]) => [key, String(value)])).toString();
  return "/api/flood/" + path + (search ? "?" + search : "");
}
export class FloodError extends Error {
  constructor(readonly status: number) { super(`HTTP ${status}`); }
}
export async function floodRead<T>(url: string, schema: z.ZodType<T>, signal: AbortSignal) {
  const response = await fetch(url, { signal, cache: "no-store" });
  if (!response.ok) throw new FloodError(response.status);
  return schema.parse(await response.json());
}
export function eventSymbol(value: Row) {
  if (value.geometry_role === "EVENT_APPROXIMATE_LOCATION" || value.spatial_precision === "APPROXIMATE_POINT") return "approximate";
  if (value.geometry_role === "EVENT_EXACT_LOCATION" || value.spatial_precision === "EXACT_POINT") return "exact";
  return "context";
}
