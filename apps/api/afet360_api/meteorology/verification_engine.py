"""MET-9: Historical Meteorological Forecast Verification, Ensemble Skill & Calibration Readiness.

Implements:
- 17-concept scientific verification taxonomy (separating meteorological forecast verification
  from physical hazard/disaster validation and official warnings).
- Resumable MET-9 transfer budget tracker (2 GiB cap, 50 MiB smoke gate, isolated from MET-3 ERA5).
- Forecast-station collocation and variable-specific strict temporal matching.
- Deterministic verification metrics (Bias, MAE, RMSE, MedAE, quantiles, std, correlation) +
  leakage-free Persistence & Climatology baseline skill.
- Categorical contingency table verification (Hit/Miss/FA/CN, POD, FAR, CSI, Frequency Bias,
  Specificity) with event imbalance reporting and negative_label_count=0 domain boundary.
- Ensemble verification: Empirical & Fair CRPS (exact O(M log M)), Brier Score & BSS,
  Reliability Diagram & binned Brier decomposition, Rank Histogram, Spread-Skill, Spatial FSS.
- Cluster-aware initialization-day block bootstrap uncertainty intervals.
- Calibration readiness & chronological Train/Validation/Holdout leakage guard
  (NO production ML/calibration model training).
"""

from __future__ import annotations

import math
import random
from datetime import datetime, timezone
from typing import Callable, Literal, Mapping, Sequence

from pydantic import BaseModel, ConfigDict, Field

MET9_METHOD_VERSION = "met9r.verification_engine.v2"
MET9_MAX_TRANSFER_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB hard cap
MET9_SMOKE_GATE_BYTES = 50 * 1024 * 1024  # 50 MiB initial smoke gate
MAX_TEMPORAL_TOLERANCE_SECONDS = 1800.0  # +/- 30 minutes strict collocation cap
MIN_BOOTSTRAP_CLUSTERS_STANDARD = 8

VerificationScope = Literal[
    "HISTORICAL_ARCHIVE_VERIFICATION",
    "STRICT_AS_OF_VERIFICATION",
    "PROSPECTIVE_VERIFICATION",
    "SYNTHETIC_METHOD_VALIDATION",
]

EnsembleVerificationRosterScope = Literal[
    "FULL_ROSTER",
    "CONSISTENT_SUBSET",
    "UNVERIFIED_EQUAL_SIZE",
    "EXPLORATORY_VARIABLE_SIZE",
]


def _normalize_utc(dt: datetime) -> datetime | None:
    """Return timezone-aware datetime normalized to UTC, or None if naive."""
    if dt.tzinfo is None or dt.utcoffset() is None:
        return None
    return dt.astimezone(timezone.utc)


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# ---------------------------------------------------------------------------
# 1. Verification Scientific Taxonomy (17 Distinct Concepts)
# ---------------------------------------------------------------------------


class VerificationConcept(_StrictModel):
    concept_id: str
    display_name: str
    category: Literal[
        "VERIFICATION_TYPE",
        "SKILL_AND_ERROR",
        "DISTRIBUTION_ATTRIBUTE",
        "PROVENANCE_SCOPE",
        "BOUNDARY_SEPARATION",
    ]
    definition: str
    cannot_be_equated_with: str


MET9_VERIFICATION_CONCEPT_REGISTRY: tuple[VerificationConcept, ...] = (
    VerificationConcept(
        concept_id="deterministic_meteorological_forecast_verification",
        display_name="Deterministic Meteorological Forecast Verification",
        category="VERIFICATION_TYPE",
        definition="Comparison of single-run meteorological forecast values against station observations.",
        cannot_be_equated_with="Physical hazard validation or official warning accuracy.",
    ),
    VerificationConcept(
        concept_id="ensemble_meteorological_forecast_verification",
        display_name="Ensemble Meteorological Forecast Verification",
        category="VERIFICATION_TYPE",
        definition="Evaluation of multi-member forecast distributions via CRPS, Brier, rank histogram, spread-skill.",
        cannot_be_equated_with="Calibrated hazard probability validation.",
    ),
    VerificationConcept(
        concept_id="threshold_event_verification",
        display_name="Threshold Event Verification",
        category="VERIFICATION_TYPE",
        definition="Binary contingency verification of meteorological variable exceedances against versioned thresholds.",
        cannot_be_equated_with="Physical disaster occurrence/non-occurrence labels.",
    ),
    VerificationConcept(
        concept_id="forecast_skill",
        display_name="Forecast Skill",
        category="SKILL_AND_ERROR",
        definition="Relative improvement of a forecast system over a leakage-free reference baseline on the same sample.",
        cannot_be_equated_with="Raw error magnitude or correlation.",
    ),
    VerificationConcept(
        concept_id="forecast_error",
        display_name="Forecast Error",
        category="SKILL_AND_ERROR",
        definition="Signed or unsigned discrepancy (forecast minus observation) in physical units.",
        cannot_be_equated_with="Ensemble spread or climatological variance.",
    ),
    VerificationConcept(
        concept_id="forecast_uncertainty",
        display_name="Forecast Uncertainty",
        category="SKILL_AND_ERROR",
        definition="Sampling, initial-condition, structural, and representativeness uncertainty around forecast/skill estimates.",
        cannot_be_equated_with="Deterministic point accuracy.",
    ),
    VerificationConcept(
        concept_id="calibration",
        display_name="Calibration",
        category="DISTRIBUTION_ATTRIBUTE",
        definition="Statistical consistency between forecast probabilities/distributions and observed relative frequencies.",
        cannot_be_equated_with="Raw uncalibrated ensemble exceedance fraction.",
    ),
    VerificationConcept(
        concept_id="reliability",
        display_name="Reliability",
        category="DISTRIBUTION_ATTRIBUTE",
        definition="Agreement between conditional mean forecast probability and observed event frequency within bins.",
        cannot_be_equated_with="Small-sample visual alignment without uncertainty bounds.",
    ),
    VerificationConcept(
        concept_id="resolution",
        display_name="Resolution",
        category="DISTRIBUTION_ATTRIBUTE",
        definition="Ability of forecasts to separate cases with different conditional observed event frequencies from base rate.",
        cannot_be_equated_with="Reliability or calibration alone.",
    ),
    VerificationConcept(
        concept_id="discrimination",
        display_name="Discrimination",
        category="DISTRIBUTION_ATTRIBUTE",
        definition="Ability of forecasts to distinguish between events and non-events given the outcome.",
        cannot_be_equated_with="Calibration.",
    ),
    VerificationConcept(
        concept_id="observational_uncertainty",
        display_name="Observational Uncertainty",
        category="DISTRIBUTION_ATTRIBUTE",
        definition="Sensor, QC, reporting-cap, and timing uncertainty inherent in ground station measurements.",
        cannot_be_equated_with="Zero-error ground truth.",
    ),
    VerificationConcept(
        concept_id="spatial_representativeness",
        display_name="Spatial Representativeness",
        category="DISTRIBUTION_ATTRIBUTE",
        definition="Mismatch between gridded NWP cell (~25-55 km) average/orography and point station elevation/microclimate.",
        cannot_be_equated_with="Pure NWP physics error.",
    ),
    VerificationConcept(
        concept_id="historical_archive_verification",
        display_name="Historical Archive Verification",
        category="PROVENANCE_SCOPE",
        definition="Verification of archived historical NWP runs where original publication time is unproven.",
        cannot_be_equated_with="Strict decision-time as-of replay validation.",
    ),
    VerificationConcept(
        concept_id="strict_as_of_verification",
        display_name="Strict As-Of Verification",
        category="PROVENANCE_SCOPE",
        definition="Verification backed by immutable first-publication or observed-availability evidence prior to cutoff.",
        cannot_be_equated_with="S3 Last-Modified retrospective archive timestamps.",
    ),
    VerificationConcept(
        concept_id="prospective_verification",
        display_name="Prospective Verification",
        category="PROVENANCE_SCOPE",
        definition="Forward-looking verification where forecast assets are captured and hashed at live availability time.",
        cannot_be_equated_with="Retrospective archive downloads.",
    ),
    VerificationConcept(
        concept_id="physical_hazard_validation",
        display_name="Physical Hazard Validation",
        category="BOUNDARY_SEPARATION",
        definition="Validation against verified disaster/impact inventories (MGM/AFAD/ESWD); currently blocked by missing inventory.",
        cannot_be_equated_with="Meteorological T2m/wind/precip forecast verification.",
    ),
    VerificationConcept(
        concept_id="official_warning_validation",
        display_name="Official Warning Validation",
        category="BOUNDARY_SEPARATION",
        definition="Evaluation of official MGM/AFAD operational public warnings; strictly out of AFET360 research scope.",
        cannot_be_equated_with="AFET360 research threshold verification.",
    ),
)


# ---------------------------------------------------------------------------
# 2. Resumable MET-9 Transfer Budget Tracker (2 GiB max, 50 MiB smoke gate)
# ---------------------------------------------------------------------------


class Met9TransferBudgetTracker(_StrictModel):
    max_total_bytes: int = MET9_MAX_TRANSFER_BYTES
    smoke_gate_bytes: int = MET9_SMOKE_GATE_BYTES
    smoke_gate_passed: bool = False
    transferred_bytes: int = 0
    gfs_bytes: int = 0
    gefs_bytes: int = 0
    metadata_index_bytes: int = 0
    retry_failed_bytes: int = 0
    separate_from_met3_era5_ledger: bool = True

    def record_transfer(
        self,
        num_bytes: int,
        category: Literal["gfs", "gefs", "metadata_index", "retry_failed"],
    ) -> Met9TransferBudgetTracker:
        if num_bytes < 0:
            raise ValueError("Transfer byte count must be non-negative.")
        new_total = self.transferred_bytes + num_bytes
        if not self.smoke_gate_passed and new_total > self.smoke_gate_bytes:
            raise ValueError(
                f"MET-9 smoke gate ({self.smoke_gate_bytes} B) exceeded before gate pass: {new_total} B."
            )
        if new_total > self.max_total_bytes:
            raise ValueError(
                f"MET-9 2 GiB transfer cap ({self.max_total_bytes} B) exceeded: {new_total} B."
            )
        return self.model_copy(
            update={
                "transferred_bytes": new_total,
                "gfs_bytes": self.gfs_bytes + (num_bytes if category == "gfs" else 0),
                "gefs_bytes": self.gefs_bytes
                + (num_bytes if category == "gefs" else 0),
                "metadata_index_bytes": self.metadata_index_bytes
                + (num_bytes if category == "metadata_index" else 0),
                "retry_failed_bytes": self.retry_failed_bytes
                + (num_bytes if category == "retry_failed" else 0),
            }
        )


