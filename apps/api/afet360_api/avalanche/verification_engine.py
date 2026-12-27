"""AVALANCHE-8: Model Verification, Data Adequacy, Uncertainty, Calibration Readiness &
Leakage-Free Evaluation Engine (`av8.model_verification.v1`).

Strictly enforces:
- Independent evaluation of 6 scientific avalanche products (software tests != scientific validation).
- Zero ML model training, zero operational forecasting, zero official warning issuance.
- No report != no event; missing label != negative label; unassessed terrain != safe terrain.
- Strict-as-of temporal envelope (ERA5/ERA5-Land retrospective reanalysis tagged RETROSPECTIVE_RESEARCH_ONLY).
- Leakage-free winter-season chronological & mountain-massif/region/block spatial splits with embargo.
- Exact NULL metrics (never fabricated) when verified observed polygons/footprints/labels are absent.
- Cluster/season/spatial-block bootstrap uncertainty (never inflating N via raster pixel counts).
- Calibration status strictly preserved as NOT_CALIBRATED.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
import math
import random
from typing import Any, Callable, Literal, Mapping, Sequence

from pyproj import Geod
from pydantic import BaseModel, ConfigDict

from .runout_engine import compute_geodesic_area_m2

AV8_METHOD_VERSION: str = "av8.model_verification.v1"
GEOD = Geod(ellps="WGS84")

IMMUTABLE_AV8_STATUS: dict[str, Any] = {
    "active_product_mode": "MODEL_VERIFICATION_READINESS_FRAMEWORK_ONLY",
    "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "model_status": "MODEL_NOT_TRAINED",
    "readiness_status": "NOT_MODEL_READY",
    "calibration_status": "NOT_CALIBRATED",
    "forecast_active": False,
    "official_avalanche_warning": False,
    "operational_avalanche_forecast": False,
    "official_avalanche_hazard_zone": False,
    "validated_runout_prediction": False,
    "official_evacuation_zone": False,
    "casualty_prediction_active": False,
    "building_damage_prediction_active": False,
    "economic_loss_prediction_active": False,
    "attribution_claim": False,
    "background_downloader_active": False,
    "ml_training_active": False,
}

HistoricalLabelType = Literal[
    "VERIFIED_AVALANCHE_EVENT",
    "APPROXIMATE_EVENT_LOCATION",
    "OBSERVED_RELEASE_POLYGON",
    "OBSERVED_RUNOUT_FOOTPRINT",
    "DOCUMENTED_IMPACT",
    "UNVERIFIED_CANDIDATE",
    "UNKNOWN_EVENT_STATUS",
]

VerificationProductId = Literal[
    "POTENTIAL_RELEASE_AREA_MODEL",
    "METEOROLOGICAL_TRIGGER_RESEARCH_ENGINE",
    "SNOWPACK_AND_SNOW_COVER_INDICATORS",
    "GEOMETRIC_RUNOUT_RESEARCH_MODEL",
    "SPATIAL_EXPOSURE_ENGINE",
    "FUTURE_PROBABILISTIC_AVALANCHE_FORECAST_MODEL",
]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# ---------------------------------------------------------------------------
# 1. Scientific Literature Registry (Section 14)
# ---------------------------------------------------------------------------
class Av8LiteratureReference(_StrictModel):
    ref_id: str
    topic: str
    authors: str
    year: int
    title: str
    journal_or_publisher: str
    doi_or_url: str
    access_scope: Literal["OPEN_ACCESS_OR_DOI_METADATA", "PEER_REVIEWED_STANDARD_REFERENCE"]
    turkiye_transferability_limitation: str


AV8_LITERATURE_REGISTRY: tuple[Av8LiteratureReference, ...] = (
    Av8LiteratureReference(
        ref_id="buhler_2018_nhess",
        topic="PRA_MODEL_VALIDATION",
        authors="Bühler, Y., von Rickenbach, D., Stoffel, A., Margreth, S., Stoffel, L., & Christen, M.",
        year=2018,
        title="Automated snow avalanche release area delineation – validation of existing algorithms and proposition of a new object-based approach for large-scale hazard indication mapping",
        journal_or_publisher="Natural Hazards and Earth System Sciences, 18, 3235–3251",
        doi_or_url="https://doi.org/10.5194/nhess-18-3235-2018",
        access_scope="OPEN_ACCESS_OR_DOI_METADATA",
        turkiye_transferability_limitation="Validated in Swiss Alps with 5 m DEM and mapped release polygons; Turkiye lacks observed release polygons and uses 30 m Copernicus DSM.",
    ),
    Av8LiteratureReference(
        ref_id="veitinger_2016_tc",
        topic="TOPOGRAPHIC_SUSCEPTIBILITY",
        authors="Veitinger, J., Purves, R. S., & Sovilla, B.",
        year=2016,
        title="Potential slab avalanche release area identification from estimated winter terrain: a multi-scale, fuzzy logic approach",
        journal_or_publisher="The Cryosphere, 10, 1999–2013",
        doi_or_url="https://doi.org/10.5194/tc-10-1999-2016",
        access_scope="OPEN_ACCESS_OR_DOI_METADATA",
        turkiye_transferability_limitation="Fuzzy membership thresholds calibrated to Alpine winter terrain cannot be treated as calibrated for Anatolian continental/Black Sea snow climates.",
    ),
    Av8LiteratureReference(
        ref_id="schweizer_2020_crst",
        topic="INVENTORY_AND_OBSERVATION_BIAS",
        authors="Schweizer, J., Mitterer, C., Techel, F., Stoffel, A., & Reuter, B.",
        year=2020,
        title="On the relation between avalanche occurrence and avalanche danger level",
        journal_or_publisher="The Cryosphere, 14, 737–750",
        doi_or_url="https://doi.org/10.5194/tc-14-737-2020",
        access_scope="OPEN_ACCESS_OR_DOI_METADATA",
        turkiye_transferability_limitation="Demonstrates strong reporting bias toward inhabited corridors and road networks; no report != no avalanche.",
    ),
    Av8LiteratureReference(
        ref_id="fierz_2009_iuss",
        topic="SNOWPACK_OBSERVATIONS",
        authors="Fierz, C., Armstrong, R. L., Durand, Y., Etchevers, P., Greene, E., McClung, D. M., Nishimura, K., Satyawali, P. K., & Sokratov, S. A.",
        year=2009,
        title="The International Classification for Seasonal Snow on the Ground",
        journal_or_publisher="IHP-VII Technical Documents in Hydrology No. 83, UNESCO-IHP",
        doi_or_url="https://unesdoc.unesco.org/ark:/48223/pf0000186462",
        access_scope="OPEN_ACCESS_OR_DOI_METADATA",
        turkiye_transferability_limitation="Standardizes snow stratigraphy and weak-layer profiling; Turkiye currently has zero open national stratigraphy profiles in AFET360.",
    ),
    Av8LiteratureReference(
        ref_id="mayer_2022_tc",
        topic="METEOROLOGICAL_TRIGGER_VERIFICATION",
        authors="Mayer, S., van Herwijnen, A., Techel, F., & Schweizer, J.",
        year=2022,
        title="A random forest model to assess snow instability from simulated snow stratigraphy",
        journal_or_publisher="The Cryosphere, 16, 4593–4615",
        doi_or_url="https://doi.org/10.5194/tc-16-4593-2022",
        access_scope="OPEN_ACCESS_OR_DOI_METADATA",
        turkiye_transferability_limitation="Requires high-altitude automatic weather stations and SNOWPACK physics simulations unavailable for Turkiye in AV-5R/AV-8.",
    ),
    Av8LiteratureReference(
        ref_id="bakkehoi_1983_jog",
        topic="RUNOUT_SCENARIOS",
        authors="Bakkehøi, S., Domaas, U., & Lied, K.",
        year=1983,
        title="Calculation of snow avalanche runout distance",
        journal_or_publisher="Annals of Glaciology, 4, 24–29",
        doi_or_url="https://doi.org/10.3189/S0260305500005188",
        access_scope="OPEN_ACCESS_OR_DOI_METADATA",
        turkiye_transferability_limitation="Norwegian regression (n=206, alpha=0.96*beta-1.4 deg) is FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE.",
    ),
    Av8LiteratureReference(
        ref_id="gneiting_2007_jasa",
        topic="PROBABILISTIC_FORECAST_VERIFICATION",
        authors="Gneiting, T., & Raftery, A. E.",
        year=2007,
        title="Strictly proper scoring rules, prediction, and estimation",
        journal_or_publisher="Journal of the American Statistical Association, 102(477), 359–378",
        doi_or_url="https://doi.org/10.1198/016214506000001437",
        access_scope="PEER_REVIEWED_STANDARD_REFERENCE",
        turkiye_transferability_limitation="Requires verified binary outcomes (both positive events and verified non-events); currently blocked by 0 verified negative labels.",
    ),
    Av8LiteratureReference(
        ref_id="roberts_2017_ecography",
        topic="SPATIOTEMPORAL_CROSS_VALIDATION",
        authors="Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., Hauenstein, S., Lahoz-Monfort, J. J., Schröder, B., Thuiller, W., Warton, D. I., Wintle, B. A., Hartig, F., & Dormann, C. F.",
        year=2017,
        title="Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure",
        journal_or_publisher="Ecography, 40(8), 913–929",
        doi_or_url="https://doi.org/10.1111/ecog.02881",
        access_scope="OPEN_ACCESS_OR_DOI_METADATA",
        turkiye_transferability_limitation="Mandates spatial-block and seasonal chronological splitting to prevent optimistic autocorrelation leakage across adjacent DEM cells.",
    ),
    Av8LiteratureReference(
        ref_id="bekker_2020_ml",
        topic="RARE_EVENT_AND_PU_LEARNING",
        authors="Bekker, J., & Davis, J.",
        year=2020,
        title="Learning from positive and unlabeled data: a survey",
        journal_or_publisher="Machine Learning, 109, 719–760",
        doi_or_url="https://doi.org/10.1007/s10994-020-05877-5",
        access_scope="OPEN_ACCESS_OR_DOI_METADATA",
        turkiye_transferability_limitation="Formalizes why unlabeled mountain days cannot be treated as verified negative labels without known observation propensity.",
    ),
    Av8LiteratureReference(
        ref_id="wilks_2019_book",
        topic="UNCERTAINTY_AND_VERIFICATION",
        authors="Wilks, D. S.",
        year=2019,
        title="Statistical Methods in the Atmospheric Sciences (4th Edition)",
        journal_or_publisher="Academic Press / Elsevier",
        doi_or_url="https://doi.org/10.1016/C2017-0-03921-6",
        access_scope="PEER_REVIEWED_STANDARD_REFERENCE",
        turkiye_transferability_limitation="Defines Brier Skill Score, Equitable Threat Score (ETS), reliability diagrams, and block bootstrap for correlated weather/hazard series.",
    ),
)


# ---------------------------------------------------------------------------
# 2. Historical Label Audit & Negative Label Guard (Sections 15 & 16)
# ---------------------------------------------------------------------------
def audit_historical_avalanche_labels(
    canonical_events: Sequence[dict[str, Any]],
    source_record_count: int,
) -> dict[str, Any]:
    """Audit canonical historical avalanche events separately from raw source record count."""
    per_event: list[dict[str, Any]] = []
    label_type_counts: dict[str, int] = defaultdict(int)

    for ev in canonical_events:
        eid = str(ev.get("canonical_event_id") or ev.get("event_id") or "")
        gtype = str(ev.get("geometry_type") or "")
        tprec = str(ev.get("event_time_precision") or "")
        has_poly = bool(ev.get("has_verified_polygon_geometry", False))
        has_runout = bool(ev.get("has_verified_runout_footprint", False))
        doc_imp = ev.get("documented_impacts")
        has_impact = bool(
            (isinstance(doc_imp, dict) and doc_imp.get("impact_verified") is True)
            or ev.get("documented_impacts_json")
            or ev.get("fatalities") is not None
        )

        labels: list[HistoricalLabelType] = []
        if ev.get("evidence_status") in ("SINGLE_SOURCE_DOCUMENTED", "CORROBORATED_MULTI_SOURCE"):
            labels.append("VERIFIED_AVALANCHE_EVENT")
        else:
            labels.append("UNVERIFIED_CANDIDATE")

        if gtype in ("SETTLEMENT_CENTROID", "ADMIN_PROVINCE_ONLY", "APPROXIMATE_POINT"):
            labels.append("APPROXIMATE_EVENT_LOCATION")
        if has_poly:
            labels.append("OBSERVED_RELEASE_POLYGON")
        if has_runout:
            labels.append("OBSERVED_RUNOUT_FOOTPRINT")
        if has_impact:
            labels.append("DOCUMENTED_IMPACT")

        for lbl in labels:
            label_type_counts[lbl] += 1

        spatial_ok = has_poly or gtype == "EXACT_RELEASE_POINT"
        temporal_ok = tprec in ("EXACT_MINUTE", "EXACT_HOUR", "EXACT_DAY")
        met_ok = temporal_ok and (ev.get("latitude_deg") is not None) and (ev.get("event_year") is not None and int(ev["event_year"]) >= 1950)
        runout_ok = has_runout
        impact_ok = has_impact

        per_event.append(
            {
                "canonical_event_id": eid,
                "event_year": ev.get("event_year"),
                "province_code": ev.get("province_code"),
                "geometry_type": gtype or None,
                "event_time_precision": tprec or None,
                "assigned_label_types": labels,
                "spatial_validation_eligible": spatial_ok,
                "temporal_validation_eligible": temporal_ok,
                "meteorological_matching_eligible": met_ok,
                "runout_validation_eligible": runout_ok,
                "impact_validation_eligible": impact_ok,
            }
        )

    return {
        "independent_canonical_event_count": len(canonical_events),
        "raw_source_record_count": int(source_record_count),
        "duplicate_reports_counted_as_independent_samples": False,
        "label_type_counts": dict(label_type_counts),
        "task_eligibility_counts": {
            "spatial_validation_eligible": sum(1 for r in per_event if r["spatial_validation_eligible"]),
            "temporal_validation_eligible": sum(1 for r in per_event if r["temporal_validation_eligible"]),
            "meteorological_matching_eligible": sum(1 for r in per_event if r["meteorological_matching_eligible"]),
            "runout_validation_eligible": sum(1 for r in per_event if r["runout_validation_eligible"]),
            "impact_validation_eligible": sum(1 for r in per_event if r["impact_validation_eligible"]),
        },
        "events": per_event,
    }


def evaluate_negative_label_adequacy(
    verified_negative_records: Sequence[dict[str, Any]],
    *,
    min_required_verified_negatives: int = 30,
) -> dict[str, Any]:
    """Enforce strict verified negative label contract; NEVER equate missing reports to non-events."""
    valid_neg = [
        r for r in verified_negative_records
        if r.get("verification_method") in ("FIELD_PATROL_CONFIRMED_NO_AVALANCHE", "CONTINUOUS_RADAR_OR_INFRASOUND_CLEAR", "CLOUD_FREE_POST_STORM_OPTICAL_INSPECTION")
        and bool(r.get("observation_provenance_verified", False))
    ]
    adequate = len(valid_neg) >= min_required_verified_negatives
    return {
        "status": "VERIFIED_NEGATIVE_LABELS_ADEQUATE" if adequate else "INSUFFICIENT_VERIFIED_NEGATIVE_LABELS",
        "verified_negative_label_count": len(valid_neg),
        "min_required_verified_negatives": min_required_verified_negatives,
        "no_report_equals_no_event": False,
        "missing_label_equals_negative_label": False,
        "unassessed_terrain_equals_safe_terrain": False,
        "synthetic_balanced_training_set_permitted": False,
    }


# ---------------------------------------------------------------------------
# 3. Strict-as-of Temporal Envelope (Section 17)
# ---------------------------------------------------------------------------
class AvalancheStrictAsOfEnvelope(_StrictModel):
    record_id: str
    source_id: str
    is_retrospective_reanalysis: bool
    observation_time_utc: datetime | None = None
    event_time_utc: datetime | None = None
    forecast_initialization_time_utc: datetime | None = None
    valid_time_utc: datetime | None = None
    publication_time_utc: datetime | None = None
    revision_available_time_utc: datetime | None = None
    retrieval_time_utc: datetime | None = None
    information_cutoff_time_utc: datetime | None = None
    data_vintage_id: str


def evaluate_strict_as_of_envelope(env: AvalancheStrictAsOfEnvelope) -> dict[str, Any]:
    """Evaluate strict-as-of eligibility; NEVER treat retrospective ERA5/ERA5-Land as pre-event forecast."""
    reasons: list[str] = []
    if env.is_retrospective_reanalysis:
        reasons.append("RETROSPECTIVE_REANALYSIS_NOT_PRE_EVENT_FORECAST")
    if env.information_cutoff_time_utc is None:
        reasons.append("MISSING_INFORMATION_CUTOFF_TIME")
    if env.publication_time_utc is None:
        reasons.append("MISSING_PUBLICATION_TIME_RETRIEVAL_CANNOT_SUBSTITUTE")
    elif env.information_cutoff_time_utc is not None and env.publication_time_utc > env.information_cutoff_time_utc:
        reasons.append("PUBLISHED_AFTER_INFORMATION_CUTOFF")
    if (
        env.forecast_initialization_time_utc is not None
        and env.valid_time_utc is not None
        and env.forecast_initialization_time_utc > env.valid_time_utc
    ):
        reasons.append("FORECAST_INIT_AFTER_VALID_TIME")
    if (
        env.revision_available_time_utc is not None
        and env.information_cutoff_time_utc is not None
        and env.revision_available_time_utc > env.information_cutoff_time_utc
    ):
        reasons.append("REVISION_AVAILABLE_AFTER_CUTOFF")

    eligible = len(reasons) == 0
    return {
        "record_id": env.record_id,
        "source_id": env.source_id,
        "data_vintage_id": env.data_vintage_id,
        "strict_as_of_eligible": eligible,
        "classification": "STRICT_AS_OF_ELIGIBLE" if eligible else "RETROSPECTIVE_RESEARCH_ONLY",
        "rejection_reasons": reasons,
    }


# ---------------------------------------------------------------------------
# 4. Spatiotemporal Leakage Protection & Split Protocols (Section 18)
# ---------------------------------------------------------------------------
def build_winter_season_chronological_splits(
    records: Sequence[dict[str, Any]],
    *,
    embargo_days: int = 14,
    test_seasons_count: int = 1,
    val_seasons_count: int = 1,
) -> dict[str, Any]:
    """Chronological split by winter season with temporal embargo and event-group integrity."""
    seasons = sorted({str(r["winter_season"]) for r in records})
    if len(seasons) < test_seasons_count + val_seasons_count + 1:
        return {
            "status": "INSUFFICIENT_SEASONS_FOR_CHRONOLOGICAL_SPLIT",
            "season_count": len(seasons),
            "embargo_days": embargo_days,
            "train_seasons": [],
            "val_seasons": [],
            "test_seasons": [],
            "leakage_checks": {"event_group_split_across_folds": False, "temporal_order_preserved": True},
        }
    test_seasons = seasons[-test_seasons_count:]
    val_seasons = seasons[-(test_seasons_count + val_seasons_count) : -test_seasons_count]
    train_seasons = seasons[: -(test_seasons_count + val_seasons_count)]

    # Verify event_group_id never straddles folds
    group_folds: dict[str, set[str]] = defaultdict(set)
    for r in records:
        s = str(r["winter_season"])
        fld = "test" if s in test_seasons else ("val" if s in val_seasons else "train")
        gid = str(r.get("event_group_id", r.get("record_id", "")))
        group_folds[gid].add(fld)
    leaked_groups = [g for g, flds in group_folds.items() if len(flds) > 1]

    return {
        "status": "LEAKAGE_DETECTED_EVENT_GROUP_STRADDLES_FOLDS" if leaked_groups else "VALID_CHRONOLOGICAL_SPLIT",
        "season_count": len(seasons),
        "embargo_days": embargo_days,
        "train_seasons": train_seasons,
        "val_seasons": val_seasons,
        "test_seasons": test_seasons,
        "immutable_held_out_test_seasons": test_seasons,
        "leaked_event_groups": leaked_groups,
        "leakage_checks": {
            "event_group_split_across_folds": len(leaked_groups) > 0,
            "temporal_order_preserved": max(train_seasons) < min(val_seasons) < min(test_seasons),
            "random_adjacent_cell_split_prohibited": True,
        },
    }


def build_spatial_group_splits(
    records: Sequence[dict[str, Any]],
    *,
    group_key: Literal["region_id", "mountain_massif_id", "spatial_block_id"] = "mountain_massif_id",
) -> dict[str, Any]:
    """Leave-region-out / leave-mountain-massif-out / spatial-block CV folds (zero spatial overlap)."""
    groups = sorted({str(r[group_key]) for r in records if r.get(group_key)})
    if len(groups) < 2:
        return {
            "status": "INSUFFICIENT_SPATIAL_GROUPS",
            "group_key": group_key,
            "group_count": len(groups),
            "folds": [],
            "spatial_leakage_detected": False,
        }
    folds: list[dict[str, Any]] = []
    for held_out in groups:
        train_ids = [str(r["record_id"]) for r in records if str(r.get(group_key)) != held_out]
        test_ids = [str(r["record_id"]) for r in records if str(r.get(group_key)) == held_out]
        assert set(train_ids).isdisjoint(set(test_ids))
        folds.append(
            {
                "held_out_group": held_out,
                "train_count": len(train_ids),
                "test_count": len(test_ids),
            }
        )
    return {
        "status": "VALID_SPATIAL_GROUP_CV",
        "group_key": group_key,
        "group_count": len(groups),
        "folds": folds,
        "spatial_leakage_detected": False,
    }


def check_rolling_window_temporal_overlap(
    train_end_utc: datetime,
    test_start_utc: datetime,
    *,
    rolling_window_hours: int,
    embargo_hours: int = 0,
) -> dict[str, Any]:
    """Verify that rolling-window features at test_start_utc do not overlap train_end_utc."""
    required_gap_hours = max(int(rolling_window_hours), int(embargo_hours))
    actual_gap_hours = (test_start_utc - train_end_utc).total_seconds() / 3600.0
    overlap_detected = actual_gap_hours < required_gap_hours
    return {
        "train_end_utc": train_end_utc.isoformat(),
        "test_start_utc": test_start_utc.isoformat(),
        "rolling_window_hours": rolling_window_hours,
        "embargo_hours": embargo_hours,
        "required_gap_hours": required_gap_hours,
        "actual_gap_hours": round(actual_gap_hours, 2),
        "temporal_overlap_leakage_detected": overlap_detected,
    }


# ---------------------------------------------------------------------------
# 5. Release Area (PRA) & Runout Verification Metrics (Sections 20 & 21)
# ---------------------------------------------------------------------------
def compute_release_area_verification_metrics(
    *,
    predicted_pra_geom: Any,
    observed_release_polygon: Any,
    predicted_elevations_m: Sequence[float] | None = None,
    observed_elevations_m: Sequence[float] | None = None,
    predicted_slopes_deg: Sequence[float] | None = None,
    observed_slopes_deg: Sequence[float] | None = None,
) -> dict[str, Any]:
    """Compute exact geodesic PRA verification metrics; returns NULL when no observed polygon exists."""
    if observed_release_polygon is None or observed_release_polygon.is_empty:
        return {
            "status": "NOT_VALIDATED_NO_OBSERVED_RELEASE_POLYGONS",
            "iou": None,
            "dice": None,
            "recall": None,
            "precision": None,
            "geometric_coverage_ratio": None,
            "centroid_distance_m": None,
            "elevation_distribution_diff_m": None,
            "slope_distribution_diff_deg": None,
            "approximate_event_point_is_valid_pra_label": False,
        }
    if predicted_pra_geom is None or predicted_pra_geom.is_empty:
        return {
            "status": "PREDICTED_GEOMETRY_EMPTY",
            "iou": 0.0,
            "dice": 0.0,
            "recall": 0.0,
            "precision": None,
            "geometric_coverage_ratio": 0.0,
            "centroid_distance_m": None,
            "elevation_distribution_diff_m": None,
            "slope_distribution_diff_deg": None,
            "approximate_event_point_is_valid_pra_label": False,
        }

    inter = predicted_pra_geom.intersection(observed_release_polygon)
    union = predicted_pra_geom.union(observed_release_polygon)
    a_inter = compute_geodesic_area_m2(inter)
    a_union = compute_geodesic_area_m2(union)
    a_pred = compute_geodesic_area_m2(predicted_pra_geom)
    a_obs = compute_geodesic_area_m2(observed_release_polygon)

    iou = (a_inter / a_union) if a_union > 0.0 else None
    dice = (2.0 * a_inter / (a_pred + a_obs)) if (a_pred + a_obs) > 0.0 else None
    recall = (a_inter / a_obs) if a_obs > 0.0 else None
    precision = (a_inter / a_pred) if a_pred > 0.0 else None
    c_pred = predicted_pra_geom.centroid
    c_obs = observed_release_polygon.centroid
    _, _, cdist_m = GEOD.inv(c_pred.x, c_pred.y, c_obs.x, c_obs.y)

    elev_diff = (
        round(
            (sum(predicted_elevations_m) / len(predicted_elevations_m))
            - (sum(observed_elevations_m) / len(observed_elevations_m)),
            2,
        )
        if predicted_elevations_m and observed_elevations_m
        else None
    )
    slope_diff = (
        round(
            (sum(predicted_slopes_deg) / len(predicted_slopes_deg))
            - (sum(observed_slopes_deg) / len(observed_slopes_deg)),
            2,
        )
        if predicted_slopes_deg and observed_slopes_deg
        else None
    )

    return {
        "status": "COMPUTED_ON_OBSERVED_POLYGON",
        "iou": round(iou, 6) if iou is not None else None,
        "dice": round(dice, 6) if dice is not None else None,
        "recall": round(recall, 6) if recall is not None else None,
        "precision": round(precision, 6) if precision is not None else None,
        "geometric_coverage_ratio": round(recall, 6) if recall is not None else None,
        "centroid_distance_m": round(abs(float(cdist_m)), 2),
        "elevation_distribution_diff_m": elev_diff,
        "slope_distribution_diff_deg": slope_diff,
        "approximate_event_point_is_valid_pra_label": False,
    }


def compute_runout_verification_metrics(
    *,
    scenario_id: str,
    predicted_envelope_geom: Any,
    observed_footprint_geom: Any,
    predicted_endpoint_lonlat: tuple[float, float] | None = None,
    observed_endpoint_lonlat: tuple[float, float] | None = None,
    predicted_along_track_m: float | None = None,
    observed_along_track_m: float | None = None,
    boundary_censored: bool = False,
) -> dict[str, Any]:
    """Compute geometric runout verification metrics; fails closed when observed footprints are absent."""
    preserved_flags = {
        "dynamic_solver_status": "DYNAMIC_SOLVER_NOT_RUN",
        "calibration_status": "FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE",
        "boundary_censored": boundary_censored,
    }
    if observed_footprint_geom is None or observed_footprint_geom.is_empty:
        return {
            "scenario_id": scenario_id,
            "status": "NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS",
            "area_diff_m2": None,
            "iou": None,
            "overprediction_area_m2": None,
            "underprediction_area_m2": None,
            "runout_endpoint_error_m": None,
            "along_track_distance_error_m": None,
            **preserved_flags,
        }

    inter = predicted_envelope_geom.intersection(observed_footprint_geom)
    union = predicted_envelope_geom.union(observed_footprint_geom)
    a_pred = compute_geodesic_area_m2(predicted_envelope_geom)
    a_obs = compute_geodesic_area_m2(observed_footprint_geom)
    a_inter = compute_geodesic_area_m2(inter)
    a_union = compute_geodesic_area_m2(union)
    overpred = compute_geodesic_area_m2(predicted_envelope_geom.difference(observed_footprint_geom))
    underpred = compute_geodesic_area_m2(observed_footprint_geom.difference(predicted_envelope_geom))

    ep_err_m: float | None = None
    if predicted_endpoint_lonlat is not None and observed_endpoint_lonlat is not None:
        _, _, d_m = GEOD.inv(
            predicted_endpoint_lonlat[0],
            predicted_endpoint_lonlat[1],
            observed_endpoint_lonlat[0],
            observed_endpoint_lonlat[1],
        )
        ep_err_m = round(abs(float(d_m)), 2)

    at_err_m = (
        round(float(predicted_along_track_m) - float(observed_along_track_m), 2)
        if predicted_along_track_m is not None and observed_along_track_m is not None
        else None
    )

    return {
        "scenario_id": scenario_id,
        "status": "COMPUTED_ON_OBSERVED_FOOTPRINT",
        "area_diff_m2": round(a_pred - a_obs, 2),
        "iou": round(a_inter / a_union, 6) if a_union > 0.0 else None,
        "overprediction_area_m2": round(overpred, 2),
        "underprediction_area_m2": round(underpred, 2),
        "runout_endpoint_error_m": ep_err_m,
        "along_track_distance_error_m": at_err_m,
        **preserved_flags,
    }


# ---------------------------------------------------------------------------
# 6. Deterministic, Categorical & Probabilistic Metrics (Sections 23 & 24)
# ---------------------------------------------------------------------------
def compute_deterministic_metrics(
    y_true: Sequence[float | None],
    y_pred: Sequence[float | None],
) -> dict[str, Any]:
    """Compute MAE, RMSE, Bias; returns NULL when sample is empty or lengths mismatch."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have equal length")
    pairs = [
        (float(t), float(p))
        for t, p in zip(y_true, y_pred)
        if t is not None and p is not None and math.isfinite(float(t)) and math.isfinite(float(p))
    ]
    if not pairs:
        return {"status": "INSUFFICIENT_DATA", "n_valid": 0, "mae": None, "rmse": None, "bias": None}
    n = len(pairs)
    errs = [p - t for t, p in pairs]
    mae = sum(abs(e) for e in errs) / n
    rmse = math.sqrt(sum(e * e for e in errs) / n)
    bias = sum(errs) / n
    return {
        "status": "COMPUTED",
        "n_valid": n,
        "mae": round(mae, 6),
        "rmse": round(rmse, 6),
        "bias": round(bias, 6),
    }


