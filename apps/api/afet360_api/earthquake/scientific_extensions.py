"""EQ-BE4 Scientific Extensions: STAI Diagnostics, Omori-Utsu Joint Uncertainty & Sensitivity.

Strict scientific boundaries:
- STAI (Short-Term Aftershock Incompleteness): evaluates empirical early-time completeness
  diagnostics on persisted sequence members; NEVER fabricates unobserved physical earthquake
  counts; keeps full parametric STAI correction as FEASIBILITY_ONLY (requires station-level
  detection thresholds absent from FDSN bulletins).
- Omori-Utsu Joint Uncertainty: uses deterministic Parametric NHPP Bootstrap (inverse-CDF
  time-rescaling) evaluating each replicate's JOINT (K_b, c_b, p_b) tuple on a fixed log-spaced
  time grid (NEVER marginal parameter CIs). Explicitly separates parameter uncertainty bands
  from future event prediction intervals.
- Preserves supercritical ETAS rejections (REJECTED_SUPERCRITICAL) and Denizli
  INSUFFICIENT_SAMPLE untouched; NEVER fabricates ETAS uncertainty bands for rejected fits.
- Sensitivity analysis uses pre-defined parameter grids (Mc shifts, t_start/t_end windows)
  without retrospective cherry-picking; never overwrites primary cohorts (Sisam 60km/70km v2).
- Reasenberg declustering remains FEASIBILITY_ONLY.
- research_only=true, official_warning=false, official_early_warning=false, as_of_eligible=false.
"""

from __future__ import annotations

from datetime import UTC, datetime
from hashlib import sha256
import json
import math
from typing import Any
from uuid import UUID, uuid5

import numpy as np

from afet360_api.earthquake.aftershocks import (
    fit_omori_utsu_mle,
    omori_integral,
)


def omori_rate(t_days: float, k: float, c: float, p: float) -> float:
    return float(k / ((t_days + c) ** p))

EQ_BE4_SCI_NS = UUID("36000000-0000-4000-8000-00000000be04")

STAI_METHOD_VERSION = "eq_be4.stai_empirical_diagnostics.v1"
OMORI_UNCERTAINTY_VERSION = "eq_be4.omori_joint_nhpp_bootstrap.v1"
SENSITIVITY_METHOD_VERSION = "eq_be4.aftershock_sensitivity_grid.v1"

STAI_EARLY_WINDOWS_DAYS: tuple[tuple[float, float], ...] = (
    (0.0, 0.25),
    (0.25, 1.0),
    (1.0, 3.0),
    (3.0, 10.0),
    (10.0, 30.0),
    (30.0, 90.0),
)

DEFAULT_UNCERTAINTY_TIME_GRID_DAYS: tuple[float, ...] = tuple(
    round(float(x), 4) for x in np.geomspace(0.1, 90.0, 25)
)


def _canonical_sha256(obj: Any) -> str:
    return sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    ).hexdigest()


# ---------------------------------------------------------------------------
# 1. STAI Empirical Early-Time Incompleteness Diagnostics (Sections 40-43)
# ---------------------------------------------------------------------------


