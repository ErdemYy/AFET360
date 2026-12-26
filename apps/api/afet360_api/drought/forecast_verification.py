"""DROUGHT-9 / 9R National Seasonal Drought Forecast Verification & Calibration Readiness.

Hardened DROUGHT-9R scientific boundaries:
- Acquisition status taxonomy strictly separates PORTAL_REACHABLE / REQUEST_NOT_SUBMITTED /
  NOT_ACQUIRED from PROVIDER_QUEUED (which requires a real provider_request_id).
- Separates FIXED_1991_2020_RESEARCH_INDEX_RETROSPECTIVE_VERIFICATION from
  FOLD_SPECIFIC_TRAINING_ONLY_INDEX_VERIFICATION with full 9-field leakage envelope.
- Separates C3S provider_lead_month from statistical_lag_months; names damped baseline
  accurately as DAMPED_LAG_CORRELATION_PERSISTENCE (not fitted AR(1)).
- Hardens validate_ensemble_roster() with expected_member_ids set, overflow/unexpected ID
  rejection, non-finite threshold rejection, and n=1 -> std=None.
- Hardens probabilistic metrics with tie-aware rank histogram, calendar-month-specific
  Brier reference, true CRP Skill Score (CRPSS), and invalid probability guards.
- Separates FORECAST_TRANSITION_CANDIDATE, OBSERVED_TRANSITION, and TRANSITION_VERIFICATION
  (never passes realized target SPI as forecast_spi).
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
DROUGHT9_METHOD_VERSION = "DR9R_SEASONAL_FORECAST_VERIFICATION_V2"

IMMUTABLE_DR9_STATUS: dict[str, Any] = {
    "phase": "DROUGHT-9R",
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

VALID_ACQUISITION_STATUSES = frozenset(
    {
        "PORTAL_REACHABLE",
        "PORTAL_UNREACHABLE",
        "AUTH_REQUIRED",
        "LICENSE_ACCEPTANCE_REQUIRED",
        "REQUEST_NOT_SUBMITTED",
        "REQUEST_SUBMITTED",
        "PROVIDER_QUEUED",
        "PROVIDER_RUNNING",
        "VERIFIED_COMPLETE",
        "NOT_ACQUIRED",
    }
)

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


def classify_forecast_acquisition_status(
    *,
    portal_reachable: bool,
    provider_request_id: str | None,
    provider_state: str | None = None,
    verified_complete: bool = False,
) -> dict[str, Any]:
    """Classify acquisition status strictly from real provider evidence (no false PROVIDER_QUEUED)."""
    if verified_complete and provider_request_id:
        status = "VERIFIED_COMPLETE"
    elif provider_request_id:
        st_up = (provider_state or "REQUEST_SUBMITTED").upper()
        if st_up not in VALID_ACQUISITION_STATUSES:
            raise ValueError(f"Unsupported provider_state: {st_up}")
        status = st_up
    else:
        status = "REQUEST_NOT_SUBMITTED"
    return {
        "portal_status": "PORTAL_REACHABLE"
        if portal_reachable
        else "PORTAL_UNREACHABLE",
        "request_status": status,
        "data_acquisition_status": "VERIFIED_COMPLETE"
        if status == "VERIFIED_COMPLETE"
        else "NOT_ACQUIRED",
        "provider_request_id": provider_request_id,
    }


def evaluate_forecast_leakage_envelope(
    *,
    experiment_scope: str,
    feature_fit_period: str,
    target_definition: str,
    index_reference_period: str,
    training_period: str,
    validation_period: str,
    evaluation_period: str,
    observation_availability_cutoff: str,
    vintage_status: str = "RETROSPECTIVE_ARCHIVE_NO_VINTAGE_PROOF",
    tuned_on_validation: bool = False,
) -> dict[str, Any]:
    """Document full 9-field leakage envelope separating fixed-index vs fold-specific index."""
    if experiment_scope not in (
        "FIXED_1991_2020_RESEARCH_INDEX_RETROSPECTIVE_VERIFICATION",
        "FOLD_SPECIFIC_TRAINING_ONLY_INDEX_VERIFICATION",
    ):
        raise ValueError(f"Unsupported experiment_scope: {experiment_scope}")
    leakage_qa = (
        "INDEX_REFERENCE_INCLUDES_2015_2020_RETROSPECTIVE_CAVEAT"
        if experiment_scope
        == "FIXED_1991_2020_RESEARCH_INDEX_RETROSPECTIVE_VERIFICATION"
        else "TRAINING_FOLD_ONLY_INDEX_AND_PARAMETERS_LEAKAGE_GUARDED"
    )
    return {
        "experiment_scope": experiment_scope,
        "feature_fit_period": feature_fit_period,
        "target_definition": target_definition,
        "index_reference_period": index_reference_period,
        "training_period": training_period,
        "validation_period": validation_period,
        "evaluation_period": evaluation_period,
        "observation_availability_cutoff": observation_availability_cutoff,
        "vintage_status": vintage_status,
        "tuned_on_validation": tuned_on_validation,
        "leakage_qa_status": leakage_qa,
    }


def map_lead_month_to_valid_ym(
    init_year: int, init_month: int, lead_month: int
) -> dict[str, Any]:
    """Map (init_year, init_month, lead_month >= 1) to exact valid calendar month & days."""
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
        "provider_lead_month": lead_month,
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
    scale = 1000.0 if source_unit in ("m s-1", "m/s") else 1.0
    return arr * scale * 86400.0 * float(days)


def validate_ensemble_roster(
    member_ids: list[int | str],
    member_values: np.ndarray,
    *,
    expected_member_count: int,
    expected_member_ids: set[int | str] | None = None,
    threshold: float = -1.0,
) -> dict[str, Any]:
    """Validate ensemble roster identity, overflow, duplicates, non-finite threshold & n=1 std."""
    vals = np.asarray(member_values, dtype=np.float64)
    if len(member_ids) != vals.size:
        raise ValueError("member_ids and member_values length mismatch")
    if expected_member_count < 1:
        raise ValueError("expected_member_count must be >= 1")
    if not np.isfinite(threshold):
        raise ValueError("Threshold must be finite")

    dup_count = len(member_ids) - len(set(member_ids))
    if dup_count > 0:
        raise ValueError(f"Duplicate ensemble member IDs detected: {dup_count}")
    if len(member_ids) > expected_member_count:
        raise ValueError(
            f"Acquired member count ({len(member_ids)}) exceeds expected_member_count ({expected_member_count})"
        )

    acquired_set = set(member_ids)
    unexpected_ids: list[int | str] = []
    missing_ids: list[int | str] = []
    roster_conflict = False
    if expected_member_ids is not None:
        if len(expected_member_ids) != expected_member_count:
            raise ValueError(
                "expected_member_ids size must match expected_member_count"
            )
        unexpected_ids = sorted(acquired_set - expected_member_ids, key=str)
        missing_ids = sorted(expected_member_ids - acquired_set, key=str)
        if unexpected_ids:
            roster_conflict = True
            raise ValueError(
                f"Unexpected ensemble member IDs detected: {unexpected_ids}"
            )

    finite_mask = np.isfinite(vals)
    qc_valid = vals[finite_mask]
    n_valid = int(qc_valid.size)
    completeness = round(min(1.0, n_valid / float(expected_member_count)), 4)

    if n_valid == 0:
        roster_scope = "EMPTY_ROSTER"
    elif expected_member_ids is not None:
        qc_valid_ids = {
            mid for mid, ok in zip(member_ids, finite_mask.tolist(), strict=True) if ok
        }
        roster_scope = (
            "FULL_ROSTER"
            if qc_valid_ids == expected_member_ids
            else "PARTIAL_OR_INCOMPLETE_ROSTER"
        )
    else:
        roster_scope = (
            "COUNT_MATCHED_UNVERIFIED_ID_SET"
            if n_valid == expected_member_count
            else "PARTIAL_OR_INCOMPLETE_ROSTER"
        )

    if n_valid == 0:
        return {
            "expected_member_count": expected_member_count,
            "acquired_member_count": len(member_ids),
            "qc_valid_member_count": 0,
            "duplicate_member_count": 0,
            "unexpected_member_ids": unexpected_ids,
            "missing_member_ids": missing_ids,
            "roster_conflict": roster_conflict,
            "completeness_fraction": 0.0,
            "roster_scope": roster_scope,
            "ensemble_mean": None,
            "ensemble_median": None,
            "ensemble_std": None,
            "raw_exceedance_fraction": None,
            "calibrated_probability": None,
        }

    ens_std = round(float(np.std(qc_valid, ddof=1)), 4) if n_valid >= 2 else None
    raw_exc = round(float(np.mean(qc_valid <= threshold)), 4)

    return {
        "expected_member_count": expected_member_count,
        "acquired_member_count": len(member_ids),
        "qc_valid_member_count": n_valid,
        "duplicate_member_count": 0,
        "unexpected_member_ids": unexpected_ids,
        "missing_member_ids": missing_ids,
        "roster_conflict": roster_conflict,
        "completeness_fraction": completeness,
        "roster_scope": roster_scope,
        "ensemble_mean": round(float(np.mean(qc_valid)), 4),
        "ensemble_median": round(float(np.median(qc_valid)), 4),
        "ensemble_q10": round(float(np.percentile(qc_valid, 10)), 4),
        "ensemble_q90": round(float(np.percentile(qc_valid, 90)), 4),
        "ensemble_std": ens_std,
        "raw_exceedance_fraction": raw_exc,
        "calibrated_probability": None,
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
    """Assemble rolling k-month SPI forecast inputs strictly blocking future observations."""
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
    if f.shape != o.shape:
        raise ValueError("forecast and observed shape mismatch")
    ok = np.isfinite(f) & np.isfinite(o)
    if baseline_forecast is not None:
        bf_arr = np.asarray(baseline_forecast, dtype=np.float64)
        if bf_arr.shape != o.shape:
            raise ValueError("baseline_forecast shape mismatch")
        ok = ok & np.isfinite(bf_arr)
    else:
        bf_arr = None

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
    if bf_arr is not None:
        mse_ref = float(np.mean((bf_arr[ok] - ob) ** 2))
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
    if not np.isfinite(threshold):
        raise ValueError("threshold must be finite")
    f = np.asarray(forecast, dtype=np.float64)
    o = np.asarray(observed, dtype=np.float64)
    if f.shape != o.shape:
        raise ValueError("forecast and observed shape mismatch")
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
    train_climatology_event_prob: float | np.ndarray | None = None,
    reference_crps: float | None = None,
    seed: int = 42,
) -> dict[str, Any]:
    """Compute Empirical CRPS, Fair CRPS, CRPSS, Brier, BSS, Spread-Skill & Tie-Aware Rank Hist."""
    if not np.isfinite(threshold):
        raise ValueError("threshold must be finite")
    ens = np.asarray(ensemble_members_2d, dtype=np.float64)
    obs = np.asarray(observed_1d, dtype=np.float64)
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
    rng = np.random.default_rng(seed)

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
        # Tie-aware rank assignment (random tie-breaking among exact matches)
        n_less = int(np.sum(mem < y))
        n_eq = int(np.sum(mem == y))
        r = n_less + (int(rng.integers(0, n_eq + 1)) if n_eq > 0 else 0)
        rank_hist[r] += 1

    mean_emp_crps = float(np.mean(crps_emp_list))
    mean_fair_crps = float(np.mean(crps_fair_list))
    crpss: float | None = None
    if (
        reference_crps is not None
        and np.isfinite(reference_crps)
        and reference_crps > 1e-12
    ):
        crpss = round(1.0 - mean_emp_crps / float(reference_crps), 4)

    raw_prob = np.mean(e_ok <= threshold, axis=1)
    obs_bin = (o_ok <= threshold).astype(np.float64)
    brier = float(np.mean((raw_prob - obs_bin) ** 2))
    bss: float | None = None
    if train_climatology_event_prob is not None:
        ref_p = np.asarray(train_climatology_event_prob, dtype=np.float64)
        if ref_p.ndim == 0:
            if not (np.isfinite(ref_p) and 0.0 <= float(ref_p) <= 1.0):
                raise ValueError("train_climatology_event_prob must lie in [0, 1]")
            ref_vec = np.full(n, float(ref_p), dtype=np.float64)
        else:
            if ref_p.shape != obs.shape:
                raise ValueError("Calendar-month ref prob vector shape mismatch")
            ref_vec = ref_p[ok]
            if not np.all(np.isfinite(ref_vec) & (ref_vec >= 0.0) & (ref_vec <= 1.0)):
                raise ValueError(
                    "Invalid probability in calendar-month Brier reference"
                )
        brier_ref = float(np.mean((ref_vec - obs_bin) ** 2))
        if brier_ref > 1e-12:
            bss = round(1.0 - brier / brier_ref, 4)

    ens_mean = np.mean(e_ok, axis=1)
    rmse_mean = float(np.sqrt(np.mean((ens_mean - o_ok) ** 2)))
    rms_spread = float(np.sqrt(np.mean(np.var(e_ok, axis=1, ddof=1))))
    spread_skill = round(rms_spread / rmse_mean, 4) if rmse_mean > 1e-12 else None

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
        "empirical_crps": round(mean_emp_crps, 4),
        "fair_crps": round(mean_fair_crps, 4),
        "crp_skill_score": crpss,
        "brier_score": round(brier, 4),
        "brier_skill_score": bss,
        "rmse_ensemble_mean": round(rmse_mean, 4),
        "rms_ensemble_spread": round(rms_spread, 4),
        "spread_skill_ratio": spread_skill,
        "rank_histogram": rank_hist,
        "rank_histogram_tie_aware": True,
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
    product_role: str = "FORECAST_TRANSITION_CANDIDATE",
) -> dict[str, Any]:
    """Classify drought transition with explicit product_role & censoring flags."""
    if product_role not in ("FORECAST_TRANSITION_CANDIDATE", "OBSERVED_TRANSITION"):
        raise ValueError(f"Unsupported product_role: {product_role}")
    if (
        initial_spi is None
        or forecast_spi is None
        or not (np.isfinite(initial_spi) and np.isfinite(forecast_spi))
    ):
        return {
            "product_role": product_role,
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
        "product_role": product_role,
        "transition_class": cls,
        "left_censored": init_dry,
        "right_censored": fc_dry,
        "exact_daily_onset_available": False,
        "intermediate_trajectory_inferred": False,
    }


def verify_onset_recovery_transition(
    *,
    initial_spi: float | None,
    forecast_spi: float | None,
    observed_target_spi: float | None,
    threshold: float = -1.0,
) -> dict[str, Any]:
    """Verify FORECAST_TRANSITION_CANDIDATE against OBSERVED_TRANSITION without leakage."""
    fc_tr = classify_onset_recovery_transition(
        initial_spi,
        forecast_spi,
        threshold=threshold,
        product_role="FORECAST_TRANSITION_CANDIDATE",
    )
    obs_tr = classify_onset_recovery_transition(
        initial_spi,
        observed_target_spi,
        threshold=threshold,
        product_role="OBSERVED_TRANSITION",
    )
    exact_match = (
        fc_tr["transition_class"] == obs_tr["transition_class"]
        if (
            fc_tr["transition_class"] != "INSUFFICIENT_DATA"
            and obs_tr["transition_class"] != "INSUFFICIENT_DATA"
        )
        else None
    )
    return {
        "product_role": "TRANSITION_VERIFICATION",
        "forecast_candidate": fc_tr,
        "observed_transition": obs_tr,
        "exact_class_match": exact_match,
    }


def compute_dr9_method_fingerprint() -> dict[str, Any]:
    """Generate deterministic SHA-256 fingerprint of DROUGHT-9/9R verification functions."""
    fns: list[Any] = [
        classify_forecast_acquisition_status,
        evaluate_forecast_leakage_envelope,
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
        verify_onset_recovery_transition,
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