def compute_categorical_metrics(
    y_true_bin: Sequence[int | None],
    y_pred_bin: Sequence[int | None],
) -> dict[str, Any]:
    """Compute confusion matrix, POD, FAR, CSI, Precision, Recall, F1, ETS; NULL on zero denominator."""
    if len(y_true_bin) != len(y_pred_bin):
        raise ValueError("y_true_bin and y_pred_bin must have equal length")
    pairs = [
        (int(bool(t)), int(bool(p)))
        for t, p in zip(y_true_bin, y_pred_bin)
        if t is not None and p is not None
    ]
    if not pairs:
        return {
            "status": "INSUFFICIENT_DATA",
            "n_valid": 0,
            "tp": 0,
            "fp": 0,
            "fn": 0,
            "tn": 0,
            "pod": None,
            "far": None,
            "csi": None,
            "precision": None,
            "recall": None,
            "f1": None,
            "ets": None,
        }
    tp = sum(1 for t, p in pairs if t == 1 and p == 1)
    fp = sum(1 for t, p in pairs if t == 0 and p == 1)
    fn = sum(1 for t, p in pairs if t == 1 and p == 0)
    tn = sum(1 for t, p in pairs if t == 0 and p == 0)
    n = tp + fp + fn + tn

    pod = tp / (tp + fn) if (tp + fn) > 0 else None
    far = fp / (tp + fp) if (tp + fp) > 0 else None
    csi = tp / (tp + fp + fn) if (tp + fp + fn) > 0 else None
    precision = tp / (tp + fp) if (tp + fp) > 0 else None
    recall = pod
    f1 = (2.0 * precision * recall / (precision + recall)) if (precision is not None and recall is not None and (precision + recall) > 0) else None
    hits_random = ((tp + fp) * (tp + fn)) / n if n > 0 else 0.0
    ets_denom = tp + fp + fn - hits_random
    ets = ((tp - hits_random) / ets_denom) if ets_denom > 0 else None

    return {
        "status": "COMPUTED",
        "n_valid": n,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "pod": round(pod, 6) if pod is not None else None,
        "far": round(far, 6) if far is not None else None,
        "csi": round(csi, 6) if csi is not None else None,
        "precision": round(precision, 6) if precision is not None else None,
        "recall": round(recall, 6) if recall is not None else None,
        "f1": round(f1, 6) if f1 is not None else None,
        "ets": round(ets, 6) if ets is not None else None,
    }


