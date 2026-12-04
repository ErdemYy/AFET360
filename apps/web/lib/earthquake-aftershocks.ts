import { z } from "zod";
import { endpoints } from "./earthquake";
import { eventDetail, faultDatasets, faultMap, faultQuery } from "./earthquake-atlas";

const uuid = z.uuid();
const snapshot = z.string().regex(/^[a-z0-9][a-z0-9_-]{0,95}$/);
const sequenceKey = z.string().regex(/^[A-Za-z0-9][A-Za-z0-9_.-]{0,95}$/);
const text = z.string().min(1);
const date = z.iso.datetime({ offset: true });
const n = z.number();
const nullable = n.nullable();
const count = n.int().nonnegative();
const sha = z.string().regex(/^[0-9a-f]{64}$/);
const flags = {
  research_only: z.literal(true), official_warning: z.literal(false), official_early_warning: z.literal(false),
  as_of_eligible: z.literal(false), deterministic_earthquake_prediction: z.literal(false),
};
const scope = { sequence_key: sequenceKey, snapshot_label: snapshot };
const provenance = { id: uuid, created_at: date, input_checksum: sha };
const sequence = z.object({
  ...scope, ...provenance, aoi_code: snapshot, mainshock_event_id: text, mainshock_provider: text,
  mainshock_origin_time: date, mainshock_latitude: n.min(-90).max(90), mainshock_longitude: n.min(-180).max(180),
  mainshock_magnitude: n, mainshock_magnitude_type: text, spatial_radius_km: n.positive(),
  temporal_window_days: n.positive(), mc_threshold: n, candidate_aftershock_count: count, eligible_aftershock_count: count,
});
const parameter = z.object({ name: text, value: n, unit: text, se: nullable, ci95_lower: nullable, ci95_upper: nullable, at_boundary: z.boolean() });
const modelScope = { ...flags, ...scope, algorithm_version: text };
const fit = { time_unit: z.literal("days"), converged: z.boolean(), iterations: count, output_checksum: sha };
const fitStatus = ["BOUNDARY_SOLUTION", "CONVERGENCE_FAILED", "INSUFFICIENT_SAMPLE"] as const;
const omori = z.object({
  ...modelScope, ...fit, run_id: uuid, scientific_status: z.enum(["VALID", ...fitStatus]), mc_threshold: n,
  t_start_days: n.nonnegative(), t_end_days: n.positive(), event_count: count,
  k_param: parameter.nullable(), c_param: parameter.nullable(), p_param: parameter.nullable(), stai_note: text,
  log_likelihood: nullable, expected_count: nullable, input_checksum: sha,
});
const etas = z.object({
  ...modelScope, ...fit, run_id: uuid, model_type: z.literal("TEMPORAL_ETAS"),
  scientific_status: z.enum(["VALID_SUBCRITICAL", "REJECTED_SUPERCRITICAL", ...fitStatus]),
  reference_magnitude_m0: n, b_value_assumed: n.positive(), train_start_days: n.nonnegative(), train_end_days: n.positive(),
  train_event_count: count, prehistory_policy: text, mu_param: parameter.nullable(), k_param: parameter.nullable(),
  alpha_param: parameter.nullable(), c_param: parameter.nullable(), p_param: parameter.nullable(),
  branching_ratio_finite_window: nullable, branching_ratio_asymptotic: nullable, is_subcritical: z.boolean(),
  train_log_likelihood: nullable, input_checksum: sha,
});
const poisson = z.object({
  ...modelScope, run_id: uuid, time_unit: z.literal("days"), train_event_count: count, eval_event_count: count,
  train_start_days: n.nonnegative(), train_end_days: n.positive(), eval_start_days: n.nonnegative(), eval_end_days: n.positive(),
  rate_per_day: n.nonnegative(), expected_eval_count: n.nonnegative(), eval_pi95_lower: count, eval_pi95_upper: count,
  train_log_likelihood: nullable, eval_log_likelihood: nullable, input_checksum: sha,
});
const bath = z.object({
  ...modelScope, result_id: uuid, scientific_status: z.enum(["DESCRIPTIVE_ONLY", "INCOMPATIBLE_MAGNITUDE_TYPES", "INSUFFICIENT_DATA"]),
  mainshock_magnitude: n, mainshock_magnitude_type: text, largest_aftershock_magnitude: nullable,
  largest_aftershock_magnitude_type: text.nullable(), magnitude_types_compatible: z.boolean(), delta_m: nullable,
  observation_days: n.positive(), aftershock_count: count, disclaimer: text,
});
const windowDays = z.tuple([n.nonnegative(), n.positive()]).refine(([start, end]) => start < end);
const evaluation = z.object({
  ...modelScope, evaluation_id: uuid, evaluation_mode: z.literal("RETROSPECTIVE_CHRONOLOGICAL_HOLDOUT"),
  etas_evaluation_semantics: z.literal("CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD"), fixed_origin_multistep_forecast: z.literal(false),
  train_window_days: windowDays, eval_window_days: windowDays, mc_threshold: n, train_event_count: count, eval_event_count: count,
  poisson_eval_ll: nullable, omori_eval_ll: nullable, etas_eval_ll: nullable,
  omori_igpe_vs_poisson: nullable, etas_igpe_vs_poisson: nullable, input_checksum: sha, limitations: text,
  best_model_by_ll: z.enum(["POISSON", "OMORI_UTSU", "TEMPORAL_ETAS", "INCONCLUSIVE"]),
}).refine((row) => row.train_window_days[1] <= row.eval_window_days[0]);
const modelRow = <T extends z.ZodType>(type: string, schema: T) => z.object({
  ...scope, ...provenance, model_type: z.literal(type), algorithm_version: text, scientific_status: text, model_payload: schema,
});
const envelope = z.object(flags);
const many = <T extends z.ZodType>(schema: T) => z.array(schema).max(200);
export const aftershockSchemas = {
  sequences: envelope.extend({ count, sequences: many(sequence) }).refine(({ count, sequences }) =>
    count === sequences.length && new Set(sequences.map((row) => row.id)).size === count &&
    new Set(sequences.map((row) => JSON.stringify([row.snapshot_label, row.sequence_key]))).size === count),
  sequence: envelope.extend({ sequence: sequence.extend({ sequence_payload: envelope.extend({
    ...scope, sequence_id: uuid, aoi_code: snapshot, mainshock_event_id: text, mc_threshold: n, input_checksum: sha,
    mc_policy: text, magnitude_type_policy: text, data_quality_note: text,
  }) }) }),
  omori: envelope.extend({ count, estimates: many(modelRow("OMORI_UTSU", omori)) }),
  etas: envelope.extend({ count, runs: many(modelRow("TEMPORAL_ETAS", etas)) }),
  poisson: envelope.extend({ count, runs: many(modelRow("POISSON_BASELINE", poisson)) }),
  bath: envelope.extend({ count, results: many(modelRow("BATH_LAW", bath)) }),
  evaluations: envelope.extend({ count, evaluations: many(z.object({
    ...scope, ...provenance, algorithm_version: text, train_event_count: count, eval_event_count: count,
    best_model_by_ll: text, evaluation_payload: evaluation,
  })) }),
  declustering: envelope.extend({ count, runs: many(z.object({
    ...provenance, snapshot_label: snapshot, aoi_code: snapshot, algorithm_version: text, output_checksum: sha,
    method: z.enum(["GARDNER_KNOPOFF_1974", "ZALIAPIN_BEN_ZION_2013", "REASENBERG_1985"]),
    scientific_status: z.enum(["VALID", "PARTIAL", "FEASIBILITY_ONLY", "INSUFFICIENT_SAMPLE"]),
    event_count: count, background_count: count, clustered_count: count, clustered_fraction: n.min(0).max(1),
    run_payload: envelope.extend({ parameters: z.record(text, z.unknown()), disclaimer: text }),
  })) }),
  capabilities: endpoints.capabilities.and(envelope),
  aois: endpoints.aois,
  event: eventDetail,
  faultDatasets,
  faults: faultMap,
};
export type AftershockKey = keyof typeof aftershockSchemas;
export type AftershockData<K extends AftershockKey> = z.infer<(typeof aftershockSchemas)[K]>;
export type Sequence = z.infer<typeof sequence>;
export type Evaluation = z.infer<typeof evaluation>;
export type Omori = z.infer<typeof omori>;
export type Etas = z.infer<typeof etas>;
export type Parameter = z.infer<typeof parameter>;

