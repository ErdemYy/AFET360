import { z } from "zod";

const uuid = z.uuid();
const utc = z.iso.datetime({ offset: true });
const count = z.number().int().nonnegative();
const key = z.string().regex(/^[a-z0-9][a-z0-9_-]{0,95}$/);
const unset = z.number().nullable();
const longitude = z.number().min(-180).max(180);
const latitude = z.number().min(-90).max(90);
const coordinate = z.tuple([longitude, latitude]);
const envelope = z.object({
  official_warning: z.literal(false), official_early_warning: z.literal(false),
  as_of_eligible: z.literal(false), automatic_collection_enabled: z.literal(false),
});
export const atlasEvent = z.object({
  canonical_event_id: uuid, reconciliation_run_id: uuid, origin_time: utc,
  longitude, latitude, magnitude: unset,
  magnitude_type: z.string().nullable(), depth_km: unset, depth_fixed: z.boolean().nullable(),
  preferred_provider: z.string(), provider_count: count, providers_present: z.array(z.string()),
  reconciliation_status: z.string(), review_status: z.string(), canonical_revision_checksum: z.string(),
  source_preference_version: z.string(), reconciliation_algorithm_version: z.string(),
  max_distance_km: unset, max_time_diff_s: unset, max_mag_diff: unset, depth_range_km: unset,
});
export const eventPage = envelope.extend({
  items: z.array(atlasEvent.extend({ snapshot_label: key })).max(100), next_offset: count.max(10_000).nullable(),
  next_cursor: z.string().nullable().optional(), total_filtered_count: count.nullable().optional(),
  applied_filters: z.record(z.string(), z.unknown()).optional(),
});
const aggregate = envelope.pick({ official_warning: true, official_early_warning: true, as_of_eligible: true }).extend({
  total_filtered_count: count, applied_filters: z.record(z.string(), z.unknown()), reconciled: z.boolean(),
});
export const granularities = ["hour", "day", "week", "month", "year"] as const;
export const atlasHistogram = aggregate.extend({
  granularity: z.enum(granularities), interval_convention: z.literal("HALF_OPEN_UTC_[bucket_start,bucket_end)"),
  bucket_count: count, buckets: z.array(z.object({ bucket_start: utc, bucket_end: utc, event_count: count })),
});
export const atlasDensity = aggregate.extend({
  research_only: z.literal(true), cell_size_deg: z.number(), returned_cell_count: count, sum_of_cells: count,
  not_physical_hazard_map: z.literal(true), is_display_aggregation: z.literal(true), truncated: z.boolean(),
  cells: z.array(z.object({
    cell_lon_min: longitude, cell_lon_max: longitude, cell_lat_min: latitude, cell_lat_max: latitude, event_count: count,
  })).max(2500),
});
export const eventDetail = envelope.extend({
  item: atlasEvent.extend({ created_at: utc, preferred_provider_event_id: z.string() }),
});
export const eventProviders = envelope.extend({ item: z.object({
  canonical_event_id: uuid, reconciliation_run_id: uuid, preferred_provider: z.string(),
  preferred_provider_event_id: z.string(), member_identities: z.array(z.string()),
  magnitude_types_present: z.array(z.string()),
}) });
export const providerRecord = envelope.extend({ item: z.object({
  provider: z.enum(["usgs", "emsc"]), provider_event_id: z.string(), origin_time: utc, retrieved_at: utc,
  magnitude: unset, magnitude_type: z.string().nullable(), depth_km: unset, depth_fixed: z.boolean().nullable(),
  latitude, longitude, revision: count, review_status: z.string(),
  horizontal_uncertainty_km: unset, vertical_uncertainty_km: unset, attribution: z.string(),
}) });
export const proximity = envelope.extend({
  source: z.string(),
  proximity: z.object({
    event_id: uuid, nearest_segment_id: uuid.nullable(), distance_km: unset,
    coverage_status: z.string(), method_version: z.string(), distance_metric: z.string(),
    distance_to_coverage_boundary_km: unset, boundary_warning: z.string().nullable(),
    is_3d_fault_plane_distance: z.literal(false), causal_attribution: z.literal("NOT_ESTABLISHED"),
  }).nullable(),
});
const line = z.array(coordinate).min(2);
export const faultMap = z.object({
  type: z.literal("FeatureCollection"),
  metadata: envelope.extend({
    dataset_id: uuid, dataset_code: z.string(), doi: z.string(),
    attribution: z.string(), license_spdx: z.string(), truncated: z.boolean(),
    geometry_mode: z.string(), feature_count: count,
  }),
  features: z.array(z.object({
    type: z.literal("Feature"), id: uuid,
    geometry: z.discriminatedUnion("type", [
      z.object({ type: z.literal("LineString"), coordinates: line }),
      z.object({ type: z.literal("MultiLineString"), coordinates: z.array(line) }),
    ]),
    properties: z.object({
      segment_id: uuid, catalog_id: z.string(), fault_name: z.string().nullable(),
      slip_type: z.string().nullable(), geodesic_length_km: unset, validation_status: z.string(),
    }),
  })).max(500),
});
export const faultDatasets = envelope.extend({ items: z.array(z.object({
  id: uuid, dataset_code: z.string(), dataset_version: z.string(), doi: z.string(),
  retrieved_at: utc, attribution: z.string(), license_spdx: z.string(), method_version: z.string(),
})), next_offset: count.nullable() });
export const faultDetail = envelope.extend({ segment: z.object({
  id: uuid, dataset_id: uuid, catalog_id: z.string(), fault_name: z.string().nullable(),
  slip_type: z.string().nullable(), geodesic_length_km: unset, validation_status: z.string(),
  was_repaired: z.boolean(), is_duplicate_flagged: z.boolean(),
}) });
export const faultProvenance = envelope.extend({
  provenance: z.object({
    id: uuid, dataset_code: z.string(), provenance_ref: z.string().optional(),
    doi: z.string(), attribution: z.string(), license_spdx: z.string(),
    outer_buffer_policy_version: z.string(), pinned_commit_sha: z.string(),
  }),
  geometry_revisions: z.array(z.object({
    geometry_role: z.string(), geometry_type: z.string(), vertex_count: count, crs: z.string(), created_at: utc,
  })),
});

