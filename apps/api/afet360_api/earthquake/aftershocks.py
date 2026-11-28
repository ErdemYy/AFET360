"""EQ-6 Aftershock Modelling, Declustering, Modified Omori-Utsu, Bath's Law,
Poisson Baseline, Temporal ETAS, and Chronological Evaluation Engine.

Strict scientific boundaries:
- Research-only statistical seismology (research_only=True, deterministic_earthquake_prediction=False).
- No operational earthquake early warning, no live alerts, no building/region risk scores.
- Retrospective chronological evaluation ONLY (as_of_eligible=False; revised catalogues are NOT strict as-of).
- Geodesic Haversine distances ONLY; memory-bounded execution; bounded simulation & optimization budgets.
"""

from __future__ import annotations

from datetime import datetime, timedelta
import hashlib
import json
import math
import random
import time
from typing import Literal
from uuid import UUID, uuid5

import numpy as np
from pydantic import Field, StrictBool, StrictInt, StrictStr

from afet360_api.earthquake.clustering import haversine_km_scalar, haversine_km_vectorized
from afet360_api.earthquake.seismicity import AnalysisEvent, normalize_magnitude_family
from afet360_api.science.common import Contract, ScientificNumber, UtcTime

_EQ6_NAMESPACE = UUID("36000000-0000-4000-8000-0000000000e6")

EQ6_GK_VERSION = "eq6.decluster.gardner_knopoff_1974.v1"
EQ6_ZBZ_VERSION = "eq6.decluster.zaliapin_ben_zion_2013.v1"
EQ6_OMORI_VERSION = "eq6.omori_utsu.mle.v1"
EQ6_POISSON_VERSION = "eq6.poisson.homogeneous.v1"
EQ6_ETAS_VERSION = "eq6.etas.temporal_mle.v1"
EQ6_BATH_VERSION = "eq6.bath_law.descriptive.v1"
EQ6_EVAL_VERSION = "eq6.evaluation.chronological.v1"

DEG_TO_RAD = math.pi / 180.0
LN_10 = math.log(10.0)


# ---------------------------------------------------------------------------
# EQ-6 Domain Contracts (Section 33)
# ---------------------------------------------------------------------------


class ModelParameterEstimate(Contract):
    name: StrictStr
    value: ScientificNumber
    unit: StrictStr
    se: ScientificNumber | None = None
    ci95_lower: ScientificNumber | None = None
    ci95_upper: ScientificNumber | None = None
    at_boundary: StrictBool = False


class EarthquakeSequence(Contract):
    sequence_id: UUID
    sequence_key: StrictStr
    snapshot_label: StrictStr
    aoi_code: StrictStr
    mainshock_event_id: StrictStr
    mainshock_provider: StrictStr
    mainshock_origin_time: UtcTime
    mainshock_latitude: ScientificNumber
    mainshock_longitude: ScientificNumber
    mainshock_magnitude: ScientificNumber
    mainshock_magnitude_type: StrictStr
    spatial_radius_km: ScientificNumber = Field(gt=0.0)
    temporal_window_days: ScientificNumber = Field(gt=0.0)
    mc_threshold: ScientificNumber
    mc_policy: StrictStr
    magnitude_type_policy: StrictStr
    candidate_aftershock_count: StrictInt = Field(ge=0)
    eligible_aftershock_count: StrictInt = Field(ge=0)
    data_quality_note: StrictStr
    input_checksum: StrictStr
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


class DeclusteringMembership(Contract):
    event_id: StrictStr
    classification: Literal["BACKGROUND", "CLUSTERED_AFTERSHOCK", "MAINSHOCK"]
    parent_event_id: StrictStr | None = None
    distance_km: ScientificNumber | None = None
    dt_days: ScientificNumber | None = None
    metric_value: ScientificNumber | None = None


class DeclusterRun(Contract):
    run_id: UUID
    snapshot_label: StrictStr
    aoi_code: StrictStr
    method: Literal["GARDNER_KNOPOFF_1974", "ZALIAPIN_BEN_ZION_2013", "REASENBERG_1985"]
    algorithm_version: StrictStr
    parameters: dict[str, object]
    event_count: StrictInt = Field(ge=0)
    background_count: StrictInt = Field(ge=0)
    clustered_count: StrictInt = Field(ge=0)
    clustered_fraction: ScientificNumber = Field(ge=0.0, le=1.0)
    scientific_status: Literal["VALID", "PARTIAL", "FEASIBILITY_ONLY", "INSUFFICIENT_SAMPLE"]
    memberships: tuple[DeclusteringMembership, ...] = ()
    input_checksum: StrictStr
    output_checksum: StrictStr
    runtime_seconds: ScientificNumber = Field(ge=0.0)
    disclaimer: StrictStr = (
        "Statistical declustering classification only; NOT a physical causal proof. Raw catalogue is never modified."
    )
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


class OmoriUtsuEstimate(Contract):
    run_id: UUID
    sequence_key: StrictStr
    snapshot_label: StrictStr
    algorithm_version: StrictStr = EQ6_OMORI_VERSION
    time_unit: Literal["days"] = "days"
    t_start_days: ScientificNumber = Field(ge=0.0)
    t_end_days: ScientificNumber = Field(gt=0.0)
    mc_threshold: ScientificNumber
    event_count: StrictInt = Field(ge=0)
    k_param: ModelParameterEstimate | None = None
    c_param: ModelParameterEstimate | None = None
    p_param: ModelParameterEstimate | None = None
    log_likelihood: ScientificNumber | None = None
    expected_count: ScientificNumber | None = None
    ks_residual_statistic: ScientificNumber | None = None
    converged: StrictBool = False
    iterations: StrictInt = Field(ge=0)
    scientific_status: Literal[
        "VALID", "BOUNDARY_SOLUTION", "CONVERGENCE_FAILED", "INSUFFICIENT_SAMPLE"
    ]
    stai_note: StrictStr = (
        "Early post-mainshock incompleteness (STAI) can bias small c-values; evaluate t_start sensitivity."
    )
    input_checksum: StrictStr
    output_checksum: StrictStr
    runtime_seconds: ScientificNumber = Field(ge=0.0)
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


class BathLawResult(Contract):
    result_id: UUID
    sequence_key: StrictStr
    snapshot_label: StrictStr
    algorithm_version: StrictStr = EQ6_BATH_VERSION
    mainshock_magnitude: ScientificNumber
    mainshock_magnitude_type: StrictStr
    largest_aftershock_magnitude: ScientificNumber | None = None
    largest_aftershock_magnitude_type: StrictStr | None = None
    magnitude_types_compatible: StrictBool
    delta_m: ScientificNumber | None = None
    observation_days: ScientificNumber = Field(gt=0.0)
    aftershock_count: StrictInt = Field(ge=0)
    scientific_status: Literal[
        "DESCRIPTIVE_ONLY", "INCOMPATIBLE_MAGNITUDE_TYPES", "INSUFFICIENT_DATA"
    ]
    disclaimer: StrictStr = (
        "Descriptive historical Bath's law statistic only; NEVER a deterministic forecast of the next aftershock magnitude."
    )
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


class PoissonBaselineRun(Contract):
    run_id: UUID
    sequence_key: StrictStr
    snapshot_label: StrictStr
    algorithm_version: StrictStr = EQ6_POISSON_VERSION
    time_unit: Literal["days"] = "days"
    train_start_days: ScientificNumber = Field(ge=0.0)
    train_end_days: ScientificNumber = Field(gt=0.0)
    eval_start_days: ScientificNumber = Field(ge=0.0)
    eval_end_days: ScientificNumber = Field(gt=0.0)
    train_event_count: StrictInt = Field(ge=0)
    eval_event_count: StrictInt = Field(ge=0)
    rate_per_day: ScientificNumber = Field(ge=0.0)
    expected_eval_count: ScientificNumber = Field(ge=0.0)
    eval_pi95_lower: StrictInt = Field(ge=0)
    eval_pi95_upper: StrictInt = Field(ge=0)
    train_log_likelihood: ScientificNumber | None = None
    eval_log_likelihood: ScientificNumber | None = None
    input_checksum: StrictStr
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