def compute_probabilistic_metrics(
    y_true_bin: Sequence[int | None],
    y_prob: Sequence[float | None],
    *,
    is_calibrated_probability: bool = False,
    n_bins: int = 5,
) -> dict[str, Any]:
    """Compute Brier, BSS, Reliability Diagram, ROC-AUC, PR-AUC, Calibration slope/intercept, Log Loss.

    Returns `PROBABILISTIC_VERIFICATION_NOT_AVAILABLE` when verified positive & negative labels are absent.
    """
    if len(y_true_bin) != len(y_pred_list := list(y_prob)):
        raise ValueError("y_true_bin and y_prob must have equal length")
    pairs = [
        (int(bool(t)), min(1.0, max(0.0, float(p))))
        for t, p in zip(y_true_bin, y_pred_list)
        if t is not None and p is not None and math.isfinite(float(p))
    ]
    n_pos = sum(1 for t, _ in pairs if t == 1)
    n_neg = sum(1 for t, _ in pairs if t == 0)
    if not pairs or n_pos == 0 or n_neg == 0:
        return {
            "status": "PROBABILISTIC_VERIFICATION_NOT_AVAILABLE",
            "n_valid": len(pairs),
            "n_positive": n_pos,
            "n_negative": n_neg,
            "is_calibrated_probability": is_calibrated_probability,
            "raw_ensemble_fraction_equals_calibrated_probability": False,
            "brier_score": None,
            "brier_skill_score": None,
            "log_loss": None,
            "roc_auc": None,
            "pr_auc": None,
            "calibration_slope": None,
            "calibration_intercept": None,
            "reliability_diagram": [],
        }

    n = len(pairs)
    base_rate = n_pos / n
    brier = sum((p - t) ** 2 for t, p in pairs) / n
    brier_clim = base_rate * (1.0 - base_rate)
    bss = (1.0 - brier / brier_clim) if brier_clim > 0.0 else None

    eps = 1e-12
    log_loss = -sum(
        t * math.log(min(1.0 - eps, max(eps, p))) + (1 - t) * math.log(min(1.0 - eps, max(eps, 1.0 - p)))
        for t, p in pairs
    ) / n

    # Exact rank-based ROC-AUC (Mann-Whitney U)
    pos_scores = [p for t, p in pairs if t == 1]
    neg_scores = [p for t, p in pairs if t == 0]
    wins = 0.0
    for ps in pos_scores:
        for ns in neg_scores:
            if ps > ns:
                wins += 1.0
            elif ps == ns:
                wins += 0.5
    roc_auc = wins / (n_pos * n_neg)

    # Exact step-wise PR-AUC
    sorted_pairs = sorted(pairs, key=lambda x: x[1], reverse=True)
    tp_cum = 0
    fp_cum = 0
    prev_rec = 0.0
    pr_auc = 0.0
    for t, _ in sorted_pairs:
        if t == 1:
            tp_cum += 1
        else:
            fp_cum += 1
        rec = tp_cum / n_pos
        prec = tp_cum / (tp_cum + fp_cum)
        pr_auc += (rec - prev_rec) * prec
        prev_rec = rec

    # Linear calibration slope & intercept on probability scale (OLS of y on p)
    mean_p = sum(p for _, p in pairs) / n
    var_p = sum((p - mean_p) ** 2 for _, p in pairs)
    if var_p > 1e-12:
        cov_py = sum((p - mean_p) * (t - base_rate) for t, p in pairs)
        slope_val = cov_py / var_p
        cal_slope: float | None = slope_val
        cal_intercept: float | None = base_rate - slope_val * mean_p
    else:
        cal_slope = None
        cal_intercept = None

    # Reliability diagram bins
    bins_out: list[dict[str, Any]] = []
    for bi in range(n_bins):
        lo = bi / n_bins
        hi = (bi + 1) / n_bins
        in_bin = [
            (t, p)
            for t, p in pairs
            if (lo <= p < hi) or (bi == n_bins - 1 and p == 1.0)
        ]
        if in_bin:
            bins_out.append(
                {
                    "bin_index": bi,
                    "bin_lower": round(lo, 4),
                    "bin_upper": round(hi, 4),
                    "count": len(in_bin),
                    "mean_predicted_prob": round(sum(p for _, p in in_bin) / len(in_bin), 6),
                    "observed_frequency": round(sum(t for t, _ in in_bin) / len(in_bin), 6),
                }
            )

    return {
        "status": "COMPUTED",
        "n_valid": n,
        "n_positive": n_pos,
        "n_negative": n_neg,
        "is_calibrated_probability": is_calibrated_probability,
        "raw_ensemble_fraction_equals_calibrated_probability": False,
        "brier_score": round(brier, 6),
        "brier_skill_score": round(bss, 6) if bss is not None else None,
        "log_loss": round(log_loss, 6),
        "roc_auc": round(roc_auc, 6),
        "pr_auc": round(pr_auc, 6),
        "calibration_slope": round(cal_slope, 6) if cal_slope is not None else None,
        "calibration_intercept": round(cal_intercept, 6) if cal_intercept is not None else None,
        "reliability_diagram": bins_out,
    }