# ---------------------------------------------------------------------------
# 3. Forecast-Station Collocation & Match Accounting
# ---------------------------------------------------------------------------


class ForecastStationPair(_StrictModel):
    match_id: str
    station_id: str
    observation_source_id: str
    source_revision: str
    forecast_run_id: str
    model_id: str
    model_version: str
    variable_id: str
    unit: str
    forecast_lead_hours: int
    initialization_time_utc: datetime
    valid_time_utc: datetime
    observation_time_utc: datetime
    temporal_diff_seconds: float
    spatial_sampling_method: Literal["NEAREST_GRID_CELL", "BILINEAR_INTERPOLATION"]
    native_grid_id: str
    grid_lat: float
    grid_lon: float
    station_lat: float
    station_lon: float
    station_elevation_m: float | None = None
    model_orography_m: float | None = None
    elevation_diff_m: float | None = None
    measurement_height_m: float | None = None
    forecast_height_m: float | None = None
    observation_height_m: float | None = None
    observation_variable_id: str | None = None
    observation_unit: str | None = None
    forecast_stat_type: str = "INSTANTANEOUS"
    observation_stat_type: str = "INSTANTANEOUS"
    accumulation_hours_forecast: float | None = None
    accumulation_hours_observation: float | None = None
    forecast_value: float
    observation_value: float
    observation_qc_status: str = "VALID"
    forecast_qc_status: str = "VALID"
    source_asset_hash: str
    verification_scope: VerificationScope = "HISTORICAL_ARCHIVE_VERIFICATION"
    strict_as_of_eligible: bool = False
    match_eligible: bool = True
    rejection_reason: str | None = None


class MatchAccounting(_StrictModel):
    planned_forecast_cases: int
    available_forecast_cases: int
    acquired_cases: int
    decoded_cases: int
    observation_candidates: int
    temporal_matches: int
    spatial_matches: int
    qc_eligible_matches: int
    strictly_comparable_matches: int
    rejected_matches: int
    missing_observations: int
    missing_forecasts: int
    unique_stations: int
    unique_init_days: int
    unique_valid_days: int


HeightComparabilityStatus = Literal[
    "MATCHED",
    "MISMATCHED",
    "UNKNOWN_FORECAST_HEIGHT",
    "UNKNOWN_OBSERVATION_HEIGHT",
    "UNKNOWN_BOTH_HEIGHTS",
    "INVALID_HEIGHT",
]


def classify_height_comparability(
    pair: ForecastStationPair,
) -> HeightComparabilityStatus:
    """Explicitly separate matched, mismatched, and unknown measurement heights."""
    for h in (
        pair.measurement_height_m,
        pair.forecast_height_m,
        pair.observation_height_m,
    ):
        if h is not None and (not math.isfinite(h) or h < 0.0):
            return "INVALID_HEIGHT"
    f_h = (
        pair.forecast_height_m
        if pair.forecast_height_m is not None
        else pair.measurement_height_m
    )
    o_h = (
        pair.observation_height_m
        if pair.observation_height_m is not None
        else pair.measurement_height_m
    )
    if f_h is None and o_h is None:
        return "UNKNOWN_BOTH_HEIGHTS"
    if f_h is None:
        return "UNKNOWN_FORECAST_HEIGHT"
    if o_h is None:
        return "UNKNOWN_OBSERVATION_HEIGHT"
    if abs(f_h - o_h) > 1e-6:
        return "MISMATCHED"
    return "MATCHED"


def validate_pair_scientific_comparability(
    pair: ForecastStationPair,
    *,
    max_temporal_tolerance_seconds: float = MAX_TEMPORAL_TOLERANCE_SECONDS,
    require_known_height: bool = False,
) -> tuple[bool, str | None]:
    """Validate strict physical, temporal, spatial, and provenance comparability of a pair.

    Note: pair.match_eligible=True alone NEVER substitutes for scientific validation.
    """
    if (
        not math.isfinite(max_temporal_tolerance_seconds)
        or max_temporal_tolerance_seconds < 0.0
    ):
        raise ValueError(
            "max_temporal_tolerance_seconds must be finite and non-negative."
        )
    # 1. Identity & provenance completeness
    for token in (
        pair.match_id,
        pair.station_id,
        pair.observation_source_id,
        pair.source_revision,
        pair.forecast_run_id,
        pair.model_id,
        pair.variable_id,
        pair.unit,
        pair.source_asset_hash,
    ):
        if not token or not token.strip():
            return False, "MISSING_PROVENANCE_OR_IDENTITY"

    # 2. Finite numeric values & coordinate bounds
    if not (
        math.isfinite(pair.forecast_value) and math.isfinite(pair.observation_value)
    ):
        return False, "NONFINITE_VALUE"
    for lat in (pair.grid_lat, pair.station_lat):
        if not math.isfinite(lat) or lat < -90.0 or lat > 90.0:
            return False, "INVALID_LATITUDE"
    for lon in (pair.grid_lon, pair.station_lon):
        if not math.isfinite(lon) or lon < -180.0 or lon > 180.0:
            return False, "INVALID_LONGITUDE"
    for elev in (
        pair.station_elevation_m,
        pair.model_orography_m,
        pair.elevation_diff_m,
    ):
        if elev is not None and not math.isfinite(elev):
            return False, "NONFINITE_ELEVATION"

    # 3. Naive timestamp rejection & UTC normalization
    init_utc = _normalize_utc(pair.initialization_time_utc)
    valid_utc = _normalize_utc(pair.valid_time_utc)
    if init_utc is None or valid_utc is None:
        return False, "NAIVE_TIMESTAMP"
    obs_utc = _normalize_utc(pair.observation_time_utc)
    if obs_utc is None:
        return False, "NAIVE_OBSERVATION_TIMESTAMP"

    # 4. Negative lead rejection & init/valid time alignment
    if pair.forecast_lead_hours < 0:
        return False, "NEGATIVE_FORECAST_LEAD"
    expected_lead = (valid_utc - init_utc).total_seconds() / 3600.0
    if expected_lead < 0.0:
        return False, "NEGATIVE_FORECAST_LEAD"
    if abs(expected_lead - pair.forecast_lead_hours) > 1e-6:
        return False, "INCONSISTENT_LEAD_VALID_TIME"

    # 5. Recompute actual observation-valid temporal difference & tolerance cap (+/- 30 min)
    if not math.isfinite(pair.temporal_diff_seconds):
        return False, "NONFINITE_TEMPORAL_DIFF"
    actual_diff_seconds = (obs_utc - valid_utc).total_seconds()
    if abs(actual_diff_seconds - pair.temporal_diff_seconds) > 1e-3:
        return False, "TEMPORAL_DIFF_INCONSISTENT"
    if abs(actual_diff_seconds) > max_temporal_tolerance_seconds:
        return False, "TEMPORAL_TOLERANCE_EXCEEDED"

    # 6. Variable & unit comparability
    if (
        pair.observation_variable_id is not None
        and pair.observation_variable_id != pair.variable_id
    ):
        return False, "VARIABLE_MISMATCH"
    if pair.observation_unit is not None and pair.observation_unit != pair.unit:
        return False, "UNIT_MISMATCH"

    # 7. Measurement height comparability & explicit unknown handling
    height_status = classify_height_comparability(pair)
    if height_status == "INVALID_HEIGHT":
        return False, "INVALID_MEASUREMENT_HEIGHT"
    if height_status == "MISMATCHED":
        return False, "MEASUREMENT_HEIGHT_MISMATCH"
    if require_known_height and height_status != "MATCHED":
        return False, "UNKNOWN_MEASUREMENT_HEIGHT"

    # 8. QC gate
    if pair.observation_qc_status != "VALID" or pair.forecast_qc_status != "VALID":
        return False, "QC_INELIGIBLE"

    # 9. Statistical processing & accumulation interval alignment
    if not pair.forecast_stat_type.strip() or not pair.observation_stat_type.strip():
        return False, "MISSING_STATISTICAL_PROCESSING"
    if pair.forecast_stat_type != pair.observation_stat_type:
        return False, "STATISTICAL_PROCESSING_MISMATCH"

    is_accum = "ACCUMULATION" in pair.forecast_stat_type.upper()
    if (
        is_accum
        or pair.accumulation_hours_forecast is not None
        or pair.accumulation_hours_observation is not None
    ):
        af = pair.accumulation_hours_forecast
        ao = pair.accumulation_hours_observation
        if af is None or ao is None:
            return False, "ACCUMULATION_INTERVAL_MISMATCH"
        if not (math.isfinite(af) and math.isfinite(ao)) or af <= 0.0 or ao <= 0.0:
            return False, "INVALID_ACCUMULATION_INTERVAL"
        if abs(af - ao) > 1e-6:
            return False, "ACCUMULATION_INTERVAL_MISMATCH"

    if (
        "gust" in pair.variable_id.lower()
        and "gust" not in pair.observation_stat_type.lower()
    ):
        if pair.observation_stat_type != "GUST":
            return False, "GUST_VS_SUSTAINED_WIND_MISMATCH"
    return True, None