class ETASModelRun(Contract):
    run_id: UUID
    sequence_key: StrictStr
    snapshot_label: StrictStr
    algorithm_version: StrictStr = EQ6_ETAS_VERSION
    model_type: Literal["TEMPORAL_ETAS"] = "TEMPORAL_ETAS"
    time_unit: Literal["days"] = "days"
    reference_magnitude_m0: ScientificNumber
    b_value_assumed: ScientificNumber = Field(gt=0.0)
    train_start_days: ScientificNumber = Field(ge=0.0)
    train_end_days: ScientificNumber = Field(gt=0.0)
    prehistory_policy: StrictStr = "FIXED_HISTORY_BEFORE_TRAIN_START"
    train_event_count: StrictInt = Field(ge=0)
    mu_param: ModelParameterEstimate | None = None
    k_param: ModelParameterEstimate | None = None
    alpha_param: ModelParameterEstimate | None = None
    c_param: ModelParameterEstimate | None = None
    p_param: ModelParameterEstimate | None = None
    train_log_likelihood: ScientificNumber | None = None
    branching_ratio_finite_window: ScientificNumber | None = None
    branching_ratio_asymptotic: ScientificNumber | None = None
    is_subcritical: StrictBool = False
    converged: StrictBool = False
    iterations: StrictInt = Field(ge=0)
    scientific_status: Literal[
        "VALID_SUBCRITICAL",
        "REJECTED_SUPERCRITICAL",
        "BOUNDARY_SOLUTION",
        "CONVERGENCE_FAILED",
        "INSUFFICIENT_SAMPLE",
    ]
    input_checksum: StrictStr
    output_checksum: StrictStr
    runtime_seconds: ScientificNumber = Field(ge=0.0)
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


class ScientificEvaluationRun(Contract):
    evaluation_id: UUID
    sequence_key: StrictStr
    snapshot_label: StrictStr
    algorithm_version: StrictStr = EQ6_EVAL_VERSION
    evaluation_mode: Literal["RETROSPECTIVE_CHRONOLOGICAL_HOLDOUT"] = (
        "RETROSPECTIVE_CHRONOLOGICAL_HOLDOUT"
    )
    etas_evaluation_semantics: Literal["CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD"] = (
        "CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD"
    )
    fixed_origin_multistep_forecast: Literal[False] = False
    train_window_days: tuple[ScientificNumber, ScientificNumber]
    eval_window_days: tuple[ScientificNumber, ScientificNumber]
    mc_threshold: ScientificNumber
    train_event_count: StrictInt = Field(ge=0)
    eval_event_count: StrictInt = Field(ge=0)
    poisson_eval_ll: ScientificNumber | None = None
    omori_eval_ll: ScientificNumber | None = None
    etas_eval_ll: ScientificNumber | None = None
    omori_igpe_vs_poisson: ScientificNumber | None = None
    etas_igpe_vs_poisson: ScientificNumber | None = None
    poisson_expected_count: ScientificNumber | None = None
    omori_expected_count: ScientificNumber | None = None
    etas_expected_count: ScientificNumber | None = None
    poisson_in_pi95: StrictBool | None = None
    omori_in_pi95: StrictBool | None = None
    etas_in_pi95: StrictBool | None = None
    best_model_by_ll: Literal["POISSON", "OMORI_UTSU", "TEMPORAL_ETAS", "INCONCLUSIVE"]
    limitations: StrictStr
    input_checksum: StrictStr
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


class AftershockModellingReadiness(Contract):
    module: Literal["earthquake_aftershock_modelling"] = "earthquake_aftershock_modelling"
    phase: Literal["EQ-6"] = "EQ-6"
    automatic_collection_enabled: Literal[False] = False
    models_available: tuple[StrictStr, ...] = (
        EQ6_GK_VERSION,
        EQ6_ZBZ_VERSION,
        EQ6_OMORI_VERSION,
        EQ6_POISSON_VERSION,
        EQ6_ETAS_VERSION,
        EQ6_BATH_VERSION,
        EQ6_EVAL_VERSION,
    )
    spatiotemporal_etas_status: Literal["FEASIBILITY_ONLY"] = "FEASIBILITY_ONLY"
    reasenberg_1985_status: Literal["FEASIBILITY_ONLY"] = "FEASIBILITY_ONLY"
    disclaimers: tuple[StrictStr, ...] = (
        "Research-only probabilistic aftershock models; NOT deterministic earthquake prediction or operational EEW.",
        "Retrospective chronological holdout on revised catalogues is NOT strict historical as-of evaluation (as_of_eligible=false).",
        "Supercritical or non-convergent ETAS fits are fail-closed rejected.",
    )
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


def get_aftershock_readiness() -> AftershockModellingReadiness:
    return AftershockModellingReadiness()


# ---------------------------------------------------------------------------
# Chronological Leakage Guard & Helpers
# ---------------------------------------------------------------------------


def assert_no_chronological_leakage(
    train_times_days: np.ndarray,
    eval_times_days: np.ndarray,
    *,
    split_day: float,
) -> None:
    """Fail-closed guard ensuring zero future events leak into the training set."""
    if len(train_times_days) > 0 and float(np.max(train_times_days)) > split_day + 1e-12:
        raise ValueError(
            f"Chronological leakage detected: max train time {float(np.max(train_times_days))} > split_day {split_day}"
        )
    if len(eval_times_days) > 0 and float(np.min(eval_times_days)) < split_day - 1e-12:
        raise ValueError(
            f"Chronological overlap detected: min eval time {float(np.min(eval_times_days))} < split_day {split_day}"
        )


def _checksum_times_mags(times: np.ndarray, mags: np.ndarray | None = None) -> str:
    h = hashlib.sha256()
    for idx in range(len(times)):
        m_str = f"{float(mags[idx]):.3f}" if mags is not None else "NA"
        h.update(f"{float(times[idx]):.6f}|{m_str}\n".encode("utf-8"))
    return h.hexdigest()


def _poisson_pi95(lam: float) -> tuple[int, int]:
    """Normal-corrected / Wilson-style 95% prediction interval for Poisson(lam)."""
    if lam <= 0.0:
        return 0, 0
    if lam < 20.0:
        # Exact Poisson CDF quantiles
        cdf = 0.0
        lo = 0
        hi = 0
        found_lo = False
        p = math.exp(-lam)
        for k in range(0, int(lam + 10 * math.sqrt(lam) + 30)):
            if k > 0:
                p *= lam / k
            cdf += p
            if not found_lo and cdf >= 0.025:
                lo = k
                found_lo = True
            if cdf >= 0.975:
                hi = k
                break
        return lo, max(lo, hi)
    sd = math.sqrt(lam)
    return max(0, int(math.floor(lam - 1.96 * sd))), int(math.ceil(lam + 1.96 * sd))


# ---------------------------------------------------------------------------
# 1. Declustering: Gardner-Knopoff (1974) & Zaliapin-Ben-Zion (2013)
# ---------------------------------------------------------------------------


def _gardner_knopoff_windows(mag: float) -> tuple[float, float]:
    """Gardner & Knopoff (1974) empirical distance (km) and time (days) windows."""
    dist_km = 10.0 ** (0.1238 * mag + 0.983)
    if mag >= 6.5:
        time_days = 10.0 ** (0.032 * mag + 2.7389)
    else:
        time_days = 10.0 ** (0.5409 * mag - 0.547)
    return dist_km, time_days


