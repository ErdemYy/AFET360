"""Deterministic synthetic wildfire dataset fixture covering all 15 WF-4B-PREP scenarios.

Strictly isolated from real scientific archives (`DataOrigin.SYNTHETIC`).
Synthetic target counts are NEVER Muğla real fire statistics.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
import random
from uuid import NAMESPACE_URL, UUID, uuid5

from afet360_api.science.common import DataOrigin
from afet360_api.science.forecasts import ForecastHorizon
from afet360_api.science.observations import CoverageStatus

from .contracts import (
    AggregationMethod,
    ExperimentClass,
    FeatureObservation,
    FeatureVector,
    MissingReason,
    TargetClusterRecord,
    TrainingSampleCandidate,
)
from .engineering import (
    WORLDCOVER_2021_PUBLISHED_AT,
    build_spatial_alignment_record,
    compute_circular_aspect_stats,
    compute_seasonality_features,
    compute_worldcover_fractions,
)
from .labeling import (
    OutcomeCoverageEvidence,
    RawThermalDetection,
    build_target_clusters,
    evaluate_label_eligibility,
)

SYNTHETIC_DATASET_VERSION = "wf-4b-prep.synthetic.v1"


@dataclass(frozen=True)
class SyntheticCell:
    cell_id: UUID
    parent_10km_cell_id: UUID
    cell_key: str
    resolution_m: int
    spatial_block: str
    is_coastal_low_pixel: bool


@dataclass(frozen=True)
class SyntheticWildfireFixture:
    seed: int
    cells: tuple[SyntheticCell, ...]
    parent_cell_to_block: dict[UUID, str]
    candidates: tuple[TrainingSampleCandidate, ...]
    feature_vectors: tuple[FeatureVector, ...]
    clusters: tuple[TargetClusterRecord, ...]
    duplicate_detections_removed: int
    scenario_sample_ids: dict[str, UUID]
    train_end: datetime
    val_end: datetime


def _det_uuid(key: str) -> UUID:
    return uuid5(NAMESPACE_URL, f"afet360:wf4b-prep:synthetic:{key}")


def generate_synthetic_wildfire_fixture(
    *,
    seed: int = 42,
    experiment_class: ExperimentClass = ExperimentClass.RETROSPECTIVE_EXPLANATORY,
    include_leakage_scenarios: bool = False,
) -> SyntheticWildfireFixture:
    """Generate a deterministic 16-cell, 60-day, 24/48/72h synthetic wildfire fixture.

    Covers all 15 required scenarios:
      1. Full valid positive candidate
      2. Full-coverage observed-no-target candidate
      3. Unknown coverage
      4. No satellite overpass period
      5. Cloudy observation
      6. Low-pixel coastal coverage rejection
      7. Partial outcome window
      8. Future feature leakage (when `include_leakage_scenarios=True`)
      9. Missing NDVI (cloud / fill rejected)
     10. ERA5 strict-as-of violation (when `include_leakage_scenarios=True`)
     11. Train/val/test boundary outcome overflow
     12. Spatial block overlap / buffer
     13. Duplicate source revision detection deduplication
     14. Missing meteorological accumulation interval
     15. UNKNOWN record ineligible for negative label
    """
    rng = random.Random(seed)
    blocks = ("BLK_TRAIN_W", "BLK_TRAIN_C", "BLK_BUFFER", "BLK_VAL_E", "BLK_TEST_S")
    cells: list[SyntheticCell] = []
    parent_map: dict[UUID, str] = {}

    for idx in range(16):
        block = blocks[idx % len(blocks)]
        cid = _det_uuid(f"cell-10km-{idx:02d}")
        cells.append(
            SyntheticCell(
                cell_id=cid,
                parent_10km_cell_id=cid,
                cell_key=f"syn-10km-{idx:02d}",
                resolution_m=10000,
                spatial_block=block,
                is_coastal_low_pixel=(idx in {14, 15}),
            )
        )
        parent_map[cid] = block

    base_start = datetime(2023, 6, 1, 6, 0, tzinfo=UTC)
    train_end = base_start + timedelta(days=35)
    val_end = base_start + timedelta(days=48)
    rev_era5 = _det_uuid("rev-era5-v1")
    rev_vnp = _det_uuid("rev-vnp13a1-v1")
    rev_dem = _det_uuid("rev-dem-v1")
    rev_wc = _det_uuid("rev-wc2021-v1")
    rev_viirs = _det_uuid("rev-viirs-v1")

    # Scenario 13: Duplicate source revision detection in raw thermal detections
    raw_detections = [
        RawThermalDetection(
            observation_id=_det_uuid("det-001"),
            source_revision_id=rev_viirs,
            external_id="SYN-DET-001",
            cell_id=cells[0].cell_id,
            observed_at=base_start + timedelta(days=5, hours=6),
            spatial_cluster_key="SYN_CLUST_001",
        ),
        RawThermalDetection(
            observation_id=_det_uuid("det-001-dup"),
            source_revision_id=rev_viirs,
            external_id="SYN-DET-001",  # exact duplicate (source_revision_id, external_id)
            cell_id=cells[0].cell_id,
            observed_at=base_start + timedelta(days=5, hours=6),
            spatial_cluster_key="SYN_CLUST_001",
        ),
        RawThermalDetection(
            observation_id=_det_uuid("det-002"),
            source_revision_id=rev_viirs,
            external_id="SYN-DET-002",
            cell_id=cells[1].cell_id,
            observed_at=train_end - timedelta(hours=12),
            spatial_cluster_key="SYN_CLUST_BOUNDARY",
        ),
        RawThermalDetection(
            observation_id=_det_uuid("det-003"),
            source_revision_id=rev_viirs,
            external_id="SYN-DET-003",
            cell_id=cells[3].cell_id,
            observed_at=base_start + timedelta(days=42, hours=8),
            spatial_cluster_key="SYN_CLUST_VAL",
        ),
        RawThermalDetection(
            observation_id=_det_uuid("det-004"),
            source_revision_id=rev_viirs,
            external_id="SYN-DET-004",
            cell_id=cells[4].cell_id,
            observed_at=base_start + timedelta(days=54, hours=4),
            spatial_cluster_key="SYN_CLUST_TEST",
        ),
    ]
    clusters, dup_removed = build_target_clusters(raw_detections)

    wc_fracs = compute_worldcover_fractions(
        {10: 520, 20: 180, 30: 120, 40: 90, 50: 30, 60: 40, 80: 20}
    )
    northness, eastness, _ = compute_circular_aspect_stats([355.0, 5.0, 2.0])
    met_align = build_spatial_alignment_record(
        source_crs="EPSG:4326",
        source_resolution="0.25 deg (~28 km)",
        target_resolution_m=10000,
        variable_kind="CONTINUOUS",
        aggregation_method=AggregationMethod.BILINEAR_CONTINUOUS,
        weighting_method="bilinear_4pt",
        valid_area_m2=100_000_000.0,
        coverage_fraction=1.0,
    )

    candidates: list[TrainingSampleCandidate] = []
    vectors: list[FeatureVector] = []
    scenario_ids: dict[str, UUID] = {}

    # Sample issue days spanning the 60-day range (every 5 days + boundary day 34)
    issue_days = (5, 10, 15, 20, 25, 30, 34, 38, 42, 47, 52, 54)
    horizons = (ForecastHorizon.HOURS_24, ForecastHorizon.HOURS_48, ForecastHorizon.HOURS_72)

    for day_offset in issue_days:
        issue_time = base_start + timedelta(days=day_offset)
        season = compute_seasonality_features(issue_time)
        for cell_idx, cell in enumerate(cells[:8]):
            for horizon in horizons:
                sid = _det_uuid(f"sample-{cell.cell_key}-d{day_offset}-h{int(horizon)}")
                outcome_start = issue_time
                outcome_end = issue_time + timedelta(hours=int(horizon))

                # Default clean full coverage
                cov = OutcomeCoverageEvidence(
                    coverage_status=CoverageStatus.SUFFICIENT,
                    temporal_completeness_verified=True,
                    pass_count=4,
                    valid_pixel_count=220,
                    fire_mask_valid=True,
                    cloud_fraction=0.05,
                    spatial_coverage_fraction=0.96,
                    acquisition_complete=True,
                )

                # Inject explicit deterministic edge scenarios
                if day_offset == 5 and cell_idx == 0 and horizon == ForecastHorizon.HOURS_24:
                    scenario_ids["01_valid_positive"] = sid
                elif day_offset == 10 and cell_idx == 1 and horizon == ForecastHorizon.HOURS_24:
                    scenario_ids["02_valid_observed_no_target"] = sid
                elif day_offset == 15 and cell_idx == 2 and horizon == ForecastHorizon.HOURS_24:
                    cov = OutcomeCoverageEvidence(
                        coverage_status=CoverageStatus.UNKNOWN,
                        temporal_completeness_verified=False,
                        pass_count=0,
                        valid_pixel_count=0,
                        fire_mask_valid=False,
                        cloud_fraction=None,
                        spatial_coverage_fraction=None,
                        acquisition_complete=False,
                    )
                    scenario_ids["03_unknown_coverage"] = sid
                    scenario_ids["15_unknown_ineligible_negative"] = sid
                elif day_offset == 15 and cell_idx == 3 and horizon == ForecastHorizon.HOURS_24:
                    cov = OutcomeCoverageEvidence(
                        coverage_status=CoverageStatus.NO_OPPORTUNITY,
                        temporal_completeness_verified=True,
                        pass_count=0,
                        valid_pixel_count=0,
                        fire_mask_valid=False,
                        cloud_fraction=None,
                        spatial_coverage_fraction=0.0,
                        acquisition_complete=True,
                    )
                    scenario_ids["04_no_overpass"] = sid
                elif day_offset == 20 and cell_idx == 4 and horizon == ForecastHorizon.HOURS_24:
                    cov = OutcomeCoverageEvidence(
                        coverage_status=CoverageStatus.INSUFFICIENT,
                        temporal_completeness_verified=True,
                        pass_count=3,
                        valid_pixel_count=180,
                        fire_mask_valid=True,
                        cloud_fraction=0.72,
                        spatial_coverage_fraction=0.90,
                        acquisition_complete=True,
                    )
                    scenario_ids["05_cloudy_observation"] = sid
                elif day_offset == 20 and cell_idx == 5 and horizon == ForecastHorizon.HOURS_24:
                    cov = OutcomeCoverageEvidence(
                        coverage_status=CoverageStatus.INSUFFICIENT,
                        temporal_completeness_verified=True,
                        pass_count=4,
                        valid_pixel_count=18,  # < 50 threshold (33 low-pixel coastal cell rule)
                        fire_mask_valid=True,
                        cloud_fraction=0.02,
                        spatial_coverage_fraction=0.35,
                        acquisition_complete=True,
                        low_pixel_coastal_rejected=True,
                    )
                    scenario_ids["06_low_pixel_coastal"] = sid
                elif day_offset == 25 and cell_idx == 6 and horizon == ForecastHorizon.HOURS_72:
                    cov = OutcomeCoverageEvidence(
                        coverage_status=CoverageStatus.SUFFICIENT,
                        temporal_completeness_verified=False,
                        pass_count=4,
                        valid_pixel_count=200,
                        fire_mask_valid=True,
                        cloud_fraction=0.05,
                        spatial_coverage_fraction=0.92,
                        acquisition_complete=True,
                        partial_window_block=True,
                    )
                    scenario_ids["07_partial_outcome_window"] = sid
                elif day_offset == 34 and cell_idx == 1 and horizon == ForecastHorizon.HOURS_72:
                    scenario_ids["11_boundary_outcome_overflow"] = sid

                label_dec = evaluate_label_eligibility(
                    sample_id=sid,
                    cell_id=cell.cell_id,
                    outcome_start=outcome_start,
                    outcome_end=outcome_end,
                    coverage=cov,
                    clusters=clusters,
                )

                t2m_val = round(26.0 + rng.uniform(-3.0, 9.0), 3)
                ndvi_val: float | None = round(0.45 + rng.uniform(-0.15, 0.25), 4)
                ndvi_missing: MissingReason | None = None
                apcp_val: float | None = round(rng.uniform(0.0, 4.0), 3)
                apcp_missing: MissingReason | None = None

                # Scenario 9: Missing NDVI (cloud contamination)
                if day_offset == 25 and cell_idx == 0 and horizon == ForecastHorizon.HOURS_24:
                    ndvi_val = None
                    ndvi_missing = MissingReason.CLOUD_CONTAMINATION
                    scenario_ids["09_missing_ndvi"] = sid

                # Scenario 14: Missing meteorological accumulation interval
                if day_offset == 30 and cell_idx == 2 and horizon == ForecastHorizon.HOURS_48:
                    apcp_val = None
                    apcp_missing = MissingReason.MISSING_SOURCE_OBSERVATION
                    scenario_ids["14_missing_met_accumulation"] = sid

                obs_list = [
                    FeatureObservation(
                        feature_id="era5_t2m_mean_24h",
                        cell_id=cell.cell_id,
                        value=t2m_val,
                        source_dataset="open_meteo_era5_reanalysis",
                        source_revision_id=rev_era5,
                        data_origin=(
                            DataOrigin.REANALYSIS
                            if include_leakage_scenarios
                            and experiment_class == ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH
                            else DataOrigin.SYNTHETIC
                        ),
                        valid_start=issue_time - timedelta(hours=24),
                        valid_end=(
                            issue_time + timedelta(hours=12)
                            if include_leakage_scenarios
                            and day_offset == 10
                            and cell_idx == 0
                            and horizon == ForecastHorizon.HOURS_24
                            else issue_time
                        ),
                        availability_evidence="REANALYSIS_RETROSPECTIVE",
                        spatial_alignment=met_align,
                    ),
                    FeatureObservation(
                        feature_id="vnp13a1_ndvi_latest",
                        cell_id=cell.cell_id,
                        value=ndvi_val,
                        missing_reason=ndvi_missing,
                        source_dataset="nasa_vnp13a1_v002",
                        source_revision_id=rev_vnp,
                        data_origin=DataOrigin.SYNTHETIC,
                        valid_start=issue_time - timedelta(days=20),
                        valid_end=issue_time - timedelta(days=4),
                        published_at=issue_time - timedelta(days=2),
                        availability_evidence="VERIFIED_PUBLICATION_PROOF",
                    ),
                    FeatureObservation(
                        feature_id="wc2021_tree_cover_frac",
                        cell_id=cell.cell_id,
                        value=wc_fracs["wc2021_tree_cover_frac"],
                        source_dataset="esa_worldcover_2021_v200",
                        source_revision_id=rev_wc,
                        data_origin=DataOrigin.SYNTHETIC,
                        valid_start=datetime(2021, 1, 1, tzinfo=UTC),
                        valid_end=datetime(2021, 12, 31, 23, 59, tzinfo=UTC),
                        published_at=WORLDCOVER_2021_PUBLISHED_AT,
                        availability_evidence="STATIC_PRODUCT_PUBLICATION",
                        temporal_window_mode="STATIC",
                    ),
                ]
                if include_leakage_scenarios and day_offset == 10 and cell_idx == 0 and horizon == ForecastHorizon.HOURS_24:
                    scenario_ids["08_future_feature_leakage"] = sid
                if include_leakage_scenarios and experiment_class == ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH and "10_era5_strict_as_of_violation" not in scenario_ids:
                    scenario_ids["10_era5_strict_as_of_violation"] = sid

                vals: dict[str, float | None] = {
                    "era5_t2m_mean_24h": t2m_val,
                    "era5_precip_sum_24h": apcp_val,
                    "vnp13a1_ndvi_latest": ndvi_val,
                    "dem_aspect_northness": northness,
                    "dem_aspect_eastness": eastness,
                    "wc2021_tree_cover_frac": wc_fracs["wc2021_tree_cover_frac"],
                    "season_doy_sin": season["season_doy_sin"],
                    "season_doy_cos": season["season_doy_cos"],
                }
                mask = {k: (v is None) for k, v in vals.items()}
                reasons_map: dict[str, MissingReason | None] = {k: None for k in vals}
                reasons_map["vnp13a1_ndvi_latest"] = ndvi_missing
                reasons_map["era5_precip_sum_24h"] = apcp_missing

                vectors.append(
                    FeatureVector(
                        sample_id=sid,
                        cell_id=cell.cell_id,
                        forecast_issue_time=issue_time,
                        horizon=horizon,
                        values=vals,
                        missingness_mask=mask,
                        missing_reasons=reasons_map,
                        observations=tuple(obs_list),
                    )
                )
                candidates.append(
                    TrainingSampleCandidate(
                        sample_id=sid,
                        grid_id="mugla-synthetic-10km-v1",
                        cell_id=cell.cell_id,
                        grid_resolution_m=10000,
                        parent_10km_cell_id=cell.parent_10km_cell_id,
                        aoi_version="1",
                        forecast_issue_time=issue_time,
                        horizon=horizon,
                        feature_history_start=issue_time - timedelta(days=30),
                        feature_history_end=issue_time,
                        outcome_start=outcome_start,
                        outcome_end=outcome_end,
                        source_revision_ids=(rev_era5, rev_vnp, rev_dem, rev_wc, rev_viirs),
                        experiment_class=experiment_class,
                        data_origin=DataOrigin.SYNTHETIC,
                        feature_eligible=(apcp_val is not None),
                        label_decision=label_dec,
                        exclusion_reasons=(
                            ("missing_met_accumulation_interval",) if apcp_val is None else ()
                        ),
                        dataset_version=SYNTHETIC_DATASET_VERSION,
                    )
                )

    return SyntheticWildfireFixture(
        seed=seed,
        cells=tuple(cells),
        parent_cell_to_block=parent_map,
        candidates=tuple(candidates),
        feature_vectors=tuple(vectors),
        clusters=tuple(clusters),
        duplicate_detections_removed=dup_removed,
        scenario_sample_ids=scenario_ids,
        train_end=train_end,
        val_end=val_end,
    )