def validate_pair_batch_integrity(
    pairs: Sequence[ForecastStationPair],
    *,
    max_temporal_tolerance_seconds: float = MAX_TEMPORAL_TOLERANCE_SECONDS,
    require_known_height: bool = False,
) -> tuple[list[ForecastStationPair], list[tuple[str, str]]]:
    """Validate comparability and duplicate match_id / composite-key integrity across a batch."""
    eligible: list[ForecastStationPair] = []
    rejected: list[tuple[str, str]] = []
    seen_match_ids: set[str] = set()
    seen_composite_keys: set[tuple[str, str, str, datetime, datetime, int]] = set()
    for p in pairs:
        if p.match_id in seen_match_ids:
            rejected.append((p.match_id, "DUPLICATE_MATCH_ID"))
            continue
        seen_match_ids.add(p.match_id)

        ok, reason = validate_pair_scientific_comparability(
            p,
            max_temporal_tolerance_seconds=max_temporal_tolerance_seconds,
            require_known_height=require_known_height,
        )
        if not ok:
            rejected.append((p.match_id, reason or "COMPARABILITY_FAILED"))
            continue
        if not p.match_eligible:
            rejected.append((p.match_id, p.rejection_reason or "MATCH_INELIGIBLE"))
            continue

        init_utc = _normalize_utc(p.initialization_time_utc)
        valid_utc = _normalize_utc(p.valid_time_utc)
        assert init_utc is not None and valid_utc is not None
        comp_key = (
            p.station_id,
            p.model_id,
            p.variable_id,
            init_utc,
            valid_utc,
            p.forecast_lead_hours,
        )
        if comp_key in seen_composite_keys:
            rejected.append((p.match_id, "DUPLICATE_STATION_FORECAST_KEY"))
            continue
        seen_composite_keys.add(comp_key)
        eligible.append(p)
    return eligible, rejected


# ---------------------------------------------------------------------------
# 4. Deterministic Verification Engine
# ---------------------------------------------------------------------------


class DeterministicMetricsResult(_StrictModel):
    variable_id: str
    unit: str
    model_id: str
    lead_hours: int | None
    station_scope: str
    evaluation_period: str
    verification_scope: VerificationScope
    strict_as_of_eligible: bool
    eligible_sample_count: int
    rejected_sample_count: int
    bias: float | None
    mae: float | None
    rmse: float | None
    medae: float | None
    error_std: float | None
    error_p10: float | None
    error_p25: float | None
    error_p50: float | None
    error_p75: float | None
    error_p90: float | None
    pearson_r: float | None
    correlation_note: str
    method_version: str = MET9_METHOD_VERSION


def _quantile_type7(sorted_vals: Sequence[float], p: float) -> float:
    n = len(sorted_vals)
    if n == 0:
        raise ValueError("Cannot compute quantile of empty sequence.")
    if n == 1:
        return float(sorted_vals[0])
    h = (n - 1) * p
    lo = int(math.floor(h))
    hi = int(math.ceil(h))
    if lo == hi:
        return float(sorted_vals[lo])
    return float(sorted_vals[lo] + (h - lo) * (sorted_vals[hi] - sorted_vals[lo]))


def compute_deterministic_metrics(
    pairs: Sequence[ForecastStationPair],
    *,
    variable_id: str,
    unit: str,
    model_id: str,
    lead_hours: int | None,
    station_scope: str,
    evaluation_period: str,
    verification_scope: VerificationScope = "HISTORICAL_ARCHIVE_VERIFICATION",
    max_temporal_tolerance_seconds: float = MAX_TEMPORAL_TOLERANCE_SECONDS,
    require_known_height: bool = False,
) -> DeterministicMetricsResult:
    """Compute Bias, MAE, RMSE, MedAE, error quantiles, std, and Pearson r on eligible pairs."""
    for p in pairs:
        if p.variable_id != variable_id or p.unit != unit or p.model_id != model_id:
            raise ValueError(
                f"Mismatched pair identity in deterministic verification: "
                f"expected ({model_id}, {variable_id}, {unit}), got ({p.model_id}, {p.variable_id}, {p.unit})"
            )
        if lead_hours is not None and p.forecast_lead_hours != lead_hours:
            raise ValueError(
                f"Mismatched lead_hours: expected {lead_hours}, got {p.forecast_lead_hours}"
            )
    eligible, rejected_entries = validate_pair_batch_integrity(
        pairs,
        max_temporal_tolerance_seconds=max_temporal_tolerance_seconds,
        require_known_height=require_known_height,
    )
    rejected = len(rejected_entries)

    n = len(eligible)
    if n == 0:
        return DeterministicMetricsResult(
            variable_id=variable_id,
            unit=unit,
            model_id=model_id,
            lead_hours=lead_hours,
            station_scope=station_scope,
            evaluation_period=evaluation_period,
            verification_scope=verification_scope,
            strict_as_of_eligible=False,
            eligible_sample_count=0,
            rejected_sample_count=rejected,
            bias=None,
            mae=None,
            rmse=None,
            medae=None,
            error_std=None,
            error_p10=None,
            error_p25=None,
            error_p50=None,
            error_p75=None,
            error_p90=None,
            pearson_r=None,
            correlation_note="Empty eligible sample; metrics are NULL.",
        )

    errors = [p.forecast_value - p.observation_value for p in eligible]
    abs_errors = [abs(e) for e in errors]
    bias = sum(errors) / n
    mae = sum(abs_errors) / n
    rmse = math.sqrt(sum(e * e for e in errors) / n)
    sorted_abs = sorted(abs_errors)
    sorted_err = sorted(errors)
    medae = _quantile_type7(sorted_abs, 0.5)
    error_std = (
        math.sqrt(sum((e - bias) ** 2 for e in errors) / (n - 1)) if n >= 2 else None
    )

    pearson_r: float | None = None
    corr_note = "Pearson r is a linear association metric, NOT a forecast error metric."
    if n < 3:
        corr_note = "Insufficient sample (n < 3) for Pearson r."
    else:
        f_vals = [p.forecast_value for p in eligible]
        o_vals = [p.observation_value for p in eligible]
        f_mean = sum(f_vals) / n
        o_mean = sum(o_vals) / n
        f_var = sum((x - f_mean) ** 2 for x in f_vals)
        o_var = sum((y - o_mean) ** 2 for y in o_vals)
        if f_var <= 0.0 or o_var <= 0.0:
            corr_note = "Constant forecast or observation series; Pearson r is NULL."
        else:
            cov = sum(
                (x - f_mean) * (y - o_mean) for x, y in zip(f_vals, o_vals, strict=True)
            )
            pearson_r = max(-1.0, min(1.0, cov / math.sqrt(f_var * o_var)))

    strict_ok = all(p.strict_as_of_eligible for p in eligible) and (
        verification_scope in ("STRICT_AS_OF_VERIFICATION", "PROSPECTIVE_VERIFICATION")
    )

    return DeterministicMetricsResult(
        variable_id=variable_id,
        unit=unit,
        model_id=model_id,
        lead_hours=lead_hours,
        station_scope=station_scope,
        evaluation_period=evaluation_period,
        verification_scope=verification_scope,
        strict_as_of_eligible=strict_ok,
        eligible_sample_count=n,
        rejected_sample_count=rejected,
        bias=bias,
        mae=mae,
        rmse=rmse,
        medae=medae,
        error_std=error_std,
        error_p10=_quantile_type7(sorted_err, 0.10),
        error_p25=_quantile_type7(sorted_err, 0.25),
        error_p50=_quantile_type7(sorted_err, 0.50),
        error_p75=_quantile_type7(sorted_err, 0.75),
        error_p90=_quantile_type7(sorted_err, 0.90),
        pearson_r=pearson_r,
        correlation_note=corr_note,
    )


# ---------------------------------------------------------------------------
# 5. Leakage-Free Baseline Comparison (Persistence & Climatology)
# ---------------------------------------------------------------------------


class PersistenceReferenceRecord(_StrictModel):
    """Per-case temporal & provenance accounting for a persistence baseline observation."""

    source_record_id: str
    baseline_observation_time_utc: datetime
    forecast_initialization_time_utc: datetime
    decision_cutoff_time_utc: datetime
    availability_time_utc: datetime | None = None
    strict_as_of_availability_proven: bool = False


class BaselineSkillResult(_StrictModel):
    baseline_type: Literal["PERSISTENCE", "STATION_CLIMATOLOGY"]
    matched_sample_count: int
    model_rmse: float | None
    baseline_rmse: float | None
    model_mae: float | None
    baseline_mae: float | None
    mse_skill_score: float | None
    mae_skill_score: float | None
    baseline_eligible: bool
    baseline_frozen: bool = False
    cutoff_accounting_verified: bool = False
    strict_as_of_eligible: bool = False
    limitation_note: str
    method_version: str = MET9_METHOD_VERSION


def _validate_persistence_references(
    references: Sequence[PersistenceReferenceRecord],
    expected_count: int,
) -> tuple[bool, bool]:
    """Validate per-case persistence timestamps against initialization & decision cutoff.

    Returns (cutoff_accounting_verified, strict_as_of_eligible).
    Raises ValueError on any temporal leakage, naive timestamp, or missing source_record_id.
    """
    if len(references) != expected_count:
        raise ValueError(
            f"persistence_references length ({len(references)}) must match sample count ({expected_count})."
        )
    all_strict = expected_count > 0
    for idx, ref in enumerate(references):
        if not ref.source_record_id or not ref.source_record_id.strip():
            raise ValueError(
                f"Persistence reference at index {idx} missing source_record_id."
            )
        obs_utc = _normalize_utc(ref.baseline_observation_time_utc)
        init_utc = _normalize_utc(ref.forecast_initialization_time_utc)
        cutoff_utc = _normalize_utc(ref.decision_cutoff_time_utc)
        if obs_utc is None or init_utc is None or cutoff_utc is None:
            raise ValueError(
                f"Persistence reference at index {idx} contains naive timestamp (leakage check impossible)."
            )
        if obs_utc > init_utc:
            raise ValueError(
                f"Persistence leakage at index {idx}: baseline observation ({obs_utc.isoformat()}) "
                f"is after forecast initialization ({init_utc.isoformat()})."
            )
        if obs_utc > cutoff_utc:
            raise ValueError(
                f"Persistence leakage at index {idx}: baseline observation ({obs_utc.isoformat()}) "
                f"is after decision cutoff ({cutoff_utc.isoformat()})."
            )
        if ref.availability_time_utc is not None:
            avail_utc = _normalize_utc(ref.availability_time_utc)
            if avail_utc is None:
                raise ValueError(
                    f"Persistence reference at index {idx} has naive availability_time_utc."
                )
            if avail_utc > cutoff_utc:
                raise ValueError(
                    f"Persistence leakage at index {idx}: availability ({avail_utc.isoformat()}) "
                    f"is after decision cutoff ({cutoff_utc.isoformat()})."
                )
            if not ref.strict_as_of_availability_proven:
                all_strict = False
        else:
            all_strict = False
    return True, all_strict


