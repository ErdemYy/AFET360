"""AVALANCHE-0: Strict Scientific Contracts for Turkiye National Avalanche Research.

Enforces:
- Separation of static susceptibility, dynamic hazard, active avalanche probability,
  observed event detection, and sovereign official avalanche warnings.
- Canonical 10-field historical avalanche event schema with zero fabricated dates or
  coordinates, strict exclusion of unverified events from training labels, and explicit
  enforcement that absence of a record is NEVER a negative sample.
- Finite float guards (explicit None for missingness; NaN/Inf strictly rejected).
- UTC-aware timestamps and strict real vs synthetic provenance separation.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime, timedelta, timezone
import math
import re
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

AVALANCHE_CONTRACT_VERSION: str = "av2r.contracts.v3"
TURKIYE_IANA_TIMEZONE: str = "Europe/Istanbul"
_LOCAL_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def resolve_turkiye_local_day_interval_utc(
    local_date_iso: str,
) -> tuple[datetime, datetime, str]:
    """Convert a verified Turkiye local date (YYYY-MM-DD) into a UTC day interval.

    Uses IANA ``Europe/Istanbul`` historical transition rules (e.g. EET UTC+02:00
    in winters before Sept 2016; permanent TRT UTC+03:00 from Sept 2016 onward).
    Never fabricates a 00:00 UTC midnight point timestamp as a real event hour.
    """
    if not _LOCAL_DATE_RE.match(local_date_iso):
        raise ValueError(f"local_date_iso must match YYYY-MM-DD: {local_date_iso!r}")
    year, month, day = (int(p) for p in local_date_iso.split("-"))
    tz = ZoneInfo(TURKIYE_IANA_TIMEZONE)
    local_start = datetime(year, month, day, 0, 0, 0, tzinfo=tz)
    local_next_day = datetime(year, month, day, 0, 0, 0, tzinfo=tz) + timedelta(days=1)
    # Re-localize next day to handle DST transition days accurately
    local_end = datetime(
        local_next_day.year,
        local_next_day.month,
        local_next_day.day,
        0,
        0,
        0,
        tzinfo=tz,
    ) - timedelta(seconds=1)
    start_utc = local_start.astimezone(timezone.utc)
    end_utc = local_end.astimezone(timezone.utc)
    offset_start = local_start.utcoffset()
    offset_h = int(offset_start.total_seconds() // 3600) if offset_start else 0
    tz_abbr = local_start.tzname() or f"UTC{offset_h:+d}"
    evidence = (
        f"IANA {TURKIYE_IANA_TIMEZONE}: {local_date_iso} resolved as {tz_abbr} "
        f"(UTC{offset_h:+03d}:00) -> [{start_utc.isoformat()}, {end_utc.isoformat()}]"
    )
    return start_utc, end_utc, evidence

EXACT_TIME_PRECISIONS: frozenset[str] = frozenset(
    {"EXACT_MINUTE", "EXACT_HOUR", "EXACT_DAY"}
)
COARSE_TIME_PRECISIONS: frozenset[str] = frozenset(
    {"MONTH_ONLY", "YEAR_ONLY", "SEASON_ONLY"}
)

POLYGON_GEOMETRY_TYPES: frozenset[str] = frozenset(
    {"RELEASE_POLYGON", "PATH_POLYGON", "DEPOSIT_POLYGON"}
)
POINT_LIKE_GEOMETRY_TYPES: frozenset[str] = frozenset(
    {"POINT_RELEASE", "POINT_IMPACT", "ROAD_CORRIDOR_SEGMENT", "SETTLEMENT_CENTROID"}
)
RELEASE_ELIGIBLE_GEOMETRY_TYPES: frozenset[str] = frozenset(
    {"RELEASE_POLYGON", "POINT_RELEASE"}
)
IMPACT_ELIGIBLE_GEOMETRY_TYPES: frozenset[str] = frozenset(
    {"PATH_POLYGON", "DEPOSIT_POLYGON", "POINT_IMPACT", "ROAD_CORRIDOR_SEGMENT"}
)
DYNAMIC_ELIGIBLE_GEOMETRY_TYPES: frozenset[str] = frozenset(
    {
        "RELEASE_POLYGON",
        "PATH_POLYGON",
        "DEPOSIT_POLYGON",
        "POINT_RELEASE",
        "POINT_IMPACT",
        "ROAD_CORRIDOR_SEGMENT",
    }
)
NON_RELEASE_LOCATION_TYPES: frozenset[str] = frozenset(
    {
        "POINT_IMPACT",
        "ROAD_CORRIDOR_SEGMENT",
        "SETTLEMENT_CENTROID",
        "ADMIN_PROVINCE_ONLY",
        "UNKNOWN",
    }
)
FINE_UNCERTAINTY_BANDS: frozenset[str] = frozenset({"SUB_50M", "M_50_TO_500"})

TrainingTargetProblem = Literal[
    "RELEASE_ZONE_SUSCEPTIBILITY",
    "DYNAMIC_HAZARD_TIMING",
    "IMPACT_EXPOSURE_RUNOUT",
]

_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
_SEASON_LABEL_RE = re.compile(r"^\d{4}-\d{4}_(WINTER|SPRING|AUTUMN|SNOW_SEASON)$")

EventTimePrecision = Literal[
    "EXACT_MINUTE",
    "EXACT_HOUR",
    "EXACT_DAY",
    "MONTH_ONLY",
    "YEAR_ONLY",
    "SEASON_ONLY",
    "UNKNOWN",
]

AvalancheGeometryType = Literal[
    "RELEASE_POLYGON",
    "PATH_POLYGON",
    "DEPOSIT_POLYGON",
    "POINT_RELEASE",
    "POINT_IMPACT",
    "ROAD_CORRIDOR_SEGMENT",
    "SETTLEMENT_CENTROID",
    "ADMIN_PROVINCE_ONLY",
    "UNKNOWN",
]

AvalancheType = Literal[
    "DRY_SLAB",
    "WET_SLAB",
    "DRY_LOOSE",
    "WET_LOOSE",
    "GLIDE",
    "CORNICE_FALL",
    "SLUSH_FLOW",
    "UNKNOWN",
]

AvalancheTriggerType = Literal[
    "NATURAL",
    "HUMAN_RECREATIONAL",
    "HUMAN_TRAFFIC_OR_WORK",
    "EXPLOSIVE_CONTROL",
    "EARTHQUAKE",
    "CORNICE_COLLAPSE",
    "UNKNOWN",
]

EventEvidenceStatus = Literal[
    "VERIFIED_PRIMARY_OFFICIAL",
    "VERIFIED_PEER_REVIEWED",
    "CORROBORATED_MULTI_SOURCE",
    "UNVERIFIED_REPORT",
    "DISPUTED",
    "METADATA_ONLY_UNACQUIRED",
]

VERIFIED_EVENT_STATUSES: frozenset[str] = frozenset(
    {
        "VERIFIED_PRIMARY_OFFICIAL",
        "VERIFIED_PEER_REVIEWED",
        "CORROBORATED_MULTI_SOURCE",
    }
)

DomainResearchStatus = Literal[
    "HIGH_PRIORITY_ALPINE_RESEARCH",
    "MODERATE_MOUNTAIN_RESEARCH",
    "LOW_PHYSICAL_SUSCEPTIBILITY_CLIMATE_TERRAIN",
    "DATA_INSUFFICIENT_UNASSESSED",
]

AvalancheProductClass = Literal[
    "STATIC_AVALANCHE_SUSCEPTIBILITY",
    "DYNAMIC_AVALANCHE_HAZARD",
    "ACTIVE_AVALANCHE_PROBABILITY",
    "OBSERVED_EVENT_DETECTION",
    "OFFICIAL_AVALANCHE_WARNING",
]


def validate_sequence_finite(values: Sequence[float | None], label: str) -> None:
    """Reject NaN or Inf values; explicit None is permitted for missingness."""
    for idx, val in enumerate(values):
        if val is not None and not math.isfinite(val):
            raise ValueError(f"Non-finite value at index {idx} in {label}: {val!r}")


class _StrictContract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class LocationUncertaintyContract(_StrictContract):
    """Explicit spatial uncertainty without fabricating missing coordinates."""

    uncertainty_radius_m: float | None = Field(default=None, ge=0.0)
    uncertainty_band: Literal[
        "SUB_50M",
        "M_50_TO_500",
        "M_500_TO_5000",
        "DISTRICT_OR_VALLEY",
        "PROVINCE_ONLY",
        "UNKNOWN",
    ] = "UNKNOWN"
    coordinate_basis: str
    fabricated_coordinates_prohibited: Literal[True] = True

    @field_validator("uncertainty_radius_m")
    @classmethod
    def _check_finite_radius(cls, value: float | None) -> float | None:
        if value is not None and not math.isfinite(value):
            raise ValueError("uncertainty_radius_m must be finite")
        return value


class DocumentedAvalancheImpactContract(_StrictContract):
    """Documented physical and human impacts (never inferred when unreported)."""

    fatalities_count: int | None = Field(default=None, ge=0)
    injuries_count: int | None = Field(default=None, ge=0)
    buried_count: int | None = Field(default=None, ge=0)
    rescued_count: int | None = Field(default=None, ge=0)
    damaged_buildings_count: int | None = Field(default=None, ge=0)
    road_closure_hours: float | None = Field(default=None, ge=0.0)
    affected_infrastructure: tuple[str, ...] = ()
    impact_verified: bool = False
    impact_notes: str | None = None

    @field_validator("road_closure_hours")
    @classmethod
    def _check_finite_hours(cls, value: float | None) -> float | None:
        if value is not None and not math.isfinite(value):
            raise ValueError("road_closure_hours must be finite")
        return value


class CanonicalAvalancheEventContract(_StrictContract):
    """Canonical historical avalanche event schema for Turkiye research (AV-0R hardened).

    Mandatory scientific invariants:
    - Missing dates and coordinates are NEVER fabricated.
    - EXACT_MINUTE / EXACT_HOUR / EXACT_DAY require real UTC-normalized event_time_utc.
    - MONTH_ONLY / YEAR_ONLY / SEASON_ONLY / UNKNOWN forbid fabricated event_time_utc.
    - Polygon geometry types require verified polygon geometry support (never point-only).
    - POINT_RELEASE != POINT_IMPACT; settlements/provinces/roads are NEVER release zones.
    - Model validator and evaluate_event_training_eligibility() enforce identical rules.
    - Absence of a record in a province/cell is NEVER a negative sample.
    """

    event_id: str = Field(min_length=3, max_length=128)
    source_record_id: str = Field(min_length=1, max_length=128)
    source_revision: str = Field(min_length=1, max_length=128)
    source_license_cleared_for_training: bool = False
    event_time_utc: datetime | None = None
    event_date_local: str | None = None
    event_time_precision: EventTimePrecision
    time_interval_start: datetime | None = None
    time_interval_end: datetime | None = None
    timezone_evidence: str | None = None
    relative_event_order: int | None = Field(default=None, ge=1)
    source_reported_time_text: str | None = None
    event_year: int | None = Field(default=None, ge=1800, le=2100)
    event_month: int | None = Field(default=None, ge=1, le=12)
    event_season_label: str | None = None

    @property
    def time_precision(self) -> EventTimePrecision:
        """Alias exposing event_time_precision under the AV-2R temporal field name."""
        return self.event_time_precision
    geometry_type: AvalancheGeometryType
    latitude_deg: float | None = Field(default=None, ge=35.5, le=42.5)
    longitude_deg: float | None = Field(default=None, ge=25.5, le=45.5)
    has_verified_polygon_geometry: bool = False
    geometry_wkt_or_uri: str | None = None
    geometry_sha256: str | None = None
    location_uncertainty: LocationUncertaintyContract
    avalanche_type: AvalancheType = "UNKNOWN"
    trigger_type: AvalancheTriggerType = "UNKNOWN"
    documented_impacts: DocumentedAvalancheImpactContract
    evidence_status: EventEvidenceStatus
    province_code: str | None = None
    training_target_problem: TrainingTargetProblem = "DYNAMIC_HAZARD_TIMING"
    training_label_eligible: bool = False
    absence_of_record_is_negative_sample: Literal[False] = False
    is_synthetic: bool = False

    @field_validator("event_time_utc", "time_interval_start", "time_interval_end")
    @classmethod
    def _check_and_normalize_utc(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "event_time_utc and time intervals must be timezone-aware with a valid UTC offset"
            )
        return value.astimezone(timezone.utc)

    @field_validator("event_date_local")
    @classmethod
    def _check_event_date_local(cls, value: str | None) -> str | None:
        if value is not None and not _LOCAL_DATE_RE.match(value):
            raise ValueError("event_date_local must match YYYY-MM-DD")
        return value

    @field_validator("latitude_deg", "longitude_deg")
    @classmethod
    def _check_finite_coords(cls, value: float | None) -> float | None:
        if value is not None and not math.isfinite(value):
            raise ValueError("Coordinates must be finite floats")
        return value

    @field_validator("geometry_sha256")
    @classmethod
    def _check_sha256(cls, value: str | None) -> str | None:
        if value is not None and not _SHA256_RE.match(value):
            raise ValueError("geometry_sha256 must be a 64-char lowercase hex digest")
        return value

    @field_validator("event_season_label")
    @classmethod
    def _check_season_label(cls, value: str | None) -> str | None:
        if value is not None and not _SEASON_LABEL_RE.match(value):
            raise ValueError(
                "event_season_label must match YYYY-YYYY_(WINTER|SPRING|AUTUMN|SNOW_SEASON)"
            )
        return value

    @model_validator(mode="after")
    def _enforce_scientific_event_invariants(self) -> CanonicalAvalancheEventContract:
        # 1. Coordinate pair completeness
        if (self.latitude_deg is None) != (self.longitude_deg is None):
            raise ValueError(
                "latitude_deg and longitude_deg must both be present or both be None"
            )

        # 2. Temporal precision vs timestamp, interval & coarse date fields
        if (self.time_interval_start is None) != (self.time_interval_end is None):
            raise ValueError(
                "time_interval_start and time_interval_end must both be present or both be None"
            )
        if (
            self.time_interval_start is not None
            and self.time_interval_end is not None
            and self.time_interval_start > self.time_interval_end
        ):
            raise ValueError(
                "time_interval_start must be less than or equal to time_interval_end"
            )

        has_interval = (
            self.time_interval_start is not None
            and self.time_interval_end is not None
        )

        if self.event_time_precision == "EXACT_MINUTE":
            if self.event_time_utc is None:
                raise ValueError(
                    "event_time_utc is required when event_time_precision is EXACT_MINUTE"
                )
        elif self.event_time_precision == "EXACT_HOUR":
            if self.event_time_utc is None and not has_interval:
                raise ValueError(
                    "event_time_utc is required (or explicit hourly time_interval_start/end) "
                    "when event_time_precision is EXACT_HOUR"
                )
            if self.event_time_utc is not None and (
                self.event_time_utc.minute != 0 or self.event_time_utc.second != 0
            ):
                raise ValueError(
                    "EXACT_HOUR precision forbids fabricated non-zero minute/second in event_time_utc "
                    "(hourly support is NOT exact minute support; use time_interval_start/end)"
                )
        elif self.event_time_precision == "EXACT_DAY":
            if has_interval and self.event_date_local is not None:
                if self.event_time_utc is not None:
                    raise ValueError(
                        "EXACT_DAY records represented as a day interval must keep event_time_utc=None "
                        "(do not fabricate 00:00 midnight as a real event hour)"
                    )
            elif self.event_time_utc is None:
                raise ValueError(
                    "event_time_utc is required (or event_date_local with day time_interval_start/end) "
                    "when event_time_precision is EXACT_DAY"
                )
        elif self.event_time_precision == "MONTH_ONLY":
            if self.event_time_utc is not None:
                raise ValueError(
                    "Fabricated event_time_utc is prohibited for MONTH_ONLY precision"
                )
            if self.event_year is None or self.event_month is None:
                raise ValueError(
                    "event_year and event_month are required for MONTH_ONLY precision"
                )
            if self.event_season_label is not None:
                raise ValueError(
                    "event_season_label must be None for MONTH_ONLY precision"
                )
        elif self.event_time_precision == "YEAR_ONLY":
            if self.event_time_utc is not None:
                raise ValueError(
                    "Fabricated event_time_utc is prohibited for YEAR_ONLY precision"
                )
            if self.event_year is None or self.event_month is not None:
                raise ValueError(
                    "event_year is required and event_month must be None for YEAR_ONLY precision"
                )
            if self.event_season_label is not None:
                raise ValueError(
                    "event_season_label must be None for YEAR_ONLY precision"
                )
        elif self.event_time_precision == "SEASON_ONLY":
            if self.event_time_utc is not None:
                raise ValueError(
                    "Fabricated event_time_utc is prohibited for SEASON_ONLY precision"
                )
            if self.event_season_label is None:
                raise ValueError(
                    "event_season_label is required for SEASON_ONLY precision"
                )
            if self.event_year is not None or self.event_month is not None:
                raise ValueError(
                    "event_year and event_month must be None for SEASON_ONLY precision"
                )
        elif self.event_time_precision == "UNKNOWN":
            if (
                self.event_time_utc is not None
                or self.event_year is not None
                or self.event_month is not None
                or self.event_season_label is not None
            ):
                raise ValueError(
                    "No timestamp or coarse date fields may be fabricated when event_time_precision is UNKNOWN"
                )

        # 3. Spatial geometry support & anti-fabrication
        if self.geometry_type == "UNKNOWN":
            if self.latitude_deg is not None or self.has_verified_polygon_geometry:
                raise ValueError(
                    "Coordinates and polygon geometry must be absent when geometry_type is UNKNOWN"
                )
        elif self.geometry_type == "ADMIN_PROVINCE_ONLY":
            if not self.province_code:
                raise ValueError(
                    "province_code is required when geometry_type is ADMIN_PROVINCE_ONLY"
                )
            if self.latitude_deg is not None or self.has_verified_polygon_geometry:
                raise ValueError(
                    "Point coordinates or polygon claims must be absent for ADMIN_PROVINCE_ONLY"
                )
            if self.location_uncertainty.uncertainty_band in FINE_UNCERTAINTY_BANDS:
                raise ValueError(
                    "ADMIN_PROVINCE_ONLY cannot claim SUB_50M or M_50_TO_500 uncertainty"
                )
        elif self.geometry_type in POINT_LIKE_GEOMETRY_TYPES:
            if self.latitude_deg is None or self.longitude_deg is None:
                raise ValueError(
                    f"latitude_deg and longitude_deg are required for geometry_type={self.geometry_type}"
                )
        elif self.geometry_type in POLYGON_GEOMETRY_TYPES:
            if (
                not self.has_verified_polygon_geometry
                or not self.geometry_wkt_or_uri
                or not self.geometry_sha256
            ):
                raise ValueError(
                    f"geometry_type={self.geometry_type} requires has_verified_polygon_geometry=True, "
                    "geometry_wkt_or_uri, and geometry_sha256 (point-only coordinates cannot masquerade as polygons)"
                )

        # 4. Exact parity with evaluate_event_training_eligibility()
        if self.training_label_eligible:
            eligible, reason = evaluate_event_training_eligibility(
                self, target_problem=self.training_target_problem
            )
            if not eligible:
                raise ValueError(
                    f"training_label_eligible=True violates scientific eligibility gate: {reason}"
                )
        return self


class AvalancheProductSeparationContract(_StrictContract):
    """Explicit boundary separating susceptibility, dynamic hazard, probability, detection, and warnings."""

    product_class: AvalancheProductClass
    display_name: str
    temporal_nature: Literal[
        "STATIC_TERRAIN_CLIMATE",
        "DYNAMIC_TIME_VARYING",
        "OBSERVED_POST_EVENT",
        "SOVEREIGN_PUBLIC_WARNING",
    ]
    scientific_meaning: str
    cannot_be_conflated_with: tuple[str, ...]
    active_in_av0: Literal[False] = False
    official_warning_allowed: Literal[False] = False


AVALANCHE_PRODUCT_SEPARATION_REGISTRY: tuple[
    AvalancheProductSeparationContract, ...
] = (
    AvalancheProductSeparationContract(
        product_class="STATIC_AVALANCHE_SUSCEPTIBILITY",
        display_name="Static Avalanche Susceptibility & Potential Release Area (PRA)",
        temporal_nature="STATIC_TERRAIN_CLIMATE",
        scientific_meaning=(
            "Long-term spatial propensity of terrain (slope 28-55 deg, curvature, aspect, "
            "elevation, forest canopy, climatological snow envelope) to initiate or convey avalanches."
        ),
        cannot_be_conflated_with=(
            "ACTIVE_AVALANCHE_PROBABILITY",
            "DYNAMIC_AVALANCHE_HAZARD",
            "OBSERVED_EVENT_DETECTION",
            "OFFICIAL_AVALANCHE_WARNING",
        ),
    ),
    AvalancheProductSeparationContract(
        product_class="DYNAMIC_AVALANCHE_HAZARD",
        display_name="Dynamic Avalanche Hazard Research Indicator",
        temporal_nature="DYNAMIC_TIME_VARYING",
        scientific_meaning=(
            "Time-varying physical research assessment combining terrain susceptibility with "
            "recent snowfall loading, wind snow transport, thermal/rain-on-snow forcing, and snowpack state."
        ),
        cannot_be_conflated_with=(
            "STATIC_AVALANCHE_SUSCEPTIBILITY",
            "OBSERVED_EVENT_DETECTION",
            "OFFICIAL_AVALANCHE_WARNING",
        ),
    ),
    AvalancheProductSeparationContract(
        product_class="ACTIVE_AVALANCHE_PROBABILITY",
        display_name="Active Avalanche Release Probability (Unbuilt / Uncalibrated)",
        temporal_nature="DYNAMIC_TIME_VARYING",
        scientific_meaning=(
            "Calibrated probabilistic likelihood of avalanche release in a defined spatiotemporal window; "
            "strictly blocked until verified inventory, high-elevation snowpack data, and out-of-sample calibration exist."
        ),
        cannot_be_conflated_with=(
            "STATIC_AVALANCHE_SUSCEPTIBILITY",
            "OBSERVED_EVENT_DETECTION",
            "OFFICIAL_AVALANCHE_WARNING",
        ),
    ),
    AvalancheProductSeparationContract(
        product_class="OBSERVED_EVENT_DETECTION",
        display_name="Observed / Detected Real Avalanche Event",
        temporal_nature="OBSERVED_POST_EVENT",
        scientific_meaning=(
            "Documented historical event (AFAD/academic/field) or satellite-detected avalanche debris "
            "(e.g., Sentinel-1 SAR backscatter change or Sentinel-2 optical deposit) with explicit uncertainty."
        ),
        cannot_be_conflated_with=(
            "STATIC_AVALANCHE_SUSCEPTIBILITY",
            "DYNAMIC_AVALANCHE_HAZARD",
            "ACTIVE_AVALANCHE_PROBABILITY",
        ),
    ),
    AvalancheProductSeparationContract(
        product_class="OFFICIAL_AVALANCHE_WARNING",
        display_name="Official Public Avalanche Warning (Sovereign Mandate — Prohibited in AFET360)",
        temporal_nature="SOVEREIGN_PUBLIC_WARNING",
        scientific_meaning=(
            "Legally mandated public avalanche warnings issued exclusively by competent Turkish authorities "
            "(AFAD, MGM, Governorships). AFET360 NEVER issues or substitutes for official warnings."
        ),
        cannot_be_conflated_with=(
            "STATIC_AVALANCHE_SUSCEPTIBILITY",
            "DYNAMIC_AVALANCHE_HAZARD",
            "ACTIVE_AVALANCHE_PROBABILITY",
        ),
    ),
)


class AvalancheDataQualityRecord(_StrictContract):
    """Honest metadata quality assessment for reused or candidate avalanche data sources."""

    assessment_id: str
    source_id: str
    source_revision: str
    spatial_coverage_turkiye: str
    temporal_resolution: str
    quality_status: Literal[
        "REUSED_WITH_LIMITATIONS",
        "PARTIAL_PILOT_ONLY",
        "NOT_ACQUIRED_AV0",
        "BLOCKED_PERMISSION_REQUIRED",
    ]
    suitable_for_daily_snowpack_stability: bool = False
    limitations: tuple[str, ...]


class AvalancheLimitationEntry(_StrictContract):
    """Structured scientific or data limitation entry for AVALANCHE-0."""

    limitation_id: str
    category: Literal[
        "SNOWPACK_PHYSICS",
        "METEOROLOGICAL_OBSERVATIONS",
        "TERRAIN_RESOLUTION",
        "HISTORICAL_INVENTORY",
        "REMOTE_SENSING",
        "THRESHOLDS_AND_STANDARDS",
        "INSTITUTIONAL_BOUNDARY",
    ]
    severity: Literal["CRITICAL", "HIGH", "MODERATE"]
    title: str
    description: str
    mitigation_phase: str


class EventTrainingEligibilityBreakdown(_StrictContract):
    """Per-dimension fail-closed training eligibility breakdown for an avalanche event."""

    target_problem: TrainingTargetProblem
    eligible: bool
    reason: str
    non_synthetic_ok: bool
    source_record_ok: bool
    license_ok: bool
    evidence_ok: bool
    temporal_ok: bool
    spatial_ok: bool
    target_variable_ok: bool


def evaluate_event_training_eligibility_detailed(
    event: CanonicalAvalancheEventContract,
    target_problem: TrainingTargetProblem | None = None,
) -> EventTrainingEligibilityBreakdown:
    """Fail-closed, target-specific eligibility audit separating all scientific dimensions."""
    target = target_problem or event.training_target_problem
    non_synthetic_ok = not event.is_synthetic
    source_record_ok = bool(
        event.source_record_id.strip() and event.source_revision.strip()
    )
    license_ok = bool(event.source_license_cleared_for_training)
    evidence_ok = event.evidence_status in VERIFIED_EVENT_STATUSES

    # Temporal dimension depends on target problem
    has_exact_interval = (
        event.time_interval_start is not None and event.time_interval_end is not None
    )
    if target == "DYNAMIC_HAZARD_TIMING":
        temporal_ok = event.event_time_precision in EXACT_TIME_PRECISIONS and (
            event.event_time_utc is not None
            or (
                event.event_time_precision in ("EXACT_HOUR", "EXACT_DAY")
                and has_exact_interval
            )
        )
    else:
        # Static release susceptibility or impact/runout requires at least non-UNKNOWN time
        # and if exact precision is declared, real UTC timestamp or verified interval must exist.
        temporal_ok = event.event_time_precision != "UNKNOWN" and (
            event.event_time_precision not in EXACT_TIME_PRECISIONS
            or event.event_time_utc is not None
            or has_exact_interval
        )

    # Spatial dimension depends strictly on target problem
    has_point = event.latitude_deg is not None and event.longitude_deg is not None
    has_poly = (
        event.has_verified_polygon_geometry
        and bool(event.geometry_wkt_or_uri)
        and bool(event.geometry_sha256)
    )
    if target == "RELEASE_ZONE_SUSCEPTIBILITY":
        spatial_ok = event.geometry_type in RELEASE_ELIGIBLE_GEOMETRY_TYPES and (
            (event.geometry_type == "RELEASE_POLYGON" and has_poly)
            or (
                event.geometry_type == "POINT_RELEASE"
                and has_point
                and event.location_uncertainty.uncertainty_band
                in FINE_UNCERTAINTY_BANDS
            )
        )
    elif target == "IMPACT_EXPOSURE_RUNOUT":
        spatial_ok = event.geometry_type in IMPACT_ELIGIBLE_GEOMETRY_TYPES and (
            (event.geometry_type in POLYGON_GEOMETRY_TYPES and has_poly)
            or (event.geometry_type in POINT_LIKE_GEOMETRY_TYPES and has_point)
        )
    else:  # DYNAMIC_HAZARD_TIMING
        spatial_ok = event.geometry_type in DYNAMIC_ELIGIBLE_GEOMETRY_TYPES and (
            (event.geometry_type in POLYGON_GEOMETRY_TYPES and has_poly)
            or (event.geometry_type in POINT_LIKE_GEOMETRY_TYPES and has_point)
        )

    # Target variable sufficiency
    if target == "IMPACT_EXPOSURE_RUNOUT":
        target_variable_ok = bool(
            event.documented_impacts.impact_verified
            or event.geometry_type in ("PATH_POLYGON", "DEPOSIT_POLYGON")
        )
    else:
        target_variable_ok = True

    reason = f"ELIGIBLE_VERIFIED_POSITIVE_CANDIDATE:{target}"
    if not non_synthetic_ok:
        reason = "BLOCKED_SYNTHETIC_RECORD"
    elif not source_record_ok:
        reason = "BLOCKED_INCOMPLETE_SOURCE_RECORD"
    elif not license_ok:
        reason = "BLOCKED_SOURCE_LICENSE_NOT_CLEARED_FOR_TRAINING"
    elif not evidence_ok:
        reason = f"BLOCKED_UNVERIFIED_EVIDENCE:{event.evidence_status}"
    elif not temporal_ok:
        reason = f"BLOCKED_INSUFFICIENT_TEMPORAL_SUPPORT:{event.event_time_precision}"
    elif not spatial_ok:
        reason = f"BLOCKED_INSUFFICIENT_SPATIAL_SUPPORT:{target}:{event.geometry_type}"
    elif not target_variable_ok:
        reason = f"BLOCKED_INSUFFICIENT_TARGET_VARIABLE:{target}"

    eligible = (
        non_synthetic_ok
        and source_record_ok
        and license_ok
        and evidence_ok
        and temporal_ok
        and spatial_ok
        and target_variable_ok
    )
    return EventTrainingEligibilityBreakdown(
        target_problem=target,
        eligible=eligible,
        reason=reason,
        non_synthetic_ok=non_synthetic_ok,
        source_record_ok=source_record_ok,
        license_ok=license_ok,
        evidence_ok=evidence_ok,
        temporal_ok=temporal_ok,
        spatial_ok=spatial_ok,
        target_variable_ok=target_variable_ok,
    )


def evaluate_event_training_eligibility(
    event: CanonicalAvalancheEventContract,
    target_problem: TrainingTargetProblem | None = None,
) -> tuple[bool, str]:
    """Fail-closed check determining whether a historical event can be a training positive."""
    breakdown = evaluate_event_training_eligibility_detailed(
        event, target_problem=target_problem
    )
    return breakdown.eligible, breakdown.reason