def run_declustering_gardner_knopoff(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    include_memberships: bool = False,
) -> DeclusterRun:
    """Deterministic Gardner & Knopoff (1974) window declustering using geodesic Haversine distances."""
    t0 = time.monotonic()
    ordered = sorted(
        [e for e in events if e.magnitude is not None],
        key=lambda e: (e.origin_time, e.event_id),
    )
    n = len(ordered)
    in_chk = hashlib.sha256(
        "\n".join(f"{e.event_id}|{e.origin_time.isoformat()}|{e.magnitude}" for e in ordered).encode()
    ).hexdigest()
    run_id = uuid5(_EQ6_NAMESPACE, f"gk:{snapshot_label}:{aoi_code}:{in_chk}")

    if n < 10:
        return DeclusterRun(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi_code=aoi_code,
            method="GARDNER_KNOPOFF_1974",
            algorithm_version=EQ6_GK_VERSION,
            parameters={"distance_metric": "WGS84_HAVERSINE_KM"},
            event_count=n,
            background_count=n,
            clustered_count=0,
            clustered_fraction=0.0,
            scientific_status="INSUFFICIENT_SAMPLE",
            input_checksum=in_chk,
            output_checksum=in_chk,
            runtime_seconds=round(time.monotonic() - t0, 4),
        )

    # Sort indices by descending magnitude so larger events claim their windows first
    mags = np.asarray([float(e.magnitude) for e in ordered if e.magnitude is not None], dtype=np.float64)
    lats_rad = np.asarray([float(e.latitude) * DEG_TO_RAD for e in ordered], dtype=np.float64)
    lons_rad = np.asarray([float(e.longitude) * DEG_TO_RAD for e in ordered], dtype=np.float64)
    t_days = np.asarray([e.origin_time.timestamp() / 86400.0 for e in ordered], dtype=np.float64)

    mag_order = np.argsort(-mags, kind="mergesort")
    is_clustered = np.zeros(n, dtype=np.bool_)
    parent_idx = np.full(n, -1, dtype=np.int32)
    parent_dist = np.full(n, -1.0, dtype=np.float64)
    parent_dt = np.full(n, -1.0, dtype=np.float64)
    has_children = np.zeros(n, dtype=np.bool_)

    for idx_np in mag_order:
        i = int(idx_np)
        if is_clustered[i]:
            continue
        r_win, t_win = _gardner_knopoff_windows(float(mags[i]))
        t_i = t_days[i]
        # Candidate events after t_i within t_win (using binary search on time-sorted array)
        lo = int(np.searchsorted(t_days, t_i, side="right"))
        hi = int(np.searchsorted(t_days, t_i + t_win, side="right"))
        if lo >= hi:
            continue
        cands = np.arange(lo, hi, dtype=np.int32)
        cands = cands[~is_clustered[cands]]
        if len(cands) == 0:
            continue
        dists = haversine_km_vectorized(
            float(lats_rad[i]), float(lons_rad[i]), lats_rad[cands], lons_rad[cands]
        )
        hits = cands[dists <= r_win]
        if len(hits) > 0:
            has_children[i] = True
            hit_dists = dists[dists <= r_win]
            is_clustered[hits] = True
            parent_idx[hits] = i
            parent_dist[hits] = hit_dists
            parent_dt[hits] = t_days[hits] - t_i

    clustered_cnt = int(np.sum(is_clustered))
    bg_cnt = n - clustered_cnt
    memberships: tuple[DeclusteringMembership, ...] = ()
    if include_memberships:
        m_list: list[DeclusteringMembership] = []
        for i, ev in enumerate(ordered):
            if is_clustered[i]:
                pi = int(parent_idx[i])
                m_list.append(
                    DeclusteringMembership(
                        event_id=ev.event_id,
                        classification="CLUSTERED_AFTERSHOCK",
                        parent_event_id=ordered[pi].event_id,
                        distance_km=round(float(parent_dist[i]), 3),
                        dt_days=round(float(parent_dt[i]), 4),
                    )
                )
            else:
                m_list.append(
                    DeclusteringMembership(
                        event_id=ev.event_id,
                        classification="MAINSHOCK" if has_children[i] else "BACKGROUND",
                    )
                )
        memberships = tuple(m_list)

    out_chk = hashlib.sha256(
        f"{run_id}:{bg_cnt}:{clustered_cnt}".encode("utf-8")
    ).hexdigest()
    return DeclusterRun(
        run_id=run_id,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        method="GARDNER_KNOPOFF_1974",
        algorithm_version=EQ6_GK_VERSION,
        parameters={"distance_metric": "WGS84_HAVERSINE_KM", "window_law": "Gardner & Knopoff (1974)"},
        event_count=n,
        background_count=bg_cnt,
        clustered_count=clustered_cnt,
        clustered_fraction=round(clustered_cnt / n, 4),
        scientific_status="VALID",
        memberships=memberships,
        input_checksum=in_chk,
        output_checksum=out_chk,
        runtime_seconds=round(time.monotonic() - t0, 4),
    )


def run_declustering_zaliapin(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    b_value: float = 1.0,
    fractal_dimension_df: float = 1.6,
    eta_threshold_log10: float = -5.0,
    max_lookback: int = 400,
    include_memberships: bool = False,
) -> DeclusterRun:
    """Zaliapin & Ben-Zion (2013) nearest-neighbor declustering."""
    t0 = time.monotonic()
    ordered = sorted(
        [e for e in events if e.magnitude is not None],
        key=lambda e: (e.origin_time, e.event_id),
    )
    n = len(ordered)
    in_chk = hashlib.sha256(
        "\n".join(f"{e.event_id}|{e.origin_time.isoformat()}|{e.magnitude}" for e in ordered).encode()
    ).hexdigest()
    run_id = uuid5(
        _EQ6_NAMESPACE,
        f"zbz:{snapshot_label}:{aoi_code}:{b_value}:{fractal_dimension_df}:{eta_threshold_log10}:{in_chk}",
    )
    if n < 20:
        return DeclusterRun(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi_code=aoi_code,
            method="ZALIAPIN_BEN_ZION_2013",
            algorithm_version=EQ6_ZBZ_VERSION,
            parameters={"b_value": b_value, "df": fractal_dimension_df, "eta_threshold_log10": eta_threshold_log10},
            event_count=n,
            background_count=n,
            clustered_count=0,
            clustered_fraction=0.0,
            scientific_status="INSUFFICIENT_SAMPLE",
            input_checksum=in_chk,
            output_checksum=in_chk,
            runtime_seconds=round(time.monotonic() - t0, 4),
        )

    mags = np.asarray([float(e.magnitude) for e in ordered if e.magnitude is not None], dtype=np.float64)
    lats_rad = np.asarray([float(e.latitude) * DEG_TO_RAD for e in ordered], dtype=np.float64)
    lons_rad = np.asarray([float(e.longitude) * DEG_TO_RAD for e in ordered], dtype=np.float64)
    t_yr = np.asarray([e.origin_time.timestamp() / (365.25 * 86400.0) for e in ordered], dtype=np.float64)

    is_clustered = np.zeros(n, dtype=np.bool_)
    parent_idx = np.full(n, -1, dtype=np.int32)
    min_log_eta = np.full(n, math.nan, dtype=np.float64)

    for j in range(1, n):
        start_i = max(0, j - max_lookback)
        dt = t_yr[j] - t_yr[start_i:j]
        valid = dt > 1e-9
        if not np.any(valid):
            continue
        cand_idx = np.arange(start_i, j, dtype=np.int32)[valid]
        dt_v = dt[valid]
        r_km = np.maximum(
            0.1,
            haversine_km_vectorized(float(lats_rad[j]), float(lons_rad[j]), lats_rad[cand_idx], lons_rad[cand_idx]),
        )
        log_eta = np.log10(dt_v) + fractal_dimension_df * np.log10(r_km) - b_value * mags[cand_idx]
        best_pos = int(np.argmin(log_eta))
        best_val = float(log_eta[best_pos])
        min_log_eta[j] = best_val
        parent_idx[j] = int(cand_idx[best_pos])
        if best_val < eta_threshold_log10:
            is_clustered[j] = True

    clustered_cnt = int(np.sum(is_clustered))
    bg_cnt = n - clustered_cnt
    memberships: tuple[DeclusteringMembership, ...] = ()
    if include_memberships:
        memberships = tuple(
            DeclusteringMembership(
                event_id=ordered[i].event_id,
                classification="CLUSTERED_AFTERSHOCK" if is_clustered[i] else "BACKGROUND",
                parent_event_id=ordered[int(parent_idx[i])].event_id if is_clustered[i] and parent_idx[i] >= 0 else None,
                metric_value=round(float(min_log_eta[i]), 4) if math.isfinite(float(min_log_eta[i])) else None,
            )
            for i in range(n)
        )

    out_chk = hashlib.sha256(f"{run_id}:{bg_cnt}:{clustered_cnt}".encode()).hexdigest()
    return DeclusterRun(
        run_id=run_id,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        method="ZALIAPIN_BEN_ZION_2013",
        algorithm_version=EQ6_ZBZ_VERSION,
        parameters={
            "b_value": b_value,
            "df": fractal_dimension_df,
            "eta_threshold_log10": eta_threshold_log10,
            "max_lookback": max_lookback,
        },
        event_count=n,
        background_count=bg_cnt,
        clustered_count=clustered_cnt,
        clustered_fraction=round(clustered_cnt / n, 4),
        scientific_status="VALID",
        memberships=memberships,
        input_checksum=in_chk,
        output_checksum=out_chk,
        runtime_seconds=round(time.monotonic() - t0, 4),
    )