const routes = {
  omori: "aftershocks/omori", etas: "research-models/etas", poisson: "research-models/poisson",
  bath: "aftershocks/bath-law", evaluations: "research-models/evaluations",
} as const;

export function aftershockEndpoint(parts: string[], query: URLSearchParams): { path: string; schema: z.ZodType } | undefined {
  const [name, id] = parts;
  const target = (key: AftershockKey, path: string) => ({ path: `/api/v1/earthquakes/${path}`, schema: aftershockSchemas[key] });
  if (parts.length === 2 && !query.size && uuid.safeParse(id).success) {
    if (name === "sequence") return target(name, `aftershocks/sequences/${id}`);
    if (name === "event") return target(name, `canonical-events/${id}`);
  }
  if (parts.length !== 1) return;
  if (!query.size) {
    if (name === "sequences") return target(name, "aftershocks/sequences?limit=200");
    if (name === "aois" || name === "capabilities") return target(name, name);
    if (name === "faultDatasets") return target(name, "faults/datasets");
  }
  if (name === "faults" && query.size === 5 && faultQuery.safeParse(Object.fromEntries(query)).success) {
    return target(name, `faults/geojson?${query}&geometry_mode=clipped&limit=500`);
  }
  if (query.size !== 1) return;
  const label = query.get("snapshot_label");
  if (name === "declustering" && snapshot.safeParse(label).success) {
    return target(name, `aftershocks/declustering?${query}&limit=200`);
  }
  if (Object.hasOwn(routes, name) && sequenceKey.safeParse(query.get("sequence_key")).success) {
    const key = name as keyof typeof routes;
    return target(key, `${routes[key]}?${query}&limit=200`);
  }
}

