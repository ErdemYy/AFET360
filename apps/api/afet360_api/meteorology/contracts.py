"""Scientific data contracts, finite unit conversions, timestamp-aware ERA5-Land
deaccumulation, strict as-of temporal guards, ensemble accounting, historical event
contracts, and climatology definitions for AFET360 Meteorology (MET-0R hardened)."""

from collections.abc import Sequence
from datetime import UTC, date, datetime
from enum import StrEnum
import math
import re
from typing import Annotated, Literal, Self

from pydantic import Field, FiniteFloat, StrictInt, model_validator

from afet360_api.science.common import (
    Contract,
    DataOrigin,
    EvidenceClassification,
    Fraction,
    Text,
    UtcTime,
)

from .taxonomy import MeteorologicalConceptType, MeteorologicalHazardType


class AccumulationSemantics(StrEnum):
    INSTANTANEOUS = "INSTANTANEOUS"
    PRECEDING_HOUR_SUM = "PRECEDING_HOUR_SUM"
    PRECEDING_HOUR_MEAN = "PRECEDING_HOUR_MEAN"
    PRECEDING_HOUR_MAX = "PRECEDING_HOUR_MAX"
    DAILY_CUMULATIVE_00UTC_RESET = "DAILY_CUMULATIVE_00UTC_RESET"
    MULTI_HOUR_STEP_ACCUMULATION = "MULTI_HOUR_STEP_ACCUMULATION"
    DAILY_AGGREGATE = "DAILY_AGGREGATE"


class Era5LandDeaccumulationStatus(StrEnum):
    VALID = "VALID"
    VALID_DAILY_RESET_01UTC = "VALID_DAILY_RESET_01UTC"
    VALID_SMALL_NEGATIVE_CLAMPED = "VALID_SMALL_NEGATIVE_CLAMPED"
    MISSING_PREDECESSOR = "MISSING_PREDECESSOR"
    MISSING_SOURCE_VALUE = "MISSING_SOURCE_VALUE"


class Era5LandHourlyStep(Contract):
    """Single timestamp-aware deaccumulated ERA5-Land step (distinct from ERA5 hourly)."""

    timestamp_utc: UtcTime
    value_mm: FiniteFloat | None
    quality_status: Era5LandDeaccumulationStatus
    source_interval_hours: FiniteFloat | None
    reason: Text
    source_product: Literal["ERA5_LAND_DAILY_CUMULATIVE_00UTC_RESET"] = (
        "ERA5_LAND_DAILY_CUMULATIVE_00UTC_RESET"
    )


class StrictAsOfEvidenceClass(StrEnum):
    VERIFIED_SOURCE_METADATA = "VERIFIED_SOURCE_METADATA"
    VERIFIED_ARCHIVE_METADATA = "VERIFIED_ARCHIVE_METADATA"
    DOCUMENTED_PROVIDER_POLICY = "DOCUMENTED_PROVIDER_POLICY"
    ESTIMATED = "ESTIMATED"
    UNKNOWN = "UNKNOWN"


STRICT_AS_OF_ELIGIBLE_EVIDENCE: frozenset[StrictAsOfEvidenceClass] = frozenset(
    {
        StrictAsOfEvidenceClass.VERIFIED_SOURCE_METADATA,
        StrictAsOfEvidenceClass.VERIFIED_ARCHIVE_METADATA,
    }
)


class EventDatePrecision(StrEnum):
    EXACT_UTC = "EXACT_UTC"
    DAY = "DAY"
    MONTH = "MONTH"
    YEAR = "YEAR"
    UNKNOWN = "UNKNOWN"


class CalibrationStatus(StrEnum):
    UNCALIBRATED = "UNCALIBRATED"
    CALIBRATED = "CALIBRATED"
    NOT_EVALUATED = "NOT_EVALUATED"


class EnsembleMemberType(StrEnum):
    CONTROL = "CONTROL"
    PERTURBED = "PERTURBED"


# ---------------------------------------------------------------------------
# Pure deterministic finite physical unit conversion helpers (MET-0R hardened)
# ---------------------------------------------------------------------------


def _require_finite(value: float, name: str) -> float:
    if (
        not isinstance(value, (int, float))
        or isinstance(value, bool)
        or not math.isfinite(value)
    ):
        raise ValueError(f"{name} must be a finite numeric value (NaN/Inf rejected)")
    return float(value)