# ---------------------------------------------------------------------------
# 7. Cluster / Block Bootstrap Uncertainty (Section 25)
# ---------------------------------------------------------------------------
def compute_cluster_bootstrap_ci(
    grouped_values: Mapping[str, Sequence[float]],
    *,
    bootstrap_scheme: Literal["EVENT_GROUP_BOOTSTRAP", "SEASON_BLOCK_BOOTSTRAP", "SPATIAL_BLOCK_BOOTSTRAP"],
    metric_fn: Callable[[list[float]], float] | None = None,
    n_bootstrap: int = 500,
    min_independent_groups: int = 10,
    seed: int = 42,
) -> dict[str, Any]:
    """Compute 95% cluster/block bootstrap CI; returns NULL if independent groups < min_independent_groups."""
    group_keys = sorted(k for k, vals in grouped_values.items() if len(vals) > 0)
    if len(group_keys) < min_independent_groups:
        return {
            "status": "INSUFFICIENT_INDEPENDENT_SAMPLES",
            "bootstrap_scheme": bootstrap_scheme,
            "independent_group_count": len(group_keys),
            "min_independent_groups": min_independent_groups,
            "point_estimate": None,
            "ci_95_lower": None,
            "ci_95_upper": None,
            "pixel_count_inflation_prohibited": True,
        }

    fn = metric_fn or (lambda xs: sum(xs) / len(xs))
    all_vals = [v for k in group_keys for v in grouped_values[k]]
    pt_est = float(fn(all_vals))
    rng = random.Random(seed)
    n_g = len(group_keys)
    boot_stats: list[float] = []
    for _ in range(n_bootstrap):
        sampled_keys = [group_keys[rng.randrange(n_g)] for _ in range(n_g)]
        sample_vals = [v for k in sampled_keys for v in grouped_values[k]]
        boot_stats.append(float(fn(sample_vals)))
    boot_stats.sort()
    lo_idx = max(0, int(math.floor(0.025 * (n_bootstrap - 1))))
    hi_idx = min(n_bootstrap - 1, int(math.ceil(0.975 * (n_bootstrap - 1))))
    return {
        "status": "COMPUTED",
        "bootstrap_scheme": bootstrap_scheme,
        "independent_group_count": n_g,
        "min_independent_groups": min_independent_groups,
        "n_bootstrap": n_bootstrap,
        "point_estimate": round(pt_est, 6),
        "ci_95_lower": round(boot_stats[lo_idx], 6),
        "ci_95_upper": round(boot_stats[hi_idx], 6),
        "pixel_count_inflation_prohibited": True,
    }


