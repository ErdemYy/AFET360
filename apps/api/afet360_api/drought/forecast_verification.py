"""DROUGHT-9 National Seasonal Drought Forecasting, Hindcast Verification & Calibration Readiness.

Strict scientific boundaries:
- Research-grade verification & calibration readiness ONLY; NEVER operational drought
  declaration, live forecast service, or uncalibrated probability claim.
- Separates 5 forecast data classes: OPERATIONAL_FORECAST_ARCHIVE, RETROSPECTIVE_HINDCAST,
  PROSPECTIVE_CAPTURE, STATISTICAL_RESEARCH_BASELINE, SYNTHETIC_TEST_FIXTURE.
- Separates ECMWF SEAS5 (system=5) from SEAS5.1 (system=51) — never merges silently.
- Strictly rejects future observations after observed_data_cutoff in rolling SPI forecasts.
- Strictly excludes held-out years from model climatology fitting.
- Enforces chronological split + overlap embargo (never random train/test split).
- Computes deterministic, categorical (-1.0/-1.5/-2.0), and probabilistic (Empirical CRPS,
  Fair CRPS, CRPSS, Brier, BSS with training-only ref prob, reliability, rank histogram,
  spread-skill) metrics with init-year bootstrap 95% CIs.
- Raw ensemble exceedance fraction is strictly separated from calibrated_probability (None).
"""

from __future__ import annotations

import calendar
import hashlib
import inspect
import json
from typing import Any

import numpy as np

from .historical_drought_impacts import compute_average_ranks_tie_aware

DROUGHT9_SCHEMA_REVISION = "dr_0010_forecast_verification"
DROUGHT9_METHOD_VERSION = "DR9_SEASONAL_FORECAST_VERIFICATION_V1"

# Section 33 Immutable Scientific & Governance Statuses
IMMUTABLE_DR9_STATUS: dict[str, Any] = {
    "phase": "DROUGHT-9",
    "status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "ml_status": "MODEL_NOT_TRAINED",
    "model_readiness": "NOT_MODEL_READY",
    "calibration_status": "NOT_CALIBRATED",
    "forecast_active": False,
    "official_drought_declaration": False,
    "operational_drought_declaration": False,
    "official_flash_drought_warning": False,
    "official_agricultural_drought_declaration": False,
    "crop_yield_prediction_active": False,
    "crop_loss_estimation_active": False,
    "economic_loss_prediction_active": False,
    "attribution_claim": False,
    "global_system_baseline_frozen": False,
    "graphify_status": "NOT_RUN",
}

FORECAST_DATA_CLASSES = frozenset(
    {
        "OPERATIONAL_FORECAST_ARCHIVE",
        "RETROSPECTIVE_HINDCAST",
        "PROSPECTIVE_CAPTURE",
        "STATISTICAL_RESEARCH_BASELINE",
        "SYNTHETIC_TEST_FIXTURE",
    }
)