def compute_stai_cohort_diagnostics(
    *,
    sequence_id: UUID,
    sequence_key: str,
    snapshot_label: str,
    mc_threshold: float,
    members: list[dict[str, Any]],
) -> dict[str, Any]:
    """Compute empirical early-time post-mainshock completeness diagnostics (STAI).

    Strictly distinguishes zero observed events from unobserved physical events.
    Full parametric STAI rate correction (Helmstetter et al. 2006 / Hainzl 2016)
    remains FEASIBILITY_ONLY without station-level detection threshold metadata.
    """
    windows_out: list[dict[str, Any]] = []
    first_24h_eligible = 0
    total_eligible = 0
    total_candidates = len(members)

    for w_start, w_end in STAI_EARLY_WINDOWS_DAYS:
        in_win = [
            m
            for m in members
            if w_start <= float(m["elapsed_days"]) < w_end
        ]
        elig = [m for m in in_win if m["eligibility_status"] == "ELIGIBLE"]
        below = [m for m in in_win if m["eligibility_status"] == "EXCLUDED_BELOW_MC"]
        mags = [float(m["magnitude"]) for m in in_win if m.get("magnitude") is not None]
        elig_mags = [float(m["magnitude"]) for m in elig if m.get("magnitude") is not None]

        if w_end <= 1.0:
            first_24h_eligible += len(elig)
        total_eligible += len(elig)

        dur = max(w_end - w_start, 1e-9)
        windows_out.append(
            {
                "window_start_days": w_start,
                "window_end_days": w_end,
                "duration_days": dur,
                "candidate_count": len(in_win),
                "eligible_count": len(elig),
                "below_mc_count": len(below),
                "observed_eligible_rate_per_day": round(len(elig) / dur, 4),
                "min_observed_magnitude": round(min(mags), 3) if mags else None,
                "median_observed_magnitude": round(float(np.median(mags)), 3) if mags else None,
                "median_eligible_magnitude": round(float(np.median(elig_mags)), 3) if elig_mags else None,
                "observation_state": (
                    "OBSERVED_EVENTS_PRESENT"
                    if in_win
                    else "ZERO_OBSERVED_NOT_PROVEN_ZERO_PHYSICAL"
                ),
            }
        )

    # Compare early (0-1d) vs late (10-90d) median observed magnitude as an empirical STAI indicator
    early_mags = [
        float(m["magnitude"])
        for m in members
        if 0.0 <= float(m["elapsed_days"]) < 1.0 and m.get("magnitude") is not None
    ]
    late_mags = [
        float(m["magnitude"])
        for m in members
        if 10.0 <= float(m["elapsed_days"]) < 90.0 and m.get("magnitude") is not None
    ]
    early_med = round(float(np.median(early_mags)), 3) if len(early_mags) >= 5 else None
    late_med = round(float(np.median(late_mags)), 3) if len(late_mags) >= 5 else None
    mag_shift = (
        round(early_med - late_med, 3)
        if (early_med is not None and late_med is not None)
        else None
    )

    if total_eligible < 50 or first_24h_eligible < 10:
        validity_status = "INSUFFICIENT_SAMPLE"
        correction_status = "FEASIBILITY_ONLY"
        diagnostic_note = (
            f"Insufficient early-time sample support (total_eligible={total_eligible}, "
            f"first_24h_eligible={first_24h_eligible}); STAI parameter estimation is not identifiable."
        )
    else:
        validity_status = "EMPIRICAL_DIAGNOSTIC_ONLY"
        correction_status = "FEASIBILITY_ONLY"
        diagnostic_note = (
            f"Early-window empirical diagnostic computed (first_24h_eligible={first_24h_eligible}, "
            f"early_vs_late_median_mag_shift={mag_shift}). Full parametric STAI rate correction "
            "(Helmstetter et al. 2006 / Hainzl 2016) remains FEASIBILITY_ONLY because unobserved "
            "physical events cannot be inferred without station-level waveform detection thresholds."
        )

    in_chk = _canonical_sha256(
        {
            "sequence_id": str(sequence_id),
            "sequence_key": sequence_key,
            "mc_threshold": mc_threshold,
            "member_count": total_candidates,
            "first_24h_eligible": first_24h_eligible,
        }
    )
    payload = {
        "sequence_id": str(sequence_id),
        "sequence_key": sequence_key,
        "snapshot_label": snapshot_label,
        "mc_threshold": mc_threshold,
        "total_candidate_members": total_candidates,
        "total_eligible_members": total_eligible,
        "first_24h_eligible_count": first_24h_eligible,
        "early_0_1d_median_magnitude": early_med,
        "late_10_90d_median_magnitude": late_med,
        "early_minus_late_median_mag_shift": mag_shift,
        "windows": windows_out,
        "stai_correction_status": correction_status,
        "literature_references": [
            "Helmstetter, A., Kagan, Y. Y., & Jackson, D. D. (2006). Comparison of short-term and time-independent earthquake forecast models for southern California. BSSA 96(1):90-106.",
            "Hainzl, S. (2016). Rate-dependent incompleteness of earthquake catalogs. Seismological Research Letters 87(2A):337-344.",
        ],
        "diagnostic_note": diagnostic_note,
    }
    out_chk = _canonical_sha256(payload)
    study_id = uuid5(
        EQ_BE4_SCI_NS, f"stai:{sequence_key}:{snapshot_label}:{in_chk}"
    )

    return {
        "id": study_id,
        "study_type": "STAI_DIAGNOSTIC",
        "sequence_id": sequence_id,
        "sequence_key": sequence_key,
        "snapshot_label": snapshot_label,
        "method_version": STAI_METHOD_VERSION,
        "random_seed": None,
        "validity_status": validity_status,
        "parameters": {
            "mc_threshold": mc_threshold,
            "windows_days": [list(w) for w in STAI_EARLY_WINDOWS_DAYS],
            "min_total_eligible": 50,
            "min_first_24h_eligible": 10,
        },
        "result_payload": payload,
        "input_checksum": in_chk,
        "output_checksum": out_chk,
        "source_rights": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
        "created_at": datetime.now(UTC).isoformat(),
    }