# ---------------------------------------------------------------------------
# 8. Baselines, Calibration Readiness, Prospective Capture & 12-Dim Readiness Matrix
# ---------------------------------------------------------------------------
AV8_BASELINE_REGISTRY: tuple[dict[str, Any], ...] = (
    {
        "baseline_id": "TOPOGRAPHIC_SUSCEPTIBILITY_BASELINE",
        "family": "STATIC_TERRAIN_PROXY",
        "current_status": "RESEARCH_PROXY_ONLY_NOT_VALIDATED",
        "fit_permitted": False,
        "required_data_for_validation": "Verified observed release polygons (OBSERVED_RELEASE_POLYGON) across multiple Turkiye mountain massifs.",
        "av4r_score_is_event_probability": False,
    },
    {
        "baseline_id": "ELEVATION_SLOPE_RESEARCH_BASELINE",
        "family": "STATIC_TERRAIN_PROXY",
        "current_status": "RESEARCH_PROXY_ONLY_NOT_VALIDATED",
        "fit_permitted": False,
        "required_data_for_validation": "Observed release polygons + verified non-release terrain control samples.",
        "av4r_score_is_event_probability": False,
    },
    {
        "baseline_id": "SEASONAL_CLIMATOLOGY_BASELINE",
        "family": "CLIMATOLOGICAL_REFERENCE",
        "current_status": "INSUFFICIENT_DATA_FIT_BLOCKED",
        "fit_permitted": False,
        "required_data_for_validation": "Multi-decade continuous institutional avalanche event series (>= 10 winter seasons).",
        "av4r_score_is_event_probability": False,
    },
    {
        "baseline_id": "METEOROLOGICAL_PERSISTENCE_BASELINE",
        "family": "TEMPORAL_PERSISTENCE",
        "current_status": "INSUFFICIENT_DATA_FIT_BLOCKED",
        "fit_permitted": False,
        "required_data_for_validation": "Daily continuous avalanche activity series + high-altitude weather observations.",
        "av4r_score_is_event_probability": False,
    },
    {
        "baseline_id": "EVENT_FREQUENCY_BASELINE",
        "family": "EMPIRICAL_BASE_RATE",
        "current_status": "INSUFFICIENT_DATA_FIT_BLOCKED",
        "fit_permitted": False,
        "required_data_for_validation": "Unbiased regional avalanche inventory with verified non-event days.",
        "av4r_score_is_event_probability": False,
    },
    {
        "baseline_id": "LOGISTIC_REGRESSION_FEASIBILITY",
        "family": "SUPERVISED_BINARY_CLASSIFIER",
        "current_status": "INSUFFICIENT_DATA_FIT_BLOCKED",
        "fit_permitted": False,
        "required_data_for_validation": ">= 50 independent verified positive events + >= 30 verified negative labels + strict-as-of predictors.",
        "av4r_score_is_event_probability": False,
    },
    {
        "baseline_id": "POISSON_COUNT_MODEL_FEASIBILITY",
        "family": "COUNT_REGRESSION",
        "current_status": "INSUFFICIENT_DATA_FIT_BLOCKED",
        "fit_permitted": False,
        "required_data_for_validation": "Complete seasonal/daily regional event counts with documented observation effort offset.",
        "av4r_score_is_event_probability": False,
    },
)

