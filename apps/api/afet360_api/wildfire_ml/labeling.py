"""Target hotspot cluster builder and fail-closed label eligibility engine (WF-4B-PREP)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import NAMESPACE_URL, UUID, uuid5

from afet360_api.science.observations import CoverageStatus, ObservationLabel

from .contracts import LabelEligibilityDecision, TargetClusterRecord

LABEL_POLICY_VERSION = "wf-4b-prep.label-policy.v1"
DEFAULT_MIN_VALID_PIXEL_THRESHOLD = 50
DEFAULT_MIN_SPATIAL_COVERAGE_FRACTION = 0.70
DEFAULT_MAX_CLOUD_FRACTION = 0.25


@dataclass(frozen=True)
class RawThermalDetection:
    observation_id: UUID
    source_revision_id: UUID
    external_id: str
    cell_id: UUID
    observed_at: datetime
    spatial_cluster_key: str
    confidence_code: str = "nominal"
    is_non_wildfire_source: bool = False


@dataclass(frozen=True)
class OutcomeCoverageEvidence:
    coverage_status: CoverageStatus
    temporal_completeness_verified: bool
    pass_count: int
    valid_pixel_count: int
    fire_mask_valid: bool
    cloud_fraction: float | None
    spatial_coverage_fraction: float | None
    acquisition_complete: bool
    partial_window_block: bool = False
    low_pixel_coastal_rejected: bool = False


def build_target_clusters(
    detections: list[RawThermalDetection],
    *,
    protocol_version: str = LABEL_POLICY_VERSION,
) -> tuple[list[TargetClusterRecord], int]:
    """Group deduplicated thermal detections into deterministic scientific TargetClusterRecords.

    Protects against duplicate source revisions / external IDs and explicitly preserves
    `independent_fire_event_claim = False`.
    """
    seen_keys: set[tuple[UUID, str]] = set()
    duplicates_removed = 0
    grouped: dict[str, list[RawThermalDetection]] = {}

    for det in sorted(detections, key=lambda d: (d.observed_at, str(d.observation_id))):
        dedup_key = (det.source_revision_id, det.external_id)
        if dedup_key in seen_keys:
            duplicates_removed += 1
            continue
        seen_keys.add(dedup_key)
        if det.is_non_wildfire_source:
            continue
        grouped.setdefault(det.spatial_cluster_key, []).append(det)

    clusters: list[TargetClusterRecord] = []
    for cluster_key, members in sorted(grouped.items()):
        obs_ids = tuple(m.observation_id for m in members)
        cell_ids = tuple(dict.fromkeys(m.cell_id for m in members))
        rev_ids = tuple(dict.fromkeys(m.source_revision_id for m in members))
        first_obs = min(m.observed_at for m in members)
        last_obs = max(m.observed_at for m in members)
        cluster_uuid = uuid5(
            NAMESPACE_URL,
            f"afet360:wildfire:target-cluster:{protocol_version}:{cluster_key}:{first_obs.isoformat()}",
        )
        clusters.append(
            TargetClusterRecord(
                cluster_id=cluster_uuid,
                protocol_version=protocol_version,
                spatial_cluster_id=cluster_key,
                first_observed_at=first_obs,
                last_observed_at=last_obs,
                cell_ids=cell_ids,
                observation_ids=obs_ids,
                source_revision_ids=rev_ids,
                provenance_note=(
                    f"VIIRS thermal hotspot cluster ({len(obs_ids)} detections); "
                    "not claimed as an independent physical fire ignition event."
                ),
            )
        )
    return clusters, duplicates_removed


def evaluate_label_eligibility(
    *,
    sample_id: UUID,
    cell_id: UUID,
    outcome_start: datetime,
    outcome_end: datetime,
    coverage: OutcomeCoverageEvidence,
    clusters: list[TargetClusterRecord],
    min_pixel_threshold: int = DEFAULT_MIN_VALID_PIXEL_THRESHOLD,
    min_spatial_coverage: float = DEFAULT_MIN_SPATIAL_COVERAGE_FRACTION,
    max_cloud_fraction: float = DEFAULT_MAX_CLOUD_FRACTION,
) -> LabelEligibilityDecision:
    """Assign fail-closed scientific outcome label for `[outcome_start, outcome_end)`.

    Rules:
    - Target clusters whose `first_observed_at` falls in `[outcome_start, outcome_end)`
      and touch `cell_id` yield `ObservationLabel.POSITIVE`.
    - `ObservationLabel.OBSERVED_NEGATIVE` is ONLY permitted when ALL 8 negative-label
      protection gates pass simultaneously and `partial_window_block=False`.
    - `UNKNOWN`, `NO_OPPORTUNITY`, `INSUFFICIENT`, partial blocks, cloudy cells, and
      low-pixel coastal cells are NEVER converted into negative labels.
    """
    matching_clusters = tuple(
        c.cluster_id
        for c in clusters
        if cell_id in c.cell_ids and outcome_start <= c.first_observed_at < outcome_end
    )
    reasons: list[str] = []

    negative_blocked = False
    if coverage.partial_window_block or not coverage.temporal_completeness_verified:
        negative_blocked = True
        reasons.append("partial_or_incomplete_outcome_temporal_window")
    if not coverage.acquisition_complete:
        negative_blocked = True
        reasons.append("incomplete_acquisition_records")
    if coverage.low_pixel_coastal_rejected or coverage.valid_pixel_count < min_pixel_threshold:
        negative_blocked = True
        reasons.append("insufficient_valid_pixel_support")
    if not coverage.fire_mask_valid:
        negative_blocked = True
        reasons.append("invalid_or_missing_fire_mask")
    if coverage.pass_count <= 0:
        negative_blocked = True
        reasons.append("no_valid_satellite_overpass")
    if coverage.cloud_fraction is None or coverage.cloud_fraction > max_cloud_fraction:
        negative_blocked = True
        reasons.append("cloud_contamination_or_unknown_cloud_mask")
    if (
        coverage.spatial_coverage_fraction is None
        or coverage.spatial_coverage_fraction < min_spatial_coverage
    ):
        negative_blocked = True
        reasons.append("insufficient_spatial_coverage_fraction")

    if matching_clusters:
        return LabelEligibilityDecision(
            sample_id=sample_id,
            outcome_start=outcome_start,
            outcome_end=outcome_end,
            coverage_status=coverage.coverage_status,
            label=ObservationLabel.POSITIVE,
            negative_label_generation_blocked=negative_blocked,
            temporal_completeness_verified=coverage.temporal_completeness_verified,
            pass_count=coverage.pass_count,
            valid_pixel_count=coverage.valid_pixel_count,
            min_pixel_threshold=min_pixel_threshold,
            fire_mask_valid=coverage.fire_mask_valid,
            cloud_fraction=coverage.cloud_fraction,
            spatial_coverage_fraction=coverage.spatial_coverage_fraction,
            acquisition_complete=coverage.acquisition_complete,
            target_cluster_ids=matching_clusters,
            reasons=tuple(reasons) if reasons else ("eligible_target_cluster_observed",),
        )

    if coverage.coverage_status == CoverageStatus.UNKNOWN:
        reasons.append("coverage_status_unknown")
        label = ObservationLabel.UNKNOWN
        negative_blocked = True
    elif coverage.coverage_status == CoverageStatus.NO_OPPORTUNITY:
        reasons.append("no_observation_opportunity")
        label = ObservationLabel.UNKNOWN
        negative_blocked = True
    elif coverage.coverage_status == CoverageStatus.INSUFFICIENT or negative_blocked:
        label = ObservationLabel.INSUFFICIENT_OBSERVATION
        negative_blocked = True
    else:
        label = ObservationLabel.OBSERVED_NEGATIVE
        reasons.append("verified_full_coverage_observed_no_target")

    return LabelEligibilityDecision(
        sample_id=sample_id,
        outcome_start=outcome_start,
        outcome_end=outcome_end,
        coverage_status=coverage.coverage_status,
        label=label,
        negative_label_generation_blocked=negative_blocked,
        temporal_completeness_verified=coverage.temporal_completeness_verified,
        pass_count=coverage.pass_count,
        valid_pixel_count=coverage.valid_pixel_count,
        min_pixel_threshold=min_pixel_threshold,
        fire_mask_valid=coverage.fire_mask_valid,
        cloud_fraction=coverage.cloud_fraction,
        spatial_coverage_fraction=coverage.spatial_coverage_fraction,
        acquisition_complete=coverage.acquisition_complete,
        target_cluster_ids=(),
        reasons=tuple(dict.fromkeys(reasons)),
    )
