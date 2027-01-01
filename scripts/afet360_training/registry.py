"""Dataset, feature, product, and algorithm registries + readiness gates for MODEL-02."""

from __future__ import annotations

from dataclasses import dataclass

from .contracts import ModelCategory, ModelLifecycleStatus

# Verified MODEL-01R-FINAL ground-truth data reality (2026-12-30)
DATA_REALITY_SNAPSHOT: dict[str, object] = {
    "glo30_verified_tiles": 114,
    "glo30_total_planned_tiles": 118,
    "glo30_full_provinces": 76,
    "glo30_partial_provinces": 5,
    "glo30_missing_provinces": 0,
    "glo30_upstream_404_tiles": ("N39E044", "N40E043", "N40E044", "N41E043"),
    "era5_daily_completed_packages": 3,
    "era5_daily_total_packages": 105,
    "era5_active_cds_request_id": "a0481472-0bab-40ed-890d-50aa2a7edd5e",
    "viirs_verified_pairs": 8189,
    "wf_dataset_r3_total_rows": 227168,
    "wf_dataset_r3_positives": 595,
    "wf_dataset_r3_valid_negatives": 156835,
    "wf_dataset_r3_excluded_uncertain": 69738,
    "wf_dataset_r3_event_groups": 439,
    "wf_dataset_r3_partitions": 36,
}


@dataclass(frozen=True)
class ProductSpec:
    """Canonical specification for an AFET360 hazard model product."""

    product_id: str
    hazard: str
    notebook_filename: str
    model_category: ModelCategory
    geographic_scope: str
    forecast_horizon: str
    validation_method: str
    baseline_algorithms: tuple[str, ...]
    candidate_algorithms: tuple[str, ...]
    required_metrics: tuple[str, ...]
    recommended_hardware: str
    default_readiness: ModelLifecycleStatus
    blocking_reasons: tuple[str, ...] = ()
    limitations: tuple[str, ...] = ()