def kelvin_to_celsius(temp_k: float) -> float:
    val = _require_finite(temp_k, "temp_k")
    if val < 0.0:
        raise ValueError("Temperature in Kelvin cannot be below absolute zero (0 K)")
    return round(val - 273.15, 6)


def celsius_to_kelvin(temp_c: float) -> float:
    val = _require_finite(temp_c, "temp_c")
    if val < -273.15:
        raise ValueError(
            "Temperature in Celsius cannot be below absolute zero (-273.15 C)"
        )
    return round(val + 273.15, 6)


def kmh_to_ms(speed_kmh: float) -> float:
    val = _require_finite(speed_kmh, "speed_kmh")
    if val < 0.0:
        raise ValueError("Wind speed cannot be negative")
    return round(val / 3.6, 6)


def ms_to_kmh(speed_ms: float) -> float:
    val = _require_finite(speed_ms, "speed_ms")
    if val < 0.0:
        raise ValueError("Wind speed cannot be negative")
    return round(val * 3.6, 6)


def mm_per_s_to_mm_per_h(rate_mm_s: float) -> float:
    val = _require_finite(rate_mm_s, "rate_mm_s")
    if val < 0.0:
        raise ValueError("Precipitation rate cannot be negative")
    return round(val * 3600.0, 6)


def mm_per_h_to_mm_per_s(rate_mm_h: float) -> float:
    val = _require_finite(rate_mm_h, "rate_mm_h")
    if val < 0.0:
        raise ValueError("Precipitation rate cannot be negative")
    return round(val / 3600.0, 9)


def meters_to_millimeters(depth_m: float) -> float:
    val = _require_finite(depth_m, "depth_m")
    if val < 0.0:
        raise ValueError("Liquid precipitation depth cannot be negative")
    return round(val * 1000.0, 6)