# ---------------------------------------------------------------------------
# 2. Omori-Utsu Joint Parameter & Curve Uncertainty (Parametric NHPP Bootstrap)
# ---------------------------------------------------------------------------


def _sample_omori_nhpp_times(
    rng: np.random.Generator,
    *,
    k: float,
    c: float,
    p: float,
    t_start: float,
    t_end: float,
) -> np.ndarray:
    """Simulate exact event times from a Non-Homogeneous Poisson Process with Omori-Utsu rate."""
    total_expected = omori_integral(t_start, t_end, k, c, p)
    n_sim = int(rng.poisson(max(total_expected, 0.0)))
    if n_sim <= 0:
        return np.empty(0, dtype=np.float64)
    u = rng.uniform(0.0, 1.0, size=n_sim)
    a = t_start + c
    b = t_end + c
    if abs(p - 1.0) < 1e-6:
        # Inverse of ln((t+c)/a) / ln(b/a) = u  =>  t+c = a * (b/a)^u
        tc = a * ((b / a) ** u)
    else:
        q = 1.0 - p
        # Inverse of ((t+c)^q - a^q) / (b^q - a^q) = u
        tc = (a**q + u * (b**q - a**q)) ** (1.0 / q)
    times = np.clip(tc - c, t_start, t_end)
    times.sort()
    return times