# ---------------------------------------------------------------------------
# 2. Modified Omori-Utsu Point-Process MLE (Sections 16 & 17)
# ---------------------------------------------------------------------------


def omori_integral(t1: float, t2: float, k: float, c: float, p: float) -> float:
    """Exact integral of K / (t + c)^p over [t1, t2] with p -> 1 numerical stability."""
    if t2 <= t1 or k <= 0.0 or c <= 0.0:
        return 0.0
    if abs(p - 1.0) < 1e-6:
        # Taylor-safe exact limit: K * ln((t2 + c)/(t1 + c)) * (1 - 0.5*(p-1)*ln((t2+c)*(t1+c)))
        ln_ratio = math.log((t2 + c) / (t1 + c))
        if abs(p - 1.0) < 1e-10:
            return k * ln_ratio
        avg_ln = 0.5 * (math.log(t2 + c) + math.log(t1 + c))
        return k * ln_ratio * math.exp(-(p - 1.0) * avg_ln)
    one_m_p = 1.0 - p
    return float(k * (((t2 + c) ** one_m_p) - ((t1 + c) ** one_m_p)) / one_m_p)


def omori_log_likelihood(
    times_days: np.ndarray, t1: float, t2: float, k: float, c: float, p: float
) -> float:
    """Exact point-process log-likelihood for Modified Omori-Utsu n(t) = K / (t + c)^p."""
    if k <= 0.0 or c <= 0.0 or p <= 0.0 or t2 <= t1:
        return -math.inf
    n = len(times_days)
    integral = omori_integral(t1, t2, k, c, p)
    if n == 0:
        return -integral
    return float(n * math.log(k) - p * float(np.sum(np.log(times_days + c))) - integral)


def _omori_profile_k(n: int, t1: float, t2: float, c: float, p: float) -> float:
    """Analytic MLE K(c, p) = N / integral_{t1}^{t2} (t + c)^(-p) dt."""
    unit_int = omori_integral(t1, t2, 1.0, c, p)
    return n / max(unit_int, 1e-15)


def fit_omori_utsu_mle(
    times_days: list[float] | np.ndarray,
    *,
    sequence_key: str,
    snapshot_label: str,
    t_start_days: float = 0.0,
    t_end_days: float = 90.0,
    mc_threshold: float = 2.0,
    c_bounds: tuple[float, float] = (1e-4, 10.0),
    p_bounds: tuple[float, float] = (0.3, 2.5),
    bootstrap_replicates: int = 80,
    random_seed: int = 20261128,
) -> OmoriUtsuEstimate:
    """Fit Modified Omori-Utsu via exact profiled point-process MLE (no binned least-squares)."""
    t0 = time.monotonic()
    arr = np.asarray(sorted(float(x) for x in times_days if t_start_days <= float(x) <= t_end_days), dtype=np.float64)
    n = len(arr)
    in_chk = _checksum_times_mags(arr)
    run_id = uuid5(
        _EQ6_NAMESPACE,
        f"omori:{sequence_key}:{snapshot_label}:{t_start_days}:{t_end_days}:{mc_threshold}:{in_chk}",
    )

    if n < 15 or t_end_days <= t_start_days:
        return OmoriUtsuEstimate(
            run_id=run_id,
            sequence_key=sequence_key,
            snapshot_label=snapshot_label,
            t_start_days=t_start_days,
            t_end_days=max(t_end_days, t_start_days + 1e-6),
            mc_threshold=mc_threshold,
            event_count=n,
            converged=False,
            iterations=0,
            scientific_status="INSUFFICIENT_SAMPLE",
            input_checksum=in_chk,
            output_checksum=in_chk,
            runtime_seconds=round(time.monotonic() - t0, 4),
        )

    def _optimize_cp(sample_arr: np.ndarray) -> tuple[float, float, float, float, int]:
        n_s = len(sample_arr)
        # Coarse log-grid over c and linear grid over p for global basin identification
        c_grid = np.geomspace(c_bounds[0], c_bounds[1], 18)
        p_grid = np.linspace(max(0.5, p_bounds[0]), min(2.0, p_bounds[1]), 16)
        best_ll = -math.inf
        best_c = 0.05
        best_p = 1.0
        iters = 0
        for cg in c_grid:
            for pg in p_grid:
                iters += 1
                kg = _omori_profile_k(n_s, t_start_days, t_end_days, float(cg), float(pg))
                ll = omori_log_likelihood(sample_arr, t_start_days, t_end_days, kg, float(cg), float(pg))
                if ll > best_ll:
                    best_ll = ll
                    best_c = float(cg)
                    best_p = float(pg)
        # Bounded coordinate pattern refinement in (log(c), p) space
        log_c = math.log(best_c)
        step_lc = 0.35
        step_p = 0.12
        lc_lo, lc_hi = math.log(c_bounds[0]), math.log(c_bounds[1])
        for _ in range(45):
            improved = False
            for dlc, dp in ((step_lc, 0.0), (-step_lc, 0.0), (0.0, step_p), (0.0, -step_p), (step_lc, step_p), (-step_lc, -step_p), (step_lc, -step_p), (-step_lc, step_p)):
                nlc = min(lc_hi, max(lc_lo, log_c + dlc))
                np_val = min(p_bounds[1], max(p_bounds[0], best_p + dp))
                nc = math.exp(nlc)
                nk = _omori_profile_k(n_s, t_start_days, t_end_days, nc, np_val)
                ll = omori_log_likelihood(sample_arr, t_start_days, t_end_days, nk, nc, np_val)
                iters += 1
                if ll > best_ll + 1e-9:
                    best_ll = ll
                    log_c = nlc
                    best_c = nc
                    best_p = np_val
                    improved = True
            if not improved:
                step_lc *= 0.5
                step_p *= 0.5
                if step_lc < 1e-4 and step_p < 1e-4:
                    break
        best_k = _omori_profile_k(n_s, t_start_days, t_end_days, best_c, best_p)
        return best_k, best_c, best_p, best_ll, iters

    k_hat, c_hat, p_hat, ll_hat, iters = _optimize_cp(arr)
    exp_cnt = omori_integral(t_start_days, t_end_days, k_hat, c_hat, p_hat)

    # Residual KS diagnostic on transformed time tau_i = Integral_{t1}^{t_i} n(t) dt / Integral_{t1}^{t2} n(t) dt
    taus = np.asarray(
        [omori_integral(t_start_days, float(ti), k_hat, c_hat, p_hat) / max(exp_cnt, 1e-9) for ti in arr],
        dtype=np.float64,
    )
    emp = (np.arange(1, n + 1, dtype=np.float64)) / n
    ks_stat = float(np.max(np.abs(taus - emp)))

    # Parametric / nonparametric bootstrap CI (bounded replicates)
    rng = np.random.default_rng(random_seed)
    boot_k: list[float] = []
    boot_c: list[float] = []
    boot_p: list[float] = []
    for _ in range(bootstrap_replicates):
        samp = np.sort(rng.choice(arr, size=n, replace=True))
        bk, bc, bp, bll, _ = _optimize_cp(samp)
        if math.isfinite(bll):
            boot_k.append(bk)
            boot_c.append(bc)
            boot_p.append(bp)

    def _param(name: str, val: float, unit: str, samples: list[float], bounds: tuple[float, float] | None) -> ModelParameterEstimate:
        at_b = False
        if bounds is not None:
            at_b = val <= bounds[0] * 1.02 or val >= bounds[1] * 0.98
        se = float(np.std(samples, ddof=1)) if len(samples) >= 10 else None
        lo = float(np.percentile(samples, 2.5)) if len(samples) >= 10 else None
        hi = float(np.percentile(samples, 97.5)) if len(samples) >= 10 else None
        return ModelParameterEstimate(
            name=name,
            value=round(val, 5),
            unit=unit,
            se=round(se, 5) if se is not None else None,
            ci95_lower=round(lo, 5) if lo is not None else None,
            ci95_upper=round(hi, 5) if hi is not None else None,
            at_boundary=at_b,
        )

    kp = _param("K", k_hat, "events * days^(p-1)", boot_k, None)
    cp = _param("c", c_hat, "days", boot_c, c_bounds)
    pp = _param("p", p_hat, "dimensionless", boot_p, p_bounds)
    status: Literal["VALID", "BOUNDARY_SOLUTION", "CONVERGENCE_FAILED", "INSUFFICIENT_SAMPLE"] = (
        "BOUNDARY_SOLUTION" if (cp.at_boundary or pp.at_boundary) else "VALID"
    )
    out_chk = hashlib.sha256(
        json.dumps({"K": kp.value, "c": cp.value, "p": pp.value, "ll": round(ll_hat, 4)}).encode()
    ).hexdigest()
    return OmoriUtsuEstimate(
        run_id=run_id,
        sequence_key=sequence_key,
        snapshot_label=snapshot_label,
        t_start_days=t_start_days,
        t_end_days=t_end_days,
        mc_threshold=mc_threshold,
        event_count=n,
        k_param=kp,
        c_param=cp,
        p_param=pp,
        log_likelihood=round(ll_hat, 4),
        expected_count=round(exp_cnt, 3),
        ks_residual_statistic=round(ks_stat, 4),
        converged=True,
        iterations=iters,
        scientific_status=status,
        input_checksum=in_chk,
        output_checksum=out_chk,
        runtime_seconds=round(time.monotonic() - t0, 4),
    )


