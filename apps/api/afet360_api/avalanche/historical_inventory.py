"""AVALANCHE-2: National Historical Avalanche Inventory Contracts, Reconciliation & Terrain Matching.

Enforces:
- Three-tier separation: SOURCE_RECORD -> RECONCILIATION_CANDIDATE -> CANONICAL_AVALANCHE_EVENT.
- Deterministic SHA-256 IDs for source records, canonical events, evidence, and revisions.
- Ambiguous duplicate candidates are NEVER auto-merged.
- Single avalanche, sequential pair, and multi-avalanche cycles are explicitly distinguished.
- Declared field observations vs model-derived estimates are strictly separated.
- Unreported impacts remain NULL (NEVER converted to 0); single-event vs aggregate impacts separated.
- Temporal precision preserved (no fabricated 00:00 hours or arbitrary UTC shifts).
- Spatial uncertainty preserved (POINT_IMPACT / SETTLEMENT_CENTROID NEVER treated as release zones).
- Target-specific training eligibility across all 3 targets; negative_label_count = 0.
"""

from __future__ import annotations

from datetime import datetime
from hashlib import sha256
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .contracts import (
    AvalancheGeometryType,
    AvalancheTriggerType,
    AvalancheType,
    CanonicalAvalancheEventContract,
    DocumentedAvalancheImpactContract,
    EventEvidenceStatus,
    EventTimePrecision,
    LocationUncertaintyContract,
    TrainingTargetProblem,
    evaluate_event_training_eligibility,
)

AV2_INVENTORY_CONTRACT_VERSION: str = "av2r.historical_inventory.v2"


def validate_corroborated_multi_source(
    evidence_status: EventEvidenceStatus,
    acquired_document_sha256s: list[str] | tuple[str, ...],
) -> None:
    """Enforce that CORROBORATED_MULTI_SOURCE requires >=2 independently acquired documents.

    Different citations quoted inside the same single PDF share the same document SHA-256
    and MUST NOT be promoted to CORROBORATED_MULTI_SOURCE.
    """
    distinct_docs = {h.strip().lower() for h in acquired_document_sha256s if h and h.strip()}
    if evidence_status == "CORROBORATED_MULTI_SOURCE" and len(distinct_docs) < 2:
        raise ValueError(
            "CORROBORATED_MULTI_SOURCE requires >=2 independently acquired source documents "
            f"(distinct source_sha256 count = {len(distinct_docs)}); multiple citations within "
            "a single PDF are NOT independent multi-source corroboration."
        )