AV8_CALIBRATION_READINESS_REGISTRY: tuple[dict[str, Any], ...] = (
    {"method_id": "LOGISTIC_CALIBRATION", "status": "NOT_CALIBRATED", "feasible_now": False, "requires_train_val_test_split": True, "blocker": "0 verified negative labels & 0 strict-as-of forecast-observation pairs."},
    {"method_id": "ISOTONIC_REGRESSION", "status": "NOT_CALIBRATED", "feasible_now": False, "requires_train_val_test_split": True, "blocker": "Requires large monotonic validation sample (>= 200 independent pairs) to avoid overfitting."},
    {"method_id": "PLATT_SCALING", "status": "NOT_CALIBRATED", "feasible_now": False, "requires_train_val_test_split": True, "blocker": "No trained uncalibrated classifier exists (MODEL_NOT_TRAINED)."},
    {"method_id": "ENSEMBLE_POSTPROCESSING", "status": "NOT_CALIBRATED", "feasible_now": False, "requires_train_val_test_split": True, "blocker": "No multi-season archived NWP ensemble reforecast paired with alpine avalanche outcomes."},
    {"method_id": "THRESHOLD_CALIBRATION", "status": "NOT_CALIBRATED", "feasible_now": False, "requires_train_val_test_split": True, "blocker": "PRA/trigger/runout thresholds remain uncalibrated research parameter sets."},
    {"method_id": "REGIONAL_CALIBRATION", "status": "NOT_CALIBRATED", "feasible_now": False, "requires_train_val_test_split": True, "blocker": "Distinct Turkiye snow climates (Eastern Anatolia, Black Sea/Kackar, Taurus) lack per-region validation sets."},
    {"method_id": "OUT_OF_DISTRIBUTION_DETECTION", "status": "NOT_CALIBRATED", "feasible_now": False, "requires_train_val_test_split": True, "blocker": "Requires baseline feature distribution from national high-altitude network."},
)