# ---------------------------------------------------------------------------
# 3. Bath's Law Descriptive Statistic (Section 18)
# ---------------------------------------------------------------------------


def compute_bath_law(
    *,
    sequence_key: str,
    snapshot_label: str,
    mainshock: AnalysisEvent,
    aftershocks: list[AnalysisEvent],
    observation_days: float,
) -> BathLawResult:
    """Compute magnitude-type-consistent Bath's law Delta M = M_main - M_max_aftershock."""
    main_mag = float(mainshock.magnitude) if mainshock.magnitude is not None else 0.0
    main_type = (mainshock.magnitude_type or "UNKNOWN").strip() or "UNKNOWN"
    main_fam = normalize_magnitude_family(main_type)
    rid = uuid5(_EQ6_NAMESPACE, f"bath:{sequence_key}:{snapshot_label}:{mainshock.event_id}:{len(aftershocks)}")

    with_mag = [e for e in aftershocks if e.magnitude is not None]
    if not with_mag:
        return BathLawResult(
            result_id=rid,
            sequence_key=sequence_key,
            snapshot_label=snapshot_label,
            mainshock_magnitude=main_mag,
            mainshock_magnitude_type=main_type,
            magnitude_types_compatible=False,
            observation_days=observation_days,
            aftershock_count=0,
            scientific_status="INSUFFICIENT_DATA",
        )

    same_fam = [e for e in with_mag if normalize_magnitude_family(e.magnitude_type) == main_fam]
    if same_fam:
        largest = max(same_fam, key=lambda e: float(e.magnitude or -9.0))
        l_mag = float(largest.magnitude or 0.0)
        l_type = (largest.magnitude_type or "UNKNOWN").strip()
        return BathLawResult(
            result_id=rid,
            sequence_key=sequence_key,
            snapshot_label=snapshot_label,
            mainshock_magnitude=round(main_mag, 3),
            mainshock_magnitude_type=main_type,
            largest_aftershock_magnitude=round(l_mag, 3),
            largest_aftershock_magnitude_type=l_type,
            magnitude_types_compatible=True,
            delta_m=round(main_mag - l_mag, 3),
            observation_days=observation_days,
            aftershock_count=len(same_fam),
            scientific_status="DESCRIPTIVE_ONLY",
        )

    # No same-family aftershock: NEVER subtract incompatible magnitude scales!
    largest_any = max(with_mag, key=lambda e: float(e.magnitude or -9.0))
    return BathLawResult(
        result_id=rid,
        sequence_key=sequence_key,
        snapshot_label=snapshot_label,
        mainshock_magnitude=round(main_mag, 3),
        mainshock_magnitude_type=main_type,
        largest_aftershock_magnitude=round(float(largest_any.magnitude or 0.0), 3),
        largest_aftershock_magnitude_type=(largest_any.magnitude_type or "UNKNOWN").strip(),
        magnitude_types_compatible=False,
        delta_m=None,
        observation_days=observation_days,
        aftershock_count=len(with_mag),
        scientific_status="INCOMPATIBLE_MAGNITUDE_TYPES",
    )


# ---------------------------------------------------------------------------
# 4. Temporal Homogeneous Poisson Baseline (Section 19)
# ---------------------------------------------------------------------------


def fit_poisson_baseline(
    train_times_days: list[float] | np.ndarray,
    eval_times_days: list[float] | np.ndarray,
    *,
    sequence_key: str,
    snapshot_label: str,
    train_start_days: float,
    train_end_days: float,
    eval_start_days: float,
    eval_end_days: float,
) -> PoissonBaselineRun:
    """Fit homogeneous Poisson rate strictly on training window and evaluate on held-out window."""
    tr = np.asarray(sorted(float(x) for x in train_times_days if train_start_days <= float(x) <= train_end_days), dtype=np.float64)
    # Half-open (eval_start_days, eval_end_days] when contiguous with train_end_days to prevent boundary double-counting
    if abs(eval_start_days - train_end_days) <= 1e-12:
        ev = np.asarray(sorted(float(x) for x in eval_times_days if eval_start_days < float(x) <= eval_end_days), dtype=np.float64)
    else:
        ev = np.asarray(sorted(float(x) for x in eval_times_days if eval_start_days <= float(x) <= eval_end_days), dtype=np.float64)
    assert_no_chronological_leakage(tr, ev, split_day=train_end_days)

    t_tr = max(train_end_days - train_start_days, 1e-9)
    t_ev = max(eval_end_days - eval_start_days, 1e-9)
    rate = len(tr) / t_tr
    exp_ev = rate * t_ev
    pi_lo, pi_hi = _poisson_pi95(exp_ev)
    tr_ll = (len(tr) * math.log(rate) - rate * t_tr) if rate > 0.0 else (0.0 if len(tr) == 0 else -math.inf)
    ev_ll = (len(ev) * math.log(rate) - rate * t_ev) if rate > 0.0 else (0.0 if len(ev) == 0 else -math.inf)

    in_chk = _checksum_times_mags(np.concatenate([tr, ev]))
    rid = uuid5(_EQ6_NAMESPACE, f"poisson:{sequence_key}:{snapshot_label}:{train_start_days}:{eval_end_days}:{in_chk}")
    return PoissonBaselineRun(
        run_id=rid,
        sequence_key=sequence_key,
        snapshot_label=snapshot_label,
        train_start_days=train_start_days,
        train_end_days=train_end_days,
        eval_start_days=eval_start_days,
        eval_end_days=eval_end_days,
        train_event_count=len(tr),
        eval_event_count=len(ev),
        rate_per_day=round(rate, 6),
        expected_eval_count=round(exp_ev, 3),
        eval_pi95_lower=pi_lo,
        eval_pi95_upper=pi_hi,
        train_log_likelihood=round(tr_ll, 4) if math.isfinite(tr_ll) else None,
        eval_log_likelihood=round(ev_ll, 4) if math.isfinite(ev_ll) else None,
        input_checksum=in_chk,
    )


# ---------------------------------------------------------------------------
# 5. Temporal ETAS Point-Process MLE & Stability (Sections 20, 21, 22)
# ---------------------------------------------------------------------------