def compute_baseline_skill(
    *,
    baseline_type: Literal["PERSISTENCE", "STATION_CLIMATOLOGY"],
    model_forecasts: Sequence[float],
    baseline_forecasts: Sequence[float],
    observations: Sequence[float],
    baseline_cutoff_valid: bool | None = None,
    baseline_frozen: bool = False,
    persistence_references: Sequence[PersistenceReferenceRecord] | None = None,
) -> BaselineSkillResult:
    """Compute skill score on the exact same matched sample against a leakage-free baseline.

    A default or unverified boolean flag alone CANNOT authorize a leakage-free persistence
    skill claim; explicit PersistenceReferenceRecord temporal accounting is required.
    Archive observation timestamps do NOT imply strict-as-of availability.
    """
    if not (len(model_forecasts) == len(baseline_forecasts) == len(observations)):
        raise ValueError(
            "Model, baseline, and observation sequences must share identical length."
        )
    if baseline_type == "STATION_CLIMATOLOGY" and not baseline_frozen:
        return BaselineSkillResult(
            baseline_type=baseline_type,
            matched_sample_count=len(observations),
            model_rmse=None,
            baseline_rmse=None,
            model_mae=None,
            baseline_mae=None,
            mse_skill_score=None,
            mae_skill_score=None,
            baseline_eligible=False,
            baseline_frozen=False,
            cutoff_accounting_verified=False,
            strict_as_of_eligible=False,
            limitation_note="MET-3 climatology baseline_frozen=false; climatology skill score withheld.",
        )
    if baseline_cutoff_valid is False:
        raise ValueError(
            "Baseline uses post-cutoff future observations (leakage prohibited)."
        )

    n = len(observations)
    cutoff_verified = False
    strict_as_of_ok = False
    if baseline_type == "PERSISTENCE":
        if persistence_references is None:
            return BaselineSkillResult(
                baseline_type=baseline_type,
                matched_sample_count=n,
                model_rmse=None,
                baseline_rmse=None,
                model_mae=None,
                baseline_mae=None,
                mse_skill_score=None,
                mae_skill_score=None,
                baseline_eligible=False,
                baseline_frozen=baseline_frozen,
                cutoff_accounting_verified=False,
                strict_as_of_eligible=False,
                limitation_note=(
                    "Persistence skill withheld: explicit per-case PersistenceReferenceRecord "
                    "accounting (obs_time <= init_time <= cutoff, source_record_id) is required; "
                    "a bare boolean flag cannot assert leakage-free skill."
                ),
            )
        cutoff_verified, strict_as_of_ok = _validate_persistence_references(
            persistence_references, n
        )
    else:
        cutoff_verified = baseline_frozen

    if n == 0:
        return BaselineSkillResult(
            baseline_type=baseline_type,
            matched_sample_count=0,
            model_rmse=None,
            baseline_rmse=None,
            model_mae=None,
            baseline_mae=None,
            mse_skill_score=None,
            mae_skill_score=None,
            baseline_eligible=False,
            baseline_frozen=baseline_frozen,
            cutoff_accounting_verified=cutoff_verified,
            strict_as_of_eligible=False,
            limitation_note="Empty matched sample; skill scores are NULL.",
        )
    for f, b, o in zip(model_forecasts, baseline_forecasts, observations, strict=True):
        if not (math.isfinite(f) and math.isfinite(b) and math.isfinite(o)):
            raise ValueError("Non-finite value in baseline comparison.")

    mse_m = (
        sum((f - o) ** 2 for f, o in zip(model_forecasts, observations, strict=True))
        / n
    )
    mse_b = (
        sum((b - o) ** 2 for b, o in zip(baseline_forecasts, observations, strict=True))
        / n
    )
    mae_m = (
        sum(abs(f - o) for f, o in zip(model_forecasts, observations, strict=True)) / n
    )
    mae_b = (
        sum(abs(b - o) for b, o in zip(baseline_forecasts, observations, strict=True))
        / n
    )

    mse_ss = (1.0 - mse_m / mse_b) if mse_b > 0.0 else None
    mae_ss = (1.0 - mae_m / mae_b) if mae_b > 0.0 else None
    if baseline_type == "PERSISTENCE":
        note = (
            "Evaluated on identical matched sample with verified per-case persistence timestamps "
            "(strict-as-of availability proven)."
            if strict_as_of_ok
            else "Evaluated on identical matched sample with verified archive persistence timestamps "
            "(obs <= init/cutoff); archive timestamps do NOT prove strict-as-of real-time availability."
        )
    else:
        note = "Evaluated on identical matched sample using frozen climatology."
    return BaselineSkillResult(
        baseline_type=baseline_type,
        matched_sample_count=n,
        model_rmse=math.sqrt(mse_m),
        baseline_rmse=math.sqrt(mse_b),
        model_mae=mae_m,
        baseline_mae=mae_b,
        mse_skill_score=mse_ss,
        mae_skill_score=mae_ss,
        baseline_eligible=True,
        baseline_frozen=baseline_frozen,
        cutoff_accounting_verified=cutoff_verified,
        strict_as_of_eligible=strict_as_of_ok,
        limitation_note=note,
    )


# ---------------------------------------------------------------------------
# 6. Categorical Verification & Event Imbalance
# ---------------------------------------------------------------------------


class CategoricalMetricsResult(_StrictModel):
    variable_id: str
    unit: str
    threshold_value: float
    operator: Literal[">=", ">", "<=", "<"]
    threshold_definition_version: str
    total_pairs: int
    hits: int
    misses: int
    false_alarms: int
    correct_negatives: int
    observed_positive_count: int
    observed_negative_threshold_count: int
    forecast_positive_count: int
    base_rate: float | None
    pod: float | None
    far: float | None
    csi: float | None
    frequency_bias: float | None
    specificity: float | None
    domain_negative_label_count: int = 0
    scientific_boundary_note: str = "Threshold-negative meteorological observations are NOT physical disaster negative labels (negative_label_count=0)."
    method_version: str = MET9_METHOD_VERSION


def _eval_op(val: float, threshold: float, op: Literal[">=", ">", "<=", "<"]) -> bool:
    if op == ">=":
        return val >= threshold
    if op == ">":
        return val > threshold
    if op == "<=":
        return val <= threshold
    if op == "<":
        return val < threshold
    raise ValueError(f"Unsupported threshold operator: {op}")


def compute_categorical_metrics(
    forecasts: Sequence[float],
    observations: Sequence[float],
    *,
    variable_id: str,
    unit: str,
    threshold_value: float,
    operator: Literal[">=", ">", "<=", "<"],
    threshold_definition_version: str = "met9.threshold.v1",
) -> CategoricalMetricsResult:
    """Compute 2x2 contingency table, POD, FAR, CSI, Frequency Bias, Specificity with zero-denominator guards."""
    if len(forecasts) != len(observations):
        raise ValueError("Forecasts and observations must have equal length.")
    if not math.isfinite(threshold_value):
        raise ValueError("Threshold value must be finite.")
    hits = misses = false_alarms = correct_negatives = 0
    for f, o in zip(forecasts, observations, strict=True):
        if not (math.isfinite(f) and math.isfinite(o)):
            raise ValueError("Non-finite input in categorical verification.")
        f_ev = _eval_op(f, threshold_value, operator)
        o_ev = _eval_op(o, threshold_value, operator)
        if f_ev and o_ev:
            hits += 1
        elif (not f_ev) and o_ev:
            misses += 1
        elif f_ev and (not o_ev):
            false_alarms += 1
        else:
            correct_negatives += 1

    total = hits + misses + false_alarms + correct_negatives
    obs_pos = hits + misses
    obs_neg = false_alarms + correct_negatives
    fcst_pos = hits + false_alarms

    base_rate = (obs_pos / total) if total > 0 else None
    pod = (hits / obs_pos) if obs_pos > 0 else None
    far = (false_alarms / fcst_pos) if fcst_pos > 0 else None
    csi_denom = hits + misses + false_alarms
    csi = (hits / csi_denom) if csi_denom > 0 else None
    freq_bias = (fcst_pos / obs_pos) if obs_pos > 0 else None
    specificity = (correct_negatives / obs_neg) if obs_neg > 0 else None

    return CategoricalMetricsResult(
        variable_id=variable_id,
        unit=unit,
        threshold_value=threshold_value,
        operator=operator,
        threshold_definition_version=threshold_definition_version,
        total_pairs=total,
        hits=hits,
        misses=misses,
        false_alarms=false_alarms,
        correct_negatives=correct_negatives,
        observed_positive_count=obs_pos,
        observed_negative_threshold_count=obs_neg,
        forecast_positive_count=fcst_pos,
        base_rate=base_rate,
        pod=pod,
        far=far,
        csi=csi,
        frequency_bias=freq_bias,
        specificity=specificity,
    )


# ---------------------------------------------------------------------------
# 7. Ensemble Verification: Empirical & Fair CRPS (exact O(M log M))
# ---------------------------------------------------------------------------


class EnsembleCaseMetadata(_StrictModel):
    """Per-case ensemble provenance & roster identity contract."""

    case_id: str
    model_id: str
    forecast_lead_hours: int
    native_grid_id: str
    source_revision: str
    member_ids: tuple[str, ...]