def deaccumulate_era5_land_hourly(
    timestamps_utc: Sequence[datetime],
    cumulative_values_m: Sequence[float | None],
    *,
    expected_interval_hours: int = 1,
    negative_artefact_tolerance_m: float = 1e-7,
) -> list[Era5LandHourlyStep]:
    """Timestamp-aware ERA5-Land daily-reset deaccumulation (meters -> mm).

    Official ECMWF ERA5-Land accumulation semantics (distinct from ERA5 single-levels):
    - 01:00 UTC is the first step of a new daily accumulation window [00:00, 01:00).
    - 00:00 UTC holds the full cumulative total of the preceding UTC day [00:00, 24:00).
    - All other hours (including 00:00 UTC) require subtracting the contiguous predecessor
      at `expected_interval_hours` earlier; if missing, emit `value_mm=None` with
      `MISSING_PREDECESSOR` rather than fabricating hourly precipitation.
    """
    if len(timestamps_utc) != len(cumulative_values_m):
        raise ValueError(
            "timestamps_utc and cumulative_values_m must have identical lengths"
        )
    if expected_interval_hours < 1:
        raise ValueError("expected_interval_hours must be >= 1")

    expected_seconds = float(expected_interval_hours * 3600)
    steps: list[Era5LandHourlyStep] = []
    prev_ts: datetime | None = None
    prev_val: float | None = None

    for ts_raw, raw_val in zip(timestamps_utc, cumulative_values_m, strict=True):
        if ts_raw.tzinfo is None or ts_raw.utcoffset() is None:
            raise ValueError("All timestamps must be timezone-aware UTC datetimes")
        ts = ts_raw.astimezone(UTC)

        if prev_ts is not None:
            if ts == prev_ts:
                raise ValueError(f"Duplicate timestamp detected: {ts.isoformat()}")
            if ts < prev_ts:
                raise ValueError(
                    f"Out-of-order timestamp detected: {ts.isoformat()} < {prev_ts.isoformat()}"
                )

        if raw_val is not None:
            val = _require_finite(raw_val, "cumulative_value_m")
            if val < -negative_artefact_tolerance_m:
                raise ValueError(
                    f"Negative cumulative precipitation ({val} m) at {ts.isoformat()}"
                )
        else:
            val = None

        interval_h = (
            round((ts - prev_ts).total_seconds() / 3600.0, 6)
            if prev_ts is not None
            else None
        )
        is_reset_step = (
            expected_interval_hours == 1
            and ts.hour == 1
            and ts.minute == 0
            and ts.second == 0
        ) or (
            expected_interval_hours > 1
            and ts.hour == expected_interval_hours
            and ts.minute == 0
            and ts.second == 0
        )

        if val is None:
            steps.append(
                Era5LandHourlyStep(
                    timestamp_utc=ts,
                    value_mm=None,
                    quality_status=Era5LandDeaccumulationStatus.MISSING_SOURCE_VALUE,
                    source_interval_hours=interval_h,
                    reason="Source cumulative value is null; no imputation performed",
                )
            )
            prev_ts = ts
            prev_val = None
            continue

        if is_reset_step:
            clamped = val < 0.0
            step_m = 0.0 if clamped else val
            steps.append(
                Era5LandHourlyStep(
                    timestamp_utc=ts,
                    value_mm=round(step_m * 1000.0, 6),
                    quality_status=(
                        Era5LandDeaccumulationStatus.VALID_SMALL_NEGATIVE_CLAMPED
                        if clamped
                        else Era5LandDeaccumulationStatus.VALID_DAILY_RESET_01UTC
                    ),
                    source_interval_hours=float(expected_interval_hours),
                    reason=(
                        "Small negative numerical artefact clamped to 0.0 mm at daily reset"
                        if clamped
                        else f"Daily 00:00 UTC reset step ({ts.hour:02d}:00 UTC)"
                    ),
                )
            )
            prev_ts = ts
            prev_val = step_m
            continue

        # Non-reset step requires contiguous predecessor at exact expected interval
        if prev_ts is None:
            steps.append(
                Era5LandHourlyStep(
                    timestamp_utc=ts,
                    value_mm=None,
                    quality_status=Era5LandDeaccumulationStatus.MISSING_PREDECESSOR,
                    source_interval_hours=None,
                    reason=(
                        f"Initial timestamp {ts.hour:02d}:00 UTC is not a daily reset step "
                        "and has no predecessor; hourly value cannot be inferred"
                    ),
                )
            )
            prev_ts = ts
            prev_val = max(0.0, val)
            continue

        actual_seconds = (ts - prev_ts).total_seconds()
        if abs(actual_seconds - expected_seconds) > 1e-6:
            steps.append(
                Era5LandHourlyStep(
                    timestamp_utc=ts,
                    value_mm=None,
                    quality_status=Era5LandDeaccumulationStatus.MISSING_PREDECESSOR,
                    source_interval_hours=interval_h,
                    reason=(
                        f"Non-contiguous predecessor gap ({interval_h} h != "
                        f"{expected_interval_hours} h); hourly accumulation unresolvable"
                    ),
                )
            )
            prev_ts = ts
            prev_val = max(0.0, val)
            continue

        if prev_val is None:
            steps.append(
                Era5LandHourlyStep(
                    timestamp_utc=ts,
                    value_mm=None,
                    quality_status=Era5LandDeaccumulationStatus.MISSING_PREDECESSOR,
                    source_interval_hours=interval_h,
                    reason="Predecessor cumulative value was null; difference cannot be computed",
                )
            )
            prev_ts = ts
            prev_val = max(0.0, val)
            continue

        delta_m = val - prev_val
        if delta_m < -negative_artefact_tolerance_m:
            raise ValueError(
                f"Non-monotonic ERA5-Land accumulation at {ts.isoformat()}: "
                f"delta={delta_m:.8f} m"
            )
        if delta_m < 0.0:
            steps.append(
                Era5LandHourlyStep(
                    timestamp_utc=ts,
                    value_mm=0.0,
                    quality_status=Era5LandDeaccumulationStatus.VALID_SMALL_NEGATIVE_CLAMPED,
                    source_interval_hours=interval_h,
                    reason="Small negative numerical delta within tolerance clamped to 0.0 mm",
                )
            )
        else:
            steps.append(
                Era5LandHourlyStep(
                    timestamp_utc=ts,
                    value_mm=round(delta_m * 1000.0, 6),
                    quality_status=Era5LandDeaccumulationStatus.VALID,
                    source_interval_hours=interval_h,
                    reason="Valid contiguous ERA5-Land deaccumulation difference",
                )
            )
        prev_ts = ts
        prev_val = max(0.0, val)

    return steps