def etas_branching_ratios(
    *,
    k: float,
    alpha: float,
    c: float,
    p: float,
    b_value: float,
    window_days: float = 365.0,
) -> tuple[float, float | None]:
    """Compute finite-window and asymptotic branching ratio for temporal ETAS.

    lambda(t) = mu + sum_{t_i < t} K * exp(alpha * (m_i - M0)) / (t - t_i + c)^p
    E[exp(alpha * (M - M0))] = beta / (beta - alpha) for alpha < beta = b * ln(10).
    """
    beta = b_value * LN_10
    if alpha >= beta - 1e-6:
        return math.inf, None
    mag_expect = beta / (beta - alpha)
    finite_int = omori_integral(0.0, window_days, k, c, p)
    eta_finite = finite_int * mag_expect
    eta_asymp: float | None = None
    if p > 1.0 + 1e-6:
        eta_asymp = (k * (c ** (1.0 - p)) / (p - 1.0)) * mag_expect
    return eta_finite, eta_asymp


def etas_temporal_log_likelihood(
    all_times: np.ndarray,
    all_mags: np.ndarray,
    *,
    t_start: float,
    t_end: float,
    m0: float,
    mu: float,
    k: float,
    alpha: float,
    c: float,
    p: float,
    max_history_events: int = 500,
) -> tuple[float, float]:
    """Exact temporal ETAS point-process log-likelihood & expected count over [t_start, t_end].

    Uses all preceding events (including prehistory < t_start) to drive intensity at events in [t_start, t_end].
    Memory-bounded: never allocates dense N x N matrix!
    """
    if mu <= 0.0 or k < 0.0 or alpha < 0.0 or c <= 0.0 or p <= 0.0 or t_end <= t_start:
        return -math.inf, 0.0

    # Expected count integral: mu * (t_end - t_start) + sum_{t_i < t_end} K * exp(alpha*(m_i - m0)) * I(max(t_start, t_i) - t_i, t_end - t_i)
    hist_mask = all_times < t_end
    h_times = all_times[hist_mask]
    h_mags = all_mags[hist_mask]
    prod_weights = k * np.exp(np.clip(alpha * (h_mags - m0), -30.0, 30.0))

    integral = mu * (t_end - t_start)
    for i in range(len(h_times)):
        ti = float(h_times[i])
        lo = max(0.0, t_start - ti)
        hi = t_end - ti
        if hi > lo:
            integral += float(prod_weights[i]) * omori_integral(lo, hi, 1.0, c, p)

    # Sum log lambda(t_j) for events j with t_start <= t_j <= t_end
    eval_indices = np.where((all_times >= t_start) & (all_times <= t_end))[0]
    if len(eval_indices) == 0:
        return -integral, integral

    sum_log_lam = 0.0
    for idx_np in eval_indices:
        j = int(idx_np)
        tj = float(all_times[j])
        start_i = max(0, j - max_history_events)
        if j > start_i:
            dt = tj - all_times[start_i:j]
            pos = dt > 1e-9
            if np.any(pos):
                w = k * np.exp(np.clip(alpha * (all_mags[start_i:j][pos] - m0), -30.0, 30.0))
                trig = float(np.sum(w * ((dt[pos] + c) ** (-p))))
            else:
                trig = 0.0
        else:
            trig = 0.0
        lam_j = mu + trig
        if lam_j <= 0.0 or not math.isfinite(lam_j):
            return -math.inf, integral
        sum_log_lam += math.log(lam_j)

    return sum_log_lam - integral, integral


def fit_temporal_etas_mle(
    all_times_days: list[float] | np.ndarray,
    all_magnitudes: list[float] | np.ndarray,
    *,
    sequence_key: str,
    snapshot_label: str,
    train_start_days: float,
    train_end_days: float,
    reference_magnitude_m0: float,
    b_value_assumed: float = 1.0,
    max_history_events: int = 500,
) -> ETASModelRun:
    """Bounded coordinate-search MLE for Temporal ETAS with strict subcriticality enforcement."""
    t0 = time.monotonic()
    order = np.argsort(np.asarray(all_times_days, dtype=np.float64), kind="mergesort")
    times = np.asarray(all_times_days, dtype=np.float64)[order]
    mags = np.asarray(all_magnitudes, dtype=np.float64)[order]

    # Strictly exclude any event after train_end_days to guarantee zero leakage!
    tr_mask = times <= train_end_days + 1e-12
    times_tr = times[tr_mask]
    mags_tr = mags[tr_mask]
    in_win_cnt = int(np.sum((times_tr >= train_start_days) & (times_tr <= train_end_days)))
    in_chk = _checksum_times_mags(times_tr, mags_tr)
    run_id = uuid5(
        _EQ6_NAMESPACE,
        f"etas:{sequence_key}:{snapshot_label}:{train_start_days}:{train_end_days}:{reference_magnitude_m0}:{in_chk}",
    )

    if in_win_cnt < 20 or train_end_days <= train_start_days:
        return ETASModelRun(
            run_id=run_id,
            sequence_key=sequence_key,
            snapshot_label=snapshot_label,
            reference_magnitude_m0=reference_magnitude_m0,
            b_value_assumed=b_value_assumed,
            train_start_days=train_start_days,
            train_end_days=max(train_end_days, train_start_days + 1e-6),
            train_event_count=in_win_cnt,
            converged=False,
            iterations=0,
            scientific_status="INSUFFICIENT_SAMPLE",
            input_checksum=in_chk,
            output_checksum=in_chk,
            runtime_seconds=round(time.monotonic() - t0, 4),
        )

    dur = max(train_end_days - train_start_days, 1e-6)
    base_rate = max(1e-4, in_win_cnt / dur)
    beta = b_value_assumed * LN_10

    # Bounds: mu > 0, K > 0, alpha in [0.05, 0.92 * beta], c in [1e-3, 5.0], p in [1.02, 2.2]
    bounds = [
        (math.log(max(1e-5, base_rate * 0.005)), math.log(base_rate * 2.0)),  # log(mu)
        (math.log(1e-4), math.log(50.0)),  # log(K)
        (0.05, min(2.2, 0.92 * beta)),  # alpha
        (math.log(1e-3), math.log(5.0)),  # log(c)
        (1.02, 2.2),  # p (strictly > 1 for finite asymptotic branching ratio)
    ]

    # Multi-start initialization (3 deterministic starting points)
    starts = [
        [math.log(base_rate * 0.25), math.log(0.05), min(1.0, 0.5 * beta), math.log(0.02), 1.15],
        [math.log(base_rate * 0.10), math.log(0.02), min(1.4, 0.7 * beta), math.log(0.05), 1.25],
        [math.log(base_rate * 0.50), math.log(0.10), min(0.6, 0.3 * beta), math.log(0.01), 1.10],
    ]

    best_ll = -math.inf
    best_x = starts[0]
    total_iters = 0

    for x0 in starts:
        x = [min(hi, max(lo, v)) for v, (lo, hi) in zip(x0, bounds, strict=True)]
        ll_cur, _ = etas_temporal_log_likelihood(
            times_tr, mags_tr, t_start=train_start_days, t_end=train_end_days,
            m0=reference_magnitude_m0, mu=math.exp(x[0]), k=math.exp(x[1]),
            alpha=x[2], c=math.exp(x[3]), p=x[4], max_history_events=max_history_events,
        )
        total_iters += 1
        steps = [0.5, 0.5, 0.25, 0.5, 0.15]
        for _ in range(30):
            improved = False
            for d in range(5):
                for sgn in (1.0, -1.0):
                    cand = list(x)
                    cand[d] = min(bounds[d][1], max(bounds[d][0], cand[d] + sgn * steps[d]))
                    ll_c, _ = etas_temporal_log_likelihood(
                        times_tr, mags_tr, t_start=train_start_days, t_end=train_end_days,
                        m0=reference_magnitude_m0, mu=math.exp(cand[0]), k=math.exp(cand[1]),
                        alpha=cand[2], c=math.exp(cand[3]), p=cand[4], max_history_events=max_history_events,
                    )
                    total_iters += 1
                    if ll_c > ll_cur + 1e-6:
                        ll_cur = ll_c
                        x = cand
                        improved = True
            if not improved:
                steps = [s * 0.5 for s in steps]
                if max(steps) < 1e-3:
                    break
        if ll_cur > best_ll:
            best_ll = ll_cur
            best_x = x

    mu_hat, k_hat, alpha_hat, c_hat, p_hat = (
        math.exp(best_x[0]),
        math.exp(best_x[1]),
        best_x[2],
        math.exp(best_x[3]),
        best_x[4],
    )
    eta_fin, eta_asym = etas_branching_ratios(
        k=k_hat, alpha=alpha_hat, c=c_hat, p=p_hat, b_value=b_value_assumed, window_days=365.0
    )
    is_sub = bool(eta_asym is not None and math.isfinite(eta_asym) and eta_asym < 1.0)
    at_b = [
        best_x[d] <= bounds[d][0] + 1e-3 or best_x[d] >= bounds[d][1] - 1e-3 for d in range(5)
    ]

    if not math.isfinite(best_ll):
        status: Literal[
            "VALID_SUBCRITICAL",
            "REJECTED_SUPERCRITICAL",
            "BOUNDARY_SOLUTION",
            "CONVERGENCE_FAILED",
            "INSUFFICIENT_SAMPLE",
        ] = "CONVERGENCE_FAILED"
    elif not is_sub:
        status = "REJECTED_SUPERCRITICAL"
    elif any(at_b):
        status = "BOUNDARY_SOLUTION"
    else:
        status = "VALID_SUBCRITICAL"

    out_chk = hashlib.sha256(
        json.dumps({"mu": round(mu_hat, 5), "K": round(k_hat, 5), "alpha": round(alpha_hat, 4), "c": round(c_hat, 5), "p": round(p_hat, 4)}).encode()
    ).hexdigest()
    return ETASModelRun(
        run_id=run_id,
        sequence_key=sequence_key,
        snapshot_label=snapshot_label,
        reference_magnitude_m0=reference_magnitude_m0,
        b_value_assumed=b_value_assumed,
        train_start_days=train_start_days,
        train_end_days=train_end_days,
        train_event_count=in_win_cnt,
        mu_param=ModelParameterEstimate(name="mu", value=round(mu_hat, 6), unit="events/day", at_boundary=at_b[0]),
        k_param=ModelParameterEstimate(name="K", value=round(k_hat, 6), unit="events * days^(p-1)", at_boundary=at_b[1]),
        alpha_param=ModelParameterEstimate(name="alpha", value=round(alpha_hat, 4), unit="1/mag", at_boundary=at_b[2]),
        c_param=ModelParameterEstimate(name="c", value=round(c_hat, 5), unit="days", at_boundary=at_b[3]),
        p_param=ModelParameterEstimate(name="p", value=round(p_hat, 4), unit="dimensionless", at_boundary=at_b[4]),
        train_log_likelihood=round(best_ll, 4) if math.isfinite(best_ll) else None,
        branching_ratio_finite_window=round(eta_fin, 4) if math.isfinite(eta_fin) else None,
        branching_ratio_asymptotic=round(eta_asym, 4) if (eta_asym is not None and math.isfinite(eta_asym)) else None,
        is_subcritical=is_sub,
        converged=math.isfinite(best_ll),
        iterations=total_iters,
        scientific_status=status,
        input_checksum=in_chk,
        output_checksum=out_chk,
        runtime_seconds=round(time.monotonic() - t0, 4),
    )