class CrpsResult(_StrictModel):
    variable_id: str
    unit: str
    expected_member_count: int
    actual_member_count: int | None
    roster_scope: EnsembleVerificationRosterScope
    roster_identity_verified: bool = False
    sample_count: int
    mean_empirical_crps: float | None
    mean_fair_crps: float | None
    crps_size_bias_note: str
    method_version: str = MET9_METHOD_VERSION


def _validate_ensemble_cases(
    member_sets: Sequence[Sequence[float]],
    observations: Sequence[float],
    *,
    expected_member_count: int | None = None,
    member_id_sets: Sequence[Sequence[str]] | None = None,
    expected_member_ids: Sequence[str] | None = None,
    preselected_subset_member_ids: Sequence[str] | None = None,
    case_metadata: Sequence[EnsembleCaseMetadata] | None = None,
) -> tuple[int | None, EnsembleVerificationRosterScope, bool]:
    """Validate ensemble member values, upper bounds, duplicates, metadata homogeneity, and roster identity."""
    if len(member_sets) != len(observations):
        raise ValueError("member_sets and observations must have equal length.")
    if expected_member_count is not None and expected_member_count < 1:
        raise ValueError("expected_member_count must be >= 1.")

    n = len(observations)
    if n == 0:
        return None, "EXPLORATORY_VARIABLE_SIZE", False

    if case_metadata is not None and len(case_metadata) != n:
        raise ValueError("case_metadata must match member_sets length.")
    if member_id_sets is not None and len(member_id_sets) != n:
        raise ValueError("member_id_sets must match member_sets length.")
    if case_metadata is not None and member_id_sets is not None:
        raise ValueError("Specify either case_metadata or member_id_sets, not both.")

    # Validate homogeneous model/lead/grid/revision across all cases when metadata provided
    if case_metadata is not None:
        ref_ctx = (
            case_metadata[0].model_id,
            case_metadata[0].forecast_lead_hours,
            case_metadata[0].native_grid_id,
            case_metadata[0].source_revision,
        )
        for idx, meta in enumerate(case_metadata):
            if (
                not meta.case_id.strip()
                or not meta.model_id.strip()
                or not meta.native_grid_id.strip()
                or not meta.source_revision.strip()
            ):
                raise ValueError(
                    f"Ensemble case metadata at index {idx} has empty provenance fields."
                )
            if meta.forecast_lead_hours < 0:
                raise ValueError(
                    f"Negative forecast_lead_hours in ensemble case metadata at index {idx}."
                )
            ctx = (
                meta.model_id,
                meta.forecast_lead_hours,
                meta.native_grid_id,
                meta.source_revision,
            )
            if ctx != ref_ctx:
                raise ValueError(
                    f"Heterogeneous ensemble case metadata at index {idx}: {ctx} != {ref_ctx}."
                )

    id_sequences: list[Sequence[str]] | None = None
    if case_metadata is not None:
        id_sequences = [m.member_ids for m in case_metadata]
    elif member_id_sets is not None:
        id_sequences = list(member_id_sets)

    sizes: set[int] = set()
    distinct_rosters: set[frozenset[str]] = set()
    for idx, (ms, obs) in enumerate(zip(member_sets, observations, strict=True)):
        m = len(ms)
        if m == 0:
            raise ValueError(
                f"Ensemble member list cannot be empty (case index {idx})."
            )
        if expected_member_count is not None and m > expected_member_count:
            raise ValueError(
                f"Case index {idx} member count ({m}) exceeds expected_member_count ({expected_member_count})."
            )
        if not math.isfinite(obs):
            raise ValueError(f"Observation must be finite (case index {idx}).")
        for v in ms:
            if not math.isfinite(v):
                raise ValueError(
                    f"Ensemble member values must be finite (case index {idx})."
                )
        sizes.add(m)

        if id_sequences is not None:
            mids = id_sequences[idx]
            if len(mids) != m:
                raise ValueError(
                    f"Member ID count ({len(mids)}) does not match member value count ({m}) at index {idx}."
                )
            seen_ids: set[str] = set()
            for mid in mids:
                if not mid or not mid.strip():
                    raise ValueError(f"Empty ensemble member ID at case index {idx}.")
                if mid in seen_ids:
                    raise ValueError(
                        f"Duplicate ensemble member ID '{mid}' at case index {idx}."
                    )
                seen_ids.add(mid)
            distinct_rosters.add(frozenset(seen_ids))

    # Validate expected_member_ids / preselected_subset_member_ids if given
    exp_id_set: frozenset[str] | None = None
    if expected_member_ids is not None:
        exp_id_set = frozenset(expected_member_ids)
        if len(exp_id_set) != len(expected_member_ids) or any(
            not mid or not mid.strip() for mid in expected_member_ids
        ):
            raise ValueError("expected_member_ids contains empty or duplicate IDs.")
        if (
            expected_member_count is not None
            and len(exp_id_set) != expected_member_count
        ):
            raise ValueError(
                f"expected_member_ids unique count ({len(exp_id_set)}) != expected_member_count ({expected_member_count})."
            )

    pre_id_set: frozenset[str] | None = None
    if preselected_subset_member_ids is not None:
        pre_id_set = frozenset(preselected_subset_member_ids)
        if len(pre_id_set) != len(preselected_subset_member_ids) or any(
            not mid or not mid.strip() for mid in preselected_subset_member_ids
        ):
            raise ValueError(
                "preselected_subset_member_ids contains empty or duplicate IDs."
            )
        if exp_id_set is not None and not pre_id_set.issubset(exp_id_set):
            raise ValueError(
                "preselected_subset_member_ids must be a subset of expected_member_ids."
            )

    if len(sizes) != 1:
        return None, "EXPLORATORY_VARIABLE_SIZE", False

    actual_m = next(iter(sizes))
    if id_sequences is None:
        # Equal size alone NEVER proves roster identity or FULL_ROSTER
        return actual_m, "UNVERIFIED_EQUAL_SIZE", False

    if len(distinct_rosters) > 1:
        # Equal member counts but differing member compositions across cases
        return actual_m, "EXPLORATORY_VARIABLE_SIZE", False

    sole_roster = next(iter(distinct_rosters))
    if (
        expected_member_count is not None
        and actual_m == expected_member_count
        and exp_id_set is not None
        and sole_roster == exp_id_set
    ):
        return actual_m, "FULL_ROSTER", True

    if pre_id_set is not None:
        if sole_roster == pre_id_set:
            return actual_m, "CONSISTENT_SUBSET", True
        return actual_m, "EXPLORATORY_VARIABLE_SIZE", False

    if exp_id_set is not None:
        if sole_roster.issubset(exp_id_set) and actual_m < len(exp_id_set):
            return actual_m, "CONSISTENT_SUBSET", True
        if not sole_roster.issubset(exp_id_set):
            raise ValueError(
                "Observed ensemble member IDs contain unexpected members outside expected_member_ids."
            )

    # Consistent member IDs across all cases, but no expected full-roster ID proof
    if expected_member_count is not None and actual_m == expected_member_count:
        return actual_m, "UNVERIFIED_EQUAL_SIZE", False
    return actual_m, "CONSISTENT_SUBSET", True


def crps_single_case(
    members: Sequence[float], observation: float
) -> tuple[float, float | None]:
    """Exact empirical CRPS and fair CRPS for a single ensemble forecast-observation pair.

    Uses sorted O(M log M) identity:
      sum_{i=1..M} sum_{j=1..M} |x_i - x_j| = 2 * sum_{k=0..M-1} (2*k - M + 1) * x_(k)
    """
    m = len(members)
    if m == 0:
        raise ValueError("Ensemble member list cannot be empty.")
    if not math.isfinite(observation):
        raise ValueError("Observation must be finite.")
    for v in members:
        if not math.isfinite(v):
            raise ValueError("Ensemble member values must be finite.")
    sorted_m = sorted(members)
    term1 = sum(abs(x - observation) for x in sorted_m) / m
    pair_sum = 2.0 * sum((2 * k - m + 1) * x for k, x in enumerate(sorted_m))
    emp_crps = max(0.0, term1 - pair_sum / (2.0 * m * m))
    fair_crps = (term1 - pair_sum / (2.0 * m * (m - 1))) if m >= 2 else None
    return emp_crps, fair_crps


def compute_ensemble_crps(
    member_sets: Sequence[Sequence[float]],
    observations: Sequence[float],
    *,
    variable_id: str,
    unit: str,
    expected_member_count: int,
    member_id_sets: Sequence[Sequence[str]] | None = None,
    expected_member_ids: Sequence[str] | None = None,
    preselected_subset_member_ids: Sequence[str] | None = None,
    case_metadata: Sequence[EnsembleCaseMetadata] | None = None,
) -> CrpsResult:
    """Compute mean Empirical CRPS and Fair CRPS over paired ensemble-observation cases."""
    actual_m, roster_scope, roster_verified = _validate_ensemble_cases(
        member_sets,
        observations,
        expected_member_count=expected_member_count,
        member_id_sets=member_id_sets,
        expected_member_ids=expected_member_ids,
        preselected_subset_member_ids=preselected_subset_member_ids,
        case_metadata=case_metadata,
    )
    n = len(observations)
    if n == 0:
        return CrpsResult(
            variable_id=variable_id,
            unit=unit,
            expected_member_count=expected_member_count,
            actual_member_count=None,
            roster_scope="EXPLORATORY_VARIABLE_SIZE",
            roster_identity_verified=False,
            sample_count=0,
            mean_empirical_crps=None,
            mean_fair_crps=None,
            crps_size_bias_note="No paired ensemble cases; CRPS is NULL.",
        )

    emp_list: list[float] = []
    fair_list: list[float] = []
    for ms, obs in zip(member_sets, observations, strict=True):
        emp, fair = crps_single_case(ms, obs)
        emp_list.append(emp)
        if fair is not None:
            fair_list.append(fair)

    mean_emp = sum(emp_list) / n
    mean_fair = (sum(fair_list) / len(fair_list)) if len(fair_list) == n else None
    if roster_scope == "FULL_ROSTER":
        note = "Verified full-roster empirical and fair CRPS; finite-ensemble bias adjusted in fair CRPS."
    elif roster_scope == "CONSISTENT_SUBSET":
        note = "Verified consistent-subset CRPS; NOT directly comparable to full-roster CRPS without fair adjustment."
    elif roster_scope == "UNVERIFIED_EQUAL_SIZE":
        note = "Equal member count without explicit roster-ID proof; FULL_ROSTER claim withheld."
    else:
        note = "Variable-size or shifting-roster CRPS is exploratory only and NOT directly comparable to full-roster CRPS."
    return CrpsResult(
        variable_id=variable_id,
        unit=unit,
        expected_member_count=expected_member_count,
        actual_member_count=actual_m,
        roster_scope=roster_scope,
        roster_identity_verified=roster_verified,
        sample_count=n,
        mean_empirical_crps=mean_emp,
        mean_fair_crps=mean_fair,
        crps_size_bias_note=note,
    )