const numeric = z.string().regex(/^-?\d+(?:\.\d+)?$/).transform(Number);
const integer = (max: number) => z.string().regex(/^\d+$/).transform(Number).pipe(count.max(max));
const bbox = z.string().max(100).refine((value) => {
  const parts = value.split(",").map((item) => numeric.safeParse(item));
  if (parts.length !== 4 || parts.some((part) => !part.success)) return false;
  const [west, south, east, north] = parts.map((part) => part.data!);
  return longitude.safeParse(west).success && longitude.safeParse(east).success &&
    latitude.safeParse(south).success && latitude.safeParse(north).success && west < east && south < north;
});
const filterFields = {
  snapshot_label: key, run_id: uuid, bbox: bbox.optional(),
  start: utc.optional(), end: utc.optional(),
  min_magnitude: numeric.pipe(z.number().min(-10).max(15)).optional(),
  max_magnitude: numeric.pipe(z.number().min(-10).max(15)).optional(),
  magnitude_type: z.string().regex(/^[A-Za-z0-9_-]{1,32}$/).optional(),
  min_depth_km: numeric.pipe(z.number().min(-5).max(1000)).optional(),
  max_depth_km: numeric.pipe(z.number().min(-5).max(1000)).optional(),
  unknown_depth: z.enum(["include", "exclude", "only"]).optional(),
  provider: z.enum(["usgs", "emsc", "isc"]).optional(),
  provider_scope: z.enum(["preferred", "any_contributing"]).optional(),
  reconciliation_status: z.enum(["SINGLE_SOURCE", "CONFIRMED_MULTI_SOURCE"]).optional(),
};
const validFilters = ({ start, end, min_magnitude, max_magnitude, min_depth_km, max_depth_km, unknown_depth }: z.infer<typeof atlasFilters>) =>
  (!start || !end || Date.parse(start) < Date.parse(end)) &&
  (min_magnitude === undefined || max_magnitude === undefined || min_magnitude <= max_magnitude) &&
  (min_depth_km === undefined || max_depth_km === undefined || min_depth_km <= max_depth_km) &&
  (unknown_depth !== "only" || (min_depth_km === undefined && max_depth_km === undefined));
const atlasFilters = z.strictObject(filterFields);
export const eventQuery = atlasFilters.extend({
  offset: integer(10_000).optional(), cursor: z.string().regex(/^[A-Za-z0-9_=-]{1,256}$/).optional(),
}).refine(validFilters).refine(({ offset, cursor }) => !offset || !cursor);
export const histogramQuery = atlasFilters.extend({ granularity: z.enum(granularities) }).refine(validFilters);
export const densityQuery = atlasFilters.extend({ cell_size_deg: numeric.pipe(z.number().min(.05).max(1)) }).refine(validFilters);
export const vectorQuery = atlasFilters.omit({ bbox: true }).refine(validFilters);
export const faultQuery = z.strictObject({
  dataset_id: uuid,
  west: numeric.pipe(longitude), east: numeric.pipe(longitude),
  south: numeric.pipe(latitude), north: numeric.pipe(latitude),
}).refine((box) => box.west < box.east && box.south < box.north);
export type AtlasEvent = z.infer<typeof atlasEvent>;
export type AtlasEventPage = z.infer<typeof eventPage>;
export type AtlasFaults = z.infer<typeof faultMap>;
