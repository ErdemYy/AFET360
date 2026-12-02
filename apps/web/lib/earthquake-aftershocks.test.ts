import { describe, expect, it } from "vitest";
import { aftershockEndpoint, aftershockSchemas, comparison, omoriRate, sameCohort, scopedRows,
  type Evaluation, type Omori, type Parameter, type Sequence } from "./earthquake-aftershocks";

const id = "09daeabf-6d5b-47b6-9ffd-6f770d558b36";
const sha = "e".repeat(64);
const when = "2017-07-20T22:31:12Z";
const scope = { sequence_key: "Bodrum_M3.0", snapshot_label: "snapshot-v1" };
const flags = {
  research_only: true, official_warning: false, official_early_warning: false,
  as_of_eligible: false, deterministic_earthquake_prediction: false,
} as const;
const param = (name: string, value: number, unit: string): Parameter =>
  ({ name, value, unit, at_boundary: false, ci95_lower: null, ci95_upper: null, se: null });
const fit: Omori = {
  ...flags, ...scope, run_id: id, algorithm_version: "example", scientific_status: "VALID", time_unit: "days",
  t_start_days: 0.1, t_end_days: 30, mc_threshold: 3, event_count: 20,
  k_param: param("K", 10, "events * days^(p-1)"), c_param: param("c", 0.5, "days"), p_param: param("p", 1, "dimensionless"),
  log_likelihood: -2, expected_count: 32, converged: true, iterations: 10,
  stai_note: "Test fixture", input_checksum: sha, output_checksum: sha,
};
const evaluation: Evaluation = {
  ...flags, ...scope, evaluation_id: id, algorithm_version: "example", mc_threshold: 3,
  evaluation_mode: "RETROSPECTIVE_CHRONOLOGICAL_HOLDOUT", fixed_origin_multistep_forecast: false,
  etas_evaluation_semantics: "CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD",
  train_window_days: [0.1, 30], eval_window_days: [30, 90], train_event_count: 20, eval_event_count: 10,
  poisson_eval_ll: -20, omori_eval_ll: -15, etas_eval_ll: null, omori_igpe_vs_poisson: 0.5, etas_igpe_vs_poisson: null,
  best_model_by_ll: "OMORI_UTSU", limitations: "Test fixture", input_checksum: sha,
};
const evalResponse = (data: Evaluation) => ({
  ...flags, count: 1, evaluations: [{
    ...scope, id, created_at: when, input_checksum: sha, algorithm_version: "example",
    train_event_count: 20, eval_event_count: 10, best_model_by_ll: "OMORI_UTSU", evaluation_payload: data,
  }],
});

describe("EQ-8D science contract", () => {
  it("evaluates the recorded Omori formula only on supported elapsed days", () => {
    expect(omoriRate(fit, 2)).toBe(4);
    expect(omoriRate(fit, 0.1)).toBeCloseTo(10 / 0.6);
    expect(omoriRate(fit, 30)).toBeCloseTo(10 / 30.5);
    for (const time of [0, 30.1, NaN, Infinity]) expect(omoriRate(fit, time)).toBeNull();
  });

  it("rejects invalid units, unsupported fits and null parameters", () => {
    expect(omoriRate({ ...fit, c_param: param("c", 0.5, "seconds") }, 2)).toBeNull();
    expect(omoriRate({ ...fit, k_param: null }, 2)).toBeNull();
    expect(omoriRate({ ...fit, converged: false }, 2)).toBeNull();
    expect(omoriRate({ ...fit, c_param: param("c", 0, "days") }, 2)).toBeNull();
    expect(omoriRate({ ...fit, scientific_status: "INSUFFICIENT_SAMPLE" }, 2)).toBeNull();
    expect(omoriRate({ ...fit, scientific_status: "BOUNDARY_SOLUTION" }, 2)).toBe(4);
  });

  it("binds a row to sequence key, snapshot, parameter cohort and nested record identity", () => {
    const selected = { ...scope, mc_threshold: 3, input_checksum: sha } as Sequence;
    const row = { ...scope, id, input_checksum: sha, created_at: when, model_payload: fit, algorithm_version: "example", scientific_status: "VALID" };
    expect(sameCohort({ ...scope, sequence_key: "Bodrum_M2.0" }, selected)).toBe(false);
    expect(scopedRows([row], selected)).toEqual([row]);
    expect(scopedRows([{ ...row, snapshot_label: "snapshot-v2" }], selected)).toEqual([]);
    expect(scopedRows([{ ...row, sequence_key: "different" }], selected)).toBeUndefined();
    expect(scopedRows([{ ...row, model_payload: { ...fit, snapshot_label: "snapshot-v2" } }], selected)).toBeUndefined();
    expect(scopedRows([{ ...row, model_payload: { ...fit, mc_threshold: 2 } }], selected)).toBeUndefined();
  });

  it("compares signed scores from a single nonempty evaluation and leaves rejected ETAS absent", () => {
    expect(comparison(evaluation)).toEqual([
      { label: "Poisson", likelihood: -20, gain: 0 },
      { label: "Omori–Utsu", likelihood: -15, gain: 0.5 },
      { label: "ETAS", likelihood: null, gain: null },
    ]);
    expect(comparison({ ...evaluation, eval_event_count: 0 }).every((value) => value.likelihood === null)).toBe(true);
  });

  it("requires the current retrospective contract and permits contiguous half-open windows", () => {
    expect(aftershockSchemas.evaluations.safeParse(evalResponse(evaluation)).success).toBe(true);
    expect(aftershockSchemas.evaluations.safeParse(evalResponse({ ...evaluation, eval_window_days: [29, 90] })).success).toBe(false);
    const { etas_evaluation_semantics, ...oldArchive } = evaluation;
    expect(etas_evaluation_semantics).toBeTruthy();
    expect(aftershockSchemas.evaluations.safeParse(evalResponse(oldArchive as Evaluation)).success).toBe(false);
    expect(aftershockSchemas.evaluations.safeParse({ ...evalResponse(evaluation), official_warning: true }).success).toBe(false);
  });
});

describe("EQ-8D bounded GET adapter", () => {
  it("maps exact read names with validated parameters and fixed maxima", () => {
    expect(aftershockEndpoint(["omori"], new URLSearchParams("sequence_key=Bodrum_M3.0"))?.path)
      .toBe("/api/v1/earthquakes/aftershocks/omori?sequence_key=Bodrum_M3.0&limit=200");
    expect(aftershockEndpoint(["sequence", id], new URLSearchParams())?.path).toBe(`/api/v1/earthquakes/aftershocks/sequences/${id}`);
  });

  it("rejects unsupported paths, duplicate keys, caller-controlled limits and unscoped models", () => {
    for (const query of ["", "sequence_key=a&sequence_key=b", "sequence_key=a&limit=999", "sequence_key=a%2F..%2Fother"]) {
      expect(aftershockEndpoint(["etas"], new URLSearchParams(query))).toBeUndefined();
    }
    for (const path of [["toString"], ["export"], ["sequence", ".."], ["capabilities", "extra"]]) {
      expect(aftershockEndpoint(path, new URLSearchParams())).toBeUndefined();
    }
  });
});
