"""Typed scientific contracts for AFET360 Landslide Intelligence (LS-0).

Reuses shared scientific enums and strict base contracts from `afet360_api.science.common`
while enforcing landslide-specific scientific boundaries:
- Historical observations, inventory polygons, susceptibility, temporal hazard,
  exposure, vulnerability, risk, ground deformation, triggering conditions,
  hypothetical scenarios, research forecasts, and official warnings are strictly separated.
- Unknown occurrence dates are preserved as None (never fabricated).
- Missing data is never treated as a negative observation.
- Raw source records are strictly separated from canonical deduplicated events.
- Official warnings and active forecasts are disabled in LS-0.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Any, Literal, Self

from pydantic import Field, StrictInt, model_validator

from ..science.common import (
    Contract,
    DataOrigin,
    Digest,
    EvidenceClassification,
    HazardType,
    ScientificNumber,
    Text,
    UtcTime,
)
from .taxonomy import ActivityState, MaterialClass, MovementType, TriggerType


class CapabilityState(StrEnum):
    AVAILABLE = "AVAILABLE"
    PARTIAL = "PARTIAL"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    LICENSE_REVIEW_REQUIRED = "LICENSE_REVIEW_REQUIRED"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    PURCHASE_REQUIRED = "PURCHASE_REQUIRED"
    NO_TURKEY_COVERAGE = "NO_TURKEY_COVERAGE"
    RESEARCH_ONLY = "RESEARCH_ONLY"
    NOT_VALIDATED = "NOT_VALIDATED"
    MODEL_NOT_TRAINED = "MODEL_NOT_TRAINED"
    DISABLED = "DISABLED"


class LandslideConceptClass(StrEnum):
    HISTORICAL_LANDSLIDE_OBSERVATION = "HISTORICAL_LANDSLIDE_OBSERVATION"
    LANDSLIDE_INVENTORY_GEOMETRY = "LANDSLIDE_INVENTORY_GEOMETRY"
    LANDSLIDE_SUSCEPTIBILITY = "LANDSLIDE_SUSCEPTIBILITY"
    TEMPORAL_HAZARD = "TEMPORAL_HAZARD"
    EXPOSURE = "EXPOSURE"
    VULNERABILITY = "VULNERABILITY"
    RISK = "RISK"
    GROUND_DEFORMATION = "GROUND_DEFORMATION"
    TRIGGERING_CONDITION = "TRIGGERING_CONDITION"
    HYPOTHETICAL_SCENARIO = "HYPOTHETICAL_SCENARIO"
    RESEARCH_FORECAST = "RESEARCH_FORECAST"
    OFFICIAL_WARNING = "OFFICIAL_WARNING"
    METADATA_FOUNDATION = "METADATA_FOUNDATION"


class LicenseStatus(StrEnum):
    OPEN_VERIFIED = "OPEN_VERIFIED"
    OPEN_WITH_ATTRIBUTION = "OPEN_WITH_ATTRIBUTION"
    OPEN_NON_COMMERCIAL_OR_RESTRICTED = "OPEN_NON_COMMERCIAL_OR_RESTRICTED"
    LICENSE_REVIEW_REQUIRED = "LICENSE_REVIEW_REQUIRED"
    PURCHASE_REQUIRED = "PURCHASE_REQUIRED"
    RESTRICTED_INSTITUTIONAL = "RESTRICTED_INSTITUTIONAL"


class AcquisitionStatus(StrEnum):
    NOT_STARTED_LS0_POLICY = "NOT_STARTED_LS0_POLICY"
    METADATA_PROBED_ONLY = "METADATA_PROBED_ONLY"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    LICENSE_REVIEW_REQUIRED = "LICENSE_REVIEW_REQUIRED"
    PURCHASE_REQUIRED = "PURCHASE_REQUIRED"
    NO_TURKEY_COVERAGE = "NO_TURKEY_COVERAGE"
    REUSED_FROM_CORE_PLATFORM = "REUSED_FROM_CORE_PLATFORM"


class DatePrecision(StrEnum):
    EXACT_TIMESTAMP = "EXACT_TIMESTAMP"
    EXACT_DATE = "EXACT_DATE"
    MONTH = "MONTH"
    YEAR = "YEAR"
    DECADE_OR_PERIOD = "DECADE_OR_PERIOD"
    UNKNOWN = "UNKNOWN"


class GeometryPrecision(StrEnum):
    EXACT_FOOTPRINT = "EXACT_FOOTPRINT"
    APPROXIMATE_POINT = "APPROXIMATE_POINT"
    COARSE_REGION = "COARSE_REGION"
    UNKNOWN = "UNKNOWN"


class VerificationEvidenceClass(StrEnum):
    FIELD_VERIFIED = "FIELD_VERIFIED"
    HIGH_RES_REMOTE_SENSING = "HIGH_RES_REMOTE_SENSING"
    INSTITUTIONAL_INVENTORY = "INSTITUTIONAL_INVENTORY"
    MEDIA_OR_CITIZEN_REPORT = "MEDIA_OR_CITIZEN_REPORT"
    UNVERIFIED = "UNVERIFIED"


class CrossHazardEvidenceClass(StrEnum):
    HYPOTHESIS_ONLY = "HYPOTHESIS_ONLY"
    CORRELATIONAL_OBSERVATION = "CORRELATIONAL_OBSERVATION"
    EMPIRICAL_CO_OCCURRENCE = "EMPIRICAL_CO_OCCURRENCE"
    PROCESS_BASED_MECHANISM = "PROCESS_BASED_MECHANISM"


class LandslideSourceRecord(Contract):
    """Raw normalized record from a single upstream source.

    Strictly separated from `CanonicalLandslideEvent`. Multiple source records
    may refer to the same physical landslide and must not be counted as
    independent events before explicit deduplication.
    """

    record_id: Text
    source_dataset_id: Text
    source_revision_id: Text
    upstream_record_id: Text | None = None
    data_origin: DataOrigin
    license_status: LicenseStatus
    raw_movement_label: str | None = None
    raw_material_label: str | None = None
    raw_activity_label: str | None = None
    raw_trigger_label: str | None = None
    movement_type: MovementType = MovementType.UNKNOWN
    material_class: MaterialClass = MaterialClass.UNKNOWN
    activity_state: ActivityState = ActivityState.UNKNOWN
    trigger_type: TriggerType = TriggerType.UNKNOWN
    occurrence_date_utc: UtcTime | None = None
    occurrence_date_precision: DatePrecision = DatePrecision.UNKNOWN
    occurrence_window_start_utc: UtcTime | None = None
    occurrence_window_end_utc: UtcTime | None = None
    is_exact_timestamp: bool = False
    observation_date_utc: UtcTime | None = None
    source_published_at: UtcTime | None = None
    source_updated_at: UtcTime | None = None
    geometry_precision: GeometryPrecision = GeometryPrecision.UNKNOWN
    has_footprint_polygon: bool = False
    geometry_sha256: Digest | None = None
    mapping_scale: str | None = None
    location_uncertainty_m: Annotated[ScientificNumber, Field(ge=0)] | None = None
    verification_evidence: VerificationEvidenceClass = (
        VerificationEvidenceClass.UNVERIFIED
    )
    province_code: str | None = None

    @model_validator(mode="after")
    def validate_scientific_invariants(self) -> Self:
        if (
            self.occurrence_date_precision == DatePrecision.UNKNOWN
            and self.occurrence_date_utc is not None
        ):
            raise ValueError(
                "occurrence_date_utc must be None when occurrence_date_precision is UNKNOWN"
            )
        if (
            self.occurrence_date_precision != DatePrecision.UNKNOWN
            and self.occurrence_date_utc is None
        ):
            raise ValueError(
                "occurrence_date_utc is required when occurrence_date_precision is not UNKNOWN"
            )
        if (
            self.is_exact_timestamp
            and self.occurrence_date_precision != DatePrecision.EXACT_TIMESTAMP
        ):
            raise ValueError(
                "is_exact_timestamp=True is only permitted for EXACT_TIMESTAMP precision"
            )
        if (
            self.occurrence_window_start_utc is not None
            and self.occurrence_window_end_utc is not None
            and self.occurrence_window_end_utc <= self.occurrence_window_start_utc
        ):
            raise ValueError(
                "occurrence_window_end_utc must be strictly after occurrence_window_start_utc"
            )
        if self.geometry_precision == GeometryPrecision.UNKNOWN:
            if self.has_footprint_polygon or self.geometry_sha256 is not None:
                raise ValueError(
                    "UNKNOWN geometry_precision cannot carry footprint polygon or geometry_sha256"
                )
        if self.geometry_precision == GeometryPrecision.EXACT_FOOTPRINT:
            if not self.has_footprint_polygon or self.geometry_sha256 is None:
                raise ValueError(
                    "EXACT_FOOTPRINT requires both has_footprint_polygon=True and a verified geometry_sha256 digest"
                )
        return self


class CanonicalLandslideEvent(Contract):
    """Canonical physical landslide event reconciled from one or more source records.

    Distinguishes inventory polygon records without dates from dated landslide events.
    Enforces precision-aware temporal integrity, verified geometry digest for exact
    footprints, explicit deduplication provenance, and never treats missing data
    as a negative observation.
    """

    event_id: Text
    source_record_ids: tuple[Text, ...] = Field(min_length=1)
    duplicate_relation_ids: tuple[Text, ...] = ()
    deduplication_method: Text = "UNVERIFIED_DEFAULT"
    deduplication_verified: bool = False
    confirmed_independent_event: bool = False
    source_record_count_equals_event_count: Literal[False] = False
    data_origin: DataOrigin
    concept_class: Literal[
        LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION,
        LandslideConceptClass.LANDSLIDE_INVENTORY_GEOMETRY,
    ]
    movement_type: MovementType = MovementType.UNKNOWN
    material_class: MaterialClass = MaterialClass.UNKNOWN
    activity_state: ActivityState = ActivityState.UNKNOWN
    trigger_type: TriggerType = TriggerType.UNKNOWN
    occurrence_date_utc: UtcTime | None = None
    occurrence_date_precision: DatePrecision = DatePrecision.UNKNOWN
    occurrence_window_start_utc: UtcTime | None = None
    occurrence_window_end_utc: UtcTime | None = None
    is_exact_timestamp: bool = False
    geometry_precision: GeometryPrecision = GeometryPrecision.UNKNOWN
    geometry_sha256: Digest | None = None
    geometry_verified: bool = False
    verification_evidence: VerificationEvidenceClass = (
        VerificationEvidenceClass.UNVERIFIED
    )
    is_negative_observation: Literal[False] = False

    @model_validator(mode="after")
    def validate_event_invariants(self) -> Self:
        if (
            self.occurrence_date_precision == DatePrecision.UNKNOWN
            and self.occurrence_date_utc is not None
        ):
            raise ValueError(
                "Canonical event cannot carry a fabricated occurrence_date_utc when precision is UNKNOWN"
            )
        if (
            self.occurrence_date_precision != DatePrecision.UNKNOWN
            and self.occurrence_date_utc is None
        ):
            raise ValueError(
                "Canonical event requires occurrence_date_utc when occurrence_date_precision is not UNKNOWN"
            )
        if (
            self.is_exact_timestamp
            and self.occurrence_date_precision != DatePrecision.EXACT_TIMESTAMP
        ):
            raise ValueError(
                "Coarse date precisions (DATE/MONTH/YEAR/DECADE/UNKNOWN) cannot set is_exact_timestamp=True"
            )
        if (
            self.occurrence_window_start_utc is not None
            and self.occurrence_window_end_utc is not None
            and self.occurrence_window_end_utc <= self.occurrence_window_start_utc
        ):
            raise ValueError(
                "occurrence_window_end_utc must be strictly after occurrence_window_start_utc"
            )
        if (
            self.concept_class == LandslideConceptClass.HISTORICAL_LANDSLIDE_OBSERVATION
            and self.occurrence_date_precision == DatePrecision.UNKNOWN
        ):
            raise ValueError(
                "Undated inventory polygons must use LANDSLIDE_INVENTORY_GEOMETRY, not dated HISTORICAL_LANDSLIDE_OBSERVATION"
            )
        if self.geometry_precision == GeometryPrecision.EXACT_FOOTPRINT:
            if self.geometry_sha256 is None or not self.geometry_verified:
                raise ValueError(
                    "EXACT_FOOTPRINT canonical event requires both geometry_sha256 and geometry_verified=True"
                )
        if self.geometry_precision == GeometryPrecision.UNKNOWN and (
            self.geometry_sha256 is not None or self.geometry_verified
        ):
            raise ValueError(
                "UNKNOWN geometry_precision canonical event cannot carry geometry_sha256 or geometry_verified=True"
            )
        if self.confirmed_independent_event and (
            not self.deduplication_verified
            or self.deduplication_method == "UNVERIFIED_DEFAULT"
        ):
            raise ValueError(
                "confirmed_independent_event=True requires deduplication_verified=True and an explicit non-default deduplication_method"
            )
        return self


class CrossHazardRelationContract(Contract):
    """Versioned contract for future cross-hazard research without encoding causality."""

    relation_id: Text
    upstream_hazard: HazardType
    downstream_hazard: HazardType
    evidence_class: CrossHazardEvidenceClass
    mechanism: Text
    temporal_ordering: Text
    spatial_scope: Text
    confidence: Literal["LOW", "MODERATE", "HIGH", "UNASSESSED"] = "UNASSESSED"
    source_provenance: Text
    scientific_limitation: Text
    causal_claim_allowed: Literal[False] = False


class LandslideCapabilityItem(Contract):
    capability_id: Text
    title_tr: Text
    title_en: Text
    state: CapabilityState
    concept_class: LandslideConceptClass
    evidence_classification: EvidenceClassification | None = None
    official_warning: Literal[False] = False
    research_only: Literal[True] = True
    notes: str


class LandslideModelStatus(Contract):
    model_state: Literal["MODEL_NOT_TRAINED"] = "MODEL_NOT_TRAINED"
    forecast_active: Literal[False] = False
    official_warning_active: Literal[False] = False
    trained_model_count: Literal[0] = 0
    susceptibility_map_available: Literal[False] = False
    temporal_hazard_map_available: Literal[False] = False
    trigger_threshold_operational: Literal[False] = False
    as_of_eligible: Literal[False] = False
    negative_label_count: Literal[0] = 0
    active_phase: Literal["LS-0"] = "LS-0"
    blocking_prerequisites: tuple[str, ...]
    limitations: tuple[str, ...]


class LandslideEnvelope(Contract):
    """Standard read-only research API envelope for `/api/v1/landslide/*`."""

    contract_version: Literal["landslide-ls0.v1"] = "landslide-ls0.v1"
    module: Literal["landslide"] = "landslide"
    phase: Literal["LS-0", "LS-1", "LS-2", "LS-3", "LS-4"] = "LS-0"
    hazard_type: Literal[HazardType.LANDSLIDE] = HazardType.LANDSLIDE
    data_origin: DataOrigin
    concept_class: LandslideConceptClass
    capability_state: CapabilityState
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    forecast_active: Literal[False] = False
    generated_at: UtcTime
    limitations: tuple[str, ...]
    record_count: Annotated[StrictInt, Field(ge=0)] | None = None
    data: Any
