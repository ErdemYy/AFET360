import { z } from "zod";

const uuid = z.uuid();
const number = z.number();
const nullable = number.nullable();
const count = number.int().nonnegative();
const utc = z.iso.datetime({ offset: true });
const label = z.string().regex(/^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,95}$/);
const dictionary = z.record(z.string(), z.unknown());
const envelope = z.object({
  research_only: z.literal(true), official_warning: z.literal(false),
  official_early_warning: z.literal(false), as_of_eligible: z.literal(false),
});
const point = z.object({ type: z.literal("Point"), coordinates: z.tuple([number.min(-180).max(180), number.min(-90).max(90)]) });
const study = z.object({
  study_type: z.string(), sequence_id: uuid, snapshot_label: label, method_version: z.string(), validity_status: z.string(),
  parameters: dictionary, result_payload: dictionary, input_checksum: z.string(), output_checksum: z.string(), created_at: utc,
});
const curve = z.object({
  id: uuid, aoi_code: label, location_label: label, intensity_measure_type: z.string(), aggregation_type: z.string(),
  aggregation_level: number, source_revision: z.string(), grid_node_latitude: number, grid_node_longitude: number,
  source_model_id: number, unit: z.literal("g"), reference_vs30_m_s: number, source_license: z.string(),
  attribution: z.string(), validation_status: z.string(), acquired_at: utc, dataset_key: z.string(),
});
const currency = z.object({ iml: number.nonnegative(), poe_50yr: number.min(0).max(1) });
const poisson = z.object({
  iml: number.nonnegative(), annual_exceedance_probability: nullable, annual_exceedance_rate: nullable, return_period_years: nullable,
});
const raster = z.object({
  id: uuid, product_key: label, aoi_code: label, intensity_measure_type: z.string(), unit: z.literal("g"),
  return_period_years_nominal: number, return_period_years_exact: number, reference_vs30_m_s: number,
  native_resolution_deg: number, crs: z.string(), min_value: number, max_value: number, nodata_value: number,
  source_license: z.string(), source_revision: z.string(), attribution: z.string(), acquired_at: utc,
});
export const imts = ["PGA", "SA_0_2S", "SA_1_0S"] as const;
export const aftershockBins = ["DAILY_1D", "THREE_DAY_3D", "SIX_HOUR_6H"] as const;
export const integrationSchemas = {
  tinti: envelope.extend({ estimator: z.string(), estimates: z.array(z.object({
    analysis_run_id: uuid, snapshot_label: label, magnitude_type_group: z.string(), algorithm_version: z.string(),
    mc_used: nullable, bin_width: number, sample_count: count, b_value: nullable, scientific_status: z.string(),
    uncertainty: z.object({ b_value_ci95_lower: nullable.optional(), b_value_ci95_upper: nullable.optional(),
      aki_utsu_b_value_reference: nullable.optional() }),
  })) }),
  temporalMc: envelope.extend({ windows: z.array(z.object({
    id: uuid, analysis_run_id: uuid, snapshot_label: label, window_start: utc, window_end: utc,
    window_convention: z.string(), estimator: z.string(), is_overlapping: z.literal(false),
    sample_count: count, estimated_mc: nullable, uncertainty_mc: nullable, validity_status: z.string(), coverage_limitation: z.string(),
  })) }),
  clusterPoints: envelope.extend({
    type: z.literal("FeatureCollection"), clustering_run_id: uuid, snapshot_label: label,
    total_matched: count, returned_count: count, next_offset: count.nullable(), missing_geometry_count: count,
    features: z.array(z.object({ type: z.literal("Feature"), geometry: point, properties: z.object({
      canonical_event_id: uuid, cluster_id: uuid.nullable(), point_role: z.string(), membership_type: z.string(),
      magnitude: nullable, depth_km: nullable, origin_time: utc,
    }) })).max(250),
  }),
  clusterDetails: envelope.extend({
    cluster_id: uuid, clustering_run_id: uuid, snapshot_label: label, member_count: count,
    magnitude_distribution: dictionary, depth_distribution_km: dictionary, temporal_extent: dictionary,
    fault_proximity_2d_surface_km: dictionary,
  }),
  afterMembers: envelope.extend({
    sequence_id: uuid, snapshot_label: label, next_offset: count.nullable(), returned_count: count,
    total_matched: count, total_candidate_count: count, total_eligible_count: count,
    mainshock: z.object({ canonical_event_id: uuid, latitude: nullable, longitude: nullable, magnitude: number, origin_time: utc }),
    selection_parameters: z.object({ spatial_radius_km: number, mc_threshold: number }),
    members: z.array(z.object({ canonical_event_id: uuid,
      eligibility_status: z.enum(["ELIGIBLE", "EXCLUDED_BELOW_MC", "EXCLUDED_MISSING_MAGNITUDE"]),
      latitude: number, longitude: number, magnitude: nullable, depth_km: nullable, elapsed_days: number, origin_time: utc })).max(250),
  }),
  observed: envelope.extend({
    sequence_id: uuid, snapshot_label: label, magnitude_threshold: number, total_eligible_events: count,
    window_start_days: number, window_end_days: number, rate_unit: z.literal("events_per_day"),
    bins: z.array(z.object({ bin_start_days: number, bin_end_days: number, bin_start_utc: utc, bin_end_utc: utc,
      event_count: count, observed_rate_per_day: number, exposure_duration_days: number })),
  }),
  stai: envelope.extend({ study }),
  uncertainty: envelope.extend({ sequence_id: uuid, studies: z.array(study).max(2) }),
  products: envelope.extend({
    source_revision: z.string(), source_license: z.string(), attribution: z.string(),
    dois: z.object({ technical_report: z.string(), output_datasets: z.string() }),
    products: z.array(z.object({ api_imt: z.string(), intensity_measure_type: z.enum(imts), availability_status: z.string(),
      return_period_years_nominal: number, return_period_years_exact: number, annual_exceedance_probability: number,
      persisted_curve_count_for_imt: count, persisted_rasters: z.array(dictionary) })),
  }),
  curves: envelope.extend({ total_count: count, curves: z.array(curve).max(24) }),
  curve: envelope.extend({ curve: curve.extend({
    curve_points: z.array(currency).max(100), derived_poisson_points: z.array(poisson).max(100), limitations: z.string(),
  }) }),
  rasters: envelope.extend({ count, rasters: z.array(raster).max(50) }),
  tilejson: envelope.extend({
    id: uuid, bounds: z.tuple([number, number, number, number]), minzoom: count.min(3).max(11), maxzoom: z.literal(11),
    legend: z.object({ stops: z.array(z.object({ value_g: number, rgb: z.tuple([count.max(255), count.max(255), count.max(255)]) })) }),
  }),
  sample: envelope.extend({
    raster_id: uuid, requested_lat: number, requested_lon: number, unit: z.literal("g"), sample: dictionary,
  }),
  lineage: envelope.extend({
    link_policy: z.literal("STRICT_FK_AND_MANIFEST_IDENTITY_ONLY_NO_AOI_INFERENCE"),
    lineage: z.array(z.object({
      snapshot_label: label, reconciliation_run_id: uuid, reconciliation_algorithm_version: z.string(),
      canonical_event_count: count, lineage_status: z.string(), acquisition_runs: z.array(dictionary),
      restricted_sources: z.array(dictionary), downstream_scientific_runs: z.record(z.string(), z.array(uuid)),
    })).max(3),
  }),
} as const;