SEASONAL_FORECAST_SOURCE_REGISTRY: list[dict[str, Any]] = [
    {
        "source_id": "C3S_ECMWF_SEAS51_SYS51",
        "provider": "Copernicus C3S / ECMWF",
        "dataset_id": "seasonal-monthly-single-levels",
        "model": "ECMWF SEAS5.1",
        "system_version": "51",
        "forecast_edition": "SEAS5.1_OPERATIONAL_AND_HINDCAST",
        "hindcast_period": "1993-2016 (25 members)",
        "ensemble_roster": "51 operational / 25 hindcast",
        "initialization_frequency": "MONTHLY_1ST_00UTC",
        "lead_months": [1, 2, 3, 4, 5, 6],
        "native_resolution_deg": 1.0,
        "units_precip": "m s-1 (monthly mean rate)",
        "units_t2m": "K (monthly mean)",
        "publication_policy": "MONTHLY_RELEASE_13TH_12UTC",
        "acquisition_permission": "CDS_ACCOUNT_AND_C3S_LICENCE_REQUIRED",
        "data_license": "C3S_COPERNICUS_LICENCE",
        "merge_with_sys5_allowed": False,
    },
    {
        "source_id": "C3S_ECMWF_SEAS5_SYS5",
        "provider": "Copernicus C3S / ECMWF",
        "dataset_id": "seasonal-monthly-single-levels",
        "model": "ECMWF SEAS5 (Legacy)",
        "system_version": "5",
        "forecast_edition": "SEAS5_LEGACY_ARCHIVE",
        "hindcast_period": "1993-2016 (25 members)",
        "ensemble_roster": "51 operational / 25 hindcast",
        "initialization_frequency": "MONTHLY_1ST_00UTC",
        "lead_months": [1, 2, 3, 4, 5, 6],
        "native_resolution_deg": 1.0,
        "units_precip": "m s-1 (monthly mean rate)",
        "units_t2m": "K (monthly mean)",
        "publication_policy": "SUPERSEDED_BY_SYS51_NOV_2022",
        "acquisition_permission": "CDS_ACCOUNT_AND_C3S_LICENCE_REQUIRED",
        "data_license": "C3S_COPERNICUS_LICENCE",
        "merge_with_sys5_allowed": False,
    },
    {
        "source_id": "NOAA_CFSV2_SEASONAL",
        "provider": "NOAA / NCEP",
        "dataset_id": "CFSv2_Seasonal_Monthly",
        "model": "NCEP CFSv2",
        "system_version": "2",
        "forecast_edition": "FEASIBILITY_ONLY_NOT_ACQUIRED",
        "hindcast_period": "1982-2010",
        "ensemble_roster": "24-40 lagged members",
        "initialization_frequency": "DAILY_LAGGED",
        "lead_months": [1, 2, 3, 4, 5, 6, 9],
        "native_resolution_deg": 1.0,
        "units_precip": "kg m-2 s-1",
        "units_t2m": "K",
        "publication_policy": "NOAA_OPEN_PUBLIC_DOMAIN",
        "acquisition_permission": "PUBLIC_OPEN_FEASIBILITY_ONLY",
        "data_license": "US_PUBLIC_DOMAIN",
        "merge_with_sys5_allowed": False,
    },
    {
        "source_id": "MET9_GFS_GEFS_SHORT_RANGE",
        "provider": "AFET360 MET-8R/MET-9 Reuse Registry",
        "dataset_id": "GFS_GEFS_SHORT_RANGE_PILOT",
        "model": "NOAA GFS / GEFS (Short-Range)",
        "system_version": "GEFSv12",
        "forecast_edition": "SHORT_RANGE_NOT_SEASONAL",
        "hindcast_period": "N/A (24-72h pilot)",
        "ensemble_roster": "31/31 members (short-range)",
        "initialization_frequency": "00Z/12Z",
        "lead_months": [],
        "native_resolution_deg": 0.25,
        "units_precip": "mm",
        "units_t2m": "K",
        "publication_policy": "NOT_SUBSTITUTABLE_FOR_SEASONAL_VERIFICATION",
        "acquisition_permission": "LOCAL_READONLY_SHORT_RANGE_ONLY",
        "data_license": "NOAA_PUBLIC_DOMAIN",
        "merge_with_sys5_allowed": False,
    },
]

READINESS_CONTRACTS_DR9: dict[str, dict[str, Any]] = {
    "SPEI_FORECAST": {
        "indicator": "SPEI",
        "status": "SPEI_FORECAST_INSUFFICIENT_INPUTS",
        "reason": "Full FAO-56 Penman-Monteith seasonal forecast inputs (radiation, wind, dewpoint, pressure) not acquired; T2m+precip alone cannot produce standard FAO-56 ET0.",
    },
    "SSMI_FORECAST": {
        "indicator": "SSMI",
        "status": "SSMI_FORECAST_NOT_AVAILABLE",
        "reason": "Seasonal multi-layer volumetric soil moisture forecast archive not acquired in DROUGHT-9.",
    },
    "SRI_FORECAST": {
        "indicator": "SRI",
        "status": "SRI_FORECAST_NOT_AVAILABLE",
        "reason": "Seasonal hydrological runoff / GloFAS seasonal forecast archive not acquired in DROUGHT-9.",
    },
    "FLASH_DROUGHT_FORECAST": {
        "indicator": "FLASH_DROUGHT",
        "status": "FLASH_DROUGHT_FORECAST_NOT_VALIDATED",
        "reason": "Monthly seasonal forecasts cannot resolve pentad-scale flash drought onset/intensification.",
    },
}