# ---------------------------------------------------------------------------
# 6. Chronological Model Comparison (Poisson vs Omori-Utsu vs Temporal ETAS)
# ---------------------------------------------------------------------------


def evaluate_models_chronologically(
    all_times_days: list[float] | np.ndarray,
    all_magnitudes: list[float] | np.ndarray,
    *,
    sequence_key: str,
    snapshot_label: str,
    train_window: tuple[float, float],
    eval_window: tuple[float, float],
    mc_threshold: float,
    b_value_assumed: float = 1.0,
) -> tuple[PoissonBaselineRun, OmoriUtsuEstimate, ETASModelRun, ScientificEvaluationRun]:
    """Run identical-window chronological holdout comparison of Poisson, Omori-Utsu, and Temporal ETAS."""
    order = np.argsort(np.asarray(all_times_days, dtype=np.float64), kind="mergesort")
    times = np.asarray(all_times_days, dtype=np.float64)[order]
    mags = np.asarray(all_magnitudes, dtype=np.float64)[order]

    t1, t2 = train_window
    e1, e2 = eval_window
    if e1 < t2 - 1e-12:
        raise ValueError("Evaluation window must start at or after training window end (no leakage).")

    tr_times = times[(times >= t1) & (times <= t2)]
    ev_times = times[(times > e1) & (times <= e2)] if abs(e1 - t2) <= 1e-12 else times[(times >= e1) & (times <= e2)]
    assert_no_chronological_leakage(tr_times, ev_times, split_day=t2)

    pois = fit_poisson_baseline(
        tr_times, ev_times, sequence_key=sequence_key, snapshot_label=snapshot_label,
        train_start_days=t1, train_end_days=t2, eval_start_days=e1, eval_end_days=e2,
    )
    omori = fit_omori_utsu_mle(
        tr_times, sequence_key=sequence_key, snapshot_label=snapshot_label,
        t_start_days=t1, t_end_days=t2, mc_threshold=mc_threshold, bootstrap_replicates=40,
    )
    etas = fit_temporal_etas_mle(
        times, mags, sequence_key=sequence_key, snapshot_label=snapshot_label,
        train_start_days=t1, train_end_days=t2, reference_magnitude_m0=mc_threshold,
        b_value_assumed=b_value_assumed,
    )

    # Evaluate held-out log-likelihoods on the EXACT same eval_window [e1, e2]
    omori_ev_ll: float | None = None
    omori_exp: float | None = None
    omori_in_pi: bool | None = None
    if omori.converged and omori.k_param and omori.c_param and omori.p_param:
        omori_ev_ll = round(
            omori_log_likelihood(ev_times, e1, e2, omori.k_param.value, omori.c_param.value, omori.p_param.value),
            4,
        )
        omori_exp = round(omori_integral(e1, e2, omori.k_param.value, omori.c_param.value, omori.p_param.value), 3)
        o_lo, o_hi = _poisson_pi95(omori_exp)
        omori_in_pi = o_lo <= len(ev_times) <= o_hi

    etas_ev_ll: float | None = None
    etas_exp: float | None = None
    etas_in_pi: bool | None = None
    if etas.converged and etas.is_subcritical and etas.mu_param and etas.k_param and etas.alpha_param and etas.c_param and etas.p_param:
        ll_e, exp_e = etas_temporal_log_likelihood(
            times, mags, t_start=e1, t_end=e2, m0=mc_threshold,
            mu=etas.mu_param.value, k=etas.k_param.value, alpha=etas.alpha_param.value,
            c=etas.c_param.value, p=etas.p_param.value,
        )
        if math.isfinite(ll_e):
            etas_ev_ll = round(ll_e, 4)
            etas_exp = round(exp_e, 3)
            e_lo, e_hi = _poisson_pi95(etas_exp)
            etas_in_pi = e_lo <= len(ev_times) <= e_hi

    n_ev = len(ev_times)
    omori_igpe = (
        round((omori_ev_ll - pois.eval_log_likelihood) / n_ev, 4)
        if (n_ev > 0 and omori_ev_ll is not None and pois.eval_log_likelihood is not None)
        else None
    )
    etas_igpe = (
        round((etas_ev_ll - pois.eval_log_likelihood) / n_ev, 4)
        if (n_ev > 0 and etas_ev_ll is not None and pois.eval_log_likelihood is not None)
        else None
    )

    cands: list[tuple[float, Literal["POISSON", "OMORI_UTSU", "TEMPORAL_ETAS"]]] = []
    if pois.eval_log_likelihood is not None:
        cands.append((pois.eval_log_likelihood, "POISSON"))
    if omori_ev_ll is not None:
        cands.append((omori_ev_ll, "OMORI_UTSU"))
    if etas_ev_ll is not None:
        cands.append((etas_ev_ll, "TEMPORAL_ETAS"))
    best: Literal["POISSON", "OMORI_UTSU", "TEMPORAL_ETAS", "INCONCLUSIVE"] = (
        max(cands, key=lambda x: x[0])[1] if cands and n_ev > 0 else "INCONCLUSIVE"
    )

    in_chk = _checksum_times_mags(times, mags)
    ev_id = uuid5(_EQ6_NAMESPACE, f"eval:{sequence_key}:{snapshot_label}:{t1}:{t2}:{e1}:{e2}:{in_chk}")
    eval_run = ScientificEvaluationRun(
        evaluation_id=ev_id,
        sequence_key=sequence_key,
        snapshot_label=snapshot_label,
        train_window_days=train_window,
        eval_window_days=eval_window,
        mc_threshold=mc_threshold,
        train_event_count=len(tr_times),
        eval_event_count=n_ev,
        poisson_eval_ll=pois.eval_log_likelihood,
        omori_eval_ll=omori_ev_ll,
        etas_eval_ll=etas_ev_ll,
        omori_igpe_vs_poisson=omori_igpe,
        etas_igpe_vs_poisson=etas_igpe,
        poisson_expected_count=pois.expected_eval_count,
        omori_expected_count=omori_exp,
        etas_expected_count=etas_exp,
        poisson_in_pi95=(pois.eval_pi95_lower <= n_ev <= pois.eval_pi95_upper),
        omori_in_pi95=omori_in_pi,
        etas_in_pi95=etas_in_pi,
        best_model_by_ll=best,
        limitations=(
            "Retrospective chronological holdout on revised historical catalogues (as_of_eligible=false); "
            "NOT strict prospective operational forecast validation."
        ),
        input_checksum=in_chk,
    )
    return pois, omori, etas, eval_run