# ---------------------------------------------------------------------------
# 8. Brier Score, Brier Skill Score & Reliability Diagram
# ---------------------------------------------------------------------------


class BrierResult(_StrictModel):
    variable_id: str
    threshold_value: float
    operator: Literal[">=", ">", "<=", "<"]
    paired_sample_count: int
    member_denominator: int
    brier_score: float | None
    reference_probability: float | None
    reference_brier_score: float | None
    brier_skill_score: float | None
    calibration_status: Literal["NOT_CALIBRATED"] = "NOT_CALIBRATED"
    reference_source_note: str
    method_version: str = MET9_METHOD_VERSION


def compute_brier_and_bss(
    forecast_probs: Sequence[float],
    observed_binary: Sequence[int],
    *,
    variable_id: str,
    threshold_value: float,
    operator: Literal[">=", ">", "<=", "<"],
    member_denominator: int,
    reference_probability: float | None = None,
    reference_source_note: str = "No independent reference probability provided; BSS withheld.",
) -> BrierResult:
    """Compute Brier Score and (if independent reference probability given) Brier Skill Score."""
    if len(forecast_probs) != len(observed_binary):
        raise ValueError("forecast_probs and observed_binary must share length.")
    n = len(observed_binary)
    if n == 0:
        return BrierResult(
            variable_id=variable_id,
            threshold_value=threshold_value,
            operator=operator,
            paired_sample_count=0,
            member_denominator=member_denominator,
            brier_score=None,
            reference_probability=reference_probability,
            reference_brier_score=None,
            brier_skill_score=None,
            reference_source_note="Empty sample; Brier Score is NULL.",
        )
    for p, y in zip(forecast_probs, observed_binary, strict=True):
        if not math.isfinite(p) or p < 0.0 or p > 1.0:
            raise ValueError(f"Forecast probability out of [0,1]: {p}")
        if y not in (0, 1):
            raise ValueError(f"Observed binary outcome must be 0 or 1, got {y}")

    bs = (
        sum((p - y) ** 2 for p, y in zip(forecast_probs, observed_binary, strict=True))
        / n
    )
    ref_bs: float | None = None
    bss: float | None = None
    if reference_probability is not None:
        if not math.isfinite(reference_probability) or not (
            0.0 <= reference_probability <= 1.0
        ):
            raise ValueError("reference_probability must be in [0,1].")
        ref_bs = sum((reference_probability - y) ** 2 for y in observed_binary) / n
        bss = (1.0 - bs / ref_bs) if ref_bs > 0.0 else None

    return BrierResult(
        variable_id=variable_id,
        threshold_value=threshold_value,
        operator=operator,
        paired_sample_count=n,
        member_denominator=member_denominator,
        brier_score=bs,
        reference_probability=reference_probability,
        reference_brier_score=ref_bs,
        brier_skill_score=bss,
        reference_source_note=reference_source_note,
    )


class ReliabilityBin(_StrictModel):
    bin_index: int
    bin_lower: float
    bin_upper: float
    sample_count: int
    mean_forecast_prob: float | None
    observed_frequency: float | None
    is_empty: bool


class ReliabilityDiagramResult(_StrictModel):
    sample_count: int
    base_rate: float | None
    num_bins: int
    bins: tuple[ReliabilityBin, ...]
    binned_reliability_component: float | None
    binned_resolution_component: float | None
    uncertainty_component: float | None
    decomposition_method: Literal["BINNED_APPROXIMATION"] = "BINNED_APPROXIMATION"
    calibration_claim_allowed: bool = False
    method_version: str = MET9_METHOD_VERSION


def compute_reliability_diagram(
    forecast_probs: Sequence[float],
    observed_binary: Sequence[int],
    *,
    num_bins: int = 10,
) -> ReliabilityDiagramResult:
    """Compute Reliability Diagram bins and binned Murphy (1973) Brier decomposition."""
    if len(forecast_probs) != len(observed_binary):
        raise ValueError("Length mismatch in reliability diagram.")
    if num_bins < 2:
        raise ValueError("num_bins must be >= 2.")
    n = len(observed_binary)
    if n == 0:
        return ReliabilityDiagramResult(
            sample_count=0,
            base_rate=None,
            num_bins=num_bins,
            bins=(),
            binned_reliability_component=None,
            binned_resolution_component=None,
            uncertainty_component=None,
        )
    for p, y in zip(forecast_probs, observed_binary, strict=True):
        if not math.isfinite(p) or p < 0.0 or p > 1.0:
            raise ValueError(f"Forecast probability out of [0,1]: {p}")
        if y not in (0, 1):
            raise ValueError(f"Observed binary outcome must be 0 or 1, got {y}")
    base_rate = sum(observed_binary) / n
    unc = base_rate * (1.0 - base_rate)
    buckets: list[list[tuple[float, int]]] = [[] for _ in range(num_bins)]
    for p, y in zip(forecast_probs, observed_binary, strict=True):
        idx = min(num_bins - 1, int(math.floor(p * num_bins)))
        buckets[idx].append((p, y))

    bins_out: list[ReliabilityBin] = []
    rel = 0.0
    res = 0.0
    for i, b in enumerate(buckets):
        lo = i / num_bins
        hi = (i + 1) / num_bins
        cnt = len(b)
        if cnt == 0:
            bins_out.append(
                ReliabilityBin(
                    bin_index=i,
                    bin_lower=lo,
                    bin_upper=hi,
                    sample_count=0,
                    mean_forecast_prob=None,
                    observed_frequency=None,
                    is_empty=True,
                )
            )
        else:
            mp = sum(x[0] for x in b) / cnt
            of = sum(x[1] for x in b) / cnt
            rel += (cnt / n) * ((mp - of) ** 2)
            res += (cnt / n) * ((of - base_rate) ** 2)
            bins_out.append(
                ReliabilityBin(
                    bin_index=i,
                    bin_lower=lo,
                    bin_upper=hi,
                    sample_count=cnt,
                    mean_forecast_prob=mp,
                    observed_frequency=of,
                    is_empty=False,
                )
            )

    return ReliabilityDiagramResult(
        sample_count=n,
        base_rate=base_rate,
        num_bins=num_bins,
        bins=tuple(bins_out),
        binned_reliability_component=rel,
        binned_resolution_component=res,
        uncertainty_component=unc,
    )


# ---------------------------------------------------------------------------
# 9. Rank Histogram & Spread-Skill & Spatial FSS
# ---------------------------------------------------------------------------


class RankHistogramResult(_StrictModel):
    member_count: int
    num_rank_bins: int
    sample_count: int
    bin_counts: tuple[float, ...]
    expected_uniform_count: float | None
    tie_handling_method: Literal["DETERMINISTIC_MIDRANK_SPLIT"] = (
        "DETERMINISTIC_MIDRANK_SPLIT"
    )
    roster_scope: EnsembleVerificationRosterScope = "UNVERIFIED_EQUAL_SIZE"
    roster_identity_verified: bool = False
    edge_bin_fraction: float | None
    diagnostic_note: str
    method_version: str = MET9_METHOD_VERSION


def compute_rank_histogram(
    member_sets: Sequence[Sequence[float]],
    observations: Sequence[float],
    *,
    expected_member_count: int | None = None,
    member_id_sets: Sequence[Sequence[str]] | None = None,
    expected_member_ids: Sequence[str] | None = None,
    case_metadata: Sequence[EnsembleCaseMetadata] | None = None,
) -> RankHistogramResult:
    """Compute Talagrand Rank Histogram with deterministic mid-rank tie splitting."""
    if len(member_sets) != len(observations):
        raise ValueError("Length mismatch in rank histogram.")
    n = len(observations)
    if n == 0:
        raise ValueError(
            "At least 1 sample required to infer constant ensemble member_count."
        )
    actual_m, roster_scope, roster_verified = _validate_ensemble_cases(
        member_sets,
        observations,
        expected_member_count=expected_member_count,
        member_id_sets=member_id_sets,
        expected_member_ids=expected_member_ids,
        case_metadata=case_metadata,
    )
    if actual_m is None or roster_scope == "EXPLORATORY_VARIABLE_SIZE":
        raise ValueError(
            "Rank histogram requires constant ensemble member count and consistent roster composition across all cases."
        )
    m = actual_m

    counts = [0.0] * (m + 1)
    for ms, obs in zip(member_sets, observations, strict=True):
        less = sum(1 for x in ms if x < obs)
        equal = sum(1 for x in ms if x == obs)
        if equal == 0:
            counts[less] += 1.0
        else:
            # Deterministic fractional split across tied ranks [less .. less+equal]
            weight = 1.0 / (equal + 1)
            for r in range(less, less + equal + 1):
                counts[r] += weight

    expected = n / (m + 1)
    edge_frac = (counts[0] + counts[-1]) / n
    uniform_edge = 2.0 / (m + 1)
    if edge_frac > uniform_edge * 1.5:
        note = "U-shaped/edge-heavy rank histogram suggests under-dispersion or bias (exploratory; not a standalone proof)."
    elif edge_frac < uniform_edge * 0.5:
        note = (
            "Dome-shaped/center-heavy rank histogram suggests possible over-dispersion."
        )
    else:
        note = "Rank distribution near uniform edge expectation; uniformity alone does not prove sharpness or calibration."

    return RankHistogramResult(
        member_count=m,
        num_rank_bins=m + 1,
        sample_count=n,
        bin_counts=tuple(counts),
        expected_uniform_count=expected,
        roster_scope=roster_scope,
        roster_identity_verified=roster_verified,
        edge_bin_fraction=edge_frac,
        diagnostic_note=note,
    )