CALIBRATION_READINESS_CATALOG: list[dict[str, Any]] = [
    {
        "method_id": "MEAN_BIAS_ADJUSTMENT",
        "status": "FEASIBILITY_ONLY_NOT_CALIBRATED",
        "requires_heldout_hindcast": True,
    },
    {
        "method_id": "ENSEMBLE_BIAS_SPREAD_DIAGNOSTICS",
        "status": "DIAGNOSTIC_READY_NOT_CALIBRATED",
        "requires_heldout_hindcast": True,
    },
    {
        "method_id": "QUANTILE_MAPPING",
        "status": "FEASIBILITY_ONLY_NOT_CALIBRATED",
        "requires_heldout_hindcast": True,
    },
    {
        "method_id": "LOGISTIC_EVENT_PROBABILITY",
        "status": "FEASIBILITY_ONLY_NOT_CALIBRATED",
        "requires_heldout_hindcast": True,
    },
    {
        "method_id": "ISOTONIC_CALIBRATION",
        "status": "FEASIBILITY_ONLY_NOT_CALIBRATED",
        "requires_heldout_hindcast": True,
    },
    {
        "method_id": "EMOS_POSTPROCESSING",
        "status": "FEASIBILITY_ONLY_NOT_CALIBRATED",
        "requires_heldout_hindcast": True,
    },
]

PROSPECTIVE_CAPTURE_PROTOCOL: dict[str, Any] = {
    "protocol_id": "DR9_PROSPECTIVE_IMMUTABLE_CAPTURE_V1",
    "background_downloader_active": False,
    "live_forecast_service_active": False,
    "required_envelope_fields": [
        "snapshot_id",
        "provider",
        "model_system_version",
        "issue_time_utc",
        "publication_time_utc",
        "ingestion_time_utc",
        "raw_file_sha256",
        "provider_revision",
        "forecast_cutoff_utc",
        "target_observation_availability_utc",
        "verification_timestamp_utc",
        "data_vintage_id",
    ],
}


def map_lead_month_to_valid_ym(
    init_year: int, init_month: int, lead_month: int
) -> dict[str, Any]:
    """Map (init_year, init_month, lead_month >= 1) to exact valid calendar month & days.

    Convention (C3S monthly seasonal): lead_month=1 corresponds to the initialization month
    for monthly-mean forecast from the 1st of init_month (or target = init + lead - 1).
    Explicitly returns valid_year, valid_month, valid_ym, calendar_days, and is_leap_year.
    """
    if not (1 <= init_month <= 12):
        raise ValueError(f"Invalid init_month: {init_month}")
    if lead_month < 1:
        raise ValueError(f"lead_month must be >= 1, got {lead_month}")
    total_m = (init_year * 12 + (init_month - 1)) + (lead_month - 1)
    v_year, v_m0 = divmod(total_m, 12)
    v_month = v_m0 + 1
    days = calendar.monthrange(v_year, v_month)[1]
    return {
        "init_ym": f"{init_year:04d}-{init_month:02d}",
        "lead_month": lead_month,
        "valid_year": v_year,
        "valid_month": v_month,
        "valid_ym": f"{v_year:04d}-{v_month:02d}",
        "calendar_days": days,
        "is_leap_year": calendar.isleap(v_year),
    }


def convert_seasonal_precip_rate_to_monthly_mm(
    precip_rate_m_per_s: float | np.ndarray,
    *,
    valid_year: int,
    valid_month: int,
    source_unit: str = "m s-1",
) -> np.ndarray:
    """Convert seasonal monthly-mean precipitation rate (m/s) to monthly total (mm/month)."""
    if source_unit not in ("m s-1", "m/s", "kg m-2 s-1"):
        raise ValueError(f"Unsupported precipitation rate unit: {source_unit}")
    days = calendar.monthrange(valid_year, valid_month)[1]
    arr = np.asarray(precip_rate_m_per_s, dtype=np.float64)
    # 1 m/s = 1000 mm/s; 1 kg m-2 s-1 = 1 mm/s
    scale = 1000.0 if source_unit in ("m s-1", "m/s") else 1.0
    return arr * scale * 86400.0 * float(days)


