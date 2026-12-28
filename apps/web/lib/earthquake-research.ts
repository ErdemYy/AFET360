import { z } from "zod";
import { endpoints } from "./earthquake";
import { faultDatasets } from "./earthquake-atlas";

const flags = z.object({
  research_only: z.literal(true), official_warning: z.literal(false), official_early_warning: z.literal(false),
  as_of_eligible: z.literal(false), deterministic_earthquake_prediction: z.literal(false),
});
const text = z.string().min(1);
const sha = z.string().regex(/^[a-f0-9]{64}$/);
const uuid = z.uuid();
const positive = z.number().positive();
const count = z.number().int().nonnegative();
const fraction = z.number().positive().max(1);
const measure = z.enum(["PGA", "PGV", "SA_0_2S", "SA_1_0S"]);
const datasetState = z.enum(["METADATA_VERIFIED_STRICT_TLS", "BLOCKED_TLS_CHAIN", "BLOCKED_RIGHTS"]);
const curveState = z.literal("METADATA_CONTRACT_ONLY_NO_FABRICATED_PSHA");
const scenarioState = z.enum(["REFERENCE_ROCK_SCENARIO", "ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO",
  "INSUFFICIENT_GROUND_MOTION_INPUTS", "OUT_OF_APPLICABILITY_RANGE"]);
const dataset = flags.extend({
  dataset_id: uuid, dataset_key: text, title: text, doi: text.regex(/^10\.\d{4,9}\/[a-z0-9._-]+$/i),
  publisher: text, release_year: count, license_spdx: text, attribution: text, access_verification_status: datasetState,
  spatial_coverage: text, intensity_measure_types: z.array(measure).min(1), reference_site_condition: text,
  return_periods_years: z.array(positive.int()), exceedance_probabilities_50yr: z.array(fraction),
  unit: text, raster_downloaded: z.boolean(), limitations: text,
}).refine((row) => row.return_periods_years.length === row.exceedance_probabilities_50yr.length);
const curve = flags.extend({
  curve_id: uuid, dataset_key: text, aoi_code: text, intensity_measure_type: measure, unit: z.enum(["g", "cm/s"]),
  reference_vs30_m_s: positive, return_period_years: positive.int(), exceedance_probability_50yr: fraction,
  data_status: curveState, concept_separation_note: text,
});
const estimate = z.object({
  site_label: text, distance_km: z.number().nonnegative(), distance_metric: z.enum(["R_JB_KM", "R_RUP_KM", "R_EPI_KM"]),
  vs30_m_s: positive, site_condition_label: text, median_pga_g: positive.nullable(),
  p16_pga_g: positive.nullable(), p84_pga_g: positive.nullable(),
  tau_ln: z.number().nonnegative().nullable(), phi_ln: z.number().nonnegative().nullable(),
  sigma_total_ln: z.number().nonnegative().nullable(), unit: z.literal("g"),
  applicability_status: z.enum(["APPLICABLE", "INSUFFICIENT_GROUND_MOTION_INPUTS", "OUT_OF_APPLICABILITY_RANGE"]), note: text,
}).refine((row) => {
  if (row.applicability_status !== "APPLICABLE") return [row.median_pga_g, row.p16_pga_g, row.p84_pga_g].every((value) => value === null);
  return row.median_pga_g !== null && (row.p16_pga_g === null || row.p16_pga_g <= row.median_pga_g) &&
    (row.p84_pga_g === null || row.p84_pga_g >= row.median_pga_g);
});
const scenario = flags.extend({
  scenario_id: uuid, scenario_key: text, reference_event_label: text, source_provenance: text, gmm_version: text,
  moment_magnitude_mw: z.number(), style_of_faulting: z.enum(["NORMAL", "REVERSE", "STRIKE_SLIP"]),
  rupture_geometry_verified: z.boolean(), is_illustrative_parametric_distances: z.boolean(),
  distance_metric_required: z.literal("R_JB_KM"), reference_vs30_m_s: positive, scientific_status: scenarioState,
  input_checksum: sha, estimates: z.array(estimate).max(200), disclaimer: text,
}).refine((row) => {
  const applicable = row.estimates.filter((item) => item.applicability_status === "APPLICABLE");
  const valid = row.scientific_status === "REFERENCE_ROCK_SCENARIO" || row.scientific_status === "ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO";
  if (!valid) return applicable.length === 0;
  return (row.scientific_status === "ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO" ? row.is_illustrative_parametric_distances :
    !row.is_illustrative_parametric_distances && row.rupture_geometry_verified) &&
    applicable.every((item) => item.vs30_m_s === row.reference_vs30_m_s && item.distance_metric === row.distance_metric_required);
});

