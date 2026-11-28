"""Versioned Synthetic Wildfire Model Fixture v2 (`wf-4c-prep.synthetic.v2`).

Preserves the WF-4B-PREP v1 fixture (`synthetic.py`, 288 candidates) untouched.
Designed for multi-horizon (24/48/72h) CPU smoke training across all 5 model families:
- 24 synthetic cells across 5 spatial blocks (including 1 buffer block & 3 coastal low-pixel cells)
- 2 synthetic fire seasons (2022-2024) with chronological distribution shift
- Controlled nonlinear feature-target hazard function + irreducible noise (NO artificial 1.0 perfection,
  NO direct label leakage into features)
- Realistic class imbalance (~12-18% positive among eligible samples), missing features (~6%),
  and invalid/cloudy/unknown coverage samples (never converted to negative labels)
- Strictly `DataOrigin.SYNTHETIC`; NEVER represents real Muğla wildfire statistics.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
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
from .engineering import (
    WORLDCOVER_2021_PUBLISHED_AT,
    compute_seasonality_features,
)
from .labeling import (
    OutcomeCoverageEvidence,
    RawThermalDetection,
    build_target_clusters,
    evaluate_label_eligibility,
)

SYNTHETIC_MODEL_FIXTURE_V2_VERSION = "wf-4c-prep.synthetic.v2"

SYNTHETIC_V2_FEATURE_ORDER: tuple[str, ...] = (
    "era5_t2m_mean_24h",
    "era5_rh2m_min_24h",
    "era5_wind_speed_mean_24h",
    "era5_precip_sum_7d",
    "era5_soil_moisture_mean_7d",
    "vnp13a1_ndvi_latest",
    "dem_elevation_mean_m",
    "dem_slope_mean_deg",
    "dem_aspect_northness",
    "wc2021_tree_cover_frac",
    "wc2021_shrubland_frac",
    "season_doy_sin",
    "season_doy_cos",
    "viirs_prev_hotspot_count_7d",
    "viirs_prior_coverage_fraction_7d",
)


@dataclass(frozen=True)
class SyntheticV2Cell:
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
class SyntheticModelFixtureV2:
    seed: int
    version: str
    cells: tuple[SyntheticV2Cell, ...]
    parent_cell_to_block: dict[UUID, str]
    feature_order: tuple[str, ...]
    candidates_by_horizon: dict[ForecastHorizon, tuple[TrainingSampleCandidate, ...]]
    vectors_by_horizon: dict[ForecastHorizon, tuple[FeatureVector, ...]]
    clusters: tuple[TargetClusterRecord, ...]
    train_end: datetime
    val_end: datetime


def _v2_uuid(key: str) -> UUID:
    return uuid5(NAMESPACE_URL, f"afet360:wf4c-prep:synthetic-v2:{key}")


def _sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def generate_synthetic_model_fixture_v2(
    *,
    seed: int = 1042,
    experiment_class: ExperimentClass = ExperimentClass.RETROSPECTIVE_EXPLANATORY,
) -> SyntheticModelFixtureV2:
    """Build deterministic multi-season synthetic fixture v2 with horizon-specific candidate sets."""
    rng = random.Random(seed)
    blocks = ("BLK_TRAIN_NW", "BLK_TRAIN_NE", "BLK_BUFFER_C", "BLK_VAL_SW", "BLK_TEST_SE")
    cells: list[SyntheticV2Cell] = []
    parent_map: dict[UUID, str] = {}

    for idx in range(24):
        block = blocks[idx % len(blocks)]
        cid = _v2_uuid(f"cell-{idx:02d}")
        elev = round(50.0 + (idx % 8) * 140.0 + rng.uniform(-20.0, 20.0), 2)
        slope = round(3.0 + (idx % 6) * 4.5 + rng.uniform(0.0, 2.0), 2)
        northness = round(math.cos(math.radians((idx * 47) % 360)), 4)
        tree = round(0.20 + 0.08 * (idx % 7), 4)
        shrub = round(min(0.45, 0.12 + 0.05 * ((idx + 2) % 5)), 4)
        spatial_offset = -0.35 + 0.15 * (idx % 5)
        cells.append(
            SyntheticV2Cell(
                cell_id=cid,
                parent_10km_cell_id=cid,
                cell_key=f"synv2-10km-{idx:02d}",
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

    # 30 issue dates across 2022, 2023, 2024 fire seasons (chronological train/val/test)
    issue_dates: list[datetime] = []
    # Train: 2022 (10 dates) + 2023 (8 dates) = 18 dates
    for step in range(10):
        issue_dates.append(datetime(2022, 6, 1, 6, 0, tzinfo=UTC) + timedelta(days=step * 9))
    for step in range(8):
        issue_dates.append(datetime(2023, 6, 5, 6, 0, tzinfo=UTC) + timedelta(days=step * 10))
    train_end = datetime(2023, 12, 31, 0, 0, tzinfo=UTC)
    # Validation: 2024 early-mid season (6 dates)
    for step in range(6):
        issue_dates.append(datetime(2024, 5, 15, 6, 0, tzinfo=UTC) + timedelta(days=step * 10))
    val_end = datetime(2024, 7, 25, 0, 0, tzinfo=UTC)
    # Test: 2024 late season with mild chronological warming shift (6 dates)
    for step in range(6):
        issue_dates.append(datetime(2024, 8, 1, 6, 0, tzinfo=UTC) + timedelta(days=step * 10))

    rev_era5 = _v2_uuid("rev-era5-v2")
    rev_vnp = _v2_uuid("rev-vnp13a1-v2")
    rev_dem = _v2_uuid("rev-dem-v2")
    rev_wc = _v2_uuid("rev-wc2021-v2")
    rev_viirs = _v2_uuid("rev-viirs-v2")

    # Pre-generate weather/vegetation state per (date_idx, cell_idx) and simulate synthetic detections
    state_map: dict[tuple[int, int], dict[str, float | None]] = {}
    missing_map: dict[tuple[int, int], dict[str, MissingReason | None]] = {}
    raw_detections: list[RawThermalDetection] = []
    det_counter = 0

    for d_idx, issue_t in enumerate(issue_dates):
        season = compute_seasonality_features(issue_t)
        year_shift = 1.6 if issue_t.year == 2024 and issue_t.month >= 8 else 0.0
        for c_idx, cell in enumerate(cells):
            temp_c = round(
                24.0 + 7.5 * max(0.0, -season["season_doy_cos"]) + year_shift
                - 0.004 * cell.elevation_m + rng.gauss(0.0, 3.2),
                3,
            )
            rh_pct = round(
                max(8.0, min(95.0, 56.0 - 1.15 * (temp_c - 22.0) + rng.gauss(0.0, 8.0))),
                3,
            )
            wind_ms = round(max(0.4, 3.8 + rng.gauss(0.0, 2.2)), 3)
            precip_7d = round(max(0.0, rng.expovariate(0.35) - 1.2), 3)
            soil_m = round(max(0.05, min(0.55, 0.24 - 0.004 * (temp_c - 20.0) + 0.01 * precip_7d + rng.gauss(0.0, 0.04))), 4)
            ndvi_true = round(max(0.10, min(0.85, 0.25 + 0.55 * cell.tree_frac + 0.2 * cell.shrub_frac + rng.gauss(0.0, 0.06))), 4)
            prev_hotspots = float(rng.choices([0, 1, 2, 4], weights=[0.84, 0.09, 0.05, 0.02])[0])
            prior_cov = round(max(0.30, min(1.0, 0.88 + rng.gauss(0.0, 0.08))), 4)

            # Controlled missingness (~6% cloud-contaminated NDVI, ~4% missing precip)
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
            reasons: dict[str, MissingReason | None] = {k: None for k in SYNTHETIC_V2_FEATURE_ORDER}
            reasons["vnp13a1_ndvi_latest"] = ndvi_miss
            reasons["era5_precip_sum_7d"] = precip_miss
            state_map[(d_idx, c_idx)] = vals
            missing_map[(d_idx, c_idx)] = reasons

            # Nonlinear latent synthetic propensity (with irreducible noise so AUC/PR-AUC is realistic, never 1.0)
            dry_heat = max(0.0, (temp_c - 27.0) / 6.0) * max(0.0, (42.0 - rh_pct) / 20.0)
            fuel = cell.tree_frac + 0.8 * cell.shrub_frac
            logit = (
                -2.65
                + 1.05 * dry_heat
                + 0.24 * (wind_ms - 4.0)
                - 0.28 * precip_7d
                - 2.2 * (soil_m - 0.18)
                + 1.1 * fuel
                + 0.35 * (prev_hotspots > 0)
                + cell.spatial_risk_offset
                + rng.gauss(0.0, 0.85)  # irreducible stochasticity
            )
            # Simulate synthetic thermal cluster arrival offset in [2h, 70h)
            base_prob = _sigmoid(logit)
            if rng.random() < base_prob:
                offset_h = rng.choice([6, 14, 20, 32, 42, 56, 66])
                det_counter += 1
                raw_detections.append(
                    RawThermalDetection(
                        observation_id=_v2_uuid(f"det-{det_counter:05d}"),
                        source_revision_id=rev_viirs,
                        external_id=f"SYNV2-DET-{det_counter:05d}",
                        cell_id=cell.cell_id,
                        observed_at=issue_t + timedelta(hours=offset_h),
                        spatial_cluster_key=f"SYNV2-CLUST-{d_idx:02d}-{c_idx:02d}",
                    )
                )

    clusters, _ = build_target_clusters(raw_detections)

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

    for horizon in (ForecastHorizon.HOURS_24, ForecastHorizon.HOURS_48, ForecastHorizon.HOURS_72):
        for d_idx, issue_t in enumerate(issue_dates):
            outcome_start = issue_t
            outcome_end = issue_t + timedelta(hours=int(horizon))
            for c_idx, cell in enumerate(cells):
                sid = _v2_uuid(f"sample-h{int(horizon)}-d{d_idx:02d}-c{c_idx:02d}")
                # Deterministic invalid/unknown coverage injection (~12% ineligible samples)
                if cell.is_coastal_low_pixel:
                    cov = OutcomeCoverageEvidence(
                        coverage_status=CoverageStatus.INSUFFICIENT,
                        temporal_completeness_verified=True,
                        pass_count=4,
                        valid_pixel_count=22,
                        fire_mask_valid=True,
                        cloud_fraction=0.05,
                        spatial_coverage_fraction=0.40,
                        acquisition_complete=True,
                        low_pixel_coastal_rejected=True,
                    )
                elif (d_idx + c_idx) % 19 == 0:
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
                elif (d_idx + c_idx) % 23 == 0:
                    cov = OutcomeCoverageEvidence(
                        coverage_status=CoverageStatus.INSUFFICIENT,
                        temporal_completeness_verified=True,
                        pass_count=3,
                        valid_pixel_count=180,
                        fire_mask_valid=True,
                        cloud_fraction=0.68,
                        spatial_coverage_fraction=0.88,
                        acquisition_complete=True,
                    )
                else:
                    cov = OutcomeCoverageEvidence(
                        coverage_status=CoverageStatus.SUFFICIENT,
                        temporal_completeness_verified=True,
                        pass_count=4,
                        valid_pixel_count=220,
                        fire_mask_valid=True,
                        cloud_fraction=0.06,
                        spatial_coverage_fraction=0.95,
                        acquisition_complete=True,
                    )

                label_dec = evaluate_label_eligibility(
                    sample_id=sid,
                    cell_id=cell.cell_id,
                    outcome_start=outcome_start,
                    outcome_end=outcome_end,
                    coverage=cov,
                    clusters=clusters,
                )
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
                        grid_id="mugla-synthetic-v2-10km",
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
                        source_revision_ids=(rev_era5, rev_vnp, rev_dem, rev_wc, rev_viirs),
                        experiment_class=experiment_class,
                        data_origin=DataOrigin.SYNTHETIC,
                        feature_eligible=True,
                        label_decision=label_dec,
                        exclusion_reasons=(),
                        dataset_version=SYNTHETIC_MODEL_FIXTURE_V2_VERSION,
                    )
                )

    return SyntheticModelFixtureV2(
        seed=seed,
        version=SYNTHETIC_MODEL_FIXTURE_V2_VERSION,
        cells=tuple(cells),
        parent_cell_to_block=parent_map,
        feature_order=SYNTHETIC_V2_FEATURE_ORDER,
        candidates_by_horizon={h: tuple(v) for h, v in candidates_by_horizon.items()},
        vectors_by_horizon={h: tuple(v) for h, v in vectors_by_horizon.items()},
        clusters=tuple(clusters),
        train_end=train_end,
        val_end=val_end,
    )