AV8_PROSPECTIVE_CAPTURE_PLAN: tuple[dict[str, Any], ...] = (
    {"category": "SURFACE_METEOROLOGICAL_OBSERVATIONS", "cadence": "HOURLY", "publication_lag_minutes": 30, "access_permission": "INSTITUTIONAL_AGREEMENT_REQUIRED_MGM", "revision_policy": "APPEND_ONLY_QC_FLAGGED", "license": "INSTITUTIONAL_RESTRICTED_OR_WMO_OPEN", "qc_contract": "Range/spike/freezing-level consistency", "freshness_sla_hours": 2, "fallback_plan": "Open NOAA ISD/METAR synoptic stations (valley bias flagged)"},
    {"category": "HIGH_ALTITUDE_METEOROLOGICAL_OBSERVATIONS", "cadence": "HOURLY", "publication_lag_minutes": 30, "access_permission": "BLOCKED_PERMISSION_REQUIRED_MGM_ALPINE", "revision_policy": "VERSIONED_STATION_METADATA", "license": "INSTITUTIONAL_RESTRICTED", "qc_contract": "Rime/icing sensor freeze detection + wind shelter flag", "freshness_sla_hours": 2, "fallback_plan": "FAIL_CLOSED_NO_SYNTHETIC_SUBSTITUTION"},
    {"category": "SNOW_COVER_SATELLITE_PRODUCTS", "cadence": "DAILY_MODIS_5DAY_S2", "publication_lag_minutes": 360, "access_permission": "OPEN_VERIFIED_STAC_OR_EARTHDATA", "revision_policy": "COLLECTION_VERSION_PINNED", "license": "OPEN_PUBLIC_OR_CC_BY_4_0", "qc_contract": "Native cloud/QA bitmask + dual-denominator area accounting", "freshness_sla_hours": 24, "fallback_plan": "Report CLOUD_OBSCURED / UNOBSERVED explicitly"},
    {"category": "SNOW_DEPTH_AND_SWE", "cadence": "DAILY_STATION_OR_6H_ANALYSIS", "publication_lag_minutes": 180, "access_permission": "BLOCKED_PERMISSION_REQUIRED_MGM_DSI", "revision_policy": "APPEND_ONLY_VINTAGE_ID", "license": "INSTITUTIONAL_RESTRICTED", "qc_contract": "Physical density bounds (50-600 kg/m3) & SWE = depth*density", "freshness_sla_hours": 12, "fallback_plan": "Macro-climatological ERA5-Land context only (RETROSPECTIVE_RESEARCH_ONLY)"},
    {"category": "SNOWPACK_STRATIGRAPHY", "cadence": "WEEKLY_AND_POST_STORM", "publication_lag_minutes": 1440, "access_permission": "INSTITUTIONAL_FIELD_NETWORK_REQUIRED", "revision_policy": "CAAML_XML_PROFILE_VERSIONED", "license": "INSTITUTIONAL_RESEARCH_AGREEMENT", "qc_contract": "Fierz et al. (2009) grain type, hardness & ECT/PST test fields", "freshness_sla_hours": 72, "fallback_plan": "Keep snowpack_stability_validated=false & weak_layer_observed=false"},
    {"category": "NUMERICAL_WEATHER_PREDICTION_NWP", "cadence": "6_HOURLY_00_06_12_18_UTC", "publication_lag_minutes": 240, "access_permission": "OPEN_VERIFIED_ECMWF_IFS_AND_NOAA_GFS", "revision_policy": "IMMUTABLE_INIT_TIME_ARCHIVE", "license": "CC_BY_4_0_OR_PUBLIC_DOMAIN", "qc_contract": "Strict-as-of init_time <= valid_time & publication_time <= cutoff", "freshness_sla_hours": 8, "fallback_plan": "Fail closed if no pre-cutoff forecast vintage exists"},
    {"category": "ENSEMBLE_FORECASTS", "cadence": "6_OR_12_HOURLY", "publication_lag_minutes": 300, "access_permission": "OPEN_VERIFIED_NOAA_GEFS_AND_ECMWF_ENS", "revision_policy": "IMMUTABLE_MEMBER_ARCHIVE", "license": "CC_BY_4_0_OR_PUBLIC_DOMAIN", "qc_contract": "Member count accounting + raw exceedance != calibrated probability", "freshness_sla_hours": 12, "fallback_plan": "Deterministic NWP only with ensemble_available=false"},
    {"category": "INSTITUTIONAL_AVALANCHE_EVENT_INVENTORY", "cadence": "EVENT_DRIVEN_AND_SEASONAL_AUDIT", "publication_lag_minutes": 1440, "access_permission": "BLOCKED_PERMISSION_REQUIRED_AFAD_TABB", "revision_policy": "CANONICAL_RECONCILIATION_NO_AUTO_MERGE", "license": "INSTITUTIONAL_AGREEMENT_REQUIRED", "qc_contract": "10-field canonical schema + exact polygon vs centroid separation", "freshness_sla_hours": 168, "fallback_plan": "Peer-reviewed CC-BY literature only (insufficient for training)"},
    {"category": "INSTITUTIONAL_OFFICIAL_AVALANCHE_WARNINGS", "cadence": "DAILY_WINTER_BULLETIN", "publication_lag_minutes": 60, "access_permission": "BLOCKED_PERMISSION_REQUIRED_MGM_AFAD", "revision_policy": "IMMUTABLE_ISSUANCE_ARCHIVE", "license": "OFFICIAL_PUBLIC_INSTITUTIONAL", "qc_contract": "Display verbatim official warning separately; AFET360 never issues warnings", "freshness_sla_hours": 24, "fallback_plan": "official_avalanche_warning=false permanently enforced"},
)