# ---------------------------------------------------------------------------
# Strict NWP temporal & as-of contracts (MET-0R hardened)
# ---------------------------------------------------------------------------


class ForecastTemporalEnvelope(Contract):
    """Strict NWP temporal contract enforcing issue/valid/publication/cutoff invariants."""

    model_name: Text
    revision_version: Text
    data_origin: DataOrigin
    concept_type: MeteorologicalConceptType
    model_initialization_time: UtcTime
    forecast_issue_time: UtcTime | None = None
    publication_time: UtcTime | None = None
    valid_time: UtcTime
    lead_time_hours: Annotated[FiniteFloat, Field(ge=0.0)]
    retrieved_at: UtcTime
    research_cutoff_time: UtcTime | None = None
    availability_evidence: StrictAsOfEvidenceClass = StrictAsOfEvidenceClass.UNKNOWN
    as_of_eligible: bool = False
    is_synthetic: bool = False

    @model_validator(mode="after")
    def validate_temporal_integrity(self) -> Self:
        if self.is_synthetic != (self.data_origin == DataOrigin.SYNTHETIC):
            raise ValueError(
                "is_synthetic must strictly match data_origin == DataOrigin.SYNTHETIC"
            )
        if self.valid_time < self.model_initialization_time:
            raise ValueError("valid_time cannot precede model_initialization_time")
        expected_lead = (
            self.valid_time - self.model_initialization_time
        ).total_seconds() / 3600.0
        if abs(expected_lead - self.lead_time_hours) > 1e-3:
            raise ValueError(
                f"lead_time_hours ({self.lead_time_hours}) must match "
                f"valid_time - model_initialization_time ({expected_lead:.3f} h)"
            )
        if (
            self.forecast_issue_time is not None
            and self.forecast_issue_time < self.model_initialization_time
        ):
            raise ValueError(
                "forecast_issue_time cannot precede model_initialization_time"
            )
        if (
            self.publication_time is not None
            and self.forecast_issue_time is not None
            and self.publication_time < self.forecast_issue_time
        ):
            raise ValueError("publication_time cannot precede forecast_issue_time")
        if (
            self.publication_time is not None
            and self.publication_time < self.model_initialization_time
        ):
            raise ValueError(
                "publication_time cannot precede model_initialization_time"
            )

        if self.as_of_eligible:
            if self.data_origin != DataOrigin.FORECAST:
                raise ValueError(
                    "Only DataOrigin.FORECAST records can be strict as_of_eligible=True "
                    "(reanalysis/synthetic/observed cannot masquerade as historical forecasts)"
                )
            if self.concept_type not in {
                MeteorologicalConceptType.NUMERICAL_FORECAST,
                MeteorologicalConceptType.ENSEMBLE_FORECAST,
            }:
                raise ValueError(
                    "Strict as-of forecast requires NUMERICAL_FORECAST or ENSEMBLE_FORECAST"
                )
            if self.availability_evidence not in STRICT_AS_OF_ELIGIBLE_EVIDENCE:
                raise ValueError(
                    "Strict as_of_eligible=True requires VERIFIED_SOURCE_METADATA or "
                    "VERIFIED_ARCHIVE_METADATA availability evidence"
                )
            if self.publication_time is None:
                raise ValueError(
                    "Strict as_of_eligible=True requires a verified publication_time "
                    "(retrieved_at cannot substitute for publication_time)"
                )
        return self

    def is_available_at_cutoff(self, cutoff_utc: datetime | None = None) -> bool:
        """Separate strict as-of eligibility from availability at a specific research cutoff."""
        cutoff = cutoff_utc or self.research_cutoff_time
        if cutoff is None:
            return False
        if cutoff.tzinfo is None or cutoff.utcoffset() is None:
            raise ValueError("cutoff_utc must be timezone-aware")
        if not self.as_of_eligible or self.publication_time is None:
            return False
        return self.publication_time <= cutoff.astimezone(UTC)


_QUANTILE_KEY_RE = re.compile(r"^[pq](\d{1,2}(?:\.\d+)?)$")


class EnsembleMemberContract(Contract):
    member_id: Text
    member_type: EnsembleMemberType
    value: FiniteFloat