def compute_omori_joint_uncertainty(
    *,
    sequence_id: UUID,
    sequence_key: str,
    snapshot_label: str,
    mc_threshold: float,
    eligible_times_days: list[float],
    t_start_days: float = 0.1,
    t_end_days: float = 90.0,
    replicates: int = 60,
    random_seed: int = 20261204,
    time_grid_days: tuple[float, ...] = DEFAULT_UNCERTAINTY_TIME_GRID_DAYS,
) -> dict[str, Any]:
    """Compute joint (K, c, p) parameter & rate curve uncertainty via Parametric NHPP Bootstrap.

    NEVER uses marginal parameter CIs to construct curve bands; evaluates each replicate's
    joint (K_b, c_b, p_b) tuple across the time grid and records failed-fit accounting.
    """
    clean_times = sorted(
        float(t) for t in eligible_times_days if t_start_days <= float(t) <= t_end_days
    )
    in_chk = _canonical_sha256(
        {
            "sequence_id": str(sequence_id),
            "sequence_key": sequence_key,
            "t_start_days": t_start_days,
            "t_end_days": t_end_days,
            "mc_threshold": mc_threshold,
            "n": len(clean_times),
            "times_sha": _canonical_sha256([round(t, 6) for t in clean_times]),
            "replicates": replicates,
            "seed": random_seed,
        }
    )

    base_fit = fit_omori_utsu_mle(
        clean_times,
        sequence_key=sequence_key,
        snapshot_label=snapshot_label,
        t_start_days=t_start_days,
        t_end_days=t_end_days,
        mc_threshold=mc_threshold,
        bootstrap_replicates=0,
        random_seed=random_seed,
    )

    if (
        base_fit.scientific_status not in {"VALID", "BOUNDARY_SOLUTION"}
        or base_fit.k_param is None
        or base_fit.c_param is None
        or base_fit.p_param is None
    ):
        payload = {
            "sequence_id": str(sequence_id),
            "sequence_key": sequence_key,
            "snapshot_label": snapshot_label,
            "t_start_days": t_start_days,
            "t_end_days": t_end_days,
            "mc_threshold": mc_threshold,
            "eligible_event_count": len(clean_times),
            "base_fit_status": base_fit.scientific_status,
            "replicates_requested": replicates,
            "valid_fit_count": 0,
            "failed_fit_count": 0,
            "valid_fit_fraction": 0.0,
            "curve_band": [],
            "uncertainty_semantics": "NOT_COMPUTED_INSUFFICIENT_SAMPLE",
        }
        out_chk = _canonical_sha256(payload)
        return {
            "id": uuid5(EQ_BE4_SCI_NS, f"omori_unc:{sequence_key}:{snapshot_label}:{in_chk}"),
            "study_type": "OMORI_JOINT_UNCERTAINTY",
            "sequence_id": sequence_id,
            "sequence_key": sequence_key,
            "snapshot_label": snapshot_label,
            "method_version": OMORI_UNCERTAINTY_VERSION,
            "random_seed": random_seed,
            "validity_status": "INSUFFICIENT_SAMPLE",
            "parameters": {
                "t_start_days": t_start_days,
                "t_end_days": t_end_days,
                "mc_threshold": mc_threshold,
                "replicates": replicates,
                "resampling_method": "PARAMETRIC_NHPP_INVERSE_CDF_BOOTSTRAP",
                "c_bounds": [1e-4, 10.0],
                "p_bounds": [0.3, 2.5],
            },
            "result_payload": payload,
            "input_checksum": in_chk,
            "output_checksum": out_chk,
            "source_rights": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
            "created_at": datetime.now(UTC).isoformat(),
        }

    k0 = float(base_fit.k_param.value)
    c0 = float(base_fit.c_param.value)
    p0 = float(base_fit.p_param.value)
    rng = np.random.default_rng(random_seed)

    joint_k: list[float] = []
    joint_c: list[float] = []
    joint_p: list[float] = []
    curve_matrix: list[list[float]] = []
    failed_fits = 0

    for idx in range(replicates):
        sim_times = _sample_omori_nhpp_times(
            rng, k=k0, c=c0, p=p0, t_start=t_start_days, t_end=t_end_days
        )
        if len(sim_times) < 15:
            failed_fits += 1
            continue
        rep_fit = fit_omori_utsu_mle(
            sim_times,
            sequence_key=sequence_key,
            snapshot_label=snapshot_label,
            t_start_days=t_start_days,
            t_end_days=t_end_days,
            mc_threshold=mc_threshold,
            bootstrap_replicates=0,
            random_seed=random_seed + idx + 1,
        )
        if (
            rep_fit.scientific_status not in {"VALID", "BOUNDARY_SOLUTION"}
            or rep_fit.k_param is None
            or rep_fit.c_param is None
            or rep_fit.p_param is None
        ):
            failed_fits += 1
            continue
        kb = float(rep_fit.k_param.value)
        cb = float(rep_fit.c_param.value)
        pb = float(rep_fit.p_param.value)
        joint_k.append(kb)
        joint_c.append(cb)
        joint_p.append(pb)
        # Evaluate JOINT (K_b, c_b, p_b) curve at every time grid point
        curve_matrix.append([float(omori_rate(tg, kb, cb, pb)) for tg in time_grid_days])

    valid_count = len(joint_k)
    valid_frac = round(valid_count / max(replicates, 1), 4)

    curve_band: list[dict[str, Any]] = []
    if valid_count >= 10:
        mat = np.asarray(curve_matrix, dtype=np.float64)
        for j, tg in enumerate(time_grid_days):
            col = mat[:, j]
            q05, q16, q50, q84, q95 = np.percentile(col, [5, 16, 50, 84, 95])
            curve_band.append(
                {
                    "elapsed_days": tg,
                    "mle_rate_per_day": round(float(omori_rate(tg, k0, c0, p0)), 5),
                    "p05_rate_per_day": round(float(q05), 5),
                    "p16_rate_per_day": round(float(q16), 5),
                    "p50_rate_per_day": round(float(q50), 5),
                    "p84_rate_per_day": round(float(q84), 5),
                    "p95_rate_per_day": round(float(q95), 5),
                }
            )
        corr_kp = float(np.corrcoef(joint_k, joint_p)[0, 1]) if np.std(joint_k) > 0 and np.std(joint_p) > 0 else None
        corr_cp = float(np.corrcoef(joint_c, joint_p)[0, 1]) if np.std(joint_c) > 0 and np.std(joint_p) > 0 else None
        corr_kc = float(np.corrcoef(joint_k, joint_c)[0, 1]) if np.std(joint_k) > 0 and np.std(joint_c) > 0 else None
        validity = "VALID_JOINT_UNCERTAINTY"
    else:
        corr_kp = corr_cp = corr_kc = None
        validity = "INSUFFICIENT_VALID_REPLICATES"

    def _ci(vals: list[float]) -> dict[str, float] | None:
        if len(vals) < 10:
            return None
        q05, q50, q95 = np.percentile(vals, [5, 50, 95])
        return {"p05": round(float(q05), 5), "p50": round(float(q50), 5), "p95": round(float(q95), 5)}

    payload = {
        "sequence_id": str(sequence_id),
        "sequence_key": sequence_key,
        "snapshot_label": snapshot_label,
        "t_start_days": t_start_days,
        "t_end_days": t_end_days,
        "mc_threshold": mc_threshold,
        "eligible_event_count": len(clean_times),
        "mle_point_estimate": {"K": round(k0, 5), "c": round(c0, 5), "p": round(p0, 5)},
        "resampling_method": "PARAMETRIC_NHPP_INVERSE_CDF_BOOTSTRAP",
        "confidence_interval_method": "EMPIRICAL_PERCENTILE_JOINT_REPLICATES_5_16_50_84_95",
        "random_seed": random_seed,
        "replicates_requested": replicates,
        "valid_fit_count": valid_count,
        "failed_fit_count": failed_fits,
        "valid_fit_fraction": valid_frac,
        "parameter_summary": {
            "K": _ci(joint_k),
            "c": _ci(joint_c),
            "p": _ci(joint_p),
            "joint_correlations": {
                "corr_K_p": round(corr_kp, 4) if corr_kp is not None and math.isfinite(corr_kp) else None,
                "corr_c_p": round(corr_cp, 4) if corr_cp is not None and math.isfinite(corr_cp) else None,
                "corr_K_c": round(corr_kc, 4) if corr_kc is not None and math.isfinite(corr_kc) else None,
            },
        },
        "rate_unit": "events_per_day",
        "curve_band": curve_band,
        "uncertainty_semantics": "PARAMETER_UNCERTAINTY_BAND_NOT_FUTURE_PREDICTION_INTERVAL",
        "limitations": (
            "Parametric NHPP bootstrap reflects sampling uncertainty of Omori-Utsu (K, c, p) under "
            "an assumed stationary-completeness point process; it is NOT a future event prediction "
            "interval and does NOT account for unmodeled STAI or secondary aftershock clustering."
        ),
    }
    out_chk = _canonical_sha256(payload)
    return {
        "id": uuid5(EQ_BE4_SCI_NS, f"omori_unc:{sequence_key}:{snapshot_label}:{in_chk}"),
        "study_type": "OMORI_JOINT_UNCERTAINTY",
        "sequence_id": sequence_id,
        "sequence_key": sequence_key,
        "snapshot_label": snapshot_label,
        "method_version": OMORI_UNCERTAINTY_VERSION,
        "random_seed": random_seed,
        "validity_status": validity,
        "parameters": {
            "t_start_days": t_start_days,
            "t_end_days": t_end_days,
            "mc_threshold": mc_threshold,
            "replicates": replicates,
            "resampling_method": "PARAMETRIC_NHPP_INVERSE_CDF_BOOTSTRAP",
            "c_bounds": [1e-4, 10.0],
            "p_bounds": [0.3, 2.5],
        },
        "result_payload": payload,
        "input_checksum": in_chk,
        "output_checksum": out_chk,
        "source_rights": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
        "created_at": datetime.now(UTC).isoformat(),
    }


