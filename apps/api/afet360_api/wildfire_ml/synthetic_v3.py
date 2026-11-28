"""Versioned 5-Partition Synthetic Evaluation Fixture v3 (`wf-4d-prep.synthetic-evaluation.v3`).

Preserves WF-4B-PREP v1 (`synthetic.py`, 288 candidates) and WF-4C-PREP v2 (`synthetic_v2.py`) untouched.
Provides strictly separated, leakage-free partitions with horizon purge and cluster integrity:
  1. TRAIN (2021-2022)
  2. MODEL_SELECTION_VALIDATION (2023 early) — early stopping / model selection only
  3. CALIBRATION (2023 late) — post-hoc Platt/Isotonic calibration fit only
  4. THRESHOLD_SELECTION (2024 early) — calibration selection & decision threshold only
  5. HELD_OUT_TEST (2024 late, with mild distribution shift) — frozen final evaluation only

Also provides a separate spatial-block holdout mapping (with geographic buffer block) for
unseen-region generalization testing. Strictly `DataOrigin.SYNTHETIC`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import math
import random
from uuid import NAMESPACE_URL, UUID, uuid5

from afet360_api.science.common import DataOrigin
from afet360_api.science.forecasts import ForecastHorizon
from afet360_api.science.observations import CoverageStatus

from .contracts import (
    ExperimentClass,
    FeatureObservation,
    FeatureVector,
    MissingReason,
    TargetClusterRecord,
    TrainingSampleCandidate,
)
from .engineering import WORLDCOVER_2021_PUBLISHED_AT, compute_seasonality_features
from .evaluation_contracts import EvaluationPartition
from .labeling import (
    OutcomeCoverageEvidence,
    RawThermalDetection,
    build_target_clusters,
    evaluate_label_eligibility,
)
from .synthetic_v2 import SYNTHETIC_V2_FEATURE_ORDER

SYNTHETIC_EVAL_FIXTURE_V3_VERSION = "wf-4d-prep.synthetic-evaluation.v3"


@dataclass(frozen=True)
class SyntheticV3Cell:
    cell_id: UUID
    parent_10km_cell_id: UUID
    cell_key: str
    spatial_block: str
    elevation_m: float
    slope_deg: float
    northness: float
    tree_frac: float
    shrub_frac: float
    is_coastal_low_pixel: bool
    spatial_risk_offset: float


@dataclass(frozen=True)
class SyntheticEvaluationFixtureV3:
    seed: int
    version: str
    cells: tuple[SyntheticV3Cell, ...]
    parent_cell_to_block: dict[UUID, str]
    feature_order: tuple[str, ...]
    candidates_by_horizon: dict[ForecastHorizon, tuple[TrainingSampleCandidate, ...]]
    vectors_by_horizon: dict[ForecastHorizon, tuple[FeatureVector, ...]]
    partitions_by_horizon: dict[ForecastHorizon, dict[UUID, EvaluationPartition]]
    temporal_block_by_sample: dict[UUID, str]
    spatial_block_by_cell: dict[UUID, str]
    clusters_by_id: dict[UUID, TargetClusterRecord]
    partition_boundaries: dict[str, datetime]
    dataset_checksum_by_horizon: dict[ForecastHorizon, str]


def _v3_uuid(key: str) -> UUID:
    return uuid5(NAMESPACE_URL, f"afet360:wf4d-prep:synthetic-v3:{key}")


def _sigmoid(x: float) -> float:
    if x >= 0.0:
        z = math.exp(-min(x, 60.0))
        return 1.0 / (1.0 + z)
    z = math.exp(max(x, -60.0))
    return z / (1.0 + z)


def generate_synthetic_evaluation_fixture_v3(
    *,
    seed: int = 2042,
    experiment_class: ExperimentClass = ExperimentClass.RETROSPECTIVE_EXPLANATORY,
) -> SyntheticEvaluationFixtureV3:
    """Generate deterministic 5-partition multi-season synthetic evaluation fixture v3."""
    rng = random.Random(seed)
    blocks = (
        "BLK_TRAIN_NW",
        "BLK_TRAIN_N",
        "BLK_TRAIN_NE",
        "BLK_BUFFER_C",
        "BLK_VAL_SW",
        "BLK_TEST_SE",
    )
    cells: list[SyntheticV3Cell] = []
    parent_map: dict[UUID, str] = {}
    spatial_map: dict[UUID, str] = {}

    for idx in range(24):
        block = blocks[idx % len(blocks)]
        cid = _v3_uuid(f"cell-{idx:02d}")
        elev = round(60.0 + (idx % 8) * 135.0 + rng.uniform(-18.0, 18.0), 2)
        slope = round(3.0 + (idx % 6) * 4.2 + rng.uniform(0.0, 2.0), 2)
        northness = round(math.cos(math.radians((idx * 43) % 360)), 4)
        tree = round(0.22 + 0.08 * (idx % 7), 4)
        shrub = round(min(0.42, 0.10 + 0.05 * ((idx + 1) % 5)), 4)
        spatial_offset = -0.30 + 0.14 * (idx % 6)
        cells.append(
            SyntheticV3Cell(
                cell_id=cid,
                parent_10km_cell_id=cid,
                cell_key=f"synv3-10km-{idx:02d}",
                spatial_block=block,
                elevation_m=elev,
                slope_deg=slope,
                northness=northness,
                tree_frac=tree,
                shrub_frac=shrub,
                is_coastal_low_pixel=(idx in {21, 22, 23}),
                spatial_risk_offset=spatial_offset,
            )
        )
        parent_map[cid] = block
        spatial_map[cid] = block

    # 50 issue dates spanning 2022-2025 (strictly after WorldCover 2021 valid_end) -> 5 disjoint partitions
    issue_dates: list[tuple[datetime, str]] = []
    # 1. TRAIN: 2022 (10 dates) + 2023 early-mid (10 dates) = 20 dates
    for step in range(10):
        dt = datetime(2022, 6, 1, 6, 0, tzinfo=UTC) + timedelta(days=step * 9)
        issue_dates.append((dt, f"TB_2022_{step // 2:02d}"))
    for step in range(10):
        dt = datetime(2023, 5, 10, 6, 0, tzinfo=UTC) + timedelta(days=step * 7)
        issue_dates.append((dt, f"TB_2023T_{step // 2:02d}"))
    train_end = datetime(2023, 7, 25, 0, 0, tzinfo=UTC)

    # 2. MODEL_SELECTION_VALIDATION: 2023 late (8 dates)
    for step in range(8):
        dt = datetime(2023, 8, 1, 6, 0, tzinfo=UTC) + timedelta(days=step * 6)
        issue_dates.append((dt, f"TB_2023V_{step // 2:02d}"))
    val_end = datetime(2023, 12, 31, 0, 0, tzinfo=UTC)

    # 3. CALIBRATION: 2024 early-mid (8 dates -> ~160+ eligible samples for Platt & Isotonic)
    for step in range(8):
        dt = datetime(2024, 5, 15, 6, 0, tzinfo=UTC) + timedelta(days=step * 6)
        issue_dates.append((dt, f"TB_2024C_{step // 2:02d}"))
    cal_end = datetime(2024, 7, 10, 0, 0, tzinfo=UTC)

    # 4. THRESHOLD_SELECTION: 2024 late (7 dates)
    for step in range(7):
        dt = datetime(2024, 7, 20, 6, 0, tzinfo=UTC) + timedelta(days=step * 6)
        issue_dates.append((dt, f"TB_2024R_{step // 2:02d}"))
    thr_end = datetime(2024, 12, 31, 0, 0, tzinfo=UTC)

    # 5. HELD_OUT_TEST: 2025 season (7 dates with 1-day overlapping windows + warming shift)
    test_offsets = (0, 1, 8, 9, 17, 25, 33)
    for idx_t, off in enumerate(test_offsets):
        dt = datetime(2025, 7, 1, 6, 0, tzinfo=UTC) + timedelta(days=off)
        issue_dates.append((dt, f"TB_2025H_{idx_t:02d}"))

    rev_era5 = _v3_uuid("rev-era5-v3")
    rev_vnp = _v3_uuid("rev-vnp13a1-v3")
    rev_dem = _v3_uuid("rev-dem-v3")
    rev_wc = _v3_uuid("rev-wc2021-v3")
    rev_viirs = _v3_uuid("rev-viirs-v3")

    state_map: dict[tuple[int, int], dict[str, float | None]] = {}
    missing_map: dict[tuple[int, int], dict[str, MissingReason | None]] = {}
    raw_detections: list[RawThermalDetection] = []
    det_counter = 0

    for d_idx, (issue_t, _) in enumerate(issue_dates):
        season = compute_seasonality_features(issue_t)
        shift_c = 1.5 if issue_t >= thr_end else 0.0
        for c_idx, cell in enumerate(cells):
            temp_c = round(
                24.5
                + 7.2 * max(0.0, -season["season_doy_cos"])
                + shift_c
                - 0.004 * cell.elevation_m
                + rng.gauss(0.0, 3.0),
                3,
            )
            rh_pct = round(
                max(
                    8.0, min(95.0, 55.0 - 1.15 * (temp_c - 22.0) + rng.gauss(0.0, 7.5))
                ),
                3,
            )
            wind_ms = round(max(0.4, 3.9 + rng.gauss(0.0, 2.1)), 3)
            precip_7d = round(max(0.0, rng.expovariate(0.38) - 1.1), 3)
            soil_m = round(
                max(
                    0.05,
                    min(
                        0.55,
                        0.23
                        - 0.004 * (temp_c - 20.0)
                        + 0.01 * precip_7d
                        + rng.gauss(0.0, 0.04),
                    ),
                ),
                4,
            )
            ndvi_true = round(
                max(
                    0.10,
                    min(
                        0.85,
                        0.24
                        + 0.54 * cell.tree_frac
                        + 0.20 * cell.shrub_frac
                        + rng.gauss(0.0, 0.05),
                    ),
                ),
                4,
            )
            prev_hotspots = float(
                rng.choices([0, 1, 2, 3], weights=[0.82, 0.10, 0.05, 0.03])[0]
            )
            prior_cov = round(max(0.35, min(1.0, 0.89 + rng.gauss(0.0, 0.07))), 4)

            ndvi_obs: float | None = ndvi_true
            ndvi_miss: MissingReason | None = None
            if rng.random() < 0.06:
                ndvi_obs = None
                ndvi_miss = MissingReason.CLOUD_CONTAMINATION

            precip_obs: float | None = precip_7d
            precip_miss: MissingReason | None = None
            if rng.random() < 0.04:
                precip_obs = None
                precip_miss = MissingReason.MISSING_SOURCE_OBSERVATION

            vals: dict[str, float | None] = {
                "era5_t2m_mean_24h": temp_c,
                "era5_rh2m_min_24h": rh_pct,
                "era5_wind_speed_mean_24h": wind_ms,
                "era5_precip_sum_7d": precip_obs,
                "era5_soil_moisture_mean_7d": soil_m,
                "vnp13a1_ndvi_latest": ndvi_obs,
                "dem_elevation_mean_m": cell.elevation_m,
                "dem_slope_mean_deg": cell.slope_deg,
                "dem_aspect_northness": cell.northness,
                "wc2021_tree_cover_frac": cell.tree_frac,
                "wc2021_shrubland_frac": cell.shrub_frac,
                "season_doy_sin": season["season_doy_sin"],
                "season_doy_cos": season["season_doy_cos"],
                "viirs_prev_hotspot_count_7d": prev_hotspots,
                "viirs_prior_coverage_fraction_7d": prior_cov,
            }
            reasons: dict[str, MissingReason | None] = {
                k: None for k in SYNTHETIC_V2_FEATURE_ORDER
            }
            reasons["vnp13a1_ndvi_latest"] = ndvi_miss
            reasons["era5_precip_sum_7d"] = precip_miss
            state_map[(d_idx, c_idx)] = vals
            missing_map[(d_idx, c_idx)] = reasons

            dry_heat = max(0.0, (temp_c - 26.5) / 5.5) * max(
                0.0, (44.0 - rh_pct) / 20.0
            )
            fuel = cell.tree_frac + 0.85 * cell.shrub_frac
            logit = (
                -2.30
                + 1.15 * dry_heat
                + 0.25 * (wind_ms - 3.8)
                - 0.25 * precip_7d
                - 2.1 * (soil_m - 0.19)
                + 1.15 * fuel
                + 0.30 * (prev_hotspots > 0)
                + cell.spatial_risk_offset
                + rng.gauss(0.0, 0.80)
            )
            if rng.random() < _sigmoid(logit):
                offset_h = rng.choice([5, 12, 20, 30, 42, 54, 64])
                det_counter += 1
                raw_detections.append(
                    RawThermalDetection(
                        observation_id=_v3_uuid(f"det-{det_counter:05d}"),
                        source_revision_id=rev_viirs,
                        external_id=f"SYNV3-DET-{det_counter:05d}",
                        cell_id=cell.cell_id,
                        observed_at=issue_t + timedelta(hours=offset_h),
                        spatial_cluster_key=f"SYNV3-CLUST-{d_idx:02d}-{c_idx:02d}",
                    )
                )

    clusters_list, _ = build_target_clusters(raw_detections)
    clusters_by_id = {c.cluster_id: c for c in clusters_list}

    candidates_by_horizon: dict[ForecastHorizon, list[TrainingSampleCandidate]] = {
        ForecastHorizon.HOURS_24: [],
        ForecastHorizon.HOURS_48: [],
        ForecastHorizon.HOURS_72: [],
    }
    vectors_by_horizon: dict[ForecastHorizon, list[FeatureVector]] = {
        ForecastHorizon.HOURS_24: [],
        ForecastHorizon.HOURS_48: [],
        ForecastHorizon.HOURS_72: [],
    }
    partitions_by_horizon: dict[ForecastHorizon, dict[UUID, EvaluationPartition]] = {
        ForecastHorizon.HOURS_24: {},
        ForecastHorizon.HOURS_48: {},
        ForecastHorizon.HOURS_72: {},
    }
    temporal_block_by_sample: dict[UUID, str] = {}

    for horizon in (
        ForecastHorizon.HOURS_24,
        ForecastHorizon.HOURS_48,
        ForecastHorizon.HOURS_72,
    ):
        cluster_owner: dict[UUID, EvaluationPartition] = {}
        for d_idx, (issue_t, tb_label) in enumerate(issue_dates):
            outcome_start = issue_t
            outcome_end = issue_t + timedelta(hours=int(horizon))
            for c_idx, cell in enumerate(cells):
                sid = _v3_uuid(f"sample-h{int(horizon)}-d{d_idx:02d}-c{c_idx:02d}")
                temporal_block_by_sample[sid] = tb_label

                if cell.is_coastal_low_pixel:
                    cov = OutcomeCoverageEvidence(
                        coverage_status=CoverageStatus.INSUFFICIENT,
                        temporal_completeness_verified=True,
                        pass_count=4,
                        valid_pixel_count=20,
                        fire_mask_valid=True,
                        cloud_fraction=0.05,
                        spatial_coverage_fraction=0.38,
                        acquisition_complete=True,
                        low_pixel_coastal_rejected=True,
                    )
                elif (d_idx + c_idx) % 21 == 0:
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
                elif (d_idx + c_idx) % 25 == 0:
                    cov = OutcomeCoverageEvidence(
                        coverage_status=CoverageStatus.INSUFFICIENT,
                        temporal_completeness_verified=True,
                        pass_count=3,
                        valid_pixel_count=170,
                        fire_mask_valid=True,
                        cloud_fraction=0.70,
                        spatial_coverage_fraction=0.86,
                        acquisition_complete=True,
                    )
                else:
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

                label_dec = evaluate_label_eligibility(
                    sample_id=sid,
                    cell_id=cell.cell_id,
                    outcome_start=outcome_start,
                    outcome_end=outcome_end,
                    coverage=cov,
                    clusters=clusters_list,
                )

                # Assign strict 5-partition chronological role with boundary purge & cluster protection
                if issue_t < train_end:
                    part = (
                        EvaluationPartition.PURGED_BUFFER
                        if outcome_end > train_end
                        else EvaluationPartition.TRAIN
                    )
                elif issue_t < val_end:
                    part = (
                        EvaluationPartition.PURGED_BUFFER
                        if outcome_end > val_end
                        else EvaluationPartition.MODEL_SELECTION_VALIDATION
                    )
                elif issue_t < cal_end:
                    part = (
                        EvaluationPartition.PURGED_BUFFER
                        if outcome_end > cal_end
                        else EvaluationPartition.CALIBRATION
                    )
                elif issue_t < thr_end:
                    part = (
                        EvaluationPartition.PURGED_BUFFER
                        if outcome_end > thr_end
                        else EvaluationPartition.THRESHOLD_SELECTION
                    )
                else:
                    part = EvaluationPartition.HELD_OUT_TEST

                if part != EvaluationPartition.PURGED_BUFFER:
                    conflict = any(
                        cluster_owner.get(cid) not in (None, part)
                        for cid in label_dec.target_cluster_ids
                    )
                    if conflict:
                        part = EvaluationPartition.PURGED_BUFFER
                    else:
                        for cid in label_dec.target_cluster_ids:
                            cluster_owner.setdefault(cid, part)

                partitions_by_horizon[horizon][sid] = part
                vals = state_map[(d_idx, c_idx)]
                reasons = missing_map[(d_idx, c_idx)]
                mask = {k: (vals[k] is None) for k in SYNTHETIC_V2_FEATURE_ORDER}

                obs = (
                    FeatureObservation(
                        feature_id="era5_t2m_mean_24h",
                        cell_id=cell.cell_id,
                        value=vals["era5_t2m_mean_24h"],
                        source_dataset="open_meteo_era5_reanalysis",
                        source_revision_id=rev_era5,
                        data_origin=DataOrigin.SYNTHETIC,
                        valid_start=issue_t - timedelta(hours=24),
                        valid_end=issue_t,
                        availability_evidence="REANALYSIS_RETROSPECTIVE",
                    ),
                    FeatureObservation(
                        feature_id="vnp13a1_ndvi_latest",
                        cell_id=cell.cell_id,
                        value=vals["vnp13a1_ndvi_latest"],
                        missing_reason=reasons["vnp13a1_ndvi_latest"],
                        source_dataset="nasa_vnp13a1_v002",
                        source_revision_id=rev_vnp,
                        data_origin=DataOrigin.SYNTHETIC,
                        valid_start=issue_t - timedelta(days=20),
                        valid_end=issue_t - timedelta(days=4),
                        published_at=issue_t - timedelta(days=2),
                        availability_evidence="VERIFIED_PUBLICATION_PROOF",
                    ),
                    FeatureObservation(
                        feature_id="wc2021_tree_cover_frac",
                        cell_id=cell.cell_id,
                        value=vals["wc2021_tree_cover_frac"],
                        source_dataset="esa_worldcover_2021_v200",
                        source_revision_id=rev_wc,
                        data_origin=DataOrigin.SYNTHETIC,
                        valid_start=datetime(2021, 1, 1, tzinfo=UTC),
                        valid_end=datetime(2021, 12, 31, 23, 59, tzinfo=UTC),
                        published_at=WORLDCOVER_2021_PUBLISHED_AT,
                        availability_evidence="STATIC_PRODUCT_PUBLICATION",
                        temporal_window_mode="STATIC",
                    ),
                    FeatureObservation(
                        feature_id="viirs_prior_coverage_fraction_7d",
                        cell_id=cell.cell_id,
                        value=vals["viirs_prior_coverage_fraction_7d"],
                        source_dataset="nasa_cmr_viirs_l2_catalog",
                        source_revision_id=rev_viirs,
                        data_origin=DataOrigin.SYNTHETIC,
                        valid_start=issue_t - timedelta(days=7),
                        valid_end=issue_t,
                        availability_evidence="VERIFIED_PUBLICATION_PROOF",
                    ),
                )
                vectors_by_horizon[horizon].append(
                    FeatureVector(
                        sample_id=sid,
                        cell_id=cell.cell_id,
                        forecast_issue_time=issue_t,
                        horizon=horizon,
                        values=dict(vals),
                        missingness_mask=mask,
                        missing_reasons=dict(reasons),
                        observations=obs,
                    )
                )
                candidates_by_horizon[horizon].append(
                    TrainingSampleCandidate(
                        sample_id=sid,
                        grid_id="mugla-synthetic-v3-10km",
                        cell_id=cell.cell_id,
                        grid_resolution_m=10000,
                        parent_10km_cell_id=cell.parent_10km_cell_id,
                        aoi_version="1",
                        forecast_issue_time=issue_t,
                        horizon=horizon,
                        feature_history_start=issue_t - timedelta(days=30),
                        feature_history_end=issue_t,
                        outcome_start=outcome_start,
                        outcome_end=outcome_end,
                        source_revision_ids=(
                            rev_era5,
                            rev_vnp,
                            rev_dem,
                            rev_wc,
                            rev_viirs,
                        ),
                        experiment_class=experiment_class,
                        data_origin=DataOrigin.SYNTHETIC,
                        feature_eligible=True,
                        label_decision=label_dec,
                        exclusion_reasons=(),
                        dataset_version=SYNTHETIC_EVAL_FIXTURE_V3_VERSION,
                    )
                )

    checksums: dict[ForecastHorizon, str] = {}
    for h, cands in candidates_by_horizon.items():
        checksums[h] = sha256(
            json.dumps(
                {
                    "version": SYNTHETIC_EVAL_FIXTURE_V3_VERSION,
                    "seed": seed,
                    "horizon": int(h),
                    "sample_ids": [str(c.sample_id) for c in cands],
                },
                sort_keys=True,
            ).encode("utf-8")
        ).hexdigest()

    return SyntheticEvaluationFixtureV3(
        seed=seed,
        version=SYNTHETIC_EVAL_FIXTURE_V3_VERSION,
        cells=tuple(cells),
        parent_cell_to_block=parent_map,
        feature_order=SYNTHETIC_V2_FEATURE_ORDER,
        candidates_by_horizon={h: tuple(v) for h, v in candidates_by_horizon.items()},
        vectors_by_horizon={h: tuple(v) for h, v in vectors_by_horizon.items()},
        partitions_by_horizon=partitions_by_horizon,
        temporal_block_by_sample=temporal_block_by_sample,
        spatial_block_by_cell=spatial_map,
        clusters_by_id=clusters_by_id,
        partition_boundaries={
            "train_end": train_end,
            "val_end": val_end,
            "cal_end": cal_end,
            "thr_end": thr_end,
        },
        dataset_checksum_by_horizon=checksums,
    )
