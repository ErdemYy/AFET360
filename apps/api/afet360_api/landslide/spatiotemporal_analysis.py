"""LS-4 Spatiotemporal Research Analysis, Earthquake Trigger Prep & LS-5 Model Readiness Gates.

Enforces AFET360 scientific boundaries:
- Pseudo-replication guard: 10,206 footprints belong to ONLY 8 rainfall episodes; classic
  independent-sample p-values over footprints are strictly prohibited.
- Dogankent_2020 (5,957 footprints = 58.37%) dominance is reported alongside episode-balanced
  statistics.
- Earthquake cross-hazard preparation aligns with Earthquake PR #7 read-only contracts without
  fabricating PGA/PGV values or bypassing Kahramanmaras LICENSE_REVIEW_REQUIRED.
- 13-dimension LS-5 model readiness assessment is strictly fail-closed (`NOT_MODEL_READY`,
  `MODEL_NOT_TRAINED`, `negative_label_count = 0`, `forecast_active = False`,
  `official_warning = False`).
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field

from ..science.common import Contract
from .trigger_episodes import EPISODE_TEMPORAL_REGISTRY


class EarthquakeTriggerCandidateContract(Contract):
    """Cross-hazard earthquake-triggered landslide candidate feature contract (read-only prep)."""

    earthquake_event_id: str
    source_provider: Literal["USGS", "AFAD_METADATA_ONLY"]
    magnitude: float = Field(ge=0.0, le=10.0)
    magnitude_type: str
    event_timestamp_utc: str
    epicentral_distance_km: float = Field(ge=0.0)
    hypocentral_distance_km: float = Field(ge=0.0)
    shaking_intensity_provenance: Literal[
        "NOT_AVAILABLE_NO_SHAKEMAP", "USGS_SHAKEMAP"
    ] = "NOT_AVAILABLE_NO_SHAKEMAP"
    ground_motion_available: bool = False
    pga_g: float | None = None
    pgv_cm_s: float | None = None
    spatial_relationship: Literal["WITHIN_CANDIDATE_RADIUS", "OUTSIDE_CANDIDATE_RADIUS"]
    temporal_relationship: Literal["POST_EARTHQUAKE_WINDOW", "UNRESOLVED_TEMPORAL"]
    evidence_confidence: Literal["EXPLORATORY_PROXIMITY_ONLY", "UNVALIDATED"] = (
        "EXPLORATORY_PROXIMITY_ONLY"
    )
    causal_claim_allowed: Literal[False] = False
    kahramanmaras_inventory_status: Literal["LICENSE_REVIEW_REQUIRED"] = (
        "LICENSE_REVIEW_REQUIRED"
    )


class ReadinessGateDimension(Contract):
    dimension_id: str
    title: str
    status: Literal["PASS", "PARTIAL", "BLOCKED"]
    threshold_proposal: str
    threshold_frozen: Literal[False] = False
    current_evidence: str
    scientific_gap: str


class ModelReadinessAssessment(Contract):
    phase: Literal["LS-4"] = "LS-4"
    overall_readiness: Literal["NOT_MODEL_READY"] = "NOT_MODEL_READY"
    model_status: Literal["MODEL_NOT_TRAINED"] = "MODEL_NOT_TRAINED"
    forecast_active: Literal[False] = False
    official_warning: Literal[False] = False
    negative_label_count: Literal[0] = 0
    confirmed_independent_event_count: None = None
    passed_dimension_count: int = Field(ge=0)
    partial_dimension_count: int = Field(ge=0)
    blocked_dimension_count: int = Field(ge=0)
    dimensions: tuple[ReadinessGateDimension, ...]


def compute_episode_distribution_summary() -> dict[str, object]:
    """Compute footprint-weighted vs episode-balanced descriptive statistics with pseudo-replication guard."""
    counts = [ep.footprint_count for ep in EPISODE_TEMPORAL_REGISTRY]
    total_fp = sum(counts)
    sorted_counts = sorted(counts)
    mid = len(sorted_counts) // 2
    median_ep_count = (sorted_counts[mid - 1] + sorted_counts[mid]) / 2.0
    dogankent = next(
        ep for ep in EPISODE_TEMPORAL_REGISTRY if ep.episode_id == "dogankent_2020"
    )
    exact_date_eps = [
        ep for ep in EPISODE_TEMPORAL_REGISTRY if ep.antecedent_feature_eligible
    ]
    year_only_eps = [
        ep for ep in EPISODE_TEMPORAL_REGISTRY if not ep.antecedent_feature_eligible
    ]
    return {
        "total_footprints": total_fp,
        "total_rainfall_episodes": len(EPISODE_TEMPORAL_REGISTRY),
        "effective_independent_episode_count": len(EPISODE_TEMPORAL_REGISTRY),
        "exact_date_verified_episodes": len(exact_date_eps),
        "exact_date_verified_footprints": sum(
            ep.footprint_count for ep in exact_date_eps
        ),
        "year_only_blocked_episodes": len(year_only_eps),
        "year_only_blocked_footprints": sum(ep.footprint_count for ep in year_only_eps),
        "dogankent_2020_footprint_count": dogankent.footprint_count,
        "dogankent_2020_share_pct": dogankent.footprint_share_pct,
        "per_episode_footprint_median": median_ep_count,
        "per_episode_footprint_min": min(counts),
        "per_episode_footprint_max": max(counts),
        "pseudo_replication_guard": (
            "10,206 polygons represent ONLY 8 independent rainfall episodes. "
            "Classical independent-sample p-values over footprints are invalid and prohibited."
        ),
        "inferential_statistics_status": "EXPLORATORY_NOT_VALIDATED",
        "density_probability_disclaimer": (
            "Descriptive historical footprint density is NOT physical landslide probability; "
            "complete mapping coverage polygons are absent."
        ),
        "episodes": [
            {
                "episode_id": ep.episode_id,
                "province_id": ep.province_id,
                "province_name_tr": ep.province_name_tr,
                "footprint_count": ep.footprint_count,
                "share_pct": ep.footprint_share_pct,
                "date_precision": ep.date_precision.value,
                "antecedent_feature_eligible": ep.antecedent_feature_eligible,
            }
            for ep in EPISODE_TEMPORAL_REGISTRY
        ],
    }


def evaluate_ls5_model_readiness() -> ModelReadinessAssessment:
    """Evaluate all 13 LS-5 pre-modeling readiness gates fail-closed."""
    dims = (
        ReadinessGateDimension(
            dimension_id="verified_inventory_availability",
            title="Verified Open Historical Inventory",
            status="PARTIAL",
            threshold_proposal=">= 3 independent regional/national open inventories covering >= 20 episodes",
            current_evidence="1 open CC BY 4.0 regional inventory (Zenodo 15017591: 10,206 footprints, 8 episodes, Eastern Black Sea only).",
            scientific_gap="National inventory (MTA/AFAD) and Kahramanmaras co-seismic inventories remain license-gated.",
        ),
        ReadinessGateDimension(
            dimension_id="inventory_temporal_precision",
            title="Inventory Temporal Precision",
            status="PARTIAL",
            threshold_proposal=">= 90% of modeled episodes with verified daily/hourly event windows",
            current_evidence="5/8 episodes (9,818/10,206 = 96.2% footprints) have corroborated event dates; 3/8 (388 footprints) remain YEAR-only.",
            scientific_gap="Individual landslide failure hour within multi-day storms is unrecorded.",
        ),
        ReadinessGateDimension(
            dimension_id="event_group_sample_adequacy",
            title="Independent Event-Group Sample Adequacy",
            status="BLOCKED",
            threshold_proposal=">= 15 balanced independent rainfall episodes for leave-one-event-out generalization",
            current_evidence="Only 8 total episodes (5 date-verified); Dogankent_2020 accounts for 58.37% of all polygons.",
            scientific_gap="Severe event-group imbalance and tiny episode N prevent reliable out-of-event generalization.",
        ),
        ReadinessGateDimension(
            dimension_id="terrain_coverage",
            title="DEM & Terrain Conditioning Coverage",
            status="PARTIAL",
            threshold_proposal="100% DEM coverage over all training and holdout episodes",
            current_evidence="Rize pilot GLO-30 covers 1,211/10,206 footprints (11.9%); 8,995 footprints outside pilot DEM.",
            scientific_gap="National 90 m screening and multi-episode 30 m DEM processing not yet executed.",
        ),
        ReadinessGateDimension(
            dimension_id="pixel_spatial_support",
            title="Footprint Pixel Spatial Support",
            status="BLOCKED",
            threshold_proposal=">= 70% of footprints with >= 4.0 area-weighted effective DEM pixels",
            current_evidence="1,209/1,211 (99.83%) Rize pilot footprints have < 4.0 area-weighted 30 m pixels (median ~178 m^2).",
            scientific_gap="30 m DSM cannot resolve sub-pixel shallow landslide geometry; slope-unit modeling or <=5 m DTM needed.",
        ),
        ReadinessGateDimension(
            dimension_id="slope_unit_scientific_validation",
            title="Slope-Unit Scientific Validation",
            status="BLOCKED",
            threshold_proposal="Contiguous, homogeneous slope units validated via r.slopeunits or smoothed watershed units (<5% disconnected)",
            current_evidence="4,430 candidate half-basin units (97.1% coverage, 0 overlap) but 3,998/4,430 are disconnected MultiPolygons.",
            scientific_gap="GRASS r.slopeunits unavailable in runtime; aspect-hemisphere fragmentation must be resolved before LS-5.",
        ),
        ReadinessGateDimension(
            dimension_id="meteorological_temporal_completeness",
            title="Meteorological Antecedent Completeness",
            status="PARTIAL",
            threshold_proposal=">= 95% hourly completeness across 24h/72h/7d/30d windows for all modeled episodes",
            current_evidence="5/5 date-verified episodes acquired via Open-Meteo ERA5-Land (~11 km reanalysis, as_of_eligible=False); 3 YEAR-only episodes blocked.",
            scientific_gap="Retrospective ~11 km reanalysis lacks station-level orographic rainfall extremes (MGM PURCHASE_REQUIRED).",
        ),
        ReadinessGateDimension(
            dimension_id="mapping_observation_coverage",
            title="Mapping & Observation Coverage Polygons",
            status="BLOCKED",
            threshold_proposal="Explicit mapped-area polygons distinguishing surveyed-no-slide from unsurveyed terrain",
            current_evidence="No explicit mapped-extent polygons provided in Zenodo 15017591; absence != stability.",
            scientific_gap="Cannot compute true spatial landslide density or verified negative samples.",
        ),
        ReadinessGateDimension(
            dimension_id="canonical_event_assessment",
            title="Cross-Source Canonical Deduplication",
            status="BLOCKED",
            threshold_proposal="Verified cross-source deduplication with confirmed_independent_event_count",
            current_evidence="confirmed_independent_event_count = NULL (NASA COOLR unreachable, MTA/AFAD gated).",
            scientific_gap="Cross-catalog independence unverified.",
        ),
        ReadinessGateDimension(
            dimension_id="positive_unlabeled_eligibility",
            title="Positive-Unlabeled (PU) vs Verified Negatives",
            status="PARTIAL",
            threshold_proposal="Explicit PU learning protocol; classical supervised probability calibration prohibited without verified negatives",
            current_evidence="negative_label_count = 0; positive-only observations preserved cleanly.",
            scientific_gap="Classical calibrated probability output is scientifically invalid without verified negative labels.",
        ),
        ReadinessGateDimension(
            dimension_id="independent_holdout_availability",
            title="Independent Geographic & Event Holdout",
            status="BLOCKED",
            threshold_proposal=">= 2 geographically distinct holdout basins with full DEM + verified dates",
            current_evidence="Rize pilot contains only Kaptanpasa_2015/2017 (same basin) and 2 Of footprints.",
            scientific_gap="Single-basin pilot cannot validate national Turkish generalization.",
        ),
        ReadinessGateDimension(
            dimension_id="source_licensing",
            title="Source Licensing & Redistribution Governance",
            status="PASS",
            threshold_proposal="100% open/attributed sources for active pipelines; restricted sources fail-closed",
            current_evidence="Zenodo 15017591 (CC BY 4.0), SoilGrids (CC BY 4.0), Copernicus DEM+WBM, Open-Meteo ERA5-Land (CC BY 4.0) verified; MTA/MGM/AFAD/KMaraş fail-closed.",
            scientific_gap="None for open sources; lithology (MTA) and gauge rainfall (MGM) remain unavailable.",
        ),
        ReadinessGateDimension(
            dimension_id="leakage_controls",
            title="Temporal & Spatial Leakage Prevention",
            status="PASS",
            threshold_proposal="Strict pre-event cutoffs, event-period separation, zero-fill prohibition, and episode grouping enforced in code & tests",
            current_evidence="Enforced in trigger_episodes.py, ls_0006 constraints, and automated unit/PostGIS tests.",
            scientific_gap="None in software controls; as-of operational forecast archive still absent.",
        ),
    )
    return ModelReadinessAssessment(
        passed_dimension_count=sum(1 for d in dims if d.status == "PASS"),
        partial_dimension_count=sum(1 for d in dims if d.status == "PARTIAL"),
        blocked_dimension_count=sum(1 for d in dims if d.status == "BLOCKED"),
        dimensions=dims,
    )