# ---------------------------------------------------------------------------
# 3. Controlled Sensitivity Grid (Pre-Defined Non-Cherry-Picked Ranges)
# ---------------------------------------------------------------------------


def compute_aftershock_sensitivity_grid(
    *,
    sequence_id: UUID,
    sequence_key: str,
    snapshot_label: str,
    base_mc: float,
    members: list[dict[str, Any]],
) -> dict[str, Any]:
    """Evaluate pre-defined Mc shift and fitting-window sensitivity without overwriting primary cohorts."""
    mc_shifts = (-0.2, 0.0, 0.2, 0.5)
    windows = ((0.1, 30.0), (0.1, 60.0), (0.1, 90.0), (1.0, 90.0))

    cases: list[dict[str, Any]] = []
    for dmc in mc_shifts:
        mc_val = round(base_mc + dmc, 2)
        for t1, t2 in windows:
            times = [
                float(m["elapsed_days"])
                for m in members
                if m.get("magnitude") is not None
                and float(m["magnitude"]) >= mc_val
                and t1 <= float(m["elapsed_days"]) <= t2
            ]
            fit = fit_omori_utsu_mle(
                times,
                sequence_key=sequence_key,
                snapshot_label=snapshot_label,
                t_start_days=t1,
                t_end_days=t2,
                mc_threshold=mc_val,
                bootstrap_replicates=0,
                random_seed=20261204,
            )
            cases.append(
                {
                    "mc_shift": dmc,
                    "mc_used": mc_val,
                    "t_start_days": t1,
                    "t_end_days": t2,
                    "event_count": len(times),
                    "scientific_status": fit.scientific_status,
                    "k_param": round(float(fit.k_param.value), 5) if fit.k_param is not None else None,
                    "c_param": round(float(fit.c_param.value), 5) if fit.c_param is not None else None,
                    "p_param": round(float(fit.p_param.value), 5) if fit.p_param is not None else None,
                    "log_likelihood": round(float(fit.log_likelihood), 4)
                    if fit.log_likelihood is not None
                    else None,
                }
            )

    valid_cases = sum(
        1 for c in cases if c["scientific_status"] in {"VALID", "BOUNDARY_SOLUTION"}
    )
    in_chk = _canonical_sha256(
        {
            "sequence_id": str(sequence_id),
            "sequence_key": sequence_key,
            "base_mc": base_mc,
            "member_count": len(members),
            "mc_shifts": list(mc_shifts),
            "windows": [list(w) for w in windows],
        }
    )
    payload = {
        "sequence_id": str(sequence_id),
        "sequence_key": sequence_key,
        "snapshot_label": snapshot_label,
        "base_mc": base_mc,
        "predefined_grid": {
            "mc_shifts": list(mc_shifts),
            "windows_days": [list(w) for w in windows],
        },
        "total_cases": len(cases),
        "valid_fit_cases": valid_cases,
        "insufficient_sample_cases": len(cases) - valid_cases,
        "cases": cases,
        "primary_cohort_preserved": True,
        "note": (
            "Pre-defined sensitivity grid only; does NOT overwrite primary cohort fits or "
            "Sisam 60km (184) / 70km v2 (186) identities."
        ),
    }
    out_chk = _canonical_sha256(payload)
    return {
        "id": uuid5(EQ_BE4_SCI_NS, f"sens:{sequence_key}:{snapshot_label}:{in_chk}"),
        "study_type": "AFTERSHOCK_SENSITIVITY_GRID",
        "sequence_id": sequence_id,
        "sequence_key": sequence_key,
        "snapshot_label": snapshot_label,
        "method_version": SENSITIVITY_METHOD_VERSION,
        "random_seed": 20261204,
        "validity_status": "VALID_SENSITIVITY_GRID" if valid_cases > 0 else "INSUFFICIENT_SAMPLE",
        "parameters": payload["predefined_grid"],
        "result_payload": payload,
        "input_checksum": in_chk,
        "output_checksum": out_chk,
        "source_rights": "LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED",
        "created_at": datetime.now(UTC).isoformat(),
    }