def validate_ensemble_roster(
    member_ids: list[int | str],
    member_values: np.ndarray,
    *,
    expected_member_count: int,
    threshold: float = -1.0,
) -> dict[str, Any]:
    """Validate ensemble member completeness, duplicates, n=1 std guard, and raw exceedance."""
    vals = np.asarray(member_values, dtype=np.float64)
    if len(member_ids) != vals.size:
        raise ValueError("member_ids and member_values length mismatch")
    if expected_member_count < 1:
        raise ValueError("expected_member_count must be >= 1")

    dup_count = len(member_ids) - len(set(member_ids))
    if dup_count > 0:
        raise ValueError(f"Duplicate ensemble member IDs detected: {dup_count}")

    finite_mask = np.isfinite(vals)
    qc_valid = vals[finite_mask]
    n_valid = int(qc_valid.size)
    completeness = round(min(1.0, n_valid / float(expected_member_count)), 4)
    roster_scope = (
        "FULL_ROSTER"
        if n_valid == expected_member_count
        else "PARTIAL_OR_INCOMPLETE_ROSTER"
    )

    if n_valid == 0:
        return {
            "expected_member_count": expected_member_count,
            "acquired_member_count": len(member_ids),
            "qc_valid_member_count": 0,
            "duplicate_member_count": 0,
            "completeness_fraction": 0.0,
            "roster_scope": "EMPTY_ROSTER",
            "ensemble_mean": None,
            "ensemble_median": None,
            "ensemble_std": None,
            "raw_exceedance_fraction": None,
            "calibrated_probability": None,
        }

    # n=1 -> sample std MUST be None (NULL)!
    ens_std = round(float(np.std(qc_valid, ddof=1)), 4) if n_valid >= 2 else None
    raw_exc = round(float(np.mean(qc_valid <= threshold)), 4)

    return {
        "expected_member_count": expected_member_count,
        "acquired_member_count": len(member_ids),
        "qc_valid_member_count": n_valid,
        "duplicate_member_count": 0,
        "completeness_fraction": completeness,
        "roster_scope": roster_scope,
        "ensemble_mean": round(float(np.mean(qc_valid)), 4),
        "ensemble_median": round(float(np.median(qc_valid)), 4),
        "ensemble_q10": round(float(np.percentile(qc_valid, 10)), 4),
        "ensemble_q90": round(float(np.percentile(qc_valid, 90)), 4),
        "ensemble_std": ens_std,
        "raw_exceedance_fraction": raw_exc,
        "calibrated_probability": None,  # Strictly NULL when NOT_CALIBRATED!
        "is_calibrated": False,
    }


def compute_held_out_model_climatology(
    hindcast_years: np.ndarray,
    hindcast_values: np.ndarray,
    *,
    held_out_year: int,
    system_version: str,
    init_month: int,
    lead_month: int,
    variable_id: str,
) -> dict[str, Any]:
    """Compute seasonal model climatology STRICTLY excluding held_out_year."""
    yrs = np.asarray(hindcast_years, dtype=np.int32)
    vals = np.asarray(hindcast_values, dtype=np.float64)
    if yrs.size != vals.size:
        raise ValueError("hindcast_years and hindcast_values length mismatch")
    train_mask = (yrs != held_out_year) & np.isfinite(vals)
    n_train = int(np.sum(train_mask))
    if n_train < 5:
        return {
            "status": "INSUFFICIENT_HINDCAST_YEARS",
            "held_out_year": held_out_year,
            "held_out_excluded": True,
            "mean": None,
            "std": None,
        }
    tr = vals[train_mask]
    return {
        "status": "COMPUTED_HELD_OUT_EXCLUDED",
        "system_version": system_version,
        "init_month": init_month,
        "lead_month": lead_month,
        "variable_id": variable_id,
        "held_out_year": held_out_year,
        "held_out_excluded": True,
        "training_year_count": n_train,
        "mean": round(float(np.mean(tr)), 4),
        "std": round(float(np.std(tr, ddof=1)), 4) if n_train >= 2 else None,
    }