class EnsembleSummaryContract(Contract):
    """Hardened ensemble contract enforcing member accounting, quantiles, and calibration provenance."""

    model_name: Text
    variable_name: Text
    unit: Text
    forecast_lead_hours: Annotated[FiniteFloat, Field(ge=0.0)]
    expected_member_count: Annotated[StrictInt, Field(ge=2)]
    available_member_count: Annotated[StrictInt, Field(ge=1)]
    control_member_id: Text
    expected_perturbed_member_count: Annotated[StrictInt, Field(ge=1)]
    available_member_ids: tuple[Text, ...] = ()
    ensemble_mean: FiniteFloat
    ensemble_spread: Annotated[FiniteFloat, Field(ge=0.0)]
    quantiles: dict[str, FiniteFloat]
    threshold_value: FiniteFloat
    threshold_exceedance_fraction: Fraction
    calibration_status: CalibrationStatus = CalibrationStatus.UNCALIBRATED
    calibrated_probability: Fraction | None = None
    calibration_artifact_id: Text | None = None
    calibration_version: Text | None = None
    calibration_validation_evidence: Text | None = None
    availability_evidence: StrictAsOfEvidenceClass = StrictAsOfEvidenceClass.UNKNOWN

    @property
    def completeness_fraction(self) -> float:
        return round(self.available_member_count / self.expected_member_count, 6)

    @model_validator(mode="after")
    def validate_ensemble_invariants(self) -> Self:
        if self.expected_member_count != 1 + self.expected_perturbed_member_count:
            raise ValueError(
                "Single-control ensemble requires expected_member_count == "
                "1 + expected_perturbed_member_count"
            )
        if self.available_member_count > self.expected_member_count:
            raise ValueError(
                "available_member_count cannot exceed expected_member_count"
            )
        if self.available_member_ids:
            if len(set(self.available_member_ids)) != len(self.available_member_ids):
                raise ValueError("available_member_ids must be unique")
            if len(self.available_member_ids) != self.available_member_count:
                raise ValueError(
                    "len(available_member_ids) must equal available_member_count when provided"
                )

        # Quantile key format and monotonic ordering validation
        parsed_q: list[tuple[float, str, float]] = []
        for key, qval in self.quantiles.items():
            m = _QUANTILE_KEY_RE.match(key)
            if not m:
                raise ValueError(
                    f"Invalid quantile key '{key}'; expected format like p10/p50/p90"
                )
            level = float(m.group(1))
            if not (0.0 < level < 100.0):
                raise ValueError(f"Quantile level out of range (0, 100): {key}")
            parsed_q.append((level, key, qval))
        parsed_q.sort(key=lambda item: item[0])
        for i in range(1, len(parsed_q)):
            if parsed_q[i][2] < parsed_q[i - 1][2]:
                raise ValueError(
                    f"Non-monotonic quantiles: {parsed_q[i - 1][1]}={parsed_q[i - 1][2]} > "
                    f"{parsed_q[i][1]}={parsed_q[i][2]}"
                )

        # Threshold exceedance fraction must be consistent with k / available_member_count
        implied_k = self.threshold_exceedance_fraction * self.available_member_count
        if (
            abs(implied_k - round(implied_k))
            > 1e-3 * self.available_member_count + 1e-3
        ):
            raise ValueError(
                f"threshold_exceedance_fraction ({self.threshold_exceedance_fraction}) is "
                f"inconsistent with available_member_count ({self.available_member_count})"
            )

        # Calibration provenance guard
        if self.calibration_status != CalibrationStatus.CALIBRATED:
            if self.calibrated_probability is not None:
                raise ValueError(
                    "calibrated_probability cannot be populated unless calibration_status == CALIBRATED"
                )
        else:
            if self.calibrated_probability is None:
                raise ValueError(
                    "calibrated_probability is required when calibration_status == CALIBRATED"
                )
            if (
                not self.calibration_artifact_id
                or not self.calibration_version
                or not self.calibration_validation_evidence
            ):
                raise ValueError(
                    "CALIBRATED status requires calibration_artifact_id, calibration_version, "
                    "and calibration_validation_evidence"
                )
        return self


# ---------------------------------------------------------------------------
# Historical severe weather event & source record contracts (MET-0R hardened)
# ---------------------------------------------------------------------------