class SpreadSkillResult(_StrictModel):
    sample_count: int
    member_count: int | None
    roster_scope: EnsembleVerificationRosterScope = "UNVERIFIED_EQUAL_SIZE"
    roster_identity_verified: bool = False
    rmse_of_ensemble_mean: float | None
    rms_ensemble_spread: float | None
    spread_skill_ratio: float | None
    scientific_note: str
    method_version: str = MET9_METHOD_VERSION


def compute_spread_skill(
    member_sets: Sequence[Sequence[float]],
    observations: Sequence[float],
    *,
    expected_member_count: int | None = None,
    member_id_sets: Sequence[Sequence[str]] | None = None,
    expected_member_ids: Sequence[str] | None = None,
    case_metadata: Sequence[EnsembleCaseMetadata] | None = None,
) -> SpreadSkillResult:
    """Compare RMS ensemble spread (ddof=1) against RMSE of ensemble mean."""
    actual_m, roster_scope, roster_verified = _validate_ensemble_cases(
        member_sets,
        observations,
        expected_member_count=expected_member_count,
        member_id_sets=member_id_sets,
        expected_member_ids=expected_member_ids,
        case_metadata=case_metadata,
    )
    n = len(observations)
    if n == 0:
        return SpreadSkillResult(
            sample_count=0,
            member_count=None,
            roster_scope="EXPLORATORY_VARIABLE_SIZE",
            roster_identity_verified=False,
            rmse_of_ensemble_mean=None,
            rms_ensemble_spread=None,
            spread_skill_ratio=None,
            scientific_note="Empty sample; spread-skill is NULL.",
        )
    sq_err_sum = 0.0
    var_sum = 0.0
    valid_var_n = 0
    for ms, obs in zip(member_sets, observations, strict=True):
        m = len(ms)
        mean_val = sum(ms) / m
        sq_err_sum += (mean_val - obs) ** 2
        if m >= 2:
            var_sum += sum((x - mean_val) ** 2 for x in ms) / (m - 1)
            valid_var_n += 1

    rmse_mean = math.sqrt(sq_err_sum / n)
    rms_spread = math.sqrt(var_sum / valid_var_n) if valid_var_n == n else None
    ratio = (
        (rms_spread / rmse_mean)
        if (rms_spread is not None and rmse_mean > 0.0)
        else None
    )
    return SpreadSkillResult(
        sample_count=n,
        member_count=actual_m,
        roster_scope=roster_scope,
        roster_identity_verified=roster_verified,
        rmse_of_ensemble_mean=rmse_mean,
        rms_ensemble_spread=rms_spread,
        spread_skill_ratio=ratio,
        scientific_note="Spread-skill ratio < 1 indicates under-dispersion (ignoring observation error); spread != calibrated error.",
    )


class FssResult(_StrictModel):
    status: Literal["COMPUTED", "NOT_AVAILABLE_INSUFFICIENT_SPATIAL_REFERENCE"]
    neighborhood_size_cells: int
    threshold_value: float
    fss: float | None
    fbs: float | None
    fbs_worst: float | None
    note: str
    method_version: str = MET9_METHOD_VERSION


def compute_fractions_skill_score(
    forecast_grid: Sequence[Sequence[float]] | None,
    observed_grid: Sequence[Sequence[float]] | None,
    *,
    threshold_value: float,
    neighborhood_size_cells: int = 3,
) -> FssResult:
    """Compute Roberts & Lean (2008) Fractions Skill Score on 2D grids, or return NOT_AVAILABLE for point data."""
    if forecast_grid is None or observed_grid is None:
        return FssResult(
            status="NOT_AVAILABLE_INSUFFICIENT_SPATIAL_REFERENCE",
            neighborhood_size_cells=neighborhood_size_cells,
            threshold_value=threshold_value,
            fss=None,
            fbs=None,
            fbs_worst=None,
            note="7 sparse point stations do not support gridded spatial FSS; gridded radar/analysis reference required.",
        )
    ny = len(forecast_grid)
    nx = len(forecast_grid[0]) if ny > 0 else 0
    if not math.isfinite(threshold_value):
        raise ValueError("threshold_value must be finite.")
    if (
        ny == 0
        or nx == 0
        or len(observed_grid) != ny
        or any(len(r) != nx for r in forecast_grid)
        or any(len(r) != nx for r in observed_grid)
    ):
        raise ValueError(
            "Forecast and observed grids must be non-empty and identically shaped."
        )
    for row_f, row_o in zip(forecast_grid, observed_grid, strict=True):
        for vf, vo in zip(row_f, row_o, strict=True):
            if not (math.isfinite(vf) and math.isfinite(vo)):
                raise ValueError("Non-finite cell value in FSS grid.")
    if neighborhood_size_cells < 1 or neighborhood_size_cells % 2 == 0:
        raise ValueError("neighborhood_size_cells must be a positive odd integer.")

    r = neighborhood_size_cells // 2
    fbs_num = 0.0
    fbs_ref = 0.0
    for y in range(ny):
        y0, y1 = max(0, y - r), min(ny, y + r + 1)
        for x in range(nx):
            x0, x1 = max(0, x - r), min(nx, x + r + 1)
            area = float((y1 - y0) * (x1 - x0))
            f_cnt = sum(
                1
                for yy in range(y0, y1)
                for xx in range(x0, x1)
                if forecast_grid[yy][xx] >= threshold_value
            )
            o_cnt = sum(
                1
                for yy in range(y0, y1)
                for xx in range(x0, x1)
                if observed_grid[yy][xx] >= threshold_value
            )
            pf = f_cnt / area
            po = o_cnt / area
            fbs_num += (pf - po) ** 2
            fbs_ref += pf * pf + po * po

    total_cells = float(ny * nx)
    fbs = fbs_num / total_cells
    fbs_worst = fbs_ref / total_cells
    fss = (1.0 - fbs / fbs_worst) if fbs_worst > 0.0 else None
    return FssResult(
        status="COMPUTED",
        neighborhood_size_cells=neighborhood_size_cells,
        threshold_value=threshold_value,
        fss=fss,
        fbs=fbs,
        fbs_worst=fbs_worst,
        note="Computed via exact neighborhood fraction squares (Roberts & Lean 2008).",
    )


# ---------------------------------------------------------------------------
# 10. Cluster-Aware Initialization-Day Block Bootstrap Uncertainty
# ---------------------------------------------------------------------------


class BlockBootstrapCI(_StrictModel):
    metric_name: str
    point_estimate: float | None
    ci_lower_95: float | None
    ci_upper_95: float | None
    cluster_count: int
    total_pairs: int
    resamples: int
    seed: int
    ci_reliability_status: Literal[
        "WITHHELD_TOO_FEW_CLUSTERS",
        "LOW_CLUSTER_COUNT_EXPLORATORY",
        "STANDARD",
    ] = "STANDARD"
    uncertainty_note: str = "Initialization-day cluster block bootstrap preserves within-day spatial correlation across stations."
    method_version: str = MET9_METHOD_VERSION


def compute_init_day_block_bootstrap_ci(
    clusters: Mapping[str, Sequence[tuple[float, float]]],
    metric_fn: Callable[[Sequence[tuple[float, float]]], float],
    *,
    metric_name: str,
    resamples: int = 500,
    seed: int = 42,
    min_clusters_for_ci: int = 2,
) -> BlockBootstrapCI:
    """Compute 95% block-bootstrap CI by resampling initialization-day clusters."""
    if not isinstance(resamples, int) or resamples < 1:
        raise ValueError("resamples must be a positive integer (>= 1).")
    if min_clusters_for_ci < 2:
        raise ValueError("min_clusters_for_ci must be >= 2.")
    keys = sorted(k for k, v in clusters.items() if len(v) > 0)
    all_pairs: list[tuple[float, float]] = []
    for k in keys:
        if not k or not k.strip():
            raise ValueError("Cluster key must be non-empty.")
        for f_val, o_val in clusters[k]:
            if not (math.isfinite(f_val) and math.isfinite(o_val)):
                raise ValueError(f"Non-finite pair value in bootstrap cluster '{k}'.")
            all_pairs.append((f_val, o_val))

    if len(keys) < min_clusters_for_ci or len(all_pairs) == 0:
        pt = metric_fn(all_pairs) if all_pairs else None
        if pt is not None and not math.isfinite(pt):
            raise ValueError(f"Non-finite point estimate from metric_fn: {pt}")
        return BlockBootstrapCI(
            metric_name=metric_name,
            point_estimate=pt,
            ci_lower_95=None,
            ci_upper_95=None,
            cluster_count=len(keys),
            total_pairs=len(all_pairs),
            resamples=resamples,
            seed=seed,
            ci_reliability_status="WITHHELD_TOO_FEW_CLUSTERS",
            uncertainty_note=(
                f"Fewer than {min_clusters_for_ci} independent initialization-day clusters "
                f"({len(keys)}); bootstrap CI withheld (NULL)."
            ),
        )
    pt = metric_fn(all_pairs)
    if not math.isfinite(pt):
        raise ValueError(f"Non-finite point estimate from metric_fn: {pt}")
    rng = random.Random(seed)
    boot_vals: list[float] = []
    k_len = len(keys)
    for _ in range(resamples):
        sampled_pairs: list[tuple[float, float]] = []
        for _ in range(k_len):
            chosen = keys[rng.randrange(k_len)]
            sampled_pairs.extend(clusters[chosen])
        val = metric_fn(sampled_pairs)
        if not math.isfinite(val):
            raise ValueError(f"Non-finite bootstrap replicate metric value: {val}")
        boot_vals.append(val)
    boot_vals.sort()
    if k_len < MIN_BOOTSTRAP_CLUSTERS_STANDARD:
        status: Literal[
            "WITHHELD_TOO_FEW_CLUSTERS",
            "LOW_CLUSTER_COUNT_EXPLORATORY",
            "STANDARD",
        ] = "LOW_CLUSTER_COUNT_EXPLORATORY"
        note = (
            f"Small independent cluster count ({k_len} < {MIN_BOOTSTRAP_CLUSTERS_STANDARD}): "
            "block-bootstrap 95% CI is exploratory and may under-cover true uncertainty."
        )
    else:
        status = "STANDARD"
        note = "Initialization-day cluster block bootstrap preserves within-day spatial correlation across stations."
    return BlockBootstrapCI(
        metric_name=metric_name,
        point_estimate=pt,
        ci_lower_95=_quantile_type7(boot_vals, 0.025),
        ci_upper_95=_quantile_type7(boot_vals, 0.975),
        cluster_count=k_len,
        total_pairs=len(all_pairs),
        resamples=resamples,
        seed=seed,
        ci_reliability_status=status,
        uncertainty_note=note,
    )