def build_rolling_spi_forecast_inputs(
    observed_ym_values: dict[str, float],
    forecast_ym_values: dict[str, float],
    *,
    observed_data_cutoff_ym: str,
    window_months: int,
    target_ym: str,
    fitted_baseline_id: str,
) -> dict[str, Any]:
    """Assemble rolling k-month SPI forecast inputs strictly blocking future observations.

    Any observation with ym > observed_data_cutoff_ym raises ValueError (leakage guard).
    """
    for obs_ym in observed_ym_values:
        if obs_ym > observed_data_cutoff_ym:
            raise ValueError(
                f"Future observation leakage blocked: {obs_ym} > cutoff {observed_data_cutoff_ym}"
            )
    ty, tm = int(target_ym[:4]), int(target_ym[5:7])
    t_idx = ty * 12 + (tm - 1)
    needed_yms = [
        f"{(t_idx - k) // 12:04d}-{(t_idx - k) % 12 + 1:02d}"
        for k in range(window_months - 1, -1, -1)
    ]
    obs_cnt = 0
    fc_cnt = 0
    total_mm = 0.0
    for ym in needed_yms:
        if ym <= observed_data_cutoff_ym:
            if ym not in observed_ym_values or not np.isfinite(observed_ym_values[ym]):
                return {"status": "MISSING_OBSERVED_MONTH", "missing_ym": ym}
            total_mm += float(observed_ym_values[ym])
            obs_cnt += 1
        else:
            if ym not in forecast_ym_values or not np.isfinite(forecast_ym_values[ym]):
                return {"status": "MISSING_FORECAST_MONTH", "missing_ym": ym}
            total_mm += float(forecast_ym_values[ym])
            fc_cnt += 1

    return {
        "status": "VALID_ROLLING_FORECAST_INPUT",
        "target_ym": target_ym,
        "window_months": window_months,
        "observed_data_cutoff": observed_data_cutoff_ym,
        "observation_month_count": obs_cnt,
        "forecast_month_count": fc_cnt,
        "rolling_total_mm": round(total_mm, 3),
        "fitted_baseline_id": fitted_baseline_id,
        "calibration_status": "UNCALIBRATED_RESEARCH_FORECAST",
    }


def validate_chronological_split_and_embargo(
    train_years: list[int],
    val_years: list[int],
    eval_years: list[int],
    *,
    embargo_years: int = 0,
    is_loyo_diagnostic: bool = False,
) -> dict[str, Any]:
    """Validate strictly chronological non-overlapping splits with embargo guard."""
    if not train_years or not val_years or not eval_years:
        raise ValueError("Train, validation, and evaluation splits cannot be empty")
    if embargo_years < 0:
        raise ValueError("embargo_years must be >= 0")
    if (
        set(train_years) & set(val_years)
        or set(val_years) & set(eval_years)
        or set(train_years) & set(eval_years)
    ):
        raise ValueError("Overlapping years detected across chronological splits")
    if max(train_years) + embargo_years >= min(val_years):
        raise ValueError("Train/validation chronological ordering or embargo violated")
    if max(val_years) + embargo_years >= min(eval_years):
        raise ValueError(
            "Validation/evaluation chronological ordering or embargo violated"
        )
    return {
        "status": "VALID_CHRONOLOGICAL_SPLIT",
        "train_span": [min(train_years), max(train_years)],
        "val_span": [min(val_years), max(val_years)],
        "eval_span": [min(eval_years), max(eval_years)],
        "embargo_years": embargo_years,
        "is_loyo_diagnostic": is_loyo_diagnostic,
        "strict_as_of_equivalent": not is_loyo_diagnostic,
    }


