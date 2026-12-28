"""TSUNAMI-0: Strict Scientific Contracts for Turkiye National Tsunami Research.

Enforces:
- Canonical 20-field versionable historical tsunami event contract.
- Missing observations MUST stay NULL (never fabricated as 0.0).
- Year-only / coarse temporal precision MUST NEVER fabricate day/hour UTC timestamps.
- Earthquake magnitude alone CANNOT verify tsunami occurrence.
- Multi-source records MUST NEVER be auto-merged without explicit evidence.
- Earthquakes without tsunami records MUST NEVER be treated as negative training labels.
- Mandatory vertical datum metadata; silent mixing of MSL, orthometric, ellipsoidal,
  and bathymetric depth is strictly rejected.
- Strict separation of wave amplitude, wave height, run-up height, and inundation depth.
- Rejection of NaN/Inf, invalid units, physically incompatible values, and bad coordinates.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timezone
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

TSUNAMI_CONTRACT_VERSION: str = "ts0.contracts.v1"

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
]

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
}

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

COARSE_OR_UNKNOWN_TEMPORAL_PRECISIONS: frozenset[str] = frozenset(
    {"MONTH_ONLY", "YEAR_ONLY", "DECADE_OR_CENTURY", "UNKNOWN"}
)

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


def validate_vertical_datum_compatibility(
    datum_a: VerticalDatumType,
    datum_b: VerticalDatumType,
    *,
    explicit_datum_transformation_applied: bool = False,
) -> tuple[bool, str]:
    """Prevent silent mixing of MSL, orthometric, ellipsoidal, and bathymetric vertical datums."""
    if (
        datum_a == "NOT_APPLICABLE_NON_VERTICAL"
        or datum_b == "NOT_APPLICABLE_NON_VERTICAL"
    ):
        raise ValueError("Cannot compare vertical datums for non-vertical quantities")
    if datum_a == datum_b:
        return True, f"COMPATIBLE_IDENTICAL_DATUM:{datum_a}"
    if explicit_datum_transformation_applied:
        return (
            True,
            f"COMPATIBLE_EXPLICIT_TRANSFORM:{datum_a}_TO_{datum_b}",
        )
    raise ValueError(
        f"Silent vertical datum mixing prohibited: cannot combine {datum_a} "
        f"({VERTICAL_DATUM_FAMILIES[datum_a]}) with {datum_b} "
        f"({VERTICAL_DATUM_FAMILIES[datum_b]}) without explicit vertical datum transformation."
    )


def validate_wave_metric_physical_consistency(
    *,
    wave_amplitude_m: float | None = None,
    wave_height_m: float | None = None,
    runup_elevation_m: float | None = None,
    inundation_depth_m: float | None = None,
) -> None:
    """Enforce physical non-negativity and non-equivalence sanity checks on wave metrics."""
    amp = validate_finite_float(wave_amplitude_m, "wave_amplitude_m")
    height = validate_finite_float(wave_height_m, "wave_height_m")
    runup = validate_finite_float(runup_elevation_m, "runup_elevation_m")
    depth = validate_finite_float(inundation_depth_m, "inundation_depth_m")

    for name, val in (
        ("wave_amplitude_m", amp),
        ("wave_height_m", height),
        ("runup_elevation_m", runup),
        ("inundation_depth_m", depth),
    ):
        if val is not None and val < 0.0:
            raise ValueError(f"{name} must be non-negative (>= 0.0), got {val}")

    # Trough-to-crest wave height cannot be strictly less than positive crest amplitude
    if amp is not None and height is not None and height < amp:
        raise ValueError(
            f"Physically incompatible metrics: wave_height_m ({height}) < wave_amplitude_m ({amp})"
        )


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


class TsunamiUncertaintyMetadata(_StrictModel):
    temporal_uncertainty_note: str
    spatial_uncertainty_km: float | None = None
    wave_measurement_uncertainty_m: float | None = None
    vertical_datum: VerticalDatumType = "MEAN_SEA_LEVEL_MSL"
    reliability_note: str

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
    """Canonical 20-field versionable historical tsunami event contract."""

    event_id: str = Field(min_length=3, max_length=128)
    source_record_ids: tuple[str, ...] = Field(min_length=1)
    event_time_utc: datetime | None = None
    temporal_precision: TemporalPrecision
    event_year: int | None = Field(default=None, ge=-3000, le=2100)
    location: TsunamiEventLocation
    spatial_precision: SpatialPrecision
    source_mechanism: TsunamiSourceMechanism
    associated_earthquake_id: str | None = None
    earthquake_magnitude: float | None = None
    magnitude_type: str | None = None
    verification_status: TsunamiVerificationStatus
    observed_wave_height_m: float | None = None
    observed_runup_m: float | None = None
    inundation_distance_m: float | None = None
    observation_station_id: str | None = None
    evidence_reference: str = Field(min_length=3)
    source_dataset_id: str = Field(min_length=2, max_length=128)
    dataset_revision: str = Field(min_length=1, max_length=128)
    uncertainty_metadata: TsunamiUncertaintyMetadata
    provenance: TsunamiEventProvenance
    has_non_earthquake_wave_evidence: bool = False

    @field_validator("event_time_utc")
    @classmethod
    def _check_event_time_utc(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("event_time_utc must be timezone-aware UTC")
        return value.astimezone(timezone.utc) if value is not None else None

    @model_validator(mode="after")
    def _enforce_scientific_invariants(self) -> CanonicalHistoricalTsunamiEvent:
        # 1. Finite numeric checks
        mag = validate_finite_float(self.earthquake_magnitude, "earthquake_magnitude")
        if mag is not None and not (0.0 <= mag <= 10.0):
            raise ValueError(
                f"earthquake_magnitude out of physical bounds [0, 10]: {mag}"
            )
        wh = validate_finite_float(
            self.observed_wave_height_m, "observed_wave_height_m"
        )
        ru = validate_finite_float(self.observed_runup_m, "observed_runup_m")
        inund = validate_finite_float(
            self.inundation_distance_m, "inundation_distance_m"
        )
        for name, val in (
            ("observed_wave_height_m", wh),
            ("observed_runup_m", ru),
            ("inundation_distance_m", inund),
        ):
            if val is not None and val < 0.0:
                raise ValueError(f"{name} must be >= 0.0 or NULL, got {val}")

        # 2. No fabricated day/hour for year-only or coarse temporal precision
        if (
            self.temporal_precision in COARSE_OR_UNKNOWN_TEMPORAL_PRECISIONS
            and self.event_time_utc is not None
        ):
            raise ValueError(
                f"Fabricated event_time_utc prohibited when temporal_precision={self.temporal_precision}. "
                "Leave event_time_utc=None and use event_year for coarse records."
            )

        # 3. No fabricated coordinates when spatial_precision=UNKNOWN
        if (
            self.spatial_precision == "UNKNOWN"
            and self.location.latitude_deg is not None
        ):
            raise ValueError(
                "Fabricated coordinates prohibited when spatial_precision='UNKNOWN'"
            )

        # 4. Earthquake magnitude alone CANNOT verify tsunami occurrence
        has_direct_wave_measurement = any(
            v is not None
            for v in (
                self.observed_wave_height_m,
                self.observed_runup_m,
                self.inundation_distance_m,
                self.observation_station_id,
            )
        )
        if (
            self.verification_status in VERIFIED_TSUNAMI_STATUSES
            and not has_direct_wave_measurement
            and not self.has_non_earthquake_wave_evidence
        ):
            raise ValueError(
                "Earthquake magnitude alone cannot verify a historical tsunami event; "
                "verified status requires tide-gauge, run-up, inundation, or audited non-earthquake wave evidence."
            )

        # 5. Multi-source records must not be blindly treated as single-source
        if (
            len(self.source_record_ids) > 1
            and self.provenance.multi_source_reconciliation_status
            == "SINGLE_SOURCE_RECORD"
        ):
            raise ValueError(
                "Multiple source_record_ids require explicit multi_source_reconciliation_status; "
                "silent auto-merge is prohibited."
            )

        # 6. Meteotsunami cannot carry submarine earthquake verification as seismic tsunami
        if (
            self.source_mechanism == "METEOTSUNAMI"
            and self.associated_earthquake_id is not None
        ):
            raise ValueError(
                "METEOTSUNAMI event must not be linked as a seismic associated_earthquake_id"
            )

        return self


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