# ---------------------------------------------------------------------------
# 11. Calibration Readiness & Chronological Leakage Guard (NO Training!)
# ---------------------------------------------------------------------------


class ChronologicalSplitCheck(_StrictModel):
    is_valid: bool
    leakage_detected: bool
    embargo_days: float
    train_count: int
    validation_count: int
    holdout_count: int
    reason: str


def _normalize_split_timestamps(
    times: Sequence[datetime], split_name: str
) -> list[datetime]:
    out: list[datetime] = []
    for idx, dt in enumerate(times):
        norm = _normalize_utc(dt)
        if norm is None:
            raise ValueError(
                f"Naive timestamp in {split_name} split at index {idx}; UTC-aware timestamp required."
            )
        out.append(norm)
    return out


def validate_chronological_splits(
    train_times: Sequence[datetime],
    validation_times: Sequence[datetime],
    holdout_times: Sequence[datetime],
    *,
    min_embargo_hours: float = 72.0,
    forecast_horizon_hours: float = 0.0,
    train_valid_times: Sequence[datetime] | None = None,
    validation_valid_times: Sequence[datetime] | None = None,
    holdout_valid_times: Sequence[datetime] | None = None,
) -> ChronologicalSplitCheck:
    """Verify strict chronological Train < Validation < Holdout separation with lead-time embargo."""
    if not math.isfinite(min_embargo_hours) or min_embargo_hours < 0.0:
        raise ValueError("min_embargo_hours must be finite and non-negative.")
    if not math.isfinite(forecast_horizon_hours) or forecast_horizon_hours < 0.0:
        raise ValueError("forecast_horizon_hours must be finite and non-negative.")
    if not train_times or not validation_times or not holdout_times:
        return ChronologicalSplitCheck(
            is_valid=False,
            leakage_detected=True,
            embargo_days=0.0,
            train_count=len(train_times),
            validation_count=len(validation_times),
            holdout_count=len(holdout_times),
            reason="Empty train, validation, or holdout split.",
        )

    t_utc = _normalize_split_timestamps(train_times, "train")
    v_utc = _normalize_split_timestamps(validation_times, "validation")
    h_utc = _normalize_split_timestamps(holdout_times, "holdout")

    # Duplicate timestamp checks within and across splits
    t_set, v_set, h_set = set(t_utc), set(v_utc), set(h_utc)
    if len(t_set) != len(t_utc) or len(v_set) != len(v_utc) or len(h_set) != len(h_utc):
        return ChronologicalSplitCheck(
            is_valid=False,
            leakage_detected=True,
            embargo_days=0.0,
            train_count=len(t_utc),
            validation_count=len(v_utc),
            holdout_count=len(h_utc),
            reason="Duplicate timestamps detected within train, validation, or holdout split.",
        )
    if (t_set & v_set) or (v_set & h_set) or (t_set & h_set):
        return ChronologicalSplitCheck(
            is_valid=False,
            leakage_detected=True,
            embargo_days=0.0,
            train_count=len(t_utc),
            validation_count=len(v_utc),
            holdout_count=len(h_utc),
            reason="Overlapping duplicate timestamps across train/validation/holdout splits.",
        )

    t_max = max(t_utc)
    v_min, v_max = min(v_utc), max(v_utc)
    h_min = min(h_utc)
    gap_tv_h = (v_min - t_max).total_seconds() / 3600.0
    gap_vh_h = (h_min - v_max).total_seconds() / 3600.0
    min_gap_h = min(gap_tv_h, gap_vh_h)
    required_embargo_h = max(min_embargo_hours, forecast_horizon_hours)

    if gap_tv_h < required_embargo_h or gap_vh_h < required_embargo_h:
        return ChronologicalSplitCheck(
            is_valid=False,
            leakage_detected=True,
            embargo_days=min_gap_h / 24.0,
            train_count=len(t_utc),
            validation_count=len(v_utc),
            holdout_count=len(h_utc),
            reason=(
                f"Temporal leakage or insufficient embargo: min gap {min_gap_h:.1f}h "
                f"< required {required_embargo_h:.1f}h (embargo={min_embargo_hours:.1f}h, "
                f"horizon={forecast_horizon_hours:.1f}h)."
            ),
        )

    # Check target valid-time overlap across split boundaries when valid times are provided
    if train_valid_times is not None:
        if len(train_valid_times) != len(t_utc):
            raise ValueError("train_valid_times must match train_times length.")
        tv_utc = _normalize_split_timestamps(train_valid_times, "train_valid")
        if max(tv_utc) >= v_min:
            return ChronologicalSplitCheck(
                is_valid=False,
                leakage_detected=True,
                embargo_days=min_gap_h / 24.0,
                train_count=len(t_utc),
                validation_count=len(v_utc),
                holdout_count=len(h_utc),
                reason="Target valid-time leakage: train target valid time overlaps validation initialization.",
            )
    if validation_valid_times is not None:
        if len(validation_valid_times) != len(v_utc):
            raise ValueError(
                "validation_valid_times must match validation_times length."
            )
        vv_utc = _normalize_split_timestamps(validation_valid_times, "validation_valid")
        if max(vv_utc) >= h_min:
            return ChronologicalSplitCheck(
                is_valid=False,
                leakage_detected=True,
                embargo_days=min_gap_h / 24.0,
                train_count=len(t_utc),
                validation_count=len(v_utc),
                holdout_count=len(h_utc),
                reason="Target valid-time leakage: validation target valid time overlaps holdout initialization.",
            )
    if holdout_valid_times is not None:
        if len(holdout_valid_times) != len(h_utc):
            raise ValueError("holdout_valid_times must match holdout_times length.")
        _normalize_split_timestamps(holdout_valid_times, "holdout_valid")

    return ChronologicalSplitCheck(
        is_valid=True,
        leakage_detected=False,
        embargo_days=min_gap_h / 24.0,
        train_count=len(t_utc),
        validation_count=len(v_utc),
        holdout_count=len(h_utc),
        reason="Strict chronological ordering, duplicate-free splits, and forecast-horizon embargo satisfied.",
    )


class CalibrationReadinessReport(_StrictModel):
    model_status: Literal["MODEL_NOT_TRAINED"] = "MODEL_NOT_TRAINED"
    readiness_status: Literal["NOT_MODEL_READY"] = "NOT_MODEL_READY"
    calibration_status: Literal["NOT_CALIBRATED"] = "NOT_CALIBRATED"
    baseline_frozen: bool = False
    forecast_active: bool = False
    official_warning: bool = False
    negative_label_count: int = 0
    candidate_methods: tuple[str, ...] = (
        "EMOS_NORMAL_TRUNCATED_NORMAL",
        "QUANTILE_MAPPING_EMPIRICAL",
        "ISOTONIC_REGRESSION",
        "PLATT_BETA_CALIBRATION",
    )
    matched_deterministic_days: int
    matched_full_ensemble_days: int
    strict_as_of_verified_days: int
    blockers: tuple[str, ...]
    evaluated_at_utc: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    method_version: str = MET9_METHOD_VERSION


def evaluate_calibration_readiness(
    *,
    matched_deterministic_days: int,
    matched_full_ensemble_days: int,
    strict_as_of_verified_days: int,
    era5_baseline_frozen: bool = False,
) -> CalibrationReadinessReport:
    """Honest, evidence-based calibration readiness assessment (never claims MODEL_READY)."""
    blockers: list[str] = []
    if not era5_baseline_frozen:
        blockers.append(
            "MET-3 ERA5 climatology baseline_frozen=false (production 0/105)."
        )
    if strict_as_of_verified_days < 90:
        blockers.append(
            f"Insufficient strict-as-of prospective archive ({strict_as_of_verified_days} days; >= 90-365 days required)."
        )
    if matched_full_ensemble_days < 90:
        blockers.append(
            f"Multi-season full-roster ensemble history insufficient for out-of-sample EMOS/calibration ({matched_full_ensemble_days} days)."
        )
    blockers.append(
        "No verified MGM/AFAD/ESWD physical hazard & disaster impact inventory (negative_label_count=0)."
    )
    blockers.append(
        "Production calibration model training is explicitly out of MET-9 scope (MODEL_NOT_TRAINED)."
    )
    return CalibrationReadinessReport(
        matched_deterministic_days=matched_deterministic_days,
        matched_full_ensemble_days=matched_full_ensemble_days,
        strict_as_of_verified_days=strict_as_of_verified_days,
        baseline_frozen=era5_baseline_frozen,
        blockers=tuple(blockers),
    )