def compute_deterministic_metrics(
    forecast: np.ndarray,
    observed: np.ndarray,
    *,
    baseline_forecast: np.ndarray | None = None,
    min_samples: int = 5,
) -> dict[str, Any]:
    """Compute MAE, RMSE, Bias, MedAE, Pearson, tie-aware Spearman, and MSESS."""
    f = np.asarray(forecast, dtype=np.float64)
    o = np.asarray(observed, dtype=np.float64)
    ok = np.isfinite(f) & np.isfinite(o)
    n = int(np.sum(ok))
    if n < min_samples:
        return {
            "status": "INSUFFICIENT_SAMPLE",
            "sample_count": n,
            "mae": None,
            "rmse": None,
            "bias": None,
            "medae": None,
            "pearson_r": None,
            "spearman_rho": None,
            "msess": None,
        }
    fc, ob = f[ok], o[ok]
    err = fc - ob
    mse = float(np.mean(err**2))
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(mse))
    bias = float(np.mean(err))
    medae = float(np.median(np.abs(err)))

    pr = (
        round(float(np.corrcoef(fc, ob)[0, 1]), 4)
        if (float(np.std(fc)) > 1e-12 and float(np.std(ob)) > 1e-12)
        else None
    )
    sr = (
        round(
            float(
                np.corrcoef(
                    compute_average_ranks_tie_aware(fc),
                    compute_average_ranks_tie_aware(ob),
                )[0, 1]
            ),
            4,
        )
        if (float(np.std(fc)) > 1e-12 and float(np.std(ob)) > 1e-12)
        else None
    )

    msess: float | None = None
    if baseline_forecast is not None:
        bf = np.asarray(baseline_forecast, dtype=np.float64)[ok]
        if np.all(np.isfinite(bf)):
            mse_ref = float(np.mean((bf - ob) ** 2))
            if mse_ref > 1e-12:
                msess = round(1.0 - mse / mse_ref, 4)

    return {
        "status": "COMPUTED",
        "sample_count": n,
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "bias": round(bias, 4),
        "medae": round(medae, 4),
        "pearson_r": pr,
        "spearman_rho": sr,
        "msess": msess,
    }


def compute_categorical_drought_metrics(
    forecast: np.ndarray,
    observed: np.ndarray,
    *,
    threshold: float = -1.0,
) -> dict[str, Any]:
    """Compute drought threshold contingency table & POD/FAR/CSI/FBIAS/ETS/Precision/Recall."""
    f = np.asarray(forecast, dtype=np.float64)
    o = np.asarray(observed, dtype=np.float64)
    ok = np.isfinite(f) & np.isfinite(o)
    fc, ob = f[ok] <= threshold, o[ok] <= threshold
    hits = int(np.sum(fc & ob))
    misses = int(np.sum((~fc) & ob))
    fa = int(np.sum(fc & (~ob)))
    cn = int(np.sum((~fc) & (~ob)))
    n = hits + misses + fa + cn
    pos_obs = hits + misses
    pos_fc = hits + fa

    pod = round(hits / pos_obs, 4) if pos_obs > 0 else None
    far = round(fa / pos_fc, 4) if pos_fc > 0 else None
    csi = round(hits / (hits + misses + fa), 4) if (hits + misses + fa) > 0 else None
    fbias = round(pos_fc / pos_obs, 4) if pos_obs > 0 else None
    precision = round(hits / pos_fc, 4) if pos_fc > 0 else None
    recall = pod

    ets: float | None = None
    if n > 0:
        hits_rand = (pos_fc * pos_obs) / float(n)
        denom = (hits + misses + fa) - hits_rand
        if denom > 1e-12:
            ets = round((hits - hits_rand) / denom, 4)

    return {
        "threshold": threshold,
        "sample_count": n,
        "hits": hits,
        "misses": misses,
        "false_alarms": fa,
        "correct_negatives": cn,
        "positive_event_count": pos_obs,
        "negative_event_count": fa + cn,
        "pod": pod,
        "far": far,
        "csi": csi,
        "frequency_bias": fbias,
        "ets": ets,
        "precision": precision,
        "recall": recall,
        "is_physical_indicator_label_not_economic_impact": True,
    }


