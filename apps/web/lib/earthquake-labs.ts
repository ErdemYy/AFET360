import { z } from "zod";
import { endpoints as overview } from "./earthquake";

const uuid = z.uuid();
const number = z.number();
const count = number.int().nonnegative();
const text = z.string().min(1);
const date = z.iso.datetime({ offset: true });
const sha = z.string().regex(/^[0-9a-f]{64}$/i);
const lon = number.min(-180).max(180);
const lat = number.min(-90).max(90);
const config = z.record(z.string(), z.json());
const envelope = {
  official_warning: z.literal(false), official_early_warning: z.literal(false), as_of_eligible: z.literal(false),
};
const catalog = { snapshot_label: text, aoi_code: text };
const scoped = { ...envelope, ...catalog, run_id: uuid };
const lineage = { input_checksum: sha, output_checksum: sha, created_at: date };
const cohort = { ...catalog, start_time: date, end_time: date, magnitude_type_group: text, reconciliation_policy: text };
const clusterEnvelope = { ...envelope, causal_attribution: z.literal("NOT_ESTABLISHED") };
const pagination = { next_offset: count.nullable() };
const window = { count, limit: count, offset: count };

export const analysisRun = z.object({
  id: uuid, cohort_id: text, ...cohort, ...lineage, observation_years: number.nonnegative(),
  acquisition_magnitude_floor: number.nullable(), depth_policy: text, total_records: count, eligible_records: count,
  excluded_records: count, ...envelope,
});
export const clusterRun = z.object({
  id: uuid, ...cohort, ...lineage, provider_cohort: text, magnitude_threshold: number.nullable(), mc_status: text,
  algorithm: text, algorithm_version: text, scientific_status: text, event_count: count, cluster_count: count,
  noise_count: count, noise_ratio: number.min(0).max(1), configuration_payload: config,
});
const estimate = {
  method: z.enum(["MAXC", "MBS", "GFT_90", "GFT_95"]), estimated_mc: number.nullable(),
  acquisition_magnitude_floor: number.nullable(), effective_analysis_threshold: number.nullable(),
  censoring_status: text, method_validity: text, sample_count_above_mc: count.nullable(),
};
const cell = z.object({
  analysis_run_id: uuid, cell_id: text, grid_version: text, aoi_code: text, west: lon, east: lon, south: lat, north: lat,
  sample_count: count, analysis_method: text, mc_estimate: number.nullable(), mc_status: text, censoring_status: text,
  b_value: number.nullable(), b_ci95_lower: number.nullable(), b_ci95_upper: number.nullable(), b_status: text,
  boundary_effect: text, land_offshore_class: text, provenance_ref: text,
}).refine((v) => v.west < v.east && v.south < v.north);
const cluster = z.object({
  id: uuid, clustering_run_id: uuid, cluster_label: number.int(), event_count: count, core_count: count,
  border_count: count, temporal_start: date.nullable(), temporal_end: date.nullable(), duration_days: number.nullable(),
  centroid_lat: lat, centroid_lon: lon, spatial_radius_km: number.nullable(), max_magnitude: number.nullable(),
  mean_magnitude: number.nullable(), mean_membership_strength: number.nullable(), persistence: number.nullable(),
  stability_status: text,
});
const uncertainty = z.object({
  ci95_lower: number.nullable().optional(), ci95_upper: number.nullable().optional(),
  block_bootstrap_ci95_lower: number.nullable().optional(), block_bootstrap_ci95_upper: number.nullable().optional(),
  sampling_unit: text.optional(), bootstrap_replicates: count.optional(), valid_replicates: count.optional(),
  failed_replicates: count.optional(), analytic_se: number.nullable().optional(),
  mc_sensitivity_b_min: number.nullable().optional(), mc_sensitivity_b_max: number.nullable().optional(),
}).nullable();
const study = { ...catalog, id: uuid, input_checksum: sha, created_at: date, scientific_status: text };

