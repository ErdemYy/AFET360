"""TSUNAMI-8: Scientific Verification, Observation Matching, 11-Axis Uncertainty Decomposition &
Future ML Training Readiness Matrix.

Enforces:
- 9 distinct verification classes (software tests != scientific validation).
- Strict observation-model compatibility gates before computing bias, MAE, RMSE, or IoU;
  returns NULL + explicit scientific status whenever samples are insufficient or measurement
  types/datums are incompatible.
- 11-axis uncertainty decomposition; different scenarios are NEVER counted as independent
  events or calibrated occurrence probabilities.
- Future ML readiness matrix (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`);
  zero ML training executed; physics-based numerical simulation strictly separated from ML.
"""

from __future__ import annotations

import math
from typing import Any

VERIFICATION_ENGINE_VERSION = "ts8.verification_uncertainty.v1"

NINE_CLASS_VERIFICATION_PROTOCOL: tuple[dict[str, Any], ...] = (
    {
        "class_id": "1_software_verification",
        "title": "Software Verification (Unit, API, Migration, Static Analysis)",
        "status": "PASS",
        "is_scientific_model_validation": False,
        "evidence": "Pytest, Ruff, Mypy, and isolated PostGIS migration/role QA passed; strictly verifies code contracts, NOT tsunami physics accuracy.",
    },
    {
        "class_id": "2_analytical_numerical_benchmark",
        "title": "Analytical & Numerical Benchmarks",
        "status": "PASS_WITH_LIMITATIONS",
        "is_scientific_model_validation": False,
        "evidence": "5/5 Okada/Tanioka-Satake/Kajiura analytical benchmarks PASS; 7/7 2D LSWE quantitative benchmarks PASS; nonlinear wet/dry & external NTHMP suite NOT_RUN.",
    },
    {
        "class_id": "3_historical_retrospective_simulation",
        "title": "Historical Retrospective Simulation",
        "status": "EXECUTED_PILOT_RESEARCH_ONLY",
        "is_scientific_model_validation": False,
        "evidence": "2020 Samos-Izmir (NP1/NP2) & 2017 Bodrum-Kos (NP1/NP2) executed on GEBCO_2020 LSWE (~900-1300 m); excludes nonlinear nearshore dynamics.",
    },
    {
        "class_id": "4_independent_observed_wave_validation",
        "title": "Independent Observed Wave Validation",
        "status": "INSUFFICIENT_COMPATIBLE_OBSERVATIONS",
        "is_scientific_model_validation": False,
        "evidence": "HGM TUDES & KOERI raw tide-gauge waveforms remain BLOCKED_PERMISSION_REQUIRED; wave-height RMSE/MAE = NULL.",
    },
    {
        "class_id": "5_runup_validation",
        "title": "Run-Up Validation",
        "status": "BLOCKED_LINEAR_SOLVER_NO_OVERLAND_RUNUP",
        "is_scientific_model_validation": False,
        "evidence": "2D LSWE does not simulate overland run-up; comparing offshore linear amplitude to field run-up is physically incompatible (runup_error = NULL).",
    },
    {
        "class_id": "6_inundation_extent_validation",
        "title": "Inundation Extent Validation (Spatial Overlap / IoU)",
        "status": "BLOCKED_INUNDATION_MODEL_BLOCKED_INPUTS",
        "is_scientific_model_validation": False,
        "evidence": "No physical hydrodynamic inundation polygon exists (INUNDATION_MODEL_BLOCKED_INPUTS); spatial overlap / IoU = NULL.",
    },
    {
        "class_id": "7_arrival_time_verification",
        "title": "Arrival-Time Verification",
        "status": "EXPLORATORY_PILOT_COMPARISON_ONLY",
        "is_scientific_model_validation": False,
        "evidence": "Exploratory comparison of 2020 Samos-Izmir eyewitness/CCTV arrival times (Dogan et al. 2021 CC-BY-4.0) vs offshore LSWE 1 cm threshold; offshore-to-shoreline lag and timing uncertainty disclosed.",
    },
    {
        "class_id": "8_calibration_readiness",
        "title": "Calibration Readiness",
        "status": "NOT_CALIBRATED",
        "is_scientific_model_validation": False,
        "evidence": "Zero probability calibration performed; insufficient independent multi-event instrumental archive.",
    },
    {
        "class_id": "9_operational_prospective_validation",
        "title": "Operational Prospective Validation",
        "status": "NOT_STARTED_CONTRACT_ONLY",
        "is_scientific_model_validation": False,
        "evidence": "Live monitoring is CONTRACT_ONLY_NOT_ACTIVE; prospective capture deferred to shared AFET360 live integration phase.",
    },
)