def compute_probabilistic_metrics(
    ensemble_members_2d: np.ndarray,
    observed_1d: np.ndarray,
    *,
    threshold: float = -1.0,
    train_climatology_event_prob: float | None = None,
) -> dict[str, Any]:
    """Compute Empirical CRPS, Fair CRPS, Brier Score, BSS, Spread-Skill & Rank Histogram."""
    ens = np.asarray(ensemble_members_2d, dtype=np.float64)  # (N, M)
    obs = np.asarray(observed_1d, dtype=np.float64)  # (N,)
    if ens.ndim != 2 or ens.shape[0] != obs.size:
        raise ValueError(
            "ensemble_members_2d must have shape (N, M) matching observed_1d"
        )
    ok = np.isfinite(obs) & np.all(np.isfinite(ens), axis=1)
    n = int(np.sum(ok))
    m = ens.shape[1]
    if n < 3 or m < 2:
        return {
            "status": "INSUFFICIENT_ENSEMBLE_OR_SAMPLE",
            "sample_count": n,
            "member_count": m,
        }

    e_ok = ens[ok]
    o_ok = obs[ok]

    # Empirical CRPS and Fair CRPS per case
    crps_emp_list: list[float] = []
    crps_fair_list: list[float] = []
    rank_hist = [0] * (m + 1)
    for i in range(n):
        mem = e_ok[i]
        y = float(o_ok[i])
        term1 = float(np.mean(np.abs(mem - y)))
        diff_mat = np.abs(mem[:, None] - mem[None, :])
        sum_pair = float(np.sum(diff_mat))
        crps_emp_list.append(term1 - sum_pair / (2.0 * m * m))
        crps_fair_list.append(term1 - sum_pair / (2.0 * m * (m - 1)))
        r = int(np.sum(mem < y))
        rank_hist[r] += 1

    # Brier Score & BSS using TRAINING-ONLY climatology probability!
    raw_prob = np.mean(e_ok <= threshold, axis=1)
    obs_bin = (o_ok <= threshold).astype(np.float64)
    brier = float(np.mean((raw_prob - obs_bin) ** 2))
    bss: float | None = None
    if (
        train_climatology_event_prob is not None
        and 0.0 <= train_climatology_event_prob <= 1.0
    ):
        brier_ref = float(np.mean((train_climatology_event_prob - obs_bin) ** 2))
        if brier_ref > 1e-12:
            bss = round(1.0 - brier / brier_ref, 4)

    # Spread-skill ratio (RMSE of ensemble mean vs RMS ensemble spread)
    ens_mean = np.mean(e_ok, axis=1)
    rmse_mean = float(np.sqrt(np.mean((ens_mean - o_ok) ** 2)))
    rms_spread = float(np.sqrt(np.mean(np.var(e_ok, axis=1, ddof=1))))
    spread_skill = round(rms_spread / rmse_mean, 4) if rmse_mean > 1e-12 else None

    # 5-bin Reliability Diagram
    bins = [(0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.01)]
    rel_bins = []
    for lo, hi in bins:
        bm = (raw_prob >= lo) & (raw_prob < hi)
        cnt = int(np.sum(bm))
        rel_bins.append(
            {
                "bin": f"[{lo:.1f},{min(hi, 1.0):.1f}]",
                "count": cnt,
                "mean_forecast_prob": round(float(np.mean(raw_prob[bm])), 4)
                if cnt > 0
                else None,
                "observed_freq": round(float(np.mean(obs_bin[bm])), 4)
                if cnt > 0
                else None,
            }
        )

    return {
        "status": "COMPUTED",
        "sample_count": n,
        "member_count": m,
        "empirical_crps": round(float(np.mean(crps_emp_list)), 4),
        "fair_crps": round(float(np.mean(crps_fair_list)), 4),
        "brier_score": round(brier, 4),
        "brier_skill_score": bss,
        "train_ref_event_prob_used": train_climatology_event_prob,
        "rmse_ensemble_mean": round(rmse_mean, 4),
        "rms_ensemble_spread": round(rms_spread, 4),
        "spread_skill_ratio": spread_skill,
        "rank_histogram": rank_hist,
        "reliability_bins": rel_bins,
        "calibrated_probability": None,
    }