export const labSchemas = {
  areas: overview.aois,
  analysisRuns: z.object({ ...envelope, ...pagination, items: z.array(analysisRun) }),
  mfd: z.object({ ...scoped, magnitude_type_group: text, acquisition_magnitude_floor: number.nullable(), mfd: z.object({
    snapshot_label: text, magnitude_type_group: text, observation_years: number.nonnegative(),
    bin_width: number.positive(), sample_count: count, inferred_rounding_increment: number.nullable().optional(),
    bins: z.array(z.object({ bin_center: number, bin_lower: number, bin_upper: number, cumulative_count: count, incremental_count: count })),
  }).nullable() }),
  mc: z.object({ ...scoped, magnitude_type_group: text, estimates: z.array(z.object({
    ...estimate, analysis_run_id: uuid, algorithm_version: text, uncertainty_mc: number.nullable(),
    parameters: config, selection_reason: text.nullable(), failure_reason: text.nullable(),
  })) }),
  spatial: z.object({ ...envelope, ...pagination, items: z.array(cell) }),
  temporal: z.object({ ...envelope, ...pagination, items: z.array(z.object({
    ...catalog, ...estimate, run_id: uuid, start_time: date, end_time: date, magnitude_type_group: text, eligible_records: count,
  })) }),
  gr: z.object({ ...scoped, estimate: z.object({
    analysis_run_id: uuid, algorithm_version: text, magnitude_type_group: text, bin_width: number.positive(),
    acquisition_magnitude_floor: number.nullable(), mc_used: number.nullable(), censoring_status: text,
    sample_count: count, observation_years: number, b_value: number.nullable(), b_value_tinti_mulargia: number.nullable().optional(), a_value_cumulative: number.nullable(),
    a_value_annualized: number.nullable(), annual_rate_above_mc: number.nullable(), uncertainty,
    scientific_status: text, failure_reason: text.nullable(),
  }) }),
  depth: z.object({ ...scoped, depth_distribution: z.object({
    total_events: count, null_depth_count: count, fixed_depth_count: count, measured_depth_count: count,
    negative_depth_count: count, unknown_fixed_status_count: count, measured_median_km: number.nullable(),
    measured_mean_km: number.nullable(), measured_p10_km: number.nullable(), measured_p90_km: number.nullable(),
    histogram_bins: z.array(z.object({ depth_min_km: number, depth_max_km: number.nullable(), count })),
  }).nullable() }),
  rate: z.object({ ...scoped, seismicity_rate: z.object({
    snapshot_label: text, aoi_code: text, magnitude_type_group: text, magnitude_threshold: number.nullable(),
    annual_series: z.array(z.object({ period_label: text, period_start: date, period_end: date, event_count: count,
      duration_years: number.nonnegative(), events_per_year: number.nullable(), is_partial_period: z.boolean() })),
  }).nullable() }),
  intervals: z.object({ ...scoped, inter_event_time: z.object({
    event_count: count, interval_count: count, min_seconds: number.nullable(), max_seconds: number.nullable(),
    mean_seconds: number.nullable(), median_seconds: number.nullable(), p90_seconds: number.nullable(),
    magnitude_threshold: number.nullable(), zero_or_subsecond_intervals: count,
  }).nullable() }),
  clusterRuns: z.object({ ...clusterEnvelope, ...window, runs: z.array(clusterRun) }),
  clusterRun: z.object({ ...clusterEnvelope, run: clusterRun }),
  clusters: z.object({ ...clusterEnvelope, ...window, clusters: z.array(cluster) }),
  members: z.object({ ...clusterEnvelope, ...window, cluster_id: uuid, members: z.array(z.object({
    cluster_id: uuid, clustering_run_id: uuid, event_id: uuid, is_noise: z.literal(false), point_role: text,
    membership_strength: number.nullable(), core_distance_km: number.nullable(),
  })) }),
  geo: z.object({ ...clusterEnvelope, type: z.literal("FeatureCollection"), count, features: z.array(z.object({
    type: z.literal("Feature"), id: uuid, geometry: z.object({ type: z.literal("Point"), coordinates: z.tuple([lon, lat]) }),
    properties: z.object({ cluster_id: uuid, clustering_run_id: uuid, cluster_label: number.int(), event_count: count }),
  })) }),
  stability: z.object({ ...clusterEnvelope, count, results: z.array(z.object({
    id: uuid, base_run_id: uuid, algorithm: text, perturbation_type: text, perturbation_detail: z.union([text, config]),
    shared_event_count: count, adjusted_rand_index: number.nullable(), adjusted_mutual_info: number.nullable(),
    base_cluster_count: count, perturbed_cluster_count: count, stability_status: text, random_seed: count.nullable(), created_at: date,
  })) }),
  density: z.object({ ...clusterEnvelope, count, density_runs: z.array(z.object({
    id: uuid, ...catalog, ...lineage, magnitude_cohort: text, magnitude_threshold: number, observation_years: number.positive(),
    event_count: count, kernel_type: text, bandwidth_km: number.positive(), spatial_resolution_deg: number.positive(),
    max_density: number.nonnegative(), mean_density: number.nonnegative(), density_payload: z.object({
      normalization_unit: z.literal("events_per_km2_per_year"), distance_metric: text, edge_correction_method: text,
      cells: z.array(z.object({ cell_id: text, center_lat: lat, center_lon: lon, is_aoi_edge: z.boolean(),
        event_density_per_km2_yr: number.nonnegative() })).optional(),
    }),
  })) }),
  moran: z.object({ ...clusterEnvelope, count, studies: z.array(z.object({
    ...study, study_payload: z.object({ morans_i: number.nullable(), expected_i: number.nullable(),
      p_value_permutation: number.min(0).max(1).nullable(), z_score_permutation: number.nullable(), weights_type: text,
      weights_parameter: z.union([number, text]), spatial_support: text, permutation_count: count, random_seed: count,
      cell_count: count, nonzero_cells: count, limitations: text }),
  })) }),
  faults: z.object({ ...clusterEnvelope, count, studies: z.array(z.object({
    ...study, clustering_run_id: uuid.nullable(), study_payload: z.object({
      null_model_type: text, effect_size_km: number.nullable(), null_median_km: number.nullable(),
      null_ci95_lower_km: number.nullable(), null_ci95_upper_km: number.nullable(), observed_clustered_median_km: number.nullable(),
      observed_noise_median_km: number.nullable(), p_value_two_sided: number.min(0).max(1).nullable(), permutation_count: count,
      boundary_limited_count: count, missing_coverage_count: count, fault_snapshot_label: text, eq_h3_status: text,
      distance_geometry: text, multiple_testing_policy: text, land_offshore_stratification: text,
      random_seed: count.optional(), clustered_event_count: count.optional(), noise_event_count: count.optional(),
      scientific_limitations: text.optional(),
    }),
  })) }),
};