const stored = <T extends z.ZodType>(payload: T) => z.object({
  id: uuid, record_key: text, scientific_status: text, record_payload: payload, input_checksum: sha,
  created_at: z.iso.datetime({ offset: true }),
});
const datasets = z.array(z.union([stored(dataset).refine((row) => row.id === row.record_payload.dataset_id &&
  row.record_key === row.record_payload.dataset_key && row.scientific_status === row.record_payload.access_verification_status), dataset])).max(50);
const curves = z.array(z.union([stored(curve).refine((row) => row.id === row.record_payload.curve_id &&
  row.scientific_status === row.record_payload.data_status &&
  row.record_key === `${row.record_payload.dataset_key}:${row.record_payload.return_period_years}`), curve])).max(50);
const scenarios = z.array(stored(scenario).refine((row) => row.id === row.record_payload.scenario_id &&
  row.record_key === row.record_payload.scenario_key && row.scientific_status === row.record_payload.scientific_status &&
  row.input_checksum === row.record_payload.input_checksum)).max(50);
const methodology = {
  gmm_version: text, psha_status: z.literal("METADATA_AND_FEASIBILITY_ONLY"),
  concept_boundaries: z.record(text, text), source_gates: z.record(text, text),
};
const providers = endpoints["providers/readiness"];
export const researchSchemas = {
  readiness: flags.extend({ ...methodology, automatic_collection_enabled: z.literal(false), phase: text }),
  methodology: flags.extend({ ...methodology, hazard_metadata_version: text }),
  datasets: flags.extend({ count, datasets }).refine((row) => row.count === row.datasets.length &&
    new Set(row.datasets.map((item) => payload(item).dataset_id)).size === row.count),
  curves: flags.extend({ count, curves }).refine((row) => row.count === row.curves.length),
  scenarios: flags.extend({ count, scenarios }).refine((row) => row.count === row.scenarios.length &&
    new Set(row.scenarios.map((item) => item.id)).size === row.count),
  capabilities: endpoints.capabilities,
  status: endpoints.status,
  providers: providers.extend({ items: z.array(providers.shape.items.element.extend({
    adapter_status: text, blocker_reason: z.string().nullable(),
  })).max(30) }),
  faults: endpoints["faults/readiness"],
  faultDatasets,
  aois: endpoints.aois,
  reconciliation: endpoints["reconciliation/runs"],
  acquisitions: endpoints["historical/snapshots"],
  analyses: endpoints["analytics/runs"],
};
const routes: Record<keyof typeof researchSchemas, string> = {
  readiness: "hazard/readiness", methodology: "hazard/methodology", datasets: "hazard/datasets", curves: "hazard/curves",
  scenarios: "hazard/ground-motion-scenarios?limit=50", capabilities: "capabilities", status: "status",
  providers: "providers/readiness", faults: "faults/readiness", faultDatasets: "faults/datasets", aois: "aois",
  reconciliation: "reconciliation/runs?limit=15", acquisitions: "historical/snapshots?limit=15", analyses: "analytics/runs?limit=15",
};
export function researchEndpoint(parts: string[], query: URLSearchParams) {
  if (parts.length !== 1 || query.size || !Object.hasOwn(routes, parts[0])) return;
  const key = parts[0] as keyof typeof routes;
  return { path: `/api/v1/earthquakes/${routes[key]}`, schema: researchSchemas[key] };
}
export function payload<T>(row: T | { record_payload: T }) {
  return row && typeof row === "object" && "record_payload" in row ? row.record_payload : row as T;
}
export type ResearchDataset = z.infer<typeof dataset>;
export type ResearchScenario = z.infer<typeof scenario>;
export type DatasetRow = z.infer<typeof datasets>[number];
export type CurveRow = z.infer<typeof curves>[number];
export type ScenarioRow = z.infer<typeof scenarios>[number];
export function plottablePga(row: ResearchScenario) {
  const data = row.estimates.filter((site) => site.applicability_status === "APPLICABLE" &&
    site.distance_metric === row.distance_metric_required && site.vs30_m_s === row.reference_vs30_m_s &&
    site.median_pga_g !== null && Number.isFinite(site.median_pga_g) && site.median_pga_g > 0);
  return data.sort((a, b) => a.distance_km - b.distance_km);
}