export type IntegrationKey = keyof typeof integrationSchemas;
export type IntegrationData<K extends IntegrationKey> = z.infer<(typeof integrationSchemas)[K]>;
const page = z.string().regex(/^(0|[1-9]\d{0,3}|10000)$/).optional();
const empty = z.strictObject({});
const analysis = z.strictObject({ analysis_run_id: uuid, snapshot_label: label });
const coordinate = (limit: number) => z.string().regex(/^-?\d+(?:\.\d+)?$/).transform(Number).pipe(number.min(-limit).max(limit));
const endpoints = {
  tinti: ["analytics/tinti-mulargia", analysis, 10],
  temporalMc: ["analytics/temporal-completeness", analysis, 100],
  clusterPoints: ["clustering/runs/:id/members-geojson", z.strictObject({ offset: page, include_noise: z.enum(["true","false"]).optional(), only_noise: z.literal("true").optional(), cluster_id: uuid.optional() }), 250],
  clusterDetails: ["clustering/clusters/:id/details", empty],
  afterMembers: ["aftershocks/sequences/:id/members", z.strictObject({ offset: page, eligibility: z.enum(["eligible","excluded","all"]).optional() }), 250],
  observed: ["aftershocks/sequences/:id/observed-series", z.strictObject({ bin_granularity: z.enum(aftershockBins) })],
  stai: ["aftershocks/sequences/:id/stai", empty],
  uncertainty: ["aftershocks/sequences/:id/uncertainty", empty],
  products: ["hazard/products", empty],
  curves: ["hazard/numerical-curves", z.strictObject({ offset: page, imt: z.enum(imts).optional(),
    aoi: label.optional(), location_label: label.optional(), aggregation_type: z.enum(["arithmetic","ordinal"]).optional() }), 24],
  curve: ["hazard/numerical-curves/:id", empty],
  rasters: ["hazard/rasters", empty, 24],
  tilejson: ["hazard/rasters/:id/tilejson", empty],
  sample: ["hazard/rasters/:id/sample", z.strictObject({ lat: coordinate(90), lon: coordinate(180) })],
  lineage: ["provenance/lineage", z.strictObject({ snapshot_label: label })],
} as const satisfies Record<IntegrationKey, readonly [string, z.ZodType, number?]>;

export function integrationEndpoint(parts: string[], search: URLSearchParams) {
  const [name, id] = parts;
  if (!Object.hasOwn(endpoints, name) || search.size !== new Set(search.keys()).size) return;
  const key = name as IntegrationKey;
  const [template, schema, limit] = endpoints[key];
  const hasId = template.includes(":id");
  if (parts.length !== (hasId ? 2 : 1) || (hasId && !uuid.safeParse(id).success) ||
    !schema.safeParse(Object.fromEntries(search)).success) return;
  if (limit) search.set("limit", String(limit));
  const path = template.replace(":id", id ?? "");
  return { path: `/api/v1/earthquakes/${path}${search.size ? `?${search}` : ""}`, schema: integrationSchemas[key] };
}