export type LabKey = keyof typeof labSchemas;
export type LabData<K extends LabKey> = z.infer<(typeof labSchemas)[K]>;
export type AnalysisRun = z.infer<typeof analysisRun>;
export type ClusterRun = z.infer<typeof clusterRun>;
export type LaboratoryRun = AnalysisRun | ClusterRun;

const offset = z.string().regex(/^(0|[1-9]\d{0,3}|10000)$/).optional();
const label = z.string().regex(/^[a-z\d][a-z\d._-]{0,95}$/i);
const runQuery = z.strictObject({ run_id: uuid });
const runPage = runQuery.extend({ offset });
const cohortQuery = z.strictObject({ snapshot_label: label, aoi_code: label });
const emptyQuery = z.strictObject({});
const endpoints = {
  areas: ["aois", emptyQuery],
  analysisRuns: ["analytics/runs", emptyQuery, 100],
  mfd: ["analytics/magnitude-frequency", runQuery],
  mc: ["analytics/completeness", runQuery],
  spatial: ["analytics/completeness/spatial", runPage, 100],
  temporal: ["analytics/completeness/temporal", cohortQuery.extend({ offset }), 100],
  gr: ["analytics/gutenberg-richter", runQuery],
  depth: ["analytics/depth-distribution", runQuery],
  rate: ["analytics/seismicity-rate", runQuery],
  intervals: ["analytics/inter-event-time", runQuery],
  clusterRuns: ["clustering/runs", z.strictObject({ include_approximate: z.literal("true").optional() }), 100],
  clusterRun: ["clustering/runs", emptyQuery],
  clusters: ["clustering/clusters", runPage, 50],
  members: ["clustering/clusters", z.strictObject({ offset }), 25],
  geo: ["clustering/geojson", runQuery, 500],
  stability: ["clustering/stability", z.strictObject({ base_run_id: uuid }), 100],
  density: ["clustering/density", cohortQuery, 20],
  moran: ["clustering/spatial-autocorrelation", cohortQuery, 20],
  faults: ["clustering/fault-association", cohortQuery, 20],
} as const satisfies Record<LabKey, readonly [string, z.ZodType, number?]>;

export function labEndpoint(parts: string[], search: URLSearchParams) {
  const [name, id] = parts;
  if (!Object.hasOwn(endpoints, name) || search.size !== new Set(search.keys()).size) return;
  const key = name as LabKey;
  const detail = key === "members" || key === "clusterRun";
  if (parts.length !== (detail ? 2 : 1) || (detail && !uuid.safeParse(id).success)) return;
  const [base, query, limit] = endpoints[key];
  if (!query.safeParse(Object.fromEntries(search)).success) return;
  const params = new URLSearchParams(search);
  if (limit) params.set("limit", String(limit));
  const path = key === "members" ? `${base}/${id}/members` : detail ? `${base}/${id}` : base;
  return { path: `/api/v1/earthquakes/${path}${params.size ? `?${params}` : ""}`, schema: labSchemas[key] };
}