ELEVEN_AXIS_UNCERTAINTY_DECOMPOSITION: tuple[dict[str, Any], ...] = (
    {"axis_id": "fault_plane_ambiguity", "status": "QUANTIFIED_IN_TS3_TS4_PILOTS", "detail": "Both NP1 & NP2 nodal planes simulated separately for 2020 Samos & 2017 Bodrum."},
    {"axis_id": "slip_distribution", "status": "PARTIALLY_QUANTIFIED_UNIFORM_SENSITIVITY", "detail": "Uniform slip +-20% sensitivity quantified in TS3; true heterogeneous slip inversion not available."},
    {"axis_id": "source_magnitude_mw", "status": "DISCLOSED_CATALOG_UNCERTAINTY", "detail": "Moment-magnitude uncertainty +-0.1-0.2 Mw scales seismic moment by ~1.4x-2.0x."},
    {"axis_id": "bathymetry_error", "status": "QUANTIFIED_CROSS_PRODUCT_TS1", "detail": "GEBCO_2020 vs EMODnet DTM 2024 cross-product differences quantified in 4 basins (untransformed datums)."},
    {"axis_id": "vertical_datum_mismatch", "status": "UNRESOLVED_BLOCKING_UNCERTAINTY", "detail": "MSL / LAT / EGM2008 / TUDKA-99 unverified; blocks seamless topo-bathymetry."},
    {"axis_id": "grid_resolution", "status": "QUANTIFIED_NEARSHORE_INADEQUACY", "detail": "GEBCO ~350 m & EMODnet ~90 m cannot resolve narrow straits/harbors."},
    {"axis_id": "coastal_dsm_bias", "status": "DISCLOSED_UNCORRECTED", "detail": "Copernicus GLO-30 DSM includes building/vegetation heights (~2-15 m positive bias)."},
    {"axis_id": "bottom_friction_manning_n", "status": "UNMODELED_IN_LSWE", "detail": "Linear SWE omits nonlinear bottom friction; deferred to nonlinear inundation phase."},
    {"axis_id": "initial_sea_level_tide_stage", "status": "UNMODELED_STATIC_MSL", "detail": "Astronomical tide stage and storm surge at event time not coupled."},
    {"axis_id": "observational_coverage", "status": "SPARSE_AND_RESTRICTED", "detail": "0 DART buoys in Med/Black Sea; HGM TUDES & KOERI restricted."},
    {"axis_id": "model_structure_lswe_vs_nswe", "status": "DISCLOSED_STRUCTURAL_LIMIT", "detail": "Linear deep/shelf SWE excludes dispersive Boussinesq & nonlinear breaking/run-up."},
)

ML_TRAINING_READINESS_MATRIX: dict[str, Any] = {
    "model_status": "MODEL_NOT_TRAINED",
    "readiness_status": "NOT_MODEL_READY",
    "calibration_status": "NOT_CALIBRATED",
    "ml_training_executed_in_tsunami_master": False,
    "physics_simulation_strictly_separated_from_ml": True,
    "deferred_to_phase": "AFET360_SHARED_LIVE_AND_ML_INTEGRATION_PHASE",
    "dimensions": [
        {"dimension": "verified_positive_labels", "status": "SPARSE_HISTORICAL_ONLY", "value": "56 regional / 51 Turkey-impact NOAA/NCEI events (-2000..2025); very few modern instrumental"},
        {"dimension": "verified_negative_labels", "status": "BLOCKED_ZERO_NEGATIVE_LABELS", "value": "0 (earthquakes without tsunami records are NEVER labeled negative)"},
        {"dimension": "unverified_cases", "status": "HIGH_UNCERTAINTY_PROPORTION", "value": "217 probable/questionable/invalid/unverified records"},
        {"dimension": "spatial_and_temporal_leakage", "status": "HIGH_RISK_SMALL_N", "value": "Strict event-grouped & chronological split mandatory"},
        {"dimension": "historical_reporting_bias", "status": "SEVERE_PRE_INSTRUMENTAL_BIAS", "value": "Ancient/historical catalogs miss small-amplitude tsunamis & unpopulated coasts"},
        {"dimension": "independent_evaluation", "status": "BLOCKED_NO_HELD_OUT_INSTRUMENTAL_SET", "value": "Requires multi-event verified instrumental waveforms"},
        {"dimension": "false_alarm_readiness", "status": "NOT_READY", "value": "Zero calibrated false-alarm dataset"},
        {"dimension": "prospective_capture_requirements", "status": "DEFINED_NOT_ACTIVE", "value": "Requires authorized KOERI/AFAD/TUDES/IOC prospective waveform & bulletin archive"},
    ],
}


def compute_compatible_verification_metrics(
    pairs: list[dict[str, Any]],
    *,
    metric_domain: str,
    min_samples: int = 2,
) -> dict[str, Any]:
    """Compute Bias, MAE, and RMSE strictly on compatibility-verified observation-model pairs.

    Returns NULL metrics + explicit scientific status if incompatible or sample size < min_samples.
    """
    compatible = [
        p
        for p in pairs
        if p.get("measurement_type_compatible") is True
        and p.get("datum_compatible") is True
        and p.get("sea_connectivity_verified") is True
        and p.get("observed") is not None
        and p.get("modeled") is not None
        and math.isfinite(float(p["observed"]))
        and math.isfinite(float(p["modeled"]))
    ]
    if len(compatible) < min_samples:
        return {
            "metric_domain": metric_domain,
            "compatible_pair_count": len(compatible),
            "total_input_pairs": len(pairs),
            "status": "INSUFFICIENT_COMPATIBLE_SAMPLES_OR_INCOMPATIBLE_MEASUREMENT",
            "bias": None,
            "mae": None,
            "rmse": None,
            "is_operational_validation": False,
        }

    diffs = [float(p["modeled"]) - float(p["observed"]) for p in compatible]
    bias = sum(diffs) / len(diffs)
    mae = sum(abs(d) for d in diffs) / len(diffs)
    rmse = math.sqrt(sum(d * d for d in diffs) / len(diffs))
    return {
        "metric_domain": metric_domain,
        "compatible_pair_count": len(compatible),
        "total_input_pairs": len(pairs),
        "status": "COMPUTED_EXPLORATORY_PILOT_METRICS_ONLY",
        "bias": round(bias, 4),
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "is_operational_validation": False,
    }