type Scope = Pick<Sequence, "sequence_key" | "snapshot_label">;
export function sameCohort(row: Scope, selected: Scope) {
  return row.sequence_key === selected.sequence_key && row.snapshot_label === selected.snapshot_label;
}

export function sameSequence(detail: AftershockData<"sequence">["sequence"], selected: Sequence) {
  const data = detail.sequence_payload;
  return sameCohort(detail, selected) && sameCohort(data, selected) && detail.id === selected.id &&
    data.sequence_id === selected.id && detail.mainshock_event_id === selected.mainshock_event_id &&
    data.mainshock_event_id === selected.mainshock_event_id && detail.aoi_code === selected.aoi_code &&
    data.aoi_code === selected.aoi_code && detail.mc_threshold === selected.mc_threshold && data.mc_threshold === selected.mc_threshold &&
    detail.input_checksum === selected.input_checksum && data.input_checksum === selected.input_checksum &&
    Date.parse(detail.mainshock_origin_time) === Date.parse(selected.mainshock_origin_time) &&
    detail.mainshock_latitude === selected.mainshock_latitude && detail.mainshock_longitude === selected.mainshock_longitude &&
    detail.eligible_aftershock_count === selected.eligible_aftershock_count;
}

export function scopedRows<P extends Scope & { algorithm_version: string; input_checksum?: string; scientific_status?: string;
  run_id?: string; result_id?: string; mc_threshold?: number; reference_magnitude_m0?: number }>(
  rows: (Scope & { id: string; created_at: string; input_checksum: string; algorithm_version: string; scientific_status: string; model_payload: P })[],
  selected: Sequence,
) {
  if (rows.some((row) => row.sequence_key !== selected.sequence_key)) return;
  const expected = rows.filter((row) => sameCohort(row, selected));
  if (expected.some((row) => {
    const p = row.model_payload;
    return !sameCohort(p, selected) || (p.run_id ?? p.result_id) !== row.id || p.algorithm_version !== row.algorithm_version ||
      (p.input_checksum ?? selected.input_checksum) !== row.input_checksum ||
      (p.scientific_status ?? "VALID") !== row.scientific_status ||
      (p.mc_threshold ?? p.reference_magnitude_m0 ?? selected.mc_threshold) !== selected.mc_threshold;
  })) return;
  return expected;
}

export function scopedEvaluations(rows: AftershockData<"evaluations">["evaluations"], selected: Sequence) {
  if (rows.some((row) => row.sequence_key !== selected.sequence_key)) return;
  const matching = rows.filter((row) => sameCohort(row, selected));
  if (matching.some((row) => {
    const p = row.evaluation_payload;
    return !sameCohort(p, selected) || p.evaluation_id !== row.id || p.input_checksum !== row.input_checksum ||
      p.algorithm_version !== row.algorithm_version || p.mc_threshold !== selected.mc_threshold ||
      p.train_event_count !== row.train_event_count || p.eval_event_count !== row.eval_event_count ||
      p.best_model_by_ll !== row.best_model_by_ll;
  })) return;
  return matching;
}

export function omoriRate(model: Omori, days: number): number | null {
  const { k_param: k, c_param: c, p_param: p } = model;
  if (!model.converged || !["VALID", "BOUNDARY_SOLUTION"].includes(model.scientific_status) ||
      model.time_unit !== "days" || !k || !c || !p || k.name !== "K" || c.name !== "c" || p.name !== "p" ||
      k.unit !== "events * days^(p-1)" || c.unit !== "days" || p.unit !== "dimensionless" ||
      ![k.value, c.value, p.value, days, model.t_start_days, model.t_end_days].every(Number.isFinite) ||
      k.value <= 0 || c.value <= 0 || p.value <= 0 || model.t_start_days >= model.t_end_days ||
      days < model.t_start_days || days > model.t_end_days) return null;
  const rate = k.value / (days + c.value) ** p.value;
  return Number.isFinite(rate) && rate > 0 ? rate : null;
}

export function comparison(evaluation: Evaluation) {
  const supported = evaluation.eval_event_count > 0 && evaluation.poisson_eval_ll !== null;
  return [
    { label: "Poisson", likelihood: supported ? evaluation.poisson_eval_ll : null, gain: supported ? 0 : null },
    { label: "Omori–Utsu", likelihood: supported ? evaluation.omori_eval_ll : null,
      gain: supported && evaluation.omori_eval_ll !== null ? evaluation.omori_igpe_vs_poisson : null },
    { label: "ETAS", likelihood: supported ? evaluation.etas_eval_ll : null,
      gain: supported && evaluation.etas_eval_ll !== null ? evaluation.etas_igpe_vs_poisson : null },
  ];
}
