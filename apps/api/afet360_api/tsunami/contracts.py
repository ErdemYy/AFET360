"""TSUNAMI-0R: Hardened Scientific Contracts for Turkiye National Tsunami Research.

Enforces:
- Evidence-backed vertical datum transformation proof (12 mandatory fields); boolean
  explicit_datum_transformation_applied=True alone is strictly rejected with
  VERTICAL_DATUM_RECONCILIATION_REQUIRED.
- Same generic datum name with different local reference surfaces/realizations or epochs
  is NOT automatically compatible.
- Unknown/unverified vertical datums produce UNKNOWN/UNVERIFIED status; no default MSL.
- Strict separation of unsigned water depth, signed bathymetric elevation, and
  datum-relative water level (preserving negative sea-level anomalies and drawdowns).
- Canonical versionable historical tsunami event contract with:
  * Unique non-empty source_record_ids.
  * Exact temporal precision requiring event_time_utc & consistency with date parts.
  * YEAR_ONLY / MONTH_ONLY preserving real year/month without fabricating day/hour UTC.
  * Explicit calendar_system and year_numbering_system for ancient records.
  * Earthquake magnitude & magnitude_type paired integrity.
  * Structured verification_evidence mandatory for VERIFIED_* statuses (station ID or
    boolean has_non_earthquake_wave_evidence=True alone is strictly rejected).
  * Separate event source_location and coastal_observation_location support.
  * Same-observation-context wave metric consistency validation.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timezone
import math
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TSUNAMI_CONTRACT_VERSION: str = "ts0r.contracts.v2"
VERTICAL_DATUM_RECONCILIATION_REQUIRED: str = "VERTICAL_DATUM_RECONCILIATION_REQUIRED"

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

VerticalDatumType = Literal[
    "MEAN_SEA_LEVEL_MSL",
    "EGM2008_ORTHOMETRIC",
    "WGS84_ELLIPSOIDAL",
    "CHART_DATUM_LAT",
    "LOCAL_TIDE_GAUGE_ZERO",
    "TURKISH_NATIONAL_VERTICAL_DATUM_TUDKA99",
    "RELATIVE_LOCAL_GROUND",
    "RELATIVE_STILL_WATER_LEVEL",
    "NOT_APPLICABLE_NON_VERTICAL",
    "UNKNOWN",
    "UNVERIFIED",
]

UNKNOWN_OR_UNVERIFIED_DATUMS: frozenset[str] = frozenset({"UNKNOWN", "UNVERIFIED"})

LOCAL_REFERENCE_SURFACE_DATUMS: frozenset[str] = frozenset(
    {"LOCAL_TIDE_GAUGE_ZERO", "RELATIVE_LOCAL_GROUND"}
)

VERTICAL_DATUM_FAMILIES: dict[str, str] = {
    "MEAN_SEA_LEVEL_MSL": "SEA_LEVEL_SURFACE",
    "CHART_DATUM_LAT": "BATHYMETRIC_CHART",
    "LOCAL_TIDE_GAUGE_ZERO": "STATION_TIDE_GAUGE",
    "EGM2008_ORTHOMETRIC": "ORTHOMETRIC_GEOID",
    "TURKISH_NATIONAL_VERTICAL_DATUM_TUDKA99": "ORTHOMETRIC_NATIONAL",
    "WGS84_ELLIPSOIDAL": "ELLIPSOIDAL_GEOMETRIC",
    "RELATIVE_LOCAL_GROUND": "LOCAL_GROUND_THICKNESS",
    "RELATIVE_STILL_WATER_LEVEL": "DYNAMIC_WATER_SURFACE",
    "NOT_APPLICABLE_NON_VERTICAL": "NON_VERTICAL",
    "UNKNOWN": "UNKNOWN_UNRECONCILED",
    "UNVERIFIED": "UNVERIFIED_UNRECONCILED",
}

VerticalQuantitySignType = Literal[
    "UNSIGNED_WATER_DEPTH",
    "SIGNED_BATHYMETRIC_ELEVATION",
    "DATUM_RELATIVE_WATER_LEVEL",
]

TemporalPrecision = Literal[
    "EXACT_SECOND",
    "EXACT_MINUTE",
    "EXACT_HOUR",
    "EXACT_DAY",
    "MONTH_ONLY",
    "YEAR_ONLY",
    "DECADE_OR_CENTURY",
    "UNKNOWN",
]

EXACT_TEMPORAL_PRECISIONS: frozenset[str] = frozenset(
    {"EXACT_SECOND", "EXACT_MINUTE", "EXACT_HOUR", "EXACT_DAY"}
)

COARSE_OR_UNKNOWN_TEMPORAL_PRECISIONS: frozenset[str] = frozenset(
    {"MONTH_ONLY", "YEAR_ONLY", "DECADE_OR_CENTURY", "UNKNOWN"}
)

CalendarSystemType = Literal[
    "GREGORIAN",
    "PROLEPTIC_GREGORIAN",
    "JULIAN",
    "HISTORICAL_UNCERTAIN",
]

YearNumberingSystemType = Literal[
    "ASTRONOMICAL_YEAR_WITH_ZERO",
    "HISTORICAL_BCE_CE_NO_ZERO",
]

SpatialPrecision = Literal[
    "EXACT_STATION",
    "COASTAL_SEGMENT_SUB_1KM",
    "SETTLEMENT_1_TO_10KM",
    "BASIN_OR_PROVINCE_COARSE",
    "UNKNOWN",
]

TsunamiSourceMechanism = Literal[
    "SUBMARINE_EARTHQUAKE",
    "SUBMARINE_LANDSLIDE",
    "EARTHQUAKE_TRIGGERED_LANDSLIDE",
    "VOLCANIC",
    "METEOTSUNAMI",
    "UNKNOWN",
]

TsunamiVerificationStatus = Literal[
    "VERIFIED_INSTRUMENTAL_TIDE_GAUGE",
    "VERIFIED_FIELD_RUNUP_SURVEY",
    "VERIFIED_HISTORICAL_CATALOG_DEFINITE",
    "PROBABLE_HISTORICAL",
    "QUESTIONABLE_OR_DOUBTFUL",
    "ERRONEOUS_OR_DISPROVEN",
    "UNVERIFIED_REPORT",
]

VERIFIED_TSUNAMI_STATUSES: frozenset[str] = frozenset(
    {
        "VERIFIED_INSTRUMENTAL_TIDE_GAUGE",
        "VERIFIED_FIELD_RUNUP_SURVEY",
        "VERIFIED_HISTORICAL_CATALOG_DEFINITE",
    }
)

TsunamiEvidenceType = Literal[
    "TIDE_GAUGE_WAVEFORM",
    "FIELD_RUNUP_SURVEY",
    "INUNDATION_SURVEY",
    "HISTORICAL_DOCUMENTARY_ACCOUNT",
    "SEDIMENTARY_DEPOSIT_EVIDENCE",
    "EYEWITNESS_COASTAL_OBSERVATION",
]

ALLOWED_MAGNITUDE_TYPES: frozenset[str] = frozenset(
    {
        "Mw",
        "Ms",
        "Mb",
        "mb",
        "ML",
        "Md",
        "Mwp",
        "M_HISTORICAL_ESTIMATE",
        "M_UNKNOWN",
    }
)

SeaBasinCode = Literal[
    "MARMARA_SEA",
    "ISTANBUL_STRAIT_BOSPHORUS",
    "CANAKKALE_STRAIT_DARDANELLES",
    "AEGEAN_SEA",
    "EASTERN_MEDITERRANEAN",
    "BLACK_SEA",
    "TRANSBOUNDARY_HELLENIC_ARC",
    "TRANSBOUNDARY_CYPRUS_ARC",
    "TRANSBOUNDARY_BLACK_SEA",
    "UNKNOWN",
]

ALLOWED_CANONICAL_UNITS: frozenset[str] = frozenset(
    {
        "Mw",
        "N m",
        "km",
        "deg",
        "m",
        "s",
        "m s-1",
        "s m-1/3",
        "count",
    }
)


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class VerticalDatumTransformationEvidence(_StrictModel):
    """Mandatory 12-field cryptographic & geodetic proof for vertical datum transformation."""

    source_vertical_datum: VerticalDatumType
    target_vertical_datum: VerticalDatumType
    datum_realization: str = Field(min_length=2)
    reference_epoch: str = Field(min_length=2)
    geographical_applicability: str = Field(min_length=3)
    transformation_method: str = Field(min_length=3)
    transformation_authority: str = Field(min_length=2)
    transformation_grid_or_model_version: str = Field(min_length=2)
    transformation_artifact_sha256: str = Field(min_length=64, max_length=64)
    estimated_transformation_uncertainty_m: float
    verification_status: Literal["VERIFIED", "UNVERIFIED", "PROVISIONAL", "REJECTED"]
    provenance: str = Field(min_length=3)

    @field_validator("transformation_artifact_sha256")
    @classmethod
    def _check_sha256(cls, value: str) -> str:
        lower = value.strip().lower()
        if not _SHA256_RE.match(lower):
            raise ValueError(
                "transformation_artifact_sha256 must be a valid 64-character lowercase hex SHA-256 digest"
            )
        return lower

    @model_validator(mode="after")
    def _check_evidence_fields(self) -> VerticalDatumTransformationEvidence:
        unc = validate_finite_float(
            self.estimated_transformation_uncertainty_m,
            "estimated_transformation_uncertainty_m",
        )
        if unc is None or unc < 0.0:
            raise ValueError(
                "estimated_transformation_uncertainty_m must be finite and >= 0.0"
            )
        if (
            self.source_vertical_datum in UNKNOWN_OR_UNVERIFIED_DATUMS
            or self.target_vertical_datum in UNKNOWN_OR_UNVERIFIED_DATUMS
        ):
            raise ValueError(
                f"{VERTICAL_DATUM_RECONCILIATION_REQUIRED}: transformation evidence cannot use UNKNOWN/UNVERIFIED datum"
            )
        if (
            self.source_vertical_datum == "NOT_APPLICABLE_NON_VERTICAL"
            or self.target_vertical_datum == "NOT_APPLICABLE_NON_VERTICAL"
        ):
            raise ValueError(
                "transformation evidence cannot reference NOT_APPLICABLE_NON_VERTICAL"
            )
        return self


def validate_finite_float(value: float | None, field_name: str) -> float | None:
    """Reject NaN and Inf; preserve explicit None for missing observations."""
    if value is None:
        return None
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{field_name} must be numeric or None")
    if not math.isfinite(float(value)):
        raise ValueError(f"Non-finite value rejected for {field_name}: {value!r}")
    return float(value)


def validate_sequence_finite(
    values: Sequence[float | None], field_name: str
) -> list[float | None]:
    """Validate every non-None element in a sequence is strictly finite."""
    return [
        validate_finite_float(v, f"{field_name}[{idx}]") for idx, v in enumerate(values)
    ]


def validate_wgs84_coordinates(
    latitude_deg: float | None, longitude_deg: float | None
) -> None:
    """Reject NaN/Inf, out-of-range coordinates, or half-populated lat/lon pairs."""
    lat = validate_finite_float(latitude_deg, "latitude_deg")
    lon = validate_finite_float(longitude_deg, "longitude_deg")
    if (lat is None) != (lon is None):
        raise ValueError(
            "latitude_deg and longitude_deg must both be provided or both NULL"
        )
    if lat is not None and not (-90.0 <= lat <= 90.0):
        raise ValueError(f"latitude_deg out of WGS84 bounds [-90, 90]: {lat}")
    if lon is not None and not (-180.0 <= lon <= 180.0):
        raise ValueError(f"longitude_deg out of WGS84 bounds [-180, 180]: {lon}")


def validate_canonical_unit(unit: str) -> str:
    """Reject unknown or non-canonical physical units."""
    if unit not in ALLOWED_CANONICAL_UNITS:
        raise ValueError(
            f"Unsupported physical unit {unit!r}; allowed: {sorted(ALLOWED_CANONICAL_UNITS)}"
        )
    return unit


def resolve_vertical_datum_status(
    datum: VerticalDatumType | None,
) -> Literal["UNKNOWN", "UNVERIFIED", "DECLARED_VERTICAL_DATUM", "NON_VERTICAL"]:
    """Explicitly classify missing/unknown/unverified vertical datums without defaulting to MSL."""
    if datum is None or datum == "UNKNOWN":
        return "UNKNOWN"
    if datum == "UNVERIFIED":
        return "UNVERIFIED"
    if datum == "NOT_APPLICABLE_NON_VERTICAL":
        return "NON_VERTICAL"
    return "DECLARED_VERTICAL_DATUM"


def validate_vertical_quantity_sign_convention(
    quantity_type: VerticalQuantitySignType,
    value_m: float | None,
    vertical_datum: VerticalDatumType,
) -> float | None:
    """Preserve strict distinction among unsigned water depth, signed bathymetric elevation,
    and datum-relative water level (which may be negative for drawdown/trough anomalies).
    """
    val = validate_finite_float(value_m, quantity_type)
    if vertical_datum in UNKNOWN_OR_UNVERIFIED_DATUMS:
        raise ValueError(
            f"{VERTICAL_DATUM_RECONCILIATION_REQUIRED}: vertical_datum is {vertical_datum} for {quantity_type}"
        )
    if vertical_datum == "NOT_APPLICABLE_NON_VERTICAL":
        raise ValueError(
            f"Vertical quantity {quantity_type} cannot use NOT_APPLICABLE_NON_VERTICAL"
        )
    if val is None:
        return None
    if quantity_type == "UNSIGNED_WATER_DEPTH" and val < 0.0:
        raise ValueError(
            f"UNSIGNED_WATER_DEPTH must be >= 0.0 (positive downward), got {val}"
        )
    if quantity_type == "SIGNED_BATHYMETRIC_ELEVATION" and val > 0.0:
        raise ValueError(
            f"SIGNED_BATHYMETRIC_ELEVATION underwater must be <= 0.0 (negative below datum), got {val}"
        )
    # DATUM_RELATIVE_WATER_LEVEL allows negative (drawdown / negative anomaly) and positive values.
    return val


def validate_vertical_datum_compatibility(
    datum_a: VerticalDatumType,
    datum_b: VerticalDatumType,
    *,
    realization_a: str | None = None,
    realization_b: str | None = None,
    epoch_a: str | None = None,
    epoch_b: str | None = None,
    explicit_datum_transformation_applied: bool = False,
    transformation_evidence: VerticalDatumTransformationEvidence | None = None,
) -> tuple[bool, str]:
    """Prevent silent mixing of vertical datums and local reference surfaces.

    Rules (TSUNAMI-0R):
    - UNKNOWN / UNVERIFIED datums NEVER pass compatibility -> VERTICAL_DATUM_RECONCILIATION_REQUIRED.
    - Boolean explicit_datum_transformation_applied=True ALONE is NOT proof; verified
      12-field VerticalDatumTransformationEvidence is mandatory.
    - Same generic datum name with different local realizations or epochs (or local
      station datums without identical realization) is NOT automatically compatible.
    - MSL, LAT, EGM2008, WGS84, TUDKA-99, and local tide gauge zeros are never equated.
    """
    if (
        datum_a == "NOT_APPLICABLE_NON_VERTICAL"
        or datum_b == "NOT_APPLICABLE_NON_VERTICAL"
    ):
        raise ValueError("Cannot compare vertical datums for non-vertical quantities")

    if (
        datum_a in UNKNOWN_OR_UNVERIFIED_DATUMS
        or datum_b in UNKNOWN_OR_UNVERIFIED_DATUMS
    ):
        raise ValueError(
            f"{VERTICAL_DATUM_RECONCILIATION_REQUIRED}: cannot verify vertical datum compatibility "
            f"when datum is UNKNOWN or UNVERIFIED ({datum_a} vs {datum_b})."
        )

    norm_real_a = realization_a.strip() if realization_a else None
    norm_real_b = realization_b.strip() if realization_b else None
    norm_epoch_a = epoch_a.strip() if epoch_a else None
    norm_epoch_b = epoch_b.strip() if epoch_b else None

    same_generic = datum_a == datum_b
    local_surface_requires_realization = (
        same_generic
        and datum_a in LOCAL_REFERENCE_SURFACE_DATUMS
        and (norm_real_a is None or norm_real_b is None or norm_real_a != norm_real_b)
    )
    realization_mismatch = (
        norm_real_a is not None or norm_real_b is not None
    ) and norm_real_a != norm_real_b
    epoch_mismatch = (
        norm_epoch_a is not None or norm_epoch_b is not None
    ) and norm_epoch_a != norm_epoch_b

    if (
        same_generic
        and not local_surface_requires_realization
        and not realization_mismatch
        and not epoch_mismatch
    ):
        if norm_real_a is not None:
            return (
                True,
                f"COMPATIBLE_IDENTICAL_DATUM_AND_REALIZATION:{datum_a}:{norm_real_a}",
            )
        return True, f"COMPATIBLE_IDENTICAL_DATUM:{datum_a}"

    if transformation_evidence is None:
        if explicit_datum_transformation_applied:
            raise ValueError(
                f"{VERTICAL_DATUM_RECONCILIATION_REQUIRED}: boolean explicit_datum_transformation_applied=True "
                "alone is NOT valid transformation proof; provide verified 12-field VerticalDatumTransformationEvidence."
            )
        raise ValueError(
            f"{VERTICAL_DATUM_RECONCILIATION_REQUIRED}: silent vertical datum or local reference surface mixing prohibited "
            f"({datum_a}[realization={norm_real_a}, epoch={norm_epoch_a}] vs "
            f"{datum_b}[realization={norm_real_b}, epoch={norm_epoch_b}])."
        )

    if transformation_evidence.verification_status != "VERIFIED":
        raise ValueError(
            f"{VERTICAL_DATUM_RECONCILIATION_REQUIRED}: transformation evidence verification_status is "
            f"{transformation_evidence.verification_status!r}, must be 'VERIFIED'."
        )

    if (
        transformation_evidence.source_vertical_datum != datum_a
        or transformation_evidence.target_vertical_datum != datum_b
    ):
        raise ValueError(
            f"{VERTICAL_DATUM_RECONCILIATION_REQUIRED}: transformation evidence pair "
            f"({transformation_evidence.source_vertical_datum} -> {transformation_evidence.target_vertical_datum}) "
            f"does not match requested pair ({datum_a} -> {datum_b})."
        )

    return (
        True,
        f"COMPATIBLE_VERIFIED_TRANSFORM:{datum_a}_TO_{datum_b}:"
        f"{transformation_evidence.transformation_artifact_sha256[:12]}",
    )


def validate_wave_metric_physical_consistency(
    *,
    wave_amplitude_m: float | None = None,
    wave_height_m: float | None = None,
    runup_elevation_m: float | None = None,
    maximum_water_elevation_m: float | None = None,
    inundation_depth_m: float | None = None,
    sea_level_anomaly_m: float | None = None,
    drawdown_m: float | None = None,
    same_observation_context: bool = True,
) -> None:
    """Enforce physical sanity checks on wave metrics ONLY within comparable observation context.

    Preserves negative sea-level anomalies and real wave drawdowns (never auto-deleted).
    """
    amp = validate_finite_float(wave_amplitude_m, "wave_amplitude_m")
    height = validate_finite_float(wave_height_m, "wave_height_m")
    runup = validate_finite_float(runup_elevation_m, "runup_elevation_m")
    max_wse = validate_finite_float(
        maximum_water_elevation_m, "maximum_water_elevation_m"
    )
    depth = validate_finite_float(inundation_depth_m, "inundation_depth_m")
    _ = validate_finite_float(sea_level_anomaly_m, "sea_level_anomaly_m")
    _ = validate_finite_float(drawdown_m, "drawdown_m")

    # Non-negative scalar magnitudes (sea_level_anomaly_m, drawdown_m, and max_wse may be negative)
    for name, val in (
        ("wave_amplitude_m", amp),
        ("wave_height_m", height),
        ("runup_elevation_m", runup),
        ("inundation_depth_m", depth),
    ):
        if val is not None and val < 0.0:
            raise ValueError(f"{name} must be non-negative (>= 0.0), got {val}")

    # Cross-metric relationships are ONLY enforced when metrics come from the same observation context
    if same_observation_context:
        if amp is not None and height is not None and height < amp:
            raise ValueError(
                f"Physically incompatible metrics in same observation context: "
                f"wave_height_m ({height}) < wave_amplitude_m ({amp})"
            )
        if max_wse is not None and runup is not None and max_wse >= 0.0 and runup < 0.0:
            raise ValueError("Invalid negative runup_elevation_m")


class TsunamiEventLocation(_StrictModel):
    latitude_deg: float | None = None
    longitude_deg: float | None = None
    sea_basin: SeaBasinCode = "UNKNOWN"
    coastal_province_code: str | None = None
    location_name: str | None = None
    coordinate_reference_system: Literal["EPSG:4326"] = "EPSG:4326"

    @model_validator(mode="after")
    def _check_coords(self) -> TsunamiEventLocation:
        validate_wgs84_coordinates(self.latitude_deg, self.longitude_deg)
        return self


class TsunamiVerificationEvidence(_StrictModel):
    """Mandatory structured verification proof for any VERIFIED_* historical tsunami event."""

    source_record_id: str = Field(min_length=1, max_length=128)
    evidence_type: TsunamiEvidenceType
    observation_or_document_reference: str = Field(min_length=3)
    verification_provenance: str = Field(min_length=3)

    @field_validator("source_record_id")
    @classmethod
    def _strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("verification_evidence.source_record_id must be non-empty")
        return cleaned


class TsunamiUncertaintyMetadata(_StrictModel):
    temporal_uncertainty_note: str
    spatial_uncertainty_km: float | None = None
    wave_measurement_uncertainty_m: float | None = None
    vertical_datum: VerticalDatumType = "UNKNOWN"
    vertical_datum_realization: str | None = None
    reliability_note: str

    @property
    def vertical_datum_status(
        self,
    ) -> Literal["UNKNOWN", "UNVERIFIED", "DECLARED_VERTICAL_DATUM", "NON_VERTICAL"]:
        return resolve_vertical_datum_status(self.vertical_datum)

    @model_validator(mode="after")
    def _check_finite(self) -> TsunamiUncertaintyMetadata:
        sp = validate_finite_float(
            self.spatial_uncertainty_km, "spatial_uncertainty_km"
        )
        wm = validate_finite_float(
            self.wave_measurement_uncertainty_m, "wave_measurement_uncertainty_m"
        )
        if sp is not None and sp < 0.0:
            raise ValueError("spatial_uncertainty_km must be >= 0")
        if wm is not None and wm < 0.0:
            raise ValueError("wave_measurement_uncertainty_m must be >= 0")
        return self


class TsunamiEventProvenance(_StrictModel):
    retrieved_at_utc: datetime | None = None
    is_synthetic: bool = False
    auto_merged: Literal[False] = False
    multi_source_reconciliation_status: Literal[
        "SINGLE_SOURCE_RECORD",
        "UNRECONCILED_MULTI_SOURCE_SEPARATE",
        "EVIDENCE_LINKED_SEPARATE_RECORDS",
    ] = "SINGLE_SOURCE_RECORD"
    earthquake_without_tsunami_record_is_negative_label: Literal[False] = False
    official_warning: Literal[False] = False

    @field_validator("retrieved_at_utc")
    @classmethod
    def _check_utc(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("retrieved_at_utc must be timezone-aware UTC")
        return value.astimezone(timezone.utc) if value is not None else None


class CanonicalHistoricalTsunamiEvent(_StrictModel):
    """Canonical versionable historical tsunami event contract (TSUNAMI-0R hardened)."""

    event_id: str = Field(min_length=3, max_length=128)
    source_record_ids: tuple[str, ...] = Field(min_length=1)
    event_time_utc: datetime | None = None
    temporal_precision: TemporalPrecision
    event_year: int | None = Field(default=None, ge=-3000, le=2100)
    event_month: int | None = Field(default=None, ge=1, le=12)
    event_day: int | None = Field(default=None, ge=1, le=31)
    calendar_system: CalendarSystemType | None = None
    year_numbering_system: YearNumberingSystemType = "HISTORICAL_BCE_CE_NO_ZERO"
    location: TsunamiEventLocation
    source_location: TsunamiEventLocation | None = None
    coastal_observation_location: TsunamiEventLocation | None = None
    spatial_precision: SpatialPrecision
    source_mechanism: TsunamiSourceMechanism
    associated_earthquake_id: str | None = None
    earthquake_magnitude: float | None = None
    magnitude_type: str | None = None
    verification_status: TsunamiVerificationStatus
    verification_evidence: tuple[TsunamiVerificationEvidence, ...] = ()
    observed_wave_height_m: float | None = None
    observed_wave_amplitude_m: float | None = None
    observed_runup_m: float | None = None
    maximum_water_elevation_m: float | None = None
    inundation_distance_m: float | None = None
    inundation_depth_m: float | None = None
    sea_level_anomaly_m: float | None = None
    drawdown_m: float | None = None
    observation_station_id: str | None = None
    evidence_reference: str = Field(min_length=3)
    source_dataset_id: str = Field(min_length=2, max_length=128)
    dataset_revision: str = Field(min_length=1, max_length=128)
    uncertainty_metadata: TsunamiUncertaintyMetadata
    provenance: TsunamiEventProvenance
    has_non_earthquake_wave_evidence: bool = False

    @field_validator("source_record_ids")
    @classmethod
    def _check_unique_non_empty_source_ids(
        cls, value: tuple[str, ...]
    ) -> tuple[str, ...]:
        cleaned: list[str] = []
        seen: set[str] = set()
        for raw in value:
            item = raw.strip()
            if not item:
                raise ValueError(
                    "source_record_ids must not contain empty or blank IDs"
                )
            if item in seen:
                raise ValueError(f"Duplicate source_record_id rejected: {item!r}")
            seen.add(item)
            cleaned.append(item)
        return tuple(cleaned)

    @field_validator("event_time_utc")
    @classmethod
    def _check_event_time_utc(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("event_time_utc must be timezone-aware UTC")
        return value.astimezone(timezone.utc) if value is not None else None

    @model_validator(mode="after")
    def _enforce_scientific_invariants(self) -> CanonicalHistoricalTsunamiEvent:
        # 1. Finite numeric checks and wave metrics (preserving negative anomaly/drawdown)
        mag = validate_finite_float(self.earthquake_magnitude, "earthquake_magnitude")
        if mag is not None and not (0.0 <= mag <= 10.0):
            raise ValueError(
                f"earthquake_magnitude out of physical bounds [0, 10]: {mag}"
            )
        if mag is not None:
            if not self.magnitude_type or not self.magnitude_type.strip():
                raise ValueError(
                    "magnitude_type is mandatory whenever earthquake_magnitude is provided"
                )
            if self.magnitude_type not in ALLOWED_MAGNITUDE_TYPES:
                raise ValueError(
                    f"Unsupported magnitude_type {self.magnitude_type!r}; allowed: {sorted(ALLOWED_MAGNITUDE_TYPES)}"
                )
        elif self.magnitude_type is not None:
            raise ValueError(
                "magnitude_type must be NULL when earthquake_magnitude is NULL"
            )

        validate_wave_metric_physical_consistency(
            wave_amplitude_m=self.observed_wave_amplitude_m,
            wave_height_m=self.observed_wave_height_m,
            runup_elevation_m=self.observed_runup_m,
            maximum_water_elevation_m=self.maximum_water_elevation_m,
            inundation_depth_m=self.inundation_depth_m,
            sea_level_anomaly_m=self.sea_level_anomaly_m,
            drawdown_m=self.drawdown_m,
            same_observation_context=True,
        )
        inund_dist = validate_finite_float(
            self.inundation_distance_m, "inundation_distance_m"
        )
        if inund_dist is not None and inund_dist < 0.0:
            raise ValueError(
                f"inundation_distance_m must be >= 0.0 or NULL, got {inund_dist}"
            )

        # 2. Calendar & ancient year numbering checks
        if (
            self.event_year == 0
            and self.year_numbering_system == "HISTORICAL_BCE_CE_NO_ZERO"
        ):
            raise ValueError(
                "Year 0 does not exist under HISTORICAL_BCE_CE_NO_ZERO; "
                "use ASTRONOMICAL_YEAR_WITH_ZERO or non-zero BCE/CE year."
            )
        if (
            self.event_year is not None
            and self.event_year < 1582
            and self.calendar_system is None
        ):
            raise ValueError(
                "Ancient/pre-Gregorian record (event_year < 1582) MUST explicitly specify calendar_system."
            )

        # 3. Temporal precision & date-field consistency
        if self.temporal_precision in EXACT_TEMPORAL_PRECISIONS:
            if self.event_time_utc is None:
                raise ValueError(
                    f"event_time_utc is required when temporal_precision={self.temporal_precision}"
                )
            if (
                self.event_year is not None
                and self.event_year != self.event_time_utc.year
            ):
                raise ValueError(
                    f"event_year ({self.event_year}) conflicts with event_time_utc.year ({self.event_time_utc.year})"
                )
            if (
                self.event_month is not None
                and self.event_month != self.event_time_utc.month
            ):
                raise ValueError(
                    f"event_month ({self.event_month}) conflicts with event_time_utc.month ({self.event_time_utc.month})"
                )
            if self.event_day is not None and self.event_day != self.event_time_utc.day:
                raise ValueError(
                    f"event_day ({self.event_day}) conflicts with event_time_utc.day ({self.event_time_utc.day})"
                )
        elif self.temporal_precision in COARSE_OR_UNKNOWN_TEMPORAL_PRECISIONS:
            if self.event_time_utc is not None:
                raise ValueError(
                    f"Fabricated event_time_utc prohibited when temporal_precision={self.temporal_precision}. "
                    "Leave event_time_utc=None and preserve event_year/event_month."
                )
            if self.temporal_precision == "YEAR_ONLY":
                if self.event_year is None:
                    raise ValueError(
                        "event_year is required when temporal_precision='YEAR_ONLY'"
                    )
                if self.event_month is not None or self.event_day is not None:
                    raise ValueError(
                        "event_month and event_day must be NULL when temporal_precision='YEAR_ONLY'"
                    )
            elif self.temporal_precision == "MONTH_ONLY":
                if self.event_year is None or self.event_month is None:
                    raise ValueError(
                        "event_year and event_month are both required when temporal_precision='MONTH_ONLY'"
                    )
                if self.event_day is not None:
                    raise ValueError(
                        "event_day must be NULL when temporal_precision='MONTH_ONLY'"
                    )
            elif self.event_month is not None or self.event_day is not None:
                raise ValueError(
                    f"event_month and event_day must be NULL when temporal_precision={self.temporal_precision}"
                )

        # 4. No fabricated coordinates when spatial_precision=UNKNOWN
        if (
            self.spatial_precision == "UNKNOWN"
            and self.location.latitude_deg is not None
        ):
            raise ValueError(
                "Fabricated coordinates prohibited when spatial_precision='UNKNOWN'"
            )

        # 5. Verified tsunami statuses REQUIRE structured verification_evidence
        #    (station ID alone or boolean has_non_earthquake_wave_evidence=True alone is NOT sufficient)
        if self.verification_status in VERIFIED_TSUNAMI_STATUSES:
            if len(self.verification_evidence) == 0:
                raise ValueError(
                    "Earthquake magnitude, observation_station_id, or boolean "
                    "has_non_earthquake_wave_evidence=True alone cannot verify a historical tsunami event; "
                    "VERIFIED_* status requires structured verification_evidence with source_record_id, "
                    "evidence_type, observation_or_document_reference, and verification_provenance."
                )
            for ev in self.verification_evidence:
                if ev.source_record_id not in self.source_record_ids:
                    raise ValueError(
                        f"verification_evidence.source_record_id ({ev.source_record_id!r}) "
                        "must match one of event.source_record_ids"
                    )

        # 6. Multi-source records must not be blindly treated as single-source
        if (
            len(self.source_record_ids) > 1
            and self.provenance.multi_source_reconciliation_status
            == "SINGLE_SOURCE_RECORD"
        ):
            raise ValueError(
                "Multiple source_record_ids require explicit multi_source_reconciliation_status; "
                "silent auto-merge is prohibited."
            )

        # 7. Meteotsunami cannot carry submarine earthquake verification as seismic tsunami
        if (
            self.source_mechanism == "METEOTSUNAMI"
            and self.associated_earthquake_id is not None
        ):
            raise ValueError(
                "METEOTSUNAMI event must not be linked as a seismic associated_earthquake_id"
            )

        return self


CANONICAL_HISTORICAL_EVENT_FIELD_NAMES: tuple[str, ...] = tuple(
    CanonicalHistoricalTsunamiEvent.model_fields.keys()
)
CANONICAL_HISTORICAL_EVENT_FIELD_COUNT: int = len(
    CANONICAL_HISTORICAL_EVENT_FIELD_NAMES
)


class TsunamiLimitationEntry(_StrictModel):
    limitation_id: str
    severity: Literal["CRITICAL", "HIGH", "MEDIUM"]
    category: str
    summary: str
    scientific_impact: str
    mitigation_phase: str


class TsunamiDataQualityRecord(_StrictModel):
    dimension: str
    status: Literal[
        "CONTRACT_DEFINED_TS0",
        "PARTIAL_REUSE_READONLY",
        "NOT_ACQUIRED_TS0",
        "BLOCKED_LICENSE_OR_AUTH",
    ]
    current_evidence: str
    blocking_gap: str