# ---------------------------------------------------------------------------
# 7. Deterministic Synthetic Point-Process Simulators (Section 34 — Bounded!)
# ---------------------------------------------------------------------------


def simulate_omori_sequence(
    *,
    k: float,
    c: float,
    p: float,
    t_start: float = 0.0,
    t_end: float = 90.0,
    seed: int = 20261128,
    max_events: int = 10000,
) -> list[float]:
    """Exact inverse-CDF / thinning simulation of non-homogeneous Modified Omori-Utsu process."""
    rng = random.Random(seed)
    exp_n = omori_integral(t_start, t_end, k, c, p)
    if exp_n > max_events:
        raise ValueError(f"Expected Omori event count {exp_n:.1f} exceeds safety bound {max_events}")
    # Draw Poisson(exp_n) count
    n_draw = int(np.random.default_rng(seed).poisson(exp_n))
    n_draw = min(n_draw, max_events)
    out: list[float] = []
    for _ in range(n_draw):
        u = rng.random()
        if abs(p - 1.0) < 1e-6:
            t_val = (t_start + c) * (((t_end + c) / (t_start + c)) ** u) - c
        else:
            one_m_p = 1.0 - p
            a1 = (t_start + c) ** one_m_p
            a2 = (t_end + c) ** one_m_p
            t_val = ((a1 + u * (a2 - a1)) ** (1.0 / one_m_p)) - c
        out.append(max(t_start, min(t_end, t_val)))
    out.sort()
    return out


def simulate_temporal_etas(
    *,
    mu: float,
    k: float,
    alpha: float,
    c: float,
    p: float,
    m0: float = 2.5,
    b_value: float = 1.0,
    t_end: float = 100.0,
    seed: int = 20261128,
    max_events: int = 5000,
) -> tuple[list[float], list[float]]:
    """Bounded Ogata thinning simulation of subcritical Temporal ETAS (rejects supercritical)."""
    _, eta_asym = etas_branching_ratios(k=k, alpha=alpha, c=c, p=p, b_value=b_value)
    if eta_asym is None or eta_asym >= 1.0:
        raise ValueError(f"Refusing to simulate supercritical/unstable ETAS (eta={eta_asym})")

    rng = random.Random(seed)
    beta = b_value * LN_10
    times: list[float] = []
    mags: list[float] = []
    t = 0.0
    while t < t_end and len(times) < max_events:
        # Upper bound intensity at current t (intensity is non-increasing between events!)
        lam_bar = mu
        for ti, mi in zip(times[-300:], mags[-300:], strict=True):
            lam_bar += k * math.exp(alpha * (mi - m0)) / ((t - ti + c) ** p)
        dt = -math.log(max(1e-12, 1.0 - rng.random())) / max(lam_bar, 1e-9)
        t += dt
        if t >= t_end:
            break
        lam_t = mu
        for ti, mi in zip(times[-300:], mags[-300:], strict=True):
            lam_t += k * math.exp(alpha * (mi - m0)) / ((t - ti + c) ** p)
        if rng.random() * lam_bar <= lam_t:
            m = m0 - math.log(max(1e-12, 1.0 - rng.random())) / beta
            times.append(t)
            mags.append(round(m, 2))
    return times, mags


def build_reference_sequence(
    events: list[AnalysisEvent],
    *,
    sequence_key: str,
    snapshot_label: str,
    aoi_code: str,
    mainshock_time_approx: datetime,
    mainshock_lat_approx: float,
    mainshock_lon_approx: float,
    spatial_radius_km: float = 60.0,
    temporal_window_days: float = 90.0,
    mc_threshold: float = 2.0,
    mc_policy: str = "DISCLOSED",
    magnitude_type_policy: str = "ALL_WITH_DISCLOSURE",
) -> tuple[EarthquakeSequence, AnalysisEvent | None, list[AnalysisEvent]]:
    """Extract a provenance-verified historical mainshock & candidate aftershock sequence."""
    # Locate actual mainshock in catalogue within +/- 2 hours and 50 km of approximate coordinates
    win_start = mainshock_time_approx - timedelta(hours=2)
    win_end = mainshock_time_approx + timedelta(hours=2)
    main_cands = [
        e
        for e in events
        if win_start <= e.origin_time <= win_end
        and e.magnitude is not None
        and haversine_km_scalar(mainshock_lat_approx, mainshock_lon_approx, float(e.latitude), float(e.longitude)) <= 50.0
    ]
    if not main_cands:
        raise ValueError(f"Mainshock not found in snapshot {snapshot_label} for {sequence_key}")
    mainshock = max(main_cands, key=lambda e: float(e.magnitude or 0.0))

    seq_end = mainshock.origin_time + timedelta(days=temporal_window_days)
    cands = [
        e
        for e in events
        if mainshock.origin_time < e.origin_time <= seq_end
        and e.event_id != mainshock.event_id
        and haversine_km_scalar(float(mainshock.latitude), float(mainshock.longitude), float(e.latitude), float(e.longitude)) <= spatial_radius_km
    ]
    eligible = sorted(
        [e for e in cands if e.magnitude is not None and float(e.magnitude) >= mc_threshold - 1e-9],
        key=lambda e: (e.origin_time, e.event_id),
    )
    in_chk = hashlib.sha256(
        "\n".join(f"{e.event_id}|{e.origin_time.isoformat()}|{e.magnitude}" for e in eligible).encode()
    ).hexdigest()
    sid = uuid5(_EQ6_NAMESPACE, f"seq:{sequence_key}:{snapshot_label}:{mainshock.event_id}:{mc_threshold}")
    seq = EarthquakeSequence(
        sequence_id=sid,
        sequence_key=sequence_key,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        mainshock_event_id=mainshock.event_id,
        mainshock_provider=mainshock.provider,
        mainshock_origin_time=mainshock.origin_time,
        mainshock_latitude=round(float(mainshock.latitude), 5),
        mainshock_longitude=round(float(mainshock.longitude), 5),
        mainshock_magnitude=round(float(mainshock.magnitude or 0.0), 3),
        mainshock_magnitude_type=(mainshock.magnitude_type or "UNKNOWN").strip() or "UNKNOWN",
        spatial_radius_km=spatial_radius_km,
        temporal_window_days=temporal_window_days,
        mc_threshold=mc_threshold,
        mc_policy=mc_policy,
        magnitude_type_policy=magnitude_type_policy,
        candidate_aftershock_count=len(cands),
        eligible_aftershock_count=len(eligible),
        data_quality_note=(
            f"Extracted from immutable {snapshot_label}; mainshock provenance={mainshock.provider}/{mainshock.event_id}."
        ),
        input_checksum=in_chk,
    )
    return seq, mainshock, eligible