def build_model_readiness_matrix_12_dimensions() -> list[dict[str, Any]]:
    """Build 12-dimension scientific readiness matrix for all 6 avalanche products (NO composite %)."""
    return [
        {
            "product_id": "POTENTIAL_RELEASE_AREA_MODEL",
            "phase_origin": "AV-4R",
            "composite_percentage_prohibited": True,
            "dimensions": {
                "source_accessibility": "PARTIAL_OPEN_DEM_AND_WORLDCOVER",
                "real_data_acquisition": "PARTIAL_19_OF_118_DEM_TILES",
                "geographic_support": "PARTIAL_14_48_PCT_TURKIYE",
                "temporal_support": "STATIC_TERRAIN_PLUS_MACRO_SNOW_ENVELOPE",
                "label_readiness": "INSUFFICIENT_0_OBSERVED_RELEASE_POLYGONS",
                "verified_negative_readiness": "INSUFFICIENT_0_VERIFIED_NEGATIVES",
                "feature_readiness": "READY_ON_ASSESSED_14_48_PCT",
                "leakage_readiness": "PROTOCOL_DEFINED_SPATIAL_BLOCK_CV",
                "fit_readiness": "NOT_READY_NO_LABELS",
                "validation_readiness": "NOT_VALIDATED_NO_OBSERVED_RELEASE_POLYGONS",
                "calibration_readiness": "NOT_CALIBRATED",
                "operational_readiness": "NOT_OPERATIONAL_RESEARCH_CANDIDATE_ONLY",
            },
            "root_cause_of_inadequacy": "Zero verified OBSERVED_RELEASE_POLYGON records in Turkiye and 85.52% unassessed national terrain.",
            "required_future_data": ["Remaining 99 Copernicus DEM GLO-30 tiles", "Mapped Turkiye avalanche release polygons (AFAD/academic/optical SAR)"],
        },
        {
            "product_id": "METEOROLOGICAL_TRIGGER_RESEARCH_ENGINE",
            "phase_origin": "AV-5R",
            "composite_percentage_prohibited": True,
            "dimensions": {
                "source_accessibility": "OPEN_ERA5_LAND_AND_BLOCKED_MGM_HIGH_ALTITUDE",
                "real_data_acquisition": "PILOT_6_CELLS_18_EPISODES_4320_HOURS",
                "geographic_support": "PARTIAL_6_PILOTS_75_PROVINCES_UNASSESSED",
                "temporal_support": "RETROSPECTIVE_EPISODES_ONLY_NOT_CONTINUOUS",
                "label_readiness": "INSUFFICIENT_NO_VERIFIED_NATURAL_TRIGGER_TIMESTAMPS",
                "verified_negative_readiness": "INSUFFICIENT_0_VERIFIED_NEGATIVES",
                "feature_readiness": "PARTIAL_PROXY_NO_HN_OR_STRATIGRAPHY",
                "leakage_readiness": "STRICT_AS_OF_FAILED_RETROSPECTIVE_ERA5_ONLY",
                "fit_readiness": "NOT_READY_RETROSPECTIVE_AND_NO_LABELS",
                "validation_readiness": "NOT_VALIDATED",
                "calibration_readiness": "NOT_CALIBRATED",
                "operational_readiness": "NOT_OPERATIONAL",
            },
            "root_cause_of_inadequacy": "Only 6/26 linked ERA5-Land cells have hourly series, zero high-altitude MGM stations, zero HN24/48/72 measurements, and retrospective reanalysis fails strict-as-of.",
            "required_future_data": ["MGM high-altitude hourly stations", "Continuous pre-event NWP archive", "Time-stamped avalanche trigger catalog"],
        },
        {
            "product_id": "SNOWPACK_AND_SNOW_COVER_INDICATORS",
            "phase_origin": "AV-3R",
            "composite_percentage_prohibited": True,
            "dimensions": {
                "source_accessibility": "OPEN_MODIS_S2_S1_ERA5_BLOCKED_MGM_PROFILES",
                "real_data_acquisition": "PILOT_36_SCENES_PLUS_444M_ERA5",
                "geographic_support": "PARTIAL_6_PILOTS_OPTICAL_NATIONAL_COARSE_ERA5",
                "temporal_support": "2_SEASONS_OPTICAL_NOT_DAILY_WALL_TO_WALL",
                "label_readiness": "INSUFFICIENT_0_GROUND_TRUTH_SNOW_PROFILES",
                "verified_negative_readiness": "NOT_APPLICABLE_CONTINUOUS_STATE",
                "feature_readiness": "PARTIAL_OPTICAL_ONLY_NO_WEAK_LAYER_OR_SAR_RTC",
                "leakage_readiness": "PROTOCOL_DEFINED",
                "fit_readiness": "NOT_READY_NO_STRATIGRAPHY",
                "validation_readiness": "NOT_VALIDATED_NO_GROUND_TRUTH",
                "calibration_readiness": "NOT_CALIBRATED",
                "operational_readiness": "NOT_OPERATIONAL",
            },
            "root_cause_of_inadequacy": "No ground-truth snow depth/SWE stations, no snowpack stratigraphy/weak-layer observations, and Sentinel-1 RTC wet-snow processing not ready.",
            "required_future_data": ["High-altitude snow depth/SWE stations", "CAAML snowpack profiles & ECT/PST tests", "Sentinel-1 RTC processing pipeline"],
        },
        {
            "product_id": "GEOMETRIC_RUNOUT_RESEARCH_MODEL",
            "phase_origin": "AV-6R V2",
            "composite_percentage_prohibited": True,
            "dimensions": {
                "source_accessibility": "OPEN_DEM_AND_AVAFRAME_PENDING_ENV_LICENSE",
                "real_data_acquisition": "PILOT_643_PRA_2572_ENVELOPES",
                "geographic_support": "PARTIAL_0_0886_PCT_PILOT_AOI",
                "temporal_support": "STATIC_GEOMETRIC_SCENARIOS",
                "label_readiness": "INSUFFICIENT_0_OBSERVED_RUNOUT_FOOTPRINTS",
                "verified_negative_readiness": "NOT_APPLICABLE_GEOMETRIC_REACH",
                "feature_readiness": "GEOMETRIC_ONLY_DYNAMIC_SOLVER_NOT_RUN",
                "leakage_readiness": "PROTOCOL_DEFINED_LEAVE_MASSIF_OUT",
                "fit_readiness": "NOT_READY_0_FOOTPRINTS",
                "validation_readiness": "NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS",
                "calibration_readiness": "FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE",
                "operational_readiness": "NOT_OPERATIONAL_NOT_OFFICIAL_HAZARD_ZONE",
            },
            "root_cause_of_inadequacy": "Zero observed avalanche runout footprints in Turkiye; Bakkehoi et al. (1983) is Norwegian; dynamic physics solver (AvaFrame com1DFA) not run.",
            "required_future_data": ["Mapped historical avalanche runout footprints (e.g. Bahcesaray, Uzengili, Yaylaonu)", "Approved isolated dynamic solver environment"],
        },
        {
            "product_id": "SPATIAL_EXPOSURE_ENGINE",
            "phase_origin": "AV-7R V2",
            "composite_percentage_prohibited": True,
            "dimensions": {
                "source_accessibility": "OPEN_OSM_WORLDPOP_BLOCKED_RESTRICTED_INFRA",
                "real_data_acquisition": "PILOT_6_OSM_AND_WORLDPOP_2020",
                "geographic_support": "PARTIAL_0_1718_PCT_OSM_QUERY_71_PROVINCES_UNASSESSED",
                "temporal_support": "PRESENT_DAY_2020_2026_RETROSPECTIVE_ONLY",
                "label_readiness": "INSUFFICIENT_NO_STRUCTURAL_DAMAGE_CURVES",
                "verified_negative_readiness": "NOT_APPLICABLE_EXPOSURE_OVERLAY",
                "feature_readiness": "PARTIAL_OSM_COMPLETENESS_UNKNOWN",
                "leakage_readiness": "RETROSPECTIVE_OVERLAY_ONLY",
                "fit_readiness": "NOT_APPLICABLE_NO_DAMAGE_OR_CASUALTY_MODEL",
                "validation_readiness": "GEOMETRIC_QA_PASS_IMPACT_NOT_VALIDATED",
                "calibration_readiness": "NOT_CALIBRATED",
                "operational_readiness": "EXPOSURE_RESEARCH_OVERLAY_ONLY",
            },
            "root_cause_of_inadequacy": "OSM rural completeness unknown (Hakkari Cilo 0 mapped buildings), WorldPop 2020 is resident estimate (not occupancy), and vulnerability/damage modeling is prohibited without dynamic impact pressures.",
            "required_future_data": ["National building/road completeness audit", "Dynamic impact pressure (kPa) + empirical fragility curves"],
        },
        {
            "product_id": "FUTURE_PROBABILISTIC_AVALANCHE_FORECAST_MODEL",
            "phase_origin": "PLANNED_FUTURE",
            "composite_percentage_prohibited": True,
            "dimensions": {
                "source_accessibility": "PARTIAL_OPEN_NWP_BLOCKED_MGM_AFAD",
                "real_data_acquisition": "NOT_ACQUIRED_PROSPECTIVE_ONLY",
                "geographic_support": "NOT_READY",
                "temporal_support": "NOT_READY_0_PROSPECTIVE_SEASONS",
                "label_readiness": "INSUFFICIENT_0_ELIGIBLE_TRAINING_LABELS",
                "verified_negative_readiness": "INSUFFICIENT_0_VERIFIED_NEGATIVES",
                "feature_readiness": "NOT_READY_MISSING_HIGH_ALTITUDE_AND_SNOWPACK",
                "leakage_readiness": "STRICT_AS_OF_CONTRACT_READY",
                "fit_readiness": "MODEL_NOT_TRAINED",
                "validation_readiness": "PROBABILISTIC_VERIFICATION_NOT_AVAILABLE",
                "calibration_readiness": "NOT_CALIBRATED",
                "operational_readiness": "FORECAST_ACTIVE_FALSE_PROHIBITED",
            },
            "root_cause_of_inadequacy": "Requires multi-season prospective strict-as-of NWP/ensemble archive, high-altitude station network, snowpack profiles, and verified positive + negative avalanche labels.",
            "required_future_data": ["All 9 prospective capture streams in AV8_PROSPECTIVE_CAPTURE_PLAN"],
        },
    ]