def compute_init_year_bootstrap_ci(
    init_years: np.ndarray,
    forecast: np.ndarray,
    observed: np.ndarray,
    *,
    n_bootstrap: int = 500,
    seed: int = 42,
) -> dict[str, Any]:
    """Bootstrap 95% CI for MAE/RMSE resampling by UNIQUE initialization year."""
    yrs = np.asarray(init_years, dtype=np.int32)
    f = np.asarray(forecast, dtype=np.float64)
    o = np.asarray(observed, dtype=np.float64)
    ok = np.isfinite(f) & np.isfinite(o)
    yrs_ok, f_ok, o_ok = yrs[ok], f[ok], o[ok]
    unique_yrs = np.unique(yrs_ok)
    if unique_yrs.size < 3:
        return {
            "unique_init_years": int(unique_yrs.size),
            "raw_sample_count": int(f_ok.size),
            "mae_ci95": [None, None],
            "rmse_ci95": [None, None],
        }
    rng = np.random.default_rng(seed)
    maes, rmses = [], []
    for _ in range(n_bootstrap):
        sampled = rng.choice(unique_yrs, size=unique_yrs.size, replace=True)
        errs = np.concatenate([f_ok[yrs_ok == y] - o_ok[yrs_ok == y] for y in sampled])
        maes.append(float(np.mean(np.abs(errs))))
        rmses.append(float(np.sqrt(np.mean(errs**2))))
    return {
        "unique_init_years": int(unique_yrs.size),
        "raw_sample_count": int(f_ok.size),
        "mae_ci95": [
            round(float(np.percentile(maes, 2.5)), 4),
            round(float(np.percentile(maes, 97.5)), 4),
        ],
        "rmse_ci95": [
            round(float(np.percentile(rmses, 2.5)), 4),
            round(float(np.percentile(rmses, 97.5)), 4),
        ],
        "effective_independence_note": "Resampled by unique initialization year; spatially correlated cells are NOT independent.",
    }


def classify_onset_recovery_transition(
    initial_spi: float | None,
    forecast_spi: float | None,
    *,
    threshold: float = -1.0,
) -> dict[str, Any]:
    """Classify drought transition candidate with explicit left/right censoring flags."""
    if (
        initial_spi is None
        or forecast_spi is None
        or not (np.isfinite(initial_spi) and np.isfinite(forecast_spi))
    ):
        return {
            "transition_class": "INSUFFICIENT_DATA",
            "left_censored": False,
            "right_censored": True,
        }
    init_dry = initial_spi <= threshold
    fc_dry = forecast_spi <= threshold
    if not init_dry and fc_dry:
        cls = "DROUGHT_ONSET_CANDIDATE"
    elif init_dry and fc_dry:
        cls = (
            "INTENSIFICATION_CANDIDATE"
            if forecast_spi < initial_spi - 0.25
            else "PERSISTENCE_CANDIDATE"
        )
    elif init_dry and not fc_dry:
        cls = "RECOVERY_CANDIDATE"
    else:
        cls = "NON_DROUGHT_PERSISTENCE"
    return {
        "transition_class": cls,
        "left_censored": init_dry,
        "right_censored": fc_dry,
        "exact_daily_onset_available": False,
    }


def compute_dr9_method_fingerprint() -> dict[str, Any]:
    """Generate deterministic SHA-256 fingerprint of DROUGHT-9 verification functions."""
    fns: list[Any] = [
        map_lead_month_to_valid_ym,
        convert_seasonal_precip_rate_to_monthly_mm,
        validate_ensemble_roster,
        compute_held_out_model_climatology,
        build_rolling_spi_forecast_inputs,
        validate_chronological_split_and_embargo,
        compute_deterministic_metrics,
        compute_categorical_drought_metrics,
        compute_probabilistic_metrics,
        compute_init_year_bootstrap_ci,
        classify_onset_recovery_transition,
    ]
    payload = {
        "method_version": DROUGHT9_METHOD_VERSION,
        "schema_revision": DROUGHT9_SCHEMA_REVISION,
        "sources": {fn.__name__: inspect.getsource(fn) for fn in fns},
        "immutable_status": IMMUTABLE_DR9_STATUS,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return {
        "method_version": DROUGHT9_METHOD_VERSION,
        "method_artifact_sha256": hashlib.sha256(raw).hexdigest(),
        "function_count": len(fns),
    }