PRODUCT_REGISTRY: dict[str, ProductSpec] = {
    "DR-P1": ProductSpec(
        product_id="DR-P1",
        hazard="drought",
        notebook_filename="AFET360_M02_Drought_DRP1_Baseline.ipynb",
        model_category=ModelCategory.STATISTICAL_BASELINE,
        geographic_scope="National (81 provinces, 115 research basins, 8,258 ERA5-Land cells)",
        forecast_horizon="1, 2, 3, 6 months",
        validation_method="Strict chronological holdout (1991-2015 train / 2016-2020 val / 2021-2025 test) with embargo max(L, k-1)",
        baseline_algorithms=("persistence", "seasonal_climatology", "damped_anomaly_persistence"),
        candidate_algorithms=("ar_arima", "hist_gradient_boosting_safe"),
        required_metrics=("rmse", "mae", "msess", "brier_score", "crps", "skill_score"),
        recommended_hardware="Kaggle CPU (4 vCPU, 16 GiB RAM)",
        default_readiness=ModelLifecycleStatus.READY_FOR_TRAINING,
        limitations=(
            "Separate fixed 1991-2020 retrospective index results from train-only fitted index results.",
            "No meteorological seasonal ensemble (SEAS5) hindcast claimed.",
            "Research reanalysis baseline; forecast_active=false, official_warning=false.",
        ),
    ),
    "WF-P1": ProductSpec(
        product_id="WF-P1",
        hazard="wildfire",
        notebook_filename="AFET360_M02_Wildfire_WFP1_Mugla_Pilot.ipynb",
        model_category=ModelCategory.MACHINE_LEARNING,
        geographic_scope="Mugla pilot only (not national Turkey)",
        forecast_horizon="24-hour daily wildfire activity research target",
        validation_method="Event-grouped (439 groups) + temporal + spatial holdout (0 leakage)",
        baseline_algorithms=("climatological_prevalence",),
        candidate_algorithms=("logistic_regression", "random_forest", "hist_gradient_boosting"),
        required_metrics=(
            "pr_auc",
            "roc_auc",
            "precision",
            "recall",
            "f1",
            "brier_score",
            "false_alarm_rate",
            "event_level_hit_rate",
            "spatial_holdout_pr_auc",
        ),
        recommended_hardware="Kaggle CPU (4 vCPU, 16 GiB RAM) or T4 GPU (only where benchmarked beneficial)",
        default_readiness=ModelLifecycleStatus.READY_FOR_TRAINING,
        limitations=(
            "Requires independent streaming SHA-256, schema, and row accounting verification of WF-DATASET-R3 on Drive before training.",
            "Severe class imbalance (595 pos / 156,835 valid neg / 69,738 excluded uncertain); never treat excluded as negative.",
            "Retrospective ERA5 features != operational NWP forecast; LightGBM security block remains active.",
            "Mugla pilot scope only; cannot be presented as national Turkey model.",
        ),
    ),
    "EQ-P1_P2": ProductSpec(
        product_id="EQ-P1_P2",
        hazard="earthquake",
        notebook_filename="AFET360_M02_Earthquake_EQP12_Statistical.ipynb",
        model_category=ModelCategory.STATISTICAL_BASELINE,
        geographic_scope=(
            "Aegean Research AOI (eq2-aegean-v1: 11,026 canonical) & Mugla Offshore Sub-Region "
            "(eq4-mugla-offshore-lowmag-v2: 48,934 canonical); 6 verified aftershock cohorts "
            "(4 physical mainshocks); NOT national 81-province Turkey"
        ),
        forecast_horizon="Chronological forward aftershock windows (30, 90] days (EQ-P2 only)",
        validation_method="Catalog completeness & GR MLE bootstrap (EQ-P1); strict chronological holdout (EQ-P2)",
        baseline_algorithms=("homogeneous_poisson",),
        candidate_algorithms=("omori_utsu", "temporal_etas"),
        required_metrics=("mc_completeness", "b_value_mle", "log_likelihood", "n_test", "brier_score"),
        recommended_hardware="Kaggle CPU (2-4 vCPU, 8 GiB RAM)",
        default_readiness=ModelLifecycleStatus.READY_FOR_TRAINING,
        limitations=(
            "Statistical seismology model, not ML training.",
            "Deterministic time/location/magnitude earthquake prediction (EQ-P5/P6) is scientifically unsupported and permanently forbidden.",
            "Previously reported 103,832 is the sum of 3 overlapping snapshot tables (11,026 + 43,872 + 48,934); cohorts are analyzed separately without double-counting.",
            "Retrospective catalog only (as_of_eligible=false, forecast_active=false, official_warning=false); ISC records LOCAL_RESEARCH_ONLY.",
        ),
    ),
    "LS-P1": ProductSpec(
        product_id="LS-P1",
        hazard="landslide",
        notebook_filename="AFET360_M02_Landslide_LSP1_Rize_PU.ipynb",
        model_category=ModelCategory.MACHINE_LEARNING,
        geographic_scope="Rize pilot only (2,332.77 km2 slope units, 1,211 Zenodo polygons)",
        forecast_horizon="Static susceptibility (no temporal trigger)",
        validation_method="5-fold 5 km spatial block cross-validation (Positive-Unlabeled)",
        baseline_algorithms=("slope_only", "frequency_ratio"),
        candidate_algorithms=("pu_logistic_regression", "pu_random_forest"),
        required_metrics=("pu_recall", "pu_enrichment_factor", "spatial_cv_std"),
        recommended_hardware="Kaggle CPU (4 vCPU, 16 GiB RAM)",
        default_readiness=ModelLifecycleStatus.READY_FOR_TRAINING,
        limitations=(
            "Positive-Unlabeled only (negative_label_count=0); unlabeled units are NEVER true negatives.",
            "Only 5 positive 5 km spatial blocks exist in Rize pilot (32/43 positive units in one Kaptanpasa block); independent 6th spatial holdout is insufficient (INSUFFICIENT_SPATIAL_SUPPORT_ONLY_5_POSITIVE_5KM_BLOCKS).",
            "No calibrated event probability claimed without known class prevalence or independent validation.",
            "Rize pilot boundary only; national generalization forbidden.",
        ),
    ),
    "TS-P1_P2": ProductSpec(
        product_id="TS-P1_P2",
        hazard="tsunami",
        notebook_filename="AFET360_M02_Tsunami_TSP12_Physical.ipynb",
        model_category=ModelCategory.PHYSICAL_MODEL,
        geographic_scope="Offshore Aegean/Eastern Mediterranean pilot (2017 Bodrum-Kos, 2020 Samos-Izmir)",
        forecast_horizon="Offshore wave propagation arrival time & polarity",
        validation_method="Tide-gauge arrival time & polarity verification + CFL/datum/grid QA",
        baseline_algorithms=("okada_source_analytical",),
        candidate_algorithms=("lswe_2d_offshore_propagation",),
        required_metrics=("arrival_time_mae_min", "polarity_match_rate", "cfl_stability_number"),
        recommended_hardware="Kaggle CPU (4 vCPU, 16 GiB RAM)",
        default_readiness=ModelLifecycleStatus.READY_FOR_TRAINING,
        limitations=(
            "Physical simulation, NOT machine learning training.",
            "Coastal inundation (TS-P3) remains strictly BLOCKED (30 m DSM != coastal DTM/bathymetry).",
        ),
    ),
    "AV-P1": ProductSpec(
        product_id="AV-P1",
        hazard="avalanche",
        notebook_filename="AFET360_M02_Avalanche_AVP1_PRA_Sensitivity.ipynb",
        model_category=ModelCategory.PHYSICAL_RULE_BASED,
        geographic_scope="6 mountainous pilot areas (643 PRA polygons) + 114/118 GLO-30 context",
        forecast_horizon="Static topographic PRA sensitivity",
        validation_method="Parameter sensitivity & spatial consistency analysis",
        baseline_algorithms=("buhler_2018_fuzzy_pra",),
        candidate_algorithms=("pra_parameter_sensitivity_grid",),
        required_metrics=("pra_area_jaccard", "spatial_consistency_index"),
        recommended_hardware="Kaggle CPU (4 vCPU, 16 GiB RAM)",
        default_readiness=ModelLifecycleStatus.READY_FOR_TRAINING,
        limitations=(
            "Physical rule-based sensitivity analysis, NOT machine learning training.",
            "0/11 trainable historical avalanche events; empirical probability and warnings forbidden.",
        ),
    ),
    "MET-P1": ProductSpec(
        product_id="MET-P1",
        hazard="meteorology",
        notebook_filename="AFET360_M02_Meteorology_METP1_Climatology.ipynb",
        model_category=ModelCategory.STATISTICAL_BASELINE,
        geographic_scope="National Turkey (blocked until 105/105 daily ERA5 complete)",
        forecast_horizon="1991-2020 climatology fit / 2021-2025 evaluation",
        validation_method="WMO/ETCCDI quantile + Zhang (2005) bootstrap + station-grid bias QA",
        baseline_algorithms=("wmo_etccdi_climatology",),
        candidate_algorithms=("gev_gpd_extremes",),
        required_metrics=("station_grid_bias", "quantile_rmse"),
        recommended_hardware="Kaggle CPU (4 vCPU, 16 GiB RAM)",
        default_readiness=ModelLifecycleStatus.NOT_READY,
        blocking_reasons=(
            "Daily national ERA5 archive is 3/105 complete (1991 tmax/tmin/prcp verified; era5_tr_tmax_1992 CDS request a0481472-0bab-40ed-890d-50aa2a7edd5e queued; 101 NOT_SUBMITTED); 105/105 required before national climatology fit.",
        ),
        limitations=("Reanalysis climatology != operational weather forecast.",),
    ),
    "FL-P1": ProductSpec(
        product_id="FL-P1",
        hazard="flood",
        notebook_filename="AFET360_M02_Flood_Blocked_Until_Labels.ipynb",
        model_category=ModelCategory.STATISTICAL_BASELINE,
        geographic_scope="National Turkey (blocked — missing flood labels, hydrometry, bare-earth DTM)",
        forecast_horizon="Blocked until verified flood labels & hydrometry exist",
        validation_method="Basin-block CV against verified flood extent polygons (unavailable)",
        baseline_algorithms=("blocked_until_labels",),
        candidate_algorithms=(),
        required_metrics=(),
        recommended_hardware="None (BLOCKED)",
        default_readiness=ModelLifecycleStatus.OPERATIONAL_BLOCKED,
        blocking_reasons=(
            "Verified flood extent polygons (e.g. CEMS) missing.",
            "DSI river discharge/hydrometry data missing (license required).",
            "Bare-earth urban DTM missing (GLO-30 30 m DSM != DTM; 4 border tiles upstream 404).",
        ),
        limitations=("Never generate synthetic flood labels or placeholder metrics.",),
    ),
}