class EventSourceRecordContract(Contract):
    """Single source-level report; distinct from canonical physical event."""

    source_record_id: Text
    source_dataset_id: Text
    source_revision: Text
    hazard_type: MeteorologicalHazardType
    concept_type: Literal[
        MeteorologicalConceptType.EXTREME_WEATHER_EVENT,
        MeteorologicalConceptType.REPORTED_DISASTER_IMPACT,
        MeteorologicalConceptType.STATION_OBSERVATION,
    ]
    data_origin: DataOrigin
    is_synthetic: bool = False
    is_aggregate_summary: bool = False
    occurrence_date_precision: EventDatePrecision
    is_exact_timestamp: bool = False
    occurrence_date_text: Text | None = None
    occurrence_start_utc: UtcTime | None = None
    occurrence_end_utc: UtcTime | None = None
    report_date: date | None = None
    publication_date: date | None = None
    latitude: Annotated[FiniteFloat, Field(ge=-90.0, le=90.0)] | None = None
    longitude: Annotated[FiniteFloat, Field(ge=-180.0, le=180.0)] | None = None
    province_name: Text | None = None
    verification_evidence: Text
    quality_level: Text = "UNVERIFIED"

    @model_validator(mode="after")
    def validate_source_record(self) -> Self:
        if self.is_synthetic != (self.data_origin == DataOrigin.SYNTHETIC):
            raise ValueError("is_synthetic must match data_origin == SYNTHETIC")
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError(
                "latitude and longitude must both be present or both be None"
            )
        if (
            self.occurrence_start_utc is not None
            and self.occurrence_end_utc is not None
            and self.occurrence_end_utc < self.occurrence_start_utc
        ):
            raise ValueError("occurrence_end_utc cannot precede occurrence_start_utc")

        if self.occurrence_date_precision == EventDatePrecision.UNKNOWN:
            if (
                self.occurrence_start_utc is not None
                or self.occurrence_end_utc is not None
                or self.occurrence_date_text is not None
                or self.is_exact_timestamp
            ):
                raise ValueError(
                    "Records with EventDatePrecision.UNKNOWN must not carry fabricated timestamps or dates"
                )
        elif self.occurrence_date_precision == EventDatePrecision.EXACT_UTC:
            if self.occurrence_start_utc is None:
                raise ValueError("EXACT_UTC precision requires occurrence_start_utc")
        elif self.occurrence_date_precision == EventDatePrecision.DAY:
            if self.occurrence_start_utc is None and self.occurrence_date_text is None:
                raise ValueError(
                    "DAY precision requires occurrence_date_text or occurrence_start_utc"
                )
            if self.is_exact_timestamp:
                raise ValueError("DAY precision cannot set is_exact_timestamp=True")
        elif self.occurrence_date_precision in {
            EventDatePrecision.MONTH,
            EventDatePrecision.YEAR,
        }:
            if self.is_exact_timestamp:
                raise ValueError(
                    "MONTH/YEAR precision cannot masquerade as an exact timestamp"
                )
            if self.occurrence_date_text is None and (
                self.occurrence_start_utc is None or self.occurrence_end_utc is None
            ):
                raise ValueError(
                    "MONTH/YEAR precision requires occurrence_date_text or an explicit bounding window"
                )

        if self.is_aggregate_summary and (
            self.latitude is not None or self.longitude is not None
        ):
            raise ValueError(
                "Aggregate institutional summary totals must not carry fabricated point coordinates"
            )
        return self


