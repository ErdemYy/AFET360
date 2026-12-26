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
from datetime import datetime
import math
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

AVALANCHE_CONTRACT_VERSION: str = "av0.contracts.v1"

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
    """Canonical 10-field historical avalanche event schema for Turkiye research.

    Mandatory scientific invariants:
    - Missing dates and coordinates are NEVER fabricated.
    - Unverified events CANNOT be used as ML training labels.
    - Absence of a record in a province/cell is NEVER a negative sample.
    """

    event_id: str = Field(min_length=3, max_length=128)
    source_record_id: str = Field(min_length=1, max_length=128)
    source_revision: str = Field(min_length=1, max_length=128)
    event_time_utc: datetime | None = None
    event_time_precision: EventTimePrecision
    geometry_type: AvalancheGeometryType
    latitude_deg: float | None = Field(default=None, ge=35.5, le=42.5)
    longitude_deg: float | None = Field(default=None, ge=25.5, le=45.5)
    location_uncertainty: LocationUncertaintyContract
    avalanche_type: AvalancheType = "UNKNOWN"
    trigger_type: AvalancheTriggerType = "UNKNOWN"
    documented_impacts: DocumentedAvalancheImpactContract
    evidence_status: EventEvidenceStatus
    province_code: str | None = None
    training_label_eligible: bool = False
    absence_of_record_is_negative_sample: Literal[False] = False
    is_synthetic: bool = False

    @field_validator("event_time_utc")
    @classmethod
    def _check_utc_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("event_time_utc must be timezone-aware UTC datetime")
        return value

    @field_validator("latitude_deg", "longitude_deg")
    @classmethod
    def _check_finite_coords(cls, value: float | None) -> float | None:
        if value is not None and not math.isfinite(value):
            raise ValueError("Coordinates must be finite floats")
        return value

    @model_validator(mode="after")
    def _enforce_scientific_event_invariants(self) -> CanonicalAvalancheEventContract:
        # Both lat and lon must be present together or both None (never partial fabrication)
        if (self.latitude_deg is None) != (self.longitude_deg is None):
            raise ValueError(
                "latitude_deg and longitude_deg must both be present or both be None"
            )
        # If event_time_precision is UNKNOWN, do not attach a fabricated exact timestamp
        if self.event_time_precision == "UNKNOWN" and self.event_time_utc is not None:
            raise ValueError(
                "event_time_utc must be None when event_time_precision is UNKNOWN"
            )
        # If geometry_type is UNKNOWN, do not attach fabricated point coordinates
        if self.geometry_type == "UNKNOWN" and self.latitude_deg is not None:
            raise ValueError("Coordinates must be None when geometry_type is UNKNOWN")
        # Unverified events MUST NEVER be marked training_label_eligible
        if (
            self.training_label_eligible
            and self.evidence_status not in VERIFIED_EVENT_STATUSES
        ):
            raise ValueError(
                "Unverified or disputed avalanche events cannot be training_label_eligible"
            )
        # Synthetic records cannot masquerade as real training labels without explicit separation
        if self.training_label_eligible and self.is_synthetic:
            raise ValueError(
                "Synthetic fixture records cannot be marked training_label_eligible"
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


def evaluate_event_training_eligibility(
    event: CanonicalAvalancheEventContract,
) -> tuple[bool, str]:
    """Fail-closed check determining whether a historical event can be a training positive."""
    if event.is_synthetic:
        return False, "BLOCKED_SYNTHETIC_RECORD"
    if event.evidence_status not in VERIFIED_EVENT_STATUSES:
        return False, f"BLOCKED_UNVERIFIED_EVIDENCE:{event.evidence_status}"
    if event.event_time_precision in ("YEAR_ONLY", "SEASON_ONLY", "UNKNOWN"):
        return False, f"BLOCKED_COARSE_TIME_PRECISION:{event.event_time_precision}"
    if event.geometry_type in ("ADMIN_PROVINCE_ONLY", "UNKNOWN"):
        return False, f"BLOCKED_COARSE_GEOMETRY:{event.geometry_type}"
    if event.latitude_deg is None or event.longitude_deg is None:
        return False, "BLOCKED_MISSING_COORDINATES"
    return True, "ELIGIBLE_VERIFIED_POSITIVE_CANDIDATE"