@dataclass(frozen=True)
class ReadinessDecision:
    """Result of the product readiness gate."""

    product_id: str
    allowed_to_train: bool
    status: ModelLifecycleStatus
    reasons: tuple[str, ...]


def evaluate_product_readiness(
    product_id: str,
    *,
    era5_daily_completed: int = 3,
    era5_daily_required: int = 105,
    drive_manifest_verified: bool = False,
    flood_labels_verified: bool = False,
) -> ReadinessDecision:
    """Fail-closed product readiness gate."""
    if product_id not in PRODUCT_REGISTRY:
        return ReadinessDecision(
            product_id=product_id,
            allowed_to_train=False,
            status=ModelLifecycleStatus.NOT_READY,
            reasons=(f"Unknown product_id: {product_id}",),
        )

    spec = PRODUCT_REGISTRY[product_id]

    if product_id == "MET-P1":
        if era5_daily_completed < era5_daily_required:
            return ReadinessDecision(
                product_id=product_id,
                allowed_to_train=False,
                status=ModelLifecycleStatus.NOT_READY,
                reasons=(
                    f"ERA5 daily archive incomplete: {era5_daily_completed}/{era5_daily_required}. "
                    "National climatology fit is blocked until 105/105 packages are verified.",
                ),
            )
        return ReadinessDecision(
            product_id=product_id,
            allowed_to_train=True,
            status=ModelLifecycleStatus.READY_FOR_TRAINING,
            reasons=("All 105/105 daily ERA5 packages verified.",),
        )

    if product_id == "FL-P1":
        if not flood_labels_verified:
            return ReadinessDecision(
                product_id=product_id,
                allowed_to_train=False,
                status=ModelLifecycleStatus.OPERATIONAL_BLOCKED,
                reasons=spec.blocking_reasons,
            )

    if product_id == "WF-P1" and not drive_manifest_verified:
        return ReadinessDecision(
            product_id=product_id,
            allowed_to_train=False,
            status=ModelLifecycleStatus.NOT_READY,
            reasons=(
                "WF-DATASET-R3 Drive Parquet partitions (36/36) and split manifest must pass "
                "independent streaming SHA-256, schema, and row-accounting verification before training.",
            ),
        )

    return ReadinessDecision(
        product_id=product_id,
        allowed_to_train=True,
        status=spec.default_readiness,
        reasons=("Product readiness gate passed.",),
    )