class CanonicalExtremeEventContract(Contract):
    """Canonical physical extreme weather event reconciled from 1+ non-aggregate source records."""

    canonical_event_id: Text
    hazard_type: MeteorologicalHazardType
    source_record_ids: tuple[Text, ...]
    duplicate_record_ids: tuple[Text, ...] = ()
    source_is_aggregate_summary: Literal[False] = False
    occurrence_date_precision: EventDatePrecision
    occurrence_date_text: Text | None = None
    occurrence_window_start_utc: UtcTime | None = None
    occurrence_window_end_utc: UtcTime | None = None
    provinces_affected: tuple[Text, ...] = ()
    observation_coverage: Text = "UNKNOWN"
    reporting_bias_note: str
    verification_status: Text = "UNVERIFIED"
    reconciliation_evidence: Text | None = None
    independent_event_count: Annotated[StrictInt, Field(ge=1)] | None = None
    is_official_warning: Literal[False] = False

    @model_validator(mode="after")
    def validate_canonical_event(self) -> Self:
        if not self.source_record_ids:
            raise ValueError(
                "CanonicalExtremeEventContract requires at least one source_record_id"
            )
        if len(set(self.source_record_ids)) != len(self.source_record_ids):
            raise ValueError("source_record_ids must be unique")
        if len(set(self.duplicate_record_ids)) != len(self.duplicate_record_ids):
            raise ValueError("duplicate_record_ids must be unique")
        overlap = set(self.source_record_ids) & set(self.duplicate_record_ids)
        if overlap:
            raise ValueError(
                f"Records cannot be simultaneously primary and duplicate: {sorted(overlap)}"
            )
        if (
            self.occurrence_window_start_utc is not None
            and self.occurrence_window_end_utc is not None
            and self.occurrence_window_end_utc < self.occurrence_window_start_utc
        ):
            raise ValueError(
                "occurrence_window_end_utc cannot precede occurrence_window_start_utc"
            )
        if self.occurrence_date_precision == EventDatePrecision.UNKNOWN and (
            self.occurrence_window_start_utc is not None
            or self.occurrence_window_end_utc is not None
            or self.occurrence_date_text is not None
        ):
            raise ValueError(
                "UNKNOWN precision canonical events must not carry fabricated dates"
            )
        if (
            self.independent_event_count is not None
            and not self.reconciliation_evidence
        ):
            raise ValueError(
                "independent_event_count must remain None unless explicit reconciliation_evidence is provided"
            )
        return self


class ResearchAdvisoryContract(Contract):
    """Strict separation of non-operational research advisories from official warnings."""

    advisory_id: Text
    evidence_classification: EvidenceClassification = (
        EvidenceClassification.RESEARCH_ADVISORY
    )
    concept_type: MeteorologicalConceptType = (
        MeteorologicalConceptType.RESEARCH_ADVISORY
    )
    is_official_warning: Literal[False] = False
    issuing_authority: Literal["AFET360_RESEARCH_NON_OPERATIONAL"] = (
        "AFET360_RESEARCH_NON_OPERATIONAL"
    )
    hazard_type: MeteorologicalHazardType
    disclaimer: str = "Experimental academic research output only. NOT an official MGM MeteoUYARI or AFAD warning."

    @model_validator(mode="after")
    def forbid_official_warning_masquerade(self) -> Self:
        if self.evidence_classification == EvidenceClassification.OFFICIAL_ALERT:
            raise ValueError(
                "ResearchAdvisoryContract cannot use EvidenceClassification.OFFICIAL_ALERT"
            )
        if self.concept_type == MeteorologicalConceptType.OFFICIAL_WARNING:
            raise ValueError(
                "ResearchAdvisoryContract cannot use MeteorologicalConceptType.OFFICIAL_WARNING"
            )
        return self


# ---------------------------------------------------------------------------
# Climatology & national geography overview contracts
# ---------------------------------------------------------------------------


class ClimatologyIndexDefinition(Contract):
    index_code: Text
    name_tr: Text
    name_en: Text
    standard_reference: Text
    hazard_family: Text
    mathematical_definition: str
    percentile_baseline_method: str
    calendar_rule: str
    missingness_tolerance: str
    fixed_vs_percentile: Literal[
        "FIXED_THRESHOLD", "LOCAL_PERCENTILE", "BLOCK_EXTREME", "DURATION_COUNT"
    ]
    unit: Text
    baseline_frozen: bool = False


class GridCandidateComparison(Contract):
    candidate_id: Text
    name: Text
    nominal_resolution: Text
    estimated_turkey_cells: StrictInt | None
    native_physical_support: bool
    resampling_creates_new_measurement: Literal[False] = False
    primary_use_case: str
    scientific_limitations: str


class NationalGeographyOverview(Contract):
    country_iso3: Literal["TUR"] = "TUR"
    province_count: Literal[81] = 81
    mugla_pilot_dependency: Literal[False] = False
    climate_regions_preserved: tuple[str, ...]
    orographic_and_coastal_considerations: str
    validated_model_scope: Literal["NONE_MODEL_NOT_TRAINED"] = "NONE_MODEL_NOT_TRAINED"
    geographic_scope_equals_validated_model_scope: Literal[False] = False
    grid_candidates: tuple[GridCandidateComparison, ...]