class SourceIndependenceSummaryContract(BaseModel):
    """Explicit AV-2R accounting separating acquired documents from upstream citations."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    independently_acquired_document_count: int = Field(ge=0)
    cited_upstream_source_count: int = Field(ge=0)
    source_record_count: int = Field(ge=0)
    evidence_link_count: int = Field(ge=0)
    canonical_event_count: int = Field(ge=0)
    verified_independent_event_count: int = Field(ge=0)
    verified_single_document_event_count: int = Field(ge=0)
    unverified_event_count: int = Field(ge=0)
    unresolved_candidate_count: int = Field(ge=0)

EventSeriesClass = Literal[
    "SINGLE_AVALANCHE",
    "SEQUENTIAL_AVALANCHE_PAIR",
    "MULTI_AVALANCHE_CYCLE",
    "UNKNOWN",
]

ReconciliationDecision = Literal[
    "MERGED_SAME_EVENT",
    "KEPT_SEPARATE_SEQUENTIAL_PAIR",
    "KEPT_SEPARATE_DISTINCT_DATES",
    "AMBIGUOUS_MANUAL_REVIEW_REQUIRED",
]

ImpactScopeClass = Literal[
    "SINGLE_EVENT_DOCUMENTED",
    "MULTI_EVENT_AGGREGATE",
    "NATIONAL_ARCHIVE_AGGREGATE",
    "UNREPORTED_NULL",
    "AMBIGUOUS_IMPACT",
]

TerrainCoverageMatchStatus = Literal[
    "MATCHED_RELEASE_TERRAIN_VERIFIED",
    "MATCHED_SITE_CONTEXT_ONLY_NOT_RELEASE",
    "OUTSIDE_AVAILABLE_TERRAIN_COVERAGE",
    "NO_VERIFIED_COORDINATES_NOT_MATCHED",
]

ALL_TRAINING_TARGETS: tuple[TrainingTargetProblem, ...] = (
    "RELEASE_ZONE_SUSCEPTIBILITY",
    "DYNAMIC_HAZARD_TIMING",
    "IMPACT_EXPOSURE_RUNOUT",
)


def deterministic_av2_id(prefix: str, *parts: str) -> str:
    """Generate a stable deterministic identifier from canonical string components."""
    payload = "|".join(p.strip().lower() for p in parts)
    digest = sha256(payload.encode("utf-8")).hexdigest()[:16]
    return f"{prefix}_{digest}"


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class SourceRecordContract(_StrictModel):
    """Level 1: Raw attributed source record before reconciliation."""

    source_record_id: str
    source_id: str
    source_key: str
    source_revision: str
    doi_or_url: str
    source_sha256: str
    citation_chain: str
    province_name: str
    province_code: str
    district_name: str | None = None
    locality_name: str | None = None
    reported_date_text: str
    event_time_precision: EventTimePrecision
    reported_time_local_text: str | None = None
    reported_timezone_known: bool = False
    event_series_class: EventSeriesClass = "UNKNOWN"
    geometry_type: AvalancheGeometryType
    latitude_deg: float | None = None
    longitude_deg: float | None = None
    coordinate_source_note: str
    observed_measurements_json: dict[str, Any] = Field(default_factory=dict)
    model_derived_estimates_json: dict[str, Any] = Field(default_factory=dict)
    documented_impact_scope: ImpactScopeClass = "UNREPORTED_NULL"
    documented_impacts_raw_json: dict[str, Any] = Field(default_factory=dict)
    evidence_status: EventEvidenceStatus
    full_text_verified: bool
    is_synthetic: bool = False


class ReconciliationCandidateContract(_StrictModel):
    """Level 2: Explicit reconciliation candidate between two source records."""

    reconciliation_id: str
    source_record_id_a: str
    source_record_id_b: str
    decision: ReconciliationDecision
    auto_merged: bool
    canonical_event_id_resulting: str | None = None
    reconciliation_evidence: str
    reviewer_required: bool = True

    @model_validator(mode="after")
    def _forbid_ambiguous_auto_merge(self) -> ReconciliationCandidateContract:
        if (
            self.decision == "AMBIGUOUS_MANUAL_REVIEW_REQUIRED"
            and self.auto_merged
        ):
            raise ValueError(
                "Ambiguous duplicate candidates must NEVER be automatically merged"
            )
        if (
            self.decision
            in ("KEPT_SEPARATE_SEQUENTIAL_PAIR", "KEPT_SEPARATE_DISTINCT_DATES")
            and self.auto_merged
        ):
            raise ValueError(
                "Separate sequential or distinct-date events must NEVER be merged"
            )
        return self


class PhysicalMeasurementsContract(_StrictModel):
    """Strict separation of declared field observations vs model-derived estimates."""

    observed_release_depth_cm: float | None = None
    observed_deposition_depth_min_m: float | None = None
    observed_deposition_depth_max_m: float | None = None
    observed_runout_length_m: float | None = None
    observed_width_m: float | None = None
    observed_new_snow_cm: float | None = None
    observed_elevation_m: float | None = None
    model_derived_release_depth_cm: float | None = None
    model_derived_volume_gt_m3: float | None = None
    measurement_provenance_note: str = "UNREPORTED_NULL"


class EventTerrainMatchContract(_StrictModel):
    """Read-only terrain matching against AV-1R DEM & WorldCover artifacts."""

    match_id: str
    event_id: str
    coverage_status: TerrainCoverageMatchStatus
    dem_tile_id: str | None = None
    release_terrain_eligible: bool = False
    site_elevation_m: float | None = None
    release_slope_deg: float | None = None
    release_aspect_deg: float | None = None
    release_tri_m: float | None = None
    release_profile_curvature_m_inv: float | None = None
    release_plan_curvature_m_inv: float | None = None
    site_local_slope_deg: float | None = None
    site_local_tri_m: float | None = None
    land_cover_class_code: int | None = None
    land_cover_class_name: str | None = None
    spatial_support_note: str

    @model_validator(mode="after")
    def _enforce_release_vs_impact_separation(self) -> EventTerrainMatchContract:
        if not self.release_terrain_eligible and (
            self.release_slope_deg is not None
            or self.release_aspect_deg is not None
            or self.release_tri_m is not None
        ):
            raise ValueError(
                "Release terrain features MUST be NULL when release_terrain_eligible is False "
                "(e.g. POINT_IMPACT or SETTLEMENT_CENTROID)"
            )
        return self


def evaluate_all_training_targets(
    event: CanonicalAvalancheEventContract,
) -> dict[str, dict[str, Any]]:
    """Evaluate training eligibility independently for all 3 AV-0R/AV-2 target problems."""
    out: dict[str, dict[str, Any]] = {}
    for target in ALL_TRAINING_TARGETS:
        # Build a target-specific view preserving all event fields
        candidate = event.model_copy(
            update={"training_target_problem": target, "training_label_eligible": False}
        )
        eligible, reason = evaluate_event_training_eligibility(candidate)
        reasons_list = (
            [r.strip() for r in reason.split(";") if r.strip()]
            if isinstance(reason, str)
            else list(reason)
        )
        out[target] = {
            "target_problem": target,
            "eligible": eligible,
            "rejection_reasons": [] if eligible else reasons_list,
        }
    return out


def build_canonical_event_from_fields(
    *,
    event_id: str,
    source_record_id: str,
    source_revision: str,
    source_license_cleared_for_training: bool,
    event_time_utc: datetime | None,
    event_time_precision: EventTimePrecision,
    event_date_local: str | None = None,
    time_interval_start: datetime | None = None,
    time_interval_end: datetime | None = None,
    timezone_evidence: str | None = None,
    relative_event_order: int | None = None,
    source_reported_time_text: str | None = None,
    event_year: int | None,
    event_month: int | None,
    event_season_label: str | None,
    geometry_type: AvalancheGeometryType,
    latitude_deg: float | None,
    longitude_deg: float | None,
    uncertainty_radius_m: float | None,
    uncertainty_band: Literal[
        "SUB_50M",
        "M_50_TO_500",
        "M_500_TO_5000",
        "DISTRICT_OR_VALLEY",
        "PROVINCE_ONLY",
        "UNKNOWN",
    ],
    coordinate_basis: str,
    avalanche_type: AvalancheType,
    trigger_type: AvalancheTriggerType,
    impacts: DocumentedAvalancheImpactContract,
    evidence_status: EventEvidenceStatus,
    province_code: str,
) -> CanonicalAvalancheEventContract:
    """Construct a strictly validated AV-0R/AV-2 CanonicalAvalancheEventContract."""
    return CanonicalAvalancheEventContract(
        event_id=event_id,
        source_record_id=source_record_id,
        source_revision=source_revision,
        source_license_cleared_for_training=source_license_cleared_for_training,
        event_time_utc=event_time_utc,
        event_date_local=event_date_local,
        event_time_precision=event_time_precision,
        time_interval_start=time_interval_start,
        time_interval_end=time_interval_end,
        timezone_evidence=timezone_evidence,
        relative_event_order=relative_event_order,
        source_reported_time_text=source_reported_time_text,
        event_year=event_year,
        event_month=event_month,
        event_season_label=event_season_label,
        geometry_type=geometry_type,
        latitude_deg=latitude_deg,
        longitude_deg=longitude_deg,
        has_verified_polygon_geometry=False,
        geometry_wkt_or_uri=None,
        geometry_sha256=None,
        location_uncertainty=LocationUncertaintyContract(
            uncertainty_radius_m=uncertainty_radius_m,
            uncertainty_band=uncertainty_band,
            coordinate_basis=coordinate_basis,
        ),
        avalanche_type=avalanche_type,
        trigger_type=trigger_type,
        documented_impacts=impacts,
        evidence_status=evidence_status,
        province_code=province_code,
        training_target_problem="DYNAMIC_HAZARD_TIMING",
        training_label_eligible=False,
        is_synthetic=False,
    )
