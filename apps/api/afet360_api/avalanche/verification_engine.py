"""AVALANCHE-8R: Hardened Model Verification, Data Adequacy, Uncertainty, Calibration Readiness &
Leakage-Free Evaluation Engine (`av8r.model_verification.v2`).

Strictly enforces:
- Independent evaluation of 6 scientific avalanche products (software tests != scientific validation).
- Zero ML model training, zero operational forecasting, zero official warning issuance.
- No report != no event; missing label != negative label; unassessed terrain != safe terrain.
- Historical label integrity: verified independent event ID, source provenance, evidenced status,
  true location precision (settlement/province centroids never treated as release points),
  geometry role + verification status + source evidence for observed polygons/footprints,
  and verified structured impact evidence.
- Verified negative label uniqueness, observation duration/area/method/provenance/detection capability,
  and AFET360 candidate research gate governance (not universal scientific standard).
- Strict-as-of UTC timezone-aware temporal envelope with source-type-specific required fields,
  explicit target_valid_time vs predictor availability separation, and RETROSPECTIVE_RESEARCH_ONLY lock.
- Real timestamp-enforced chronological embargo (train|val and val|test) and spatial leakage guard
  (missing group ID, duplicate event across groups, overlapping blocks, shared DEM/meteo support, buffer purge).
- Strict binary {0, 1} validation (no bool() coercion), exact F1 = 2TP/(2TP+FP+FN), [0, 1] probability
  range rejection (no silent clipping), tie-aware ROC-AUC, score-grouped Average Precision vs
  trapezoidal PR-AUC, independent training-period Brier Skill Score reference, separated OLS vs
  logistic calibration, 6-state PRA/runout missing/censored geometry handling, and pooled vs
  equal-weight cluster bootstrap uncertainty QA.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
import math
import random
import re
from typing import Any, Callable, Literal, Mapping, Sequence

from pyproj import Geod
from pydantic import BaseModel, ConfigDict

from .runout_engine import compute_geodesic_area_m2

AV8_METHOD_VERSION: str = "av8r.model_verification.v2"
GEOD = Geod(ellps="WGS84")
LOG_LOSS_EPSILON: float = 1e-12
_WINTER_SEASON_RE = re.compile(r"^(\d{4})-(\d{4})$")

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
# Internal Strict Validation Helpers
# ---------------------------------------------------------------------------
_VERIFIED_EVENT_STATUSES: frozenset[str] = frozenset(
    {
        "VERIFIED_PEER_REVIEWED",
        "SINGLE_SOURCE_DOCUMENTED",
        "CORROBORATED_MULTI_SOURCE",
        "VERIFIED_INSTITUTIONAL",
    }
)
_UNVERIFIED_EVENT_STATUSES: frozenset[str] = frozenset(
    {
        "UNVERIFIED_REPORT",
        "UNVERIFIED_CANDIDATE",
    }
)
_APPROXIMATE_GEOMETRY_TYPES: frozenset[str] = frozenset(
    {
        "SETTLEMENT_CENTROID",
        "ADMIN_PROVINCE_ONLY",
        "ADMIN_DISTRICT_ONLY",
        "PROVINCE_CENTROID",
        "APPROXIMATE_POINT",
        "UNKNOWN",
    }
)
_VALID_NEGATIVE_METHODS: frozenset[str] = frozenset(
    {
        "FIELD_PATROL_CONFIRMED_NO_AVALANCHE",
        "CONTINUOUS_RADAR_OR_INFRASOUND_CLEAR",
        "CLOUD_FREE_POST_STORM_OPTICAL_INSPECTION",
    }
)
_VALID_DETECTION_CAPABILITIES: frozenset[str] = frozenset(
    {
        "HIGH_DIRECT_PATROL",
        "CONTINUOUS_INSTRUMENTAL",
        "HIGH_RES_CLOUD_FREE_OPTICAL",
    }
)


def _is_utc_aware(dt: datetime | None) -> bool:
    if dt is None:
        return False
    return dt.tzinfo is not None and dt.utcoffset() == timedelta(0)


def _parse_utc_datetime(val: Any) -> datetime | None:
    if val is None:
        return None
    if isinstance(val, datetime):
        return val if _is_utc_aware(val) else None
    if isinstance(val, str):
        s = val.strip()
        if not s:
            return None
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        try:
            parsed = datetime.fromisoformat(s)
        except ValueError:
            return None
        return parsed if _is_utc_aware(parsed) else None
    return None


def _validate_strict_binary_label(val: Any, *, field_name: str) -> int:
    if isinstance(val, bool) or not isinstance(val, int) or val not in (0, 1):
        raise ValueError(f"{field_name} must be strictly binary integer 0 or 1, got {val!r} ({type(val).__name__})")
    return int(val)


def _validate_finite_float(val: Any, *, field_name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise ValueError(f"{field_name} must be a finite real number, got {val!r} ({type(val).__name__})")
    f = float(val)
    if not math.isfinite(f):
        raise ValueError(f"{field_name} must be finite, got {val!r}")
    return f


def _validate_probability(val: Any, *, field_name: str) -> float:
    f = _validate_finite_float(val, field_name=field_name)
    if f < 0.0 or f > 1.0:
        raise ValueError(f"{field_name} must be within [0.0, 1.0], got {f!r} (silent clipping prohibited)")
    return f


def _parse_winter_season(season_str: Any) -> tuple[int, int]:
    if not isinstance(season_str, str):
        raise ValueError(f"winter_season must be a 'YYYY-YYYY' string, got {season_str!r}")
    m = _WINTER_SEASON_RE.match(season_str.strip())
    if not m:
        raise ValueError(f"Invalid winter_season format {season_str!r}; expected 'YYYY-YYYY'")
    y1, y2 = int(m.group(1)), int(m.group(2))
    if y2 != y1 + 1:
        raise ValueError(f"Invalid winter_season span {season_str!r}; second year must equal first year + 1")
    return y1, y2


# ---------------------------------------------------------------------------
# 2. Historical Label Audit & Negative Label Guard (AV-8R R01 & R02)
# ---------------------------------------------------------------------------
def audit_historical_avalanche_labels(
    canonical_events: Sequence[dict[str, Any]],
    source_record_count: int,
    *,
    source_records: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Audit canonical historical avalanche events separately from raw source record count.

    Separately verifies:
    - Verified independent canonical event ID (detecting missing/duplicate IDs).
    - Source record provenance (non-empty source_record_ids; cross-checked against source_records if provided).
    - Evidenced event status (VERIFIED_* vs UNVERIFIED_* vs UNKNOWN).
    - True location precision (settlement/province centroids are NEVER exact release points).
    - Temporal precision (EXACT_MINUTE / EXACT_HOUR / EXACT_DAY vs YEAR_ONLY / UNKNOWN).
    - Observed release polygon (metadata boolean alone is insufficient; requires source evidence,
      explicit geometry role, verification status, and geometry WKT/URI + SHA-256).
    - Observed runout footprint (same strict provenance + role + verification gate).
    - Documented impact (merely non-empty documented_impacts_json or fatalities field is insufficient;
      requires verified event provenance, impact_verified=True, and structured documented impact value).
    """
    source_record_map: dict[str, dict[str, Any]] = {}
    if source_records is not None:
        for sr in source_records:
            srid = str(sr.get("source_record_id") or "").strip()
            if srid:
                source_record_map[srid] = sr

    per_event: list[dict[str, Any]] = []
    label_type_counts: dict[str, int] = defaultdict(int)
    seen_event_ids: set[str] = set()
    duplicate_event_ids: list[str] = []
    missing_event_id_count = 0
    missing_provenance_event_ids: list[str] = []
    unverified_polygon_claims_rejected = 0
    unverified_runout_claims_rejected = 0
    unverified_impact_claims_rejected = 0
    linked_source_record_ids: set[str] = set()

    for idx, ev in enumerate(canonical_events):
        raw_eid = ev.get("canonical_event_id") or ev.get("event_id")
        eid = str(raw_eid).strip() if raw_eid is not None else ""
        has_valid_id = bool(eid)
        if not has_valid_id:
            missing_event_id_count += 1
            eid = f"MISSING_EVENT_ID_{idx}"
        elif eid in seen_event_ids:
            duplicate_event_ids.append(eid)
        else:
            seen_event_ids.add(eid)

        # Source record provenance check
        sr_ids_raw = ev.get("source_record_ids")
        sr_ids: list[str] = []
        if isinstance(sr_ids_raw, (list, tuple)):
            sr_ids = [str(x).strip() for x in sr_ids_raw if str(x).strip()]
        elif ev.get("source_record_id"):
            sr_ids = [str(ev["source_record_id"]).strip()]
        linked_source_record_ids.update(sr_ids)

        if source_records is not None:
            provenance_ok = bool(sr_ids) and all(
                srid in source_record_map
                and bool(
                    source_record_map[srid].get("source_sha256")
                    or source_record_map[srid].get("doi_or_url")
                    or source_record_map[srid].get("source_id")
                )
                for srid in sr_ids
            )
        else:
            provenance_ok = bool(sr_ids) or bool(ev.get("source_revision") or ev.get("source_id"))

        if not provenance_ok:
            missing_provenance_event_ids.append(eid)

        # Evidenced event status
        ev_status = str(ev.get("evidence_status") or "").strip()
        is_verified_event = (ev_status in _VERIFIED_EVENT_STATUSES) and provenance_ok

        # Geometry precision & polygon/runout verification
        gtype = str(ev.get("geometry_type") or "").strip()
        grole = str(ev.get("geometry_role") or gtype).strip()
        gverif = str(ev.get("geometry_verification_status") or "").strip()
        has_geom_artifact = bool(str(ev.get("geometry_wkt_or_uri") or "").strip()) and bool(
            str(ev.get("geometry_sha256") or "").strip()
        )
        is_approx_location = gtype in _APPROXIMATE_GEOMETRY_TYPES or not gtype

        raw_poly_flag = bool(ev.get("has_verified_polygon_geometry", False))
        observed_release_polygon_verified = (
            raw_poly_flag
            and is_verified_event
            and grole == "OBSERVED_RELEASE_POLYGON"
            and gverif == "VERIFIED"
            and has_geom_artifact
        )
        if raw_poly_flag and not observed_release_polygon_verified:
            unverified_polygon_claims_rejected += 1

        raw_runout_flag = bool(ev.get("has_verified_runout_footprint", False))
        rrole = str(ev.get("runout_geometry_role") or (gtype if gtype == "OBSERVED_RUNOUT_FOOTPRINT" else "")).strip()
        rverif = str(ev.get("runout_verification_status") or "").strip()
        has_runout_artifact = bool(str(ev.get("runout_geometry_wkt_or_uri") or "").strip()) and bool(
            str(ev.get("runout_geometry_sha256") or "").strip()
        )
        observed_runout_footprint_verified = (
            raw_runout_flag
            and is_verified_event
            and rrole == "OBSERVED_RUNOUT_FOOTPRINT"
            and rverif == "VERIFIED"
            and has_runout_artifact
        )
        if raw_runout_flag and not observed_runout_footprint_verified:
            unverified_runout_claims_rejected += 1

        # Temporal precision
        tprec = str(ev.get("event_time_precision") or "").strip()
        temporal_ok = tprec in ("EXACT_MINUTE", "EXACT_HOUR", "EXACT_DAY") and is_verified_event

        # Documented impact verification (reject bare fatalities or raw documented_impacts_json without verification)
        doc_imp = ev.get("documented_impacts")
        has_structured_impact_value = False
        impact_flag_true = False
        if isinstance(doc_imp, dict):
            impact_flag_true = doc_imp.get("impact_verified") is True
            has_structured_impact_value = any(
                doc_imp.get(k) is not None
                for k in (
                    "fatalities_count",
                    "injuries_count",
                    "buried_count",
                    "rescued_count",
                    "damaged_buildings_count",
                    "road_closure_hours",
                )
            ) or bool(doc_imp.get("affected_infrastructure"))
        raw_unverified_impact_present = (
            ev.get("documented_impacts_json") is not None or ev.get("fatalities") is not None
        )
        impact_verified = is_verified_event and impact_flag_true and has_structured_impact_value
        if (raw_unverified_impact_present or impact_flag_true) and not impact_verified:
            unverified_impact_claims_rejected += 1

        labels: list[HistoricalLabelType] = []
        if is_verified_event:
            labels.append("VERIFIED_AVALANCHE_EVENT")
        elif ev_status in _UNVERIFIED_EVENT_STATUSES:
            labels.append("UNVERIFIED_CANDIDATE")
        else:
            labels.append("UNKNOWN_EVENT_STATUS")

        if is_approx_location:
            labels.append("APPROXIMATE_EVENT_LOCATION")
        if observed_release_polygon_verified:
            labels.append("OBSERVED_RELEASE_POLYGON")
        if observed_runout_footprint_verified:
            labels.append("OBSERVED_RUNOUT_FOOTPRINT")
        if impact_verified:
            labels.append("DOCUMENTED_IMPACT")

        for lbl in labels:
            label_type_counts[lbl] += 1

        # Exact release point requires verified event + non-approximate release geometry
        exact_release_point_verified = (
            is_verified_event
            and gtype == "EXACT_RELEASE_POINT"
            and not is_approx_location
            and ev.get("latitude_deg") is not None
            and ev.get("longitude_deg") is not None
        )
        spatial_ok = observed_release_polygon_verified or exact_release_point_verified
        has_coords = ev.get("latitude_deg") is not None and ev.get("longitude_deg") is not None
        met_ok = (
            temporal_ok
            and has_coords
            and (ev.get("event_year") is not None and int(ev["event_year"]) >= 1950)
        )
        runout_ok = observed_runout_footprint_verified
        impact_ok = impact_verified

        per_event.append(
            {
                "canonical_event_id": eid,
                "has_valid_independent_id": has_valid_id and eid not in duplicate_event_ids,
                "source_record_ids": sr_ids,
                "source_provenance_verified": provenance_ok,
                "evidence_status": ev_status or "UNKNOWN",
                "event_year": ev.get("event_year"),
                "province_code": ev.get("province_code"),
                "geometry_type": gtype or None,
                "location_is_approximate_centroid": is_approx_location,
                "event_time_precision": tprec or None,
                "observed_release_polygon_verified": observed_release_polygon_verified,
                "observed_runout_footprint_verified": observed_runout_footprint_verified,
                "documented_impact_verified": impact_verified,
                "assigned_label_types": labels,
                "spatial_validation_eligible": spatial_ok,
                "temporal_validation_eligible": temporal_ok,
                "meteorological_matching_eligible": met_ok,
                "meteorological_matching_location_caveat": (
                    "SETTLEMENT_CENTROID_ONLY_NOT_EXACT_RELEASE_POINT"
                    if (met_ok and is_approx_location)
                    else None
                ),
                "runout_validation_eligible": runout_ok,
                "impact_validation_eligible": impact_ok,
            }
        )

    return {
        "independent_canonical_event_count": len(seen_event_ids),
        "input_canonical_event_rows": len(canonical_events),
        "raw_source_record_count": int(source_record_count),
        "linked_unique_source_record_count": len(linked_source_record_ids),
        "duplicate_reports_counted_as_independent_samples": False,
        "duplicate_event_ids_detected": sorted(set(duplicate_event_ids)),
        "missing_event_id_count": missing_event_id_count,
        "missing_provenance_event_ids": missing_provenance_event_ids,
        "unverified_polygon_claims_rejected": unverified_polygon_claims_rejected,
        "unverified_runout_claims_rejected": unverified_runout_claims_rejected,
        "unverified_impact_claims_rejected": unverified_impact_claims_rejected,
        "settlement_or_province_centroid_treated_as_release_point": False,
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
    min_required_independent_groups: int = 10,
) -> dict[str, Any]:
    """Enforce strict verified negative label contract; NEVER equate missing reports to non-events.

    Every candidate negative record is audited for:
    - unique record_id (duplicates rejected, never inflating N),
    - UTC observation_time_utc and positive observation_duration_hours,
    - observation_area_id and positive finite observation_area_km2,
    - approved verification_method,
    - source provenance (observation_provenance_verified=True + non-empty source_id/source_provenance),
    - verified detection capability,
    - missing_observation_flag is False,
    - independent event_group_id, winter_season, and spatial_group_id.
    """
    if (
        isinstance(min_required_verified_negatives, bool)
        or not isinstance(min_required_verified_negatives, int)
        or min_required_verified_negatives < 1
    ):
        raise ValueError("min_required_verified_negatives must be a positive integer")
    if (
        isinstance(min_required_independent_groups, bool)
        or not isinstance(min_required_independent_groups, int)
        or min_required_independent_groups < 1
    ):
        raise ValueError("min_required_independent_groups must be a positive integer")

    seen_ids: set[str] = set()
    duplicate_ids_rejected: list[str] = []
    rejected_records: list[dict[str, Any]] = []
    valid_neg: list[dict[str, Any]] = []
    independent_event_groups: set[str] = set()
    independent_seasons: set[str] = set()
    independent_spatial_groups: set[str] = set()

    for idx, r in enumerate(verified_negative_records):
        reasons: list[str] = []
        rid = str(r.get("record_id") or "").strip()
        if not rid:
            reasons.append("MISSING_RECORD_ID")
        elif rid in seen_ids:
            duplicate_ids_rejected.append(rid)
            reasons.append("DUPLICATE_RECORD_ID")
        else:
            seen_ids.add(rid)

        if _parse_utc_datetime(r.get("observation_time_utc")) is None:
            reasons.append("MISSING_OR_NON_UTC_OBSERVATION_TIME")

        dur = r.get("observation_duration_hours")
        if isinstance(dur, bool) or not isinstance(dur, (int, float)) or not math.isfinite(float(dur)) or float(dur) <= 0.0:
            reasons.append("INVALID_OBSERVATION_DURATION_HOURS")

        area_id = str(r.get("observation_area_id") or "").strip()
        area_km2 = r.get("observation_area_km2")
        if not area_id:
            reasons.append("MISSING_OBSERVATION_AREA_ID")
        if (
            isinstance(area_km2, bool)
            or not isinstance(area_km2, (int, float))
            or not math.isfinite(float(area_km2))
            or float(area_km2) <= 0.0
        ):
            reasons.append("INVALID_OBSERVATION_AREA_KM2")

        if r.get("verification_method") not in _VALID_NEGATIVE_METHODS:
            reasons.append("UNAPPROVED_VERIFICATION_METHOD")

        prov_ok = bool(r.get("observation_provenance_verified") is True) and bool(
            str(r.get("source_provenance") or r.get("source_id") or "").strip()
        )
        if not prov_ok:
            reasons.append("UNVERIFIED_SOURCE_PROVENANCE")

        det_ok = (r.get("detection_capability_verified") is True) or (
            r.get("detection_capability_class") in _VALID_DETECTION_CAPABILITIES
        )
        if not det_ok:
            reasons.append("UNVERIFIED_DETECTION_CAPABILITY")

        if r.get("missing_observation_flag") is not False:
            reasons.append("MISSING_OR_UNCONFIRMED_OBSERVATION_STATUS")

        eg_id = str(r.get("independent_event_group_id") or r.get("event_group_id") or "").strip()
        season = str(r.get("winter_season") or "").strip()
        sg_id = str(r.get("spatial_group_id") or r.get("mountain_massif_id") or "").strip()
        if not eg_id:
            reasons.append("MISSING_INDEPENDENT_EVENT_GROUP_ID")
        if not season:
            reasons.append("MISSING_WINTER_SEASON")
        if not sg_id:
            reasons.append("MISSING_SPATIAL_GROUP_ID")

        if reasons:
            rejected_records.append({"record_id": rid or f"ROW_{idx}", "rejection_reasons": reasons})
        else:
            valid_neg.append(r)
            independent_event_groups.add(eg_id)
            independent_seasons.add(season)
            independent_spatial_groups.add(sg_id)

    adequate = (
        len(valid_neg) >= min_required_verified_negatives
        and len(independent_event_groups) >= min_required_independent_groups
    )
    return {
        "status": "VERIFIED_NEGATIVE_LABELS_ADEQUATE" if adequate else "INSUFFICIENT_VERIFIED_NEGATIVE_LABELS",
        "raw_candidate_record_count": len(verified_negative_records),
        "verified_negative_label_count": len(valid_neg),
        "rejected_record_count": len(rejected_records),
        "duplicate_record_ids_rejected": sorted(set(duplicate_ids_rejected)),
        "independent_event_group_count": len(independent_event_groups),
        "independent_season_count": len(independent_seasons),
        "independent_spatial_group_count": len(independent_spatial_groups),
        "min_required_verified_negatives": min_required_verified_negatives,
        "min_required_independent_groups": min_required_independent_groups,
        "threshold_governance": "AFET360_CANDIDATE_RESEARCH_GATE_NOT_UNIVERSAL_STANDARD",
        "no_report_equals_no_event": False,
        "missing_label_equals_negative_label": False,
        "unassessed_terrain_equals_safe_terrain": False,
        "synthetic_balanced_training_set_permitted": False,
        "rejected_records": rejected_records,
    }


# ---------------------------------------------------------------------------
# 3. Strict-as-of Temporal Envelope (AV-8R R03)
# ---------------------------------------------------------------------------
StrictAsOfSourceType = Literal[
    "NWP_FORECAST",
    "OBSERVATION",
    "EVENT_INVENTORY",
    "RETROSPECTIVE_REANALYSIS",
]


class AvalancheStrictAsOfEnvelope(_StrictModel):
    record_id: str
    source_id: str
    is_retrospective_reanalysis: bool
    source_type: StrictAsOfSourceType | None = None
    observation_time_utc: datetime | None = None
    event_time_utc: datetime | None = None
    forecast_initialization_time_utc: datetime | None = None
    valid_time_utc: datetime | None = None
    target_valid_time_utc: datetime | None = None
    publication_time_utc: datetime | None = None
    revision_available_time_utc: datetime | None = None
    retrieval_time_utc: datetime | None = None
    information_cutoff_time_utc: datetime | None = None
    data_vintage_id: str
    is_synthetic_example: bool = False


def evaluate_strict_as_of_envelope(env: AvalancheStrictAsOfEnvelope) -> dict[str, Any]:
    """Evaluate strict-as-of eligibility; enforces UTC timezone-aware timestamps,
    source-type-specific required fields, target_valid_time vs predictor cutoff separation,
    and permanent RETROSPECTIVE_RESEARCH_ONLY lock for reanalysis.
    """
    inferred_source_type: StrictAsOfSourceType = (
        env.source_type
        if env.source_type is not None
        else (
            "RETROSPECTIVE_REANALYSIS"
            if env.is_retrospective_reanalysis
            else (
                "NWP_FORECAST"
                if env.forecast_initialization_time_utc is not None
                else ("EVENT_INVENTORY" if env.event_time_utc is not None else "OBSERVATION")
            )
        )
    )
    reasons: list[str] = []

    # 1. Retrospective reanalysis prohibition
    if env.is_retrospective_reanalysis or inferred_source_type == "RETROSPECTIVE_REANALYSIS":
        reasons.append("RETROSPECTIVE_REANALYSIS_NOT_PRE_EVENT_FORECAST")

    # 2. Data vintage ID required & non-empty
    if not str(env.data_vintage_id or "").strip():
        reasons.append("EMPTY_DATA_VINTAGE_ID")

    # 3. UTC timezone-awareness check on all provided timestamps
    ts_fields: dict[str, datetime | None] = {
        "observation_time_utc": env.observation_time_utc,
        "event_time_utc": env.event_time_utc,
        "forecast_initialization_time_utc": env.forecast_initialization_time_utc,
        "valid_time_utc": env.valid_time_utc,
        "target_valid_time_utc": env.target_valid_time_utc,
        "publication_time_utc": env.publication_time_utc,
        "revision_available_time_utc": env.revision_available_time_utc,
        "retrieval_time_utc": env.retrieval_time_utc,
        "information_cutoff_time_utc": env.information_cutoff_time_utc,
    }
    for fname, fval in ts_fields.items():
        if fval is not None and not _is_utc_aware(fval):
            reasons.append(f"NON_UTC_OR_NAIVE_TIMESTAMP:{fname}")

    # 4. Mandatory cutoff, publication, and revision availability timestamps
    if env.information_cutoff_time_utc is None:
        reasons.append("MISSING_INFORMATION_CUTOFF_TIME")
    if env.publication_time_utc is None:
        reasons.append("MISSING_PUBLICATION_TIME_RETRIEVAL_CANNOT_SUBSTITUTE")
    if env.revision_available_time_utc is None:
        reasons.append("MISSING_REVISION_AVAILABLE_TIME")

    # 5. Source-type-specific required fields
    effective_target_valid = env.target_valid_time_utc or env.valid_time_utc
    if inferred_source_type == "NWP_FORECAST":
        if env.forecast_initialization_time_utc is None:
            reasons.append("MISSING_FORECAST_INITIALIZATION_TIME")
        if effective_target_valid is None:
            reasons.append("MISSING_FORECAST_VALID_TIME")
    elif inferred_source_type == "OBSERVATION":
        if env.observation_time_utc is None:
            reasons.append("MISSING_OBSERVATION_TIME")
    elif inferred_source_type == "EVENT_INVENTORY":
        if env.event_time_utc is None:
            reasons.append("MISSING_EVENT_TIME")

    # Only compare timestamps if they are UTC-aware
    cutoff = env.information_cutoff_time_utc if _is_utc_aware(env.information_cutoff_time_utc) else None
    pub = env.publication_time_utc if _is_utc_aware(env.publication_time_utc) else None
    rev = env.revision_available_time_utc if _is_utc_aware(env.revision_available_time_utc) else None
    init_t = env.forecast_initialization_time_utc if _is_utc_aware(env.forecast_initialization_time_utc) else None
    valid_t = effective_target_valid if _is_utc_aware(effective_target_valid) else None
    obs_t = env.observation_time_utc if _is_utc_aware(env.observation_time_utc) else None
    ret_t = env.retrieval_time_utc if _is_utc_aware(env.retrieval_time_utc) else None

    # 6. Cutoff causality checks (predictor availability <= cutoff; target_valid_time may be >= cutoff for forecast)
    if pub is not None and cutoff is not None and pub > cutoff:
        reasons.append("PUBLISHED_AFTER_INFORMATION_CUTOFF")
    if rev is not None and cutoff is not None and rev > cutoff:
        reasons.append("REVISION_AVAILABLE_AFTER_CUTOFF")
    if init_t is not None and cutoff is not None and init_t > cutoff:
        reasons.append("FORECAST_INIT_AFTER_INFORMATION_CUTOFF")
    if obs_t is not None and cutoff is not None and obs_t > cutoff:
        reasons.append("OBSERVATION_AFTER_INFORMATION_CUTOFF")

    # 7. Temporal ordering consistency checks
    if init_t is not None and valid_t is not None and init_t > valid_t:
        reasons.append("FORECAST_INIT_AFTER_VALID_TIME")
    if init_t is not None and pub is not None and pub < init_t:
        reasons.append("PUBLICATION_BEFORE_FORECAST_INIT")
    if pub is not None and rev is not None and rev < pub:
        reasons.append("REVISION_AVAILABLE_BEFORE_PUBLICATION")
    if obs_t is not None and pub is not None and pub < obs_t:
        reasons.append("PUBLICATION_BEFORE_OBSERVATION")
    if pub is not None and ret_t is not None and ret_t < pub:
        reasons.append("RETRIEVAL_BEFORE_PUBLICATION")

    eligible = len(reasons) == 0
    return {
        "record_id": env.record_id,
        "source_id": env.source_id,
        "source_type": inferred_source_type,
        "data_vintage_id": env.data_vintage_id,
        "is_synthetic_example": env.is_synthetic_example,
        "predictor_cutoff_time_utc": cutoff.isoformat() if cutoff else None,
        "verification_target_valid_time_utc": valid_t.isoformat() if valid_t else None,
        "strict_as_of_eligible": eligible,
        "classification": "STRICT_AS_OF_ELIGIBLE" if eligible else "RETROSPECTIVE_RESEARCH_ONLY",
        "rejection_reasons": reasons,
    }


# ---------------------------------------------------------------------------
# 4. Spatiotemporal Leakage Protection & Split Protocols (AV-8R R04 & R05)
# ---------------------------------------------------------------------------
def build_winter_season_chronological_splits(
    records: Sequence[dict[str, Any]],
    *,
    embargo_days: int = 14,
    test_seasons_count: int = 1,
    val_seasons_count: int = 1,
) -> dict[str, Any]:
    """Chronological split by winter season with REAL timestamp-enforced embargo and leakage checks.

    Validates:
    - Split parameters (non-negative int embargo_days, positive int val/test season counts).
    - Valid 'YYYY-YYYY' winter_season definitions.
    - Duplicate record_id detection.
    - Feature window start/end and label horizon consistency (rejects conflicting ranges).
    - Event-group integrity across folds.
    - Actual temporal embargo enforcement at BOTH train|val and val|test boundaries.
    """
    if isinstance(embargo_days, bool) or not isinstance(embargo_days, int) or embargo_days < 0:
        raise ValueError(f"embargo_days must be a non-negative integer, got {embargo_days!r}")
    if isinstance(test_seasons_count, bool) or not isinstance(test_seasons_count, int) or test_seasons_count < 1:
        raise ValueError(f"test_seasons_count must be a positive integer, got {test_seasons_count!r}")
    if isinstance(val_seasons_count, bool) or not isinstance(val_seasons_count, int) or val_seasons_count < 1:
        raise ValueError(f"val_seasons_count must be a positive integer, got {val_seasons_count!r}")

    # Validate duplicate record IDs, season format, and timestamp consistency
    seen_rids: set[str] = set()
    dup_rids: list[str] = []
    conflicting_range_rids: list[str] = []
    missing_ts_rids: list[str] = []
    parsed_records: list[dict[str, Any]] = []

    for idx, r in enumerate(records):
        rid = str(r.get("record_id") or "").strip()
        if not rid:
            raise ValueError(f"Record at index {idx} is missing record_id")
        if rid in seen_rids:
            dup_rids.append(rid)
        seen_rids.add(rid)

        _parse_winter_season(r.get("winter_season"))

        fw_start = _parse_utc_datetime(r.get("feature_window_start_utc") or r.get("timestamp_utc") or r.get("event_time_utc"))
        fw_end = _parse_utc_datetime(r.get("feature_window_end_utc") or r.get("timestamp_utc") or r.get("event_time_utc"))
        lh_end = _parse_utc_datetime(r.get("label_horizon_end_utc") or r.get("feature_window_end_utc") or r.get("timestamp_utc") or r.get("event_time_utc"))

        if fw_start is None or fw_end is None or lh_end is None:
            missing_ts_rids.append(rid)
        elif fw_start > fw_end or lh_end < fw_end:
            conflicting_range_rids.append(rid)

        parsed_records.append(
            {
                "record": r,
                "record_id": rid,
                "winter_season": str(r["winter_season"]).strip(),
                "event_group_id": str(r.get("event_group_id") or rid),
                "feature_window_start_utc": fw_start,
                "feature_window_end_utc": fw_end,
                "label_horizon_end_utc": lh_end,
            }
        )

    if dup_rids:
        return {
            "status": "DUPLICATE_RECORD_IDS_DETECTED",
            "evaluation_permitted": False,
            "duplicate_record_ids": sorted(set(dup_rids)),
            "season_count": len({pr["winter_season"] for pr in parsed_records}),
            "embargo_days": embargo_days,
            "embargo_enforced_on_timestamps": False,
            "train_seasons": [],
            "val_seasons": [],
            "test_seasons": [],
            "leakage_checks": {"event_group_split_across_folds": False, "temporal_order_preserved": False},
        }
    if conflicting_range_rids:
        return {
            "status": "CONFLICTING_TIME_RANGES_DETECTED",
            "evaluation_permitted": False,
            "conflicting_record_ids": sorted(set(conflicting_range_rids)),
            "season_count": len({pr["winter_season"] for pr in parsed_records}),
            "embargo_days": embargo_days,
            "embargo_enforced_on_timestamps": False,
            "train_seasons": [],
            "val_seasons": [],
            "test_seasons": [],
            "leakage_checks": {"event_group_split_across_folds": False, "temporal_order_preserved": False},
        }

    seasons = sorted({pr["winter_season"] for pr in parsed_records})
    if len(seasons) < test_seasons_count + val_seasons_count + 1:
        return {
            "status": "INSUFFICIENT_SEASONS_FOR_CHRONOLOGICAL_SPLIT",
            "evaluation_permitted": False,
            "season_count": len(seasons),
            "embargo_days": embargo_days,
            "embargo_enforced_on_timestamps": False,
            "train_seasons": [],
            "val_seasons": [],
            "test_seasons": [],
            "leakage_checks": {"event_group_split_across_folds": False, "temporal_order_preserved": True},
        }

    if missing_ts_rids:
        return {
            "status": "MISSING_TIMESTAMPS_FOR_EMBARGO_ENFORCEMENT",
            "evaluation_permitted": False,
            "missing_timestamp_record_ids": sorted(set(missing_ts_rids)),
            "season_count": len(seasons),
            "embargo_days": embargo_days,
            "embargo_enforced_on_timestamps": False,
            "train_seasons": [],
            "val_seasons": [],
            "test_seasons": [],
            "leakage_checks": {"event_group_split_across_folds": False, "temporal_order_preserved": False},
        }

    test_seasons = seasons[-test_seasons_count:]
    val_seasons = seasons[-(test_seasons_count + val_seasons_count) : -test_seasons_count]
    train_seasons = seasons[: -(test_seasons_count + val_seasons_count)]

    train_recs = [pr for pr in parsed_records if pr["winter_season"] in train_seasons]
    val_recs = [pr for pr in parsed_records if pr["winter_season"] in val_seasons]
    test_recs = [pr for pr in parsed_records if pr["winter_season"] in test_seasons]

    # Verify event_group_id never straddles folds
    group_folds: dict[str, set[str]] = defaultdict(set)
    for pr in train_recs:
        group_folds[pr["event_group_id"]].add("train")
    for pr in val_recs:
        group_folds[pr["event_group_id"]].add("val")
    for pr in test_recs:
        group_folds[pr["event_group_id"]].add("test")
    leaked_groups = sorted(g for g, flds in group_folds.items() if len(flds) > 1)

    # Enforce REAL embargo on timestamps at train|val and val|test boundaries
    embargo_delta = timedelta(days=embargo_days)
    val_min_start: datetime = min(pr["feature_window_start_utc"] for pr in val_recs)
    test_min_start: datetime = min(pr["feature_window_start_utc"] for pr in test_recs)

    train_kept: list[dict[str, Any]] = []
    train_purged_ids: list[str] = []
    for pr in train_recs:
        if pr["label_horizon_end_utc"] + embargo_delta > val_min_start:
            train_purged_ids.append(pr["record_id"])
        else:
            train_kept.append(pr)

    val_kept: list[dict[str, Any]] = []
    val_purged_ids: list[str] = []
    for pr in val_recs:
        if pr["label_horizon_end_utc"] + embargo_delta > test_min_start:
            val_purged_ids.append(pr["record_id"])
        else:
            val_kept.append(pr)

    train_val_gap_days = (
        round((val_min_start - max(pr["label_horizon_end_utc"] for pr in train_kept)).total_seconds() / 86400.0, 3)
        if train_kept
        else None
    )
    val_test_gap_days = (
        round((test_min_start - max(pr["label_horizon_end_utc"] for pr in val_kept)).total_seconds() / 86400.0, 3)
        if val_kept
        else None
    )

    embargo_depleted = (len(train_kept) == 0) or (len(val_kept) == 0)
    if leaked_groups:
        status = "LEAKAGE_DETECTED_EVENT_GROUP_STRADDLES_FOLDS"
    elif embargo_depleted:
        status = "EMBARGO_DEPLETED_FOLD_INSUFFICIENT_RECORDS"
    else:
        status = "VALID_CHRONOLOGICAL_SPLIT"

    return {
        "status": status,
        "evaluation_permitted": status == "VALID_CHRONOLOGICAL_SPLIT",
        "season_count": len(seasons),
        "embargo_days": embargo_days,
        "embargo_enforced_on_timestamps": True,
        "train_seasons": train_seasons,
        "val_seasons": val_seasons,
        "test_seasons": test_seasons,
        "immutable_held_out_test_seasons": test_seasons,
        "train_record_ids": [pr["record_id"] for pr in train_kept],
        "val_record_ids": [pr["record_id"] for pr in val_kept],
        "test_record_ids": [pr["record_id"] for pr in test_recs],
        "embargo_purged_train_record_ids": sorted(train_purged_ids),
        "embargo_purged_val_record_ids": sorted(val_purged_ids),
        "actual_train_val_gap_days": train_val_gap_days,
        "actual_val_test_gap_days": val_test_gap_days,
        "leaked_event_groups": leaked_groups,
        "leakage_checks": {
            "event_group_split_across_folds": len(leaked_groups) > 0,
            "temporal_order_preserved": max(train_seasons) < min(val_seasons) < min(test_seasons),
            "train_val_embargo_satisfied": (train_val_gap_days is not None and train_val_gap_days >= embargo_days),
            "val_test_embargo_satisfied": (val_test_gap_days is not None and val_test_gap_days >= embargo_days),
            "random_adjacent_cell_split_prohibited": True,
        },
    }


def build_spatial_group_splits(
    records: Sequence[dict[str, Any]],
    *,
    group_key: Literal["region_id", "mountain_massif_id", "spatial_block_id"] = "mountain_massif_id",
    min_buffer_km: float = 0.0,
    apply_spatial_buffer_purge: bool = True,
    purge_shared_support: bool = True,
) -> dict[str, Any]:
    """Leave-region-out / leave-mountain-massif-out / spatial-block CV folds with spatial leakage guard.

    Audits:
    - Missing/empty group_key (fail-closed).
    - Duplicate record_id (fail-closed).
    - Same canonical/event ID repeated across different spatial groups.
    - Overlapping spatial block bounding boxes (`bbox_wgs84`) across distinct groups.
    - Shared DEM tile (`dem_tile_id`), meteorological cell (`meteo_cell_id`), or feature support (`feature_support_id`).
    - Geodesic boundary proximity (`min_buffer_km`) using WGS84 `GEOD.inv` with optional buffer purge.
    """
    if isinstance(min_buffer_km, bool) or not isinstance(min_buffer_km, (int, float)) or not math.isfinite(float(min_buffer_km)) or float(min_buffer_km) < 0.0:
        raise ValueError(f"min_buffer_km must be a non-negative finite number, got {min_buffer_km!r}")

    missing_group_ids: list[str] = []
    seen_rids: set[str] = set()
    dup_rids: list[str] = []
    event_to_groups: dict[str, set[str]] = defaultdict(set)
    group_bboxes: dict[str, list[tuple[float, float, float, float]]] = defaultdict(list)

    for idx, r in enumerate(records):
        rid = str(r.get("record_id") or "").strip()
        if not rid:
            raise ValueError(f"Record at index {idx} is missing record_id")
        if rid in seen_rids:
            dup_rids.append(rid)
        seen_rids.add(rid)

        gval = str(r.get(group_key) or "").strip()
        if not gval:
            missing_group_ids.append(rid)
            continue
        eid = str(r.get("canonical_event_id") or r.get("event_id") or "").strip()
        if eid:
            event_to_groups[eid].add(gval)
        bbox = r.get("bbox_wgs84")
        if isinstance(bbox, (list, tuple)) and len(bbox) == 4:
            group_bboxes[gval].append((float(bbox[0]), float(bbox[1]), float(bbox[2]), float(bbox[3])))

    if dup_rids:
        return {
            "status": "DUPLICATE_RECORD_IDS_DETECTED",
            "group_key": group_key,
            "duplicate_record_ids": sorted(set(dup_rids)),
            "group_count": 0,
            "folds": [],
            "spatial_leakage_detected": True,
        }
    if missing_group_ids:
        return {
            "status": "MISSING_SPATIAL_GROUP_ID",
            "group_key": group_key,
            "missing_group_record_ids": sorted(set(missing_group_ids)),
            "group_count": 0,
            "folds": [],
            "spatial_leakage_detected": True,
        }

    same_event_across_groups = sorted(eid for eid, gs in event_to_groups.items() if len(gs) > 1)

    # Check overlapping spatial block bounding boxes between distinct groups
    overlapping_group_pairs: list[tuple[str, str]] = []
    g_names = sorted(group_bboxes.keys())
    for i in range(len(g_names)):
        for j in range(i + 1, len(g_names)):
            g1, g2 = g_names[i], g_names[j]
            overlaps = False
            for b1 in group_bboxes[g1]:
                for b2 in group_bboxes[g2]:
                    if not (b1[2] <= b2[0] or b2[2] <= b1[0] or b1[3] <= b2[1] or b2[3] <= b1[1]):
                        overlaps = True
                        break
                if overlaps:
                    break
            if overlaps:
                overlapping_group_pairs.append((g1, g2))

    groups = sorted({str(r[group_key]).strip() for r in records})
    if len(groups) < 2:
        return {
            "status": "INSUFFICIENT_SPATIAL_GROUPS",
            "group_key": group_key,
            "group_count": len(groups),
            "folds": [],
            "spatial_leakage_detected": bool(same_event_across_groups or overlapping_group_pairs),
        }

    folds: list[dict[str, Any]] = []
    any_unpurged_support_leak = False
    any_unpurged_buffer_leak = False

    for held_out in groups:
        test_recs = [r for r in records if str(r[group_key]).strip() == held_out]
        raw_train_recs = [r for r in records if str(r[group_key]).strip() != held_out]

        test_dem_tiles = {str(r["dem_tile_id"]) for r in test_recs if r.get("dem_tile_id")}
        test_meteo_cells = {str(r["meteo_cell_id"]) for r in test_recs if r.get("meteo_cell_id")}
        test_feat_supports = {str(r["feature_support_id"]) for r in test_recs if r.get("feature_support_id")}
        test_coords = [
            (float(r["longitude_deg"]), float(r["latitude_deg"]))
            for r in test_recs
            if r.get("longitude_deg") is not None and r.get("latitude_deg") is not None
        ]

        purged_support_ids: list[str] = []
        purged_buffer_ids: list[str] = []
        kept_train_ids: list[str] = []

        for r in raw_train_recs:
            rid = str(r["record_id"])
            shares_support = (
                (r.get("dem_tile_id") is not None and str(r["dem_tile_id"]) in test_dem_tiles)
                or (r.get("meteo_cell_id") is not None and str(r["meteo_cell_id"]) in test_meteo_cells)
                or (r.get("feature_support_id") is not None and str(r["feature_support_id"]) in test_feat_supports)
            )
            within_buffer = False
            if min_buffer_km > 0.0 and test_coords and r.get("longitude_deg") is not None and r.get("latitude_deg") is not None:
                rlon, rlat = float(r["longitude_deg"]), float(r["latitude_deg"])
                for tlon, tlat in test_coords:
                    _, _, dist_m = GEOD.inv(rlon, rlat, tlon, tlat)
                    if abs(float(dist_m)) / 1000.0 < min_buffer_km:
                        within_buffer = True
                        break

            purged = False
            if shares_support:
                if purge_shared_support:
                    purged_support_ids.append(rid)
                    purged = True
                else:
                    any_unpurged_support_leak = True
            if within_buffer and not purged:
                if apply_spatial_buffer_purge:
                    purged_buffer_ids.append(rid)
                    purged = True
                else:
                    any_unpurged_buffer_leak = True
            if not purged:
                kept_train_ids.append(rid)

        test_ids = [str(r["record_id"]) for r in test_recs]
        assert set(kept_train_ids).isdisjoint(set(test_ids))
        folds.append(
            {
                "held_out_group": held_out,
                "train_count": len(kept_train_ids),
                "test_count": len(test_ids),
                "train_record_ids": kept_train_ids,
                "test_record_ids": test_ids,
                "purged_shared_support_record_ids": sorted(purged_support_ids),
                "purged_buffer_record_ids": sorted(purged_buffer_ids),
            }
        )

    leakage_detected = bool(
        same_event_across_groups
        or overlapping_group_pairs
        or any_unpurged_support_leak
        or any_unpurged_buffer_leak
    )
    if same_event_across_groups:
        status = "SPATIAL_LEAKAGE_SAME_EVENT_ACROSS_GROUPS"
    elif overlapping_group_pairs:
        status = "SPATIAL_LEAKAGE_OVERLAPPING_BLOCKS"
    elif any_unpurged_support_leak:
        status = "SPATIAL_LEAKAGE_SHARED_FEATURE_SUPPORT"
    elif any_unpurged_buffer_leak:
        status = "SPATIAL_LEAKAGE_BUFFER_VIOLATION"
    else:
        status = "VALID_SPATIAL_GROUP_CV"

    return {
        "status": status,
        "group_key": group_key,
        "group_count": len(groups),
        "min_buffer_km": float(min_buffer_km),
        "apply_spatial_buffer_purge": apply_spatial_buffer_purge,
        "purge_shared_support": purge_shared_support,
        "same_event_across_groups": same_event_across_groups,
        "overlapping_group_pairs": [list(p) for p in overlapping_group_pairs],
        "folds": folds,
        "spatial_leakage_detected": leakage_detected,
    }


def check_rolling_window_temporal_overlap(
    train_end_utc: datetime,
    test_start_utc: datetime,
    *,
    rolling_window_hours: int,
    embargo_hours: int = 0,
) -> dict[str, Any]:
    """Verify that rolling-window features at test_start_utc do not overlap train_end_utc."""
    if not _is_utc_aware(train_end_utc) or not _is_utc_aware(test_start_utc):
        raise ValueError("train_end_utc and test_start_utc must be UTC timezone-aware datetimes")
    if isinstance(rolling_window_hours, bool) or not isinstance(rolling_window_hours, int) or rolling_window_hours < 0:
        raise ValueError("rolling_window_hours must be a non-negative integer")
    if isinstance(embargo_hours, bool) or not isinstance(embargo_hours, int) or embargo_hours < 0:
        raise ValueError("embargo_hours must be a non-negative integer")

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
# 5. Release Area (PRA) & Runout Verification Metrics (AV-8R R11)
# ---------------------------------------------------------------------------
def compute_release_area_verification_metrics(
    *,
    predicted_pra_geom: Any,
    observed_release_polygon: Any,
    predicted_artifact_acquired: bool | None = None,
    common_evaluation_domain_geom: Any = None,
    predicted_crs_epsg: int = 4326,
    observed_crs_epsg: int = 4326,
    boundary_censored: bool = False,
    predicted_elevations_m: Sequence[float] | None = None,
    observed_elevations_m: Sequence[float] | None = None,
    predicted_slopes_deg: Sequence[float] | None = None,
    observed_slopes_deg: Sequence[float] | None = None,
) -> dict[str, Any]:
    """Compute exact geodesic PRA verification metrics; distinguishes 6 data/geometry states.

    States:
    1. No observed geometry -> NOT_VALIDATED_NO_OBSERVED_RELEASE_POLYGONS (NULL).
    2. CRS mismatch -> CRS_MISMATCH_REJECTED (NULL).
    3. Prediction artifact missing (`predicted_pra_geom is None` or `predicted_artifact_acquired is False`)
       -> PREDICTED_ARTIFACT_MISSING (ALL metrics NULL; NEVER IoU=0).
    4. Invalid geometry -> INVALID_GEOMETRY_REJECTED (NULL).
    5. Missing spatial evaluation support -> MISSING_SPATIAL_EVALUATION_SUPPORT (NULL).
    6. Valid empty prediction geometry (`predicted_pra_geom.is_empty` with artifact acquired)
       -> VALID_EMPTY_PREDICTION_GEOMETRY (IoU=0.0, Recall=0.0, Precision=NULL).
    """
    base_null: dict[str, Any] = {
        "iou": None,
        "dice": None,
        "recall": None,
        "precision": None,
        "geometric_coverage_ratio": None,
        "centroid_distance_m": None,
        "elevation_distribution_diff_m": None,
        "slope_distribution_diff_deg": None,
        "boundary_censored": boundary_censored,
        "crs_epsg": observed_crs_epsg,
        "approximate_event_point_is_valid_pra_label": False,
    }
    if observed_release_polygon is None or observed_release_polygon.is_empty:
        return {"status": "NOT_VALIDATED_NO_OBSERVED_RELEASE_POLYGONS", **base_null}
    if predicted_crs_epsg != observed_crs_epsg or observed_crs_epsg != 4326:
        return {"status": "CRS_MISMATCH_REJECTED", **base_null}
    if predicted_pra_geom is None or predicted_artifact_acquired is False:
        return {"status": "PREDICTED_ARTIFACT_MISSING", **base_null}
    if not getattr(observed_release_polygon, "is_valid", True) or not getattr(predicted_pra_geom, "is_valid", True):
        return {"status": "INVALID_GEOMETRY_REJECTED", **base_null}
    if common_evaluation_domain_geom is not None:
        if common_evaluation_domain_geom.is_empty or not getattr(common_evaluation_domain_geom, "is_valid", True):
            return {"status": "MISSING_SPATIAL_EVALUATION_SUPPORT", **base_null}
        if not common_evaluation_domain_geom.intersects(observed_release_polygon):
            return {"status": "MISSING_SPATIAL_EVALUATION_SUPPORT", **base_null}
    if predicted_pra_geom.is_empty:
        return {
            **base_null,
            "status": "VALID_EMPTY_PREDICTION_GEOMETRY",
            "iou": 0.0,
            "dice": 0.0,
            "recall": 0.0,
            "precision": None,
            "geometric_coverage_ratio": 0.0,
        }

    eval_pred = (
        predicted_pra_geom.intersection(common_evaluation_domain_geom)
        if common_evaluation_domain_geom is not None
        else predicted_pra_geom
    )
    eval_obs = (
        observed_release_polygon.intersection(common_evaluation_domain_geom)
        if common_evaluation_domain_geom is not None
        else observed_release_polygon
    )

    inter = eval_pred.intersection(eval_obs)
    union = eval_pred.union(eval_obs)
    a_inter = compute_geodesic_area_m2(inter)
    a_union = compute_geodesic_area_m2(union)
    a_pred = compute_geodesic_area_m2(eval_pred)
    a_obs = compute_geodesic_area_m2(eval_obs)

    iou = (a_inter / a_union) if a_union > 0.0 else None
    dice = (2.0 * a_inter / (a_pred + a_obs)) if (a_pred + a_obs) > 0.0 else None
    recall = (a_inter / a_obs) if a_obs > 0.0 else None
    precision = (a_inter / a_pred) if a_pred > 0.0 else None
    c_pred = eval_pred.centroid
    c_obs = eval_obs.centroid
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
        "status": "COMPUTED_ON_OBSERVED_POLYGON_BOUNDARY_CENSORED" if boundary_censored else "COMPUTED_ON_OBSERVED_POLYGON",
        "iou": round(iou, 6) if iou is not None else None,
        "dice": round(dice, 6) if dice is not None else None,
        "recall": round(recall, 6) if recall is not None else None,
        "precision": round(precision, 6) if precision is not None else None,
        "geometric_coverage_ratio": round(recall, 6) if recall is not None else None,
        "centroid_distance_m": round(abs(float(cdist_m)), 2),
        "elevation_distribution_diff_m": elev_diff,
        "slope_distribution_diff_deg": slope_diff,
        "boundary_censored": boundary_censored,
        "crs_epsg": observed_crs_epsg,
        "approximate_event_point_is_valid_pra_label": False,
    }


def compute_runout_verification_metrics(
    *,
    scenario_id: str,
    predicted_envelope_geom: Any,
    observed_footprint_geom: Any,
    predicted_artifact_acquired: bool | None = None,
    common_evaluation_domain_geom: Any = None,
    predicted_crs_epsg: int = 4326,
    observed_crs_epsg: int = 4326,
    predicted_endpoint_lonlat: tuple[float, float] | None = None,
    observed_endpoint_lonlat: tuple[float, float] | None = None,
    predicted_along_track_m: float | None = None,
    observed_along_track_m: float | None = None,
    boundary_censored: bool = False,
) -> dict[str, Any]:
    """Compute geometric runout verification metrics; fails closed on missing/invalid/censored geometries."""
    preserved_flags = {
        "dynamic_solver_status": "DYNAMIC_SOLVER_NOT_RUN",
        "calibration_status": "FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE",
        "boundary_censored": boundary_censored,
        "crs_epsg": observed_crs_epsg,
    }
    base_null: dict[str, Any] = {
        "scenario_id": scenario_id,
        "area_diff_m2": None,
        "iou": None,
        "overprediction_area_m2": None,
        "underprediction_area_m2": None,
        "runout_endpoint_error_m": None,
        "along_track_distance_error_m": None,
        "endpoint_comparison_status": "NOT_APPLICABLE",
        **preserved_flags,
    }
    if observed_footprint_geom is None or observed_footprint_geom.is_empty:
        return {"status": "NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS", **base_null}
    if predicted_crs_epsg != observed_crs_epsg or observed_crs_epsg != 4326:
        return {"status": "CRS_MISMATCH_REJECTED", **base_null}
    if predicted_envelope_geom is None or predicted_artifact_acquired is False:
        return {"status": "PREDICTED_ARTIFACT_MISSING", **base_null}
    if not getattr(observed_footprint_geom, "is_valid", True) or not getattr(predicted_envelope_geom, "is_valid", True):
        return {"status": "INVALID_GEOMETRY_REJECTED", **base_null}
    if common_evaluation_domain_geom is not None:
        if common_evaluation_domain_geom.is_empty or not getattr(common_evaluation_domain_geom, "is_valid", True):
            return {"status": "MISSING_SPATIAL_EVALUATION_SUPPORT", **base_null}
        if not common_evaluation_domain_geom.intersects(observed_footprint_geom):
            return {"status": "MISSING_SPATIAL_EVALUATION_SUPPORT", **base_null}
    if predicted_envelope_geom.is_empty:
        a_obs_only = compute_geodesic_area_m2(observed_footprint_geom)
        return {
            **base_null,
            "status": "VALID_EMPTY_PREDICTION_GEOMETRY",
            "area_diff_m2": round(-a_obs_only, 2),
            "iou": 0.0,
            "overprediction_area_m2": 0.0,
            "underprediction_area_m2": round(a_obs_only, 2),
        }

    eval_pred = (
        predicted_envelope_geom.intersection(common_evaluation_domain_geom)
        if common_evaluation_domain_geom is not None
        else predicted_envelope_geom
    )
    eval_obs = (
        observed_footprint_geom.intersection(common_evaluation_domain_geom)
        if common_evaluation_domain_geom is not None
        else observed_footprint_geom
    )

    inter = eval_pred.intersection(eval_obs)
    union = eval_pred.union(eval_obs)
    a_pred = compute_geodesic_area_m2(eval_pred)
    a_obs = compute_geodesic_area_m2(eval_obs)
    a_inter = compute_geodesic_area_m2(inter)
    a_union = compute_geodesic_area_m2(union)
    overpred = compute_geodesic_area_m2(eval_pred.difference(eval_obs))
    underpred = compute_geodesic_area_m2(eval_obs.difference(eval_pred))

    ep_err_m: float | None = None
    at_err_m: float | None = None
    if boundary_censored:
        # NEVER equate a boundary-censored endpoint to a real observed stopping point!
        ep_status = "CENSORED_ENDPOINT_NOT_DIRECTLY_COMPARABLE"
    else:
        ep_status = "DIRECT_ENDPOINT_COMPARISON" if (predicted_endpoint_lonlat and observed_endpoint_lonlat) else "ENDPOINT_NOT_PROVIDED"
        if predicted_endpoint_lonlat is not None and observed_endpoint_lonlat is not None:
            _, _, d_m = GEOD.inv(
                predicted_endpoint_lonlat[0],
                predicted_endpoint_lonlat[1],
                observed_endpoint_lonlat[0],
                observed_endpoint_lonlat[1],
            )
            ep_err_m = round(abs(float(d_m)), 2)
        if predicted_along_track_m is not None and observed_along_track_m is not None:
            at_err_m = round(float(predicted_along_track_m) - float(observed_along_track_m), 2)

    return {
        "scenario_id": scenario_id,
        "status": "COMPUTED_ON_OBSERVED_FOOTPRINT_BOUNDARY_CENSORED" if boundary_censored else "COMPUTED_ON_OBSERVED_FOOTPRINT",
        "area_diff_m2": round(a_pred - a_obs, 2),
        "iou": round(a_inter / a_union, 6) if a_union > 0.0 else None,
        "overprediction_area_m2": round(overpred, 2),
        "underprediction_area_m2": round(underpred, 2),
        "runout_endpoint_error_m": ep_err_m,
        "along_track_distance_error_m": at_err_m,
        "endpoint_comparison_status": ep_status,
        **preserved_flags,
    }


# ---------------------------------------------------------------------------
# 6. Deterministic, Categorical & Probabilistic Metrics (AV-8R R06-R10)
# ---------------------------------------------------------------------------
def compute_deterministic_metrics(
    y_true: Sequence[float | None],
    y_pred: Sequence[float | None],
) -> dict[str, Any]:
    """Compute MAE, RMSE, Bias; strictly rejects bool/non-numeric/non-finite inputs."""
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have equal length")
    pairs: list[tuple[float, float]] = []
    n_missing_skipped = 0
    for t, p in zip(y_true, y_pred):
        if t is None or p is None:
            n_missing_skipped += 1
            continue
        pairs.append(
            (
                _validate_finite_float(t, field_name="y_true"),
                _validate_finite_float(p, field_name="y_pred"),
            )
        )
    if not pairs:
        return {
            "status": "INSUFFICIENT_DATA",
            "n_valid": 0,
            "n_missing_skipped": n_missing_skipped,
            "mae": None,
            "rmse": None,
            "bias": None,
        }
    n = len(pairs)
    errs = [p - t for t, p in pairs]
    mae = sum(abs(e) for e in errs) / n
    rmse = math.sqrt(sum(e * e for e in errs) / n)
    bias = sum(errs) / n
    return {
        "status": "COMPUTED",
        "n_valid": n,
        "n_missing_skipped": n_missing_skipped,
        "mae": round(mae, 6),
        "rmse": round(rmse, 6),
        "bias": round(bias, 6),
    }


def compute_categorical_metrics(
    y_true_bin: Sequence[int | None],
    y_pred_bin: Sequence[int | None],
) -> dict[str, Any]:
    """Compute confusion matrix, POD, FAR, CSI, Precision, Recall, F1, ETS.

    - Accepts ONLY strictly binary integer 0 or 1 (never coerces via bool()).
    - Uses exact F1 = 2*TP / (2*TP + FP + FN) so F1=0.0 when TP=0 and FP+FN>0 (NULL only when 2TP+FP+FN==0).
    """
    if len(y_true_bin) != len(y_pred_bin):
        raise ValueError("y_true_bin and y_pred_bin must have equal length")
    pairs: list[tuple[int, int]] = []
    n_missing_skipped = 0
    for t, p in zip(y_true_bin, y_pred_bin):
        if t is None or p is None:
            n_missing_skipped += 1
            continue
        pairs.append(
            (
                _validate_strict_binary_label(t, field_name="y_true_bin"),
                _validate_strict_binary_label(p, field_name="y_pred_bin"),
            )
        )
    if not pairs:
        return {
            "status": "INSUFFICIENT_DATA",
            "n_valid": 0,
            "n_missing_skipped": n_missing_skipped,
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
    f1_denom = 2 * tp + fp + fn
    f1 = (2.0 * tp / f1_denom) if f1_denom > 0 else None
    hits_random = ((tp + fp) * (tp + fn)) / n if n > 0 else 0.0
    ets_denom = tp + fp + fn - hits_random
    ets = ((tp - hits_random) / ets_denom) if ets_denom > 0 else None

    return {
        "status": "COMPUTED",
        "n_valid": n,
        "n_missing_skipped": n_missing_skipped,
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
    reference_prob: float | Sequence[float | None] | None = None,
    reference_artifact_id: str | None = None,
    reference_baseline_version: str | None = None,
    reference_from_training_period: bool = False,
) -> dict[str, Any]:
    """Compute Brier, independent-reference BSS, Log Loss, Reliability Diagram, tie-aware ROC-AUC,
    score-grouped Average Precision vs trapezoidal PR-AUC, and separated probability-scale OLS vs
    logistic calibration fields.

    Hardened AV-8R rules:
    - Strictly rejects invalid binary labels (only 0 or 1) and probabilities outside [0, 1] (no silent clipping).
    - Requires positive integer n_bins >= 1 and exact reliability bin count conservation.
    - Tie-aware ROC-AUC and score-grouped Average Precision / trapezoidal PR-AUC are invariant to sample order.
    - Brier Skill Score NEVER uses held-out evaluation base rate as reference; returns NULL unless a frozen
      training-period reference probability + artifact_id + baseline_version are supplied.
    - Probability-scale OLS slope/intercept are strictly separated from logistic calibration slope/intercept (NULL
      when logistic calibration has not been executed).
    """
    if isinstance(n_bins, bool) or not isinstance(n_bins, int) or n_bins < 1:
        raise ValueError(f"n_bins must be a positive integer >= 1, got {n_bins!r}")
    y_pred_list = list(y_prob)
    if len(y_true_bin) != len(y_pred_list):
        raise ValueError("y_true_bin and y_prob must have equal length")

    ref_seq: list[float | None] | None = None
    ref_scalar: float | None = None
    if reference_prob is not None:
        if isinstance(reference_prob, (list, tuple)):
            if len(reference_prob) != len(y_true_bin):
                raise ValueError("reference_prob sequence must have the same length as y_true_bin")
            ref_seq = [
                _validate_probability(rv, field_name="reference_prob") if rv is not None else None
                for rv in reference_prob
            ]
        else:
            ref_scalar = _validate_probability(reference_prob, field_name="reference_prob")

    pairs: list[tuple[int, float, float | None]] = []
    n_missing_skipped = 0
    for idx, (t, p) in enumerate(zip(y_true_bin, y_pred_list)):
        if t is None or p is None:
            n_missing_skipped += 1
            continue
        tb = _validate_strict_binary_label(t, field_name="y_true_bin")
        pf = _validate_probability(p, field_name="y_prob")
        rp = ref_seq[idx] if ref_seq is not None else ref_scalar
        pairs.append((tb, pf, rp))

    n_pos = sum(1 for t, _, _ in pairs if t == 1)
    n_neg = sum(1 for t, _, _ in pairs if t == 0)
    if not pairs or n_pos == 0 or n_neg == 0:
        return {
            "status": "PROBABILISTIC_VERIFICATION_NOT_AVAILABLE",
            "n_valid": len(pairs),
            "n_missing_skipped": n_missing_skipped,
            "n_positive": n_pos,
            "n_negative": n_neg,
            "is_calibrated_probability": is_calibrated_probability,
            "raw_ensemble_fraction_equals_calibrated_probability": False,
            "log_loss_epsilon": LOG_LOSS_EPSILON,
            "log_loss_epsilon_policy": "CLIP_EXTREME_0_1_PROBABILITIES_BY_EPSILON_1E_12",
            "brier_score": None,
            "reference_brier_score": None,
            "brier_skill_score": None,
            "brier_skill_score_status": "PROBABILISTIC_VERIFICATION_NOT_AVAILABLE",
            "in_sample_evaluation_base_rate_used_for_bss": False,
            "reference_artifact_id": reference_artifact_id,
            "reference_baseline_version": reference_baseline_version,
            "log_loss": None,
            "roc_auc": None,
            "average_precision": None,
            "pr_auc_trapezoidal": None,
            "pr_auc": None,
            "pr_auc_definition": "AVERAGE_PRECISION_TIE_AWARE_SCORE_GROUPED",
            "probability_scale_ols_slope": None,
            "probability_scale_ols_intercept": None,
            "logistic_calibration_slope": None,
            "logistic_calibration_intercept": None,
            "logistic_calibration_executed": False,
            "reliability_bin_total_count": 0,
            "reliability_diagram": [],
        }

    n = len(pairs)
    eval_mean_y = n_pos / n
    brier = sum((p - t) ** 2 for t, p, _ in pairs) / n

    # Independent training-period Brier Skill Score reference (NEVER held-out base rate)
    has_valid_ref_provenance = (
        reference_from_training_period is True
        and bool(str(reference_artifact_id or "").strip())
        and bool(str(reference_baseline_version or "").strip())
        and all(rp is not None for _, _, rp in pairs)
    )
    ref_brier: float | None = None
    bss: float | None = None
    if has_valid_ref_provenance:
        rb_val = sum((float(rp) - t) ** 2 for t, _, rp in pairs if rp is not None) / n
        ref_brier = rb_val
        if rb_val > 0.0:
            bss = 1.0 - (brier / rb_val)
            bss_status = "COMPUTED_WITH_FROZEN_TRAINING_REFERENCE"
        else:
            bss = None
            bss_status = "ZERO_REFERENCE_BRIER_UNDEFINED"
    else:
        bss_status = "INSUFFICIENT_INDEPENDENT_TRAINING_REFERENCE"

    eps = LOG_LOSS_EPSILON
    log_loss = -sum(
        t * math.log(min(1.0 - eps, max(eps, p))) + (1 - t) * math.log(min(1.0 - eps, max(eps, 1.0 - p)))
        for t, p, _ in pairs
    ) / n

    # Exact tie-aware rank-based ROC-AUC (Mann-Whitney U)
    pos_scores = [p for t, p, _ in pairs if t == 1]
    neg_scores = [p for t, p, _ in pairs if t == 0]
    wins = 0.0
    for ps in pos_scores:
        for ns in neg_scores:
            if ps > ns:
                wins += 1.0
            elif ps == ns:
                wins += 0.5
    roc_auc = wins / (n_pos * n_neg)

    # Tie-aware score-grouped Average Precision (AP) and Trapezoidal PR-AUC (order-invariant)
    score_groups: dict[float, list[int]] = defaultdict(list)
    for t, p, _ in pairs:
        score_groups[p].append(t)
    tp_cum = 0
    fp_cum = 0
    prev_rec = 0.0
    prev_prec: float | None = None
    average_precision = 0.0
    pr_auc_trapezoidal = 0.0
    for score in sorted(score_groups.keys(), reverse=True):
        labels_at_score = score_groups[score]
        tp_cum += sum(1 for lbl in labels_at_score if lbl == 1)
        fp_cum += sum(1 for lbl in labels_at_score if lbl == 0)
        rec = tp_cum / n_pos
        prec = tp_cum / (tp_cum + fp_cum)
        delta_rec = rec - prev_rec
        average_precision += delta_rec * prec
        if prev_prec is None:
            pr_auc_trapezoidal += delta_rec * prec
        else:
            pr_auc_trapezoidal += 0.5 * (prec + prev_prec) * delta_rec
        prev_rec = rec
        prev_prec = prec

    # Probability-scale OLS slope & intercept (explicitly separated from logistic calibration)
    mean_p = sum(p for _, p, _ in pairs) / n
    var_p = sum((p - mean_p) ** 2 for _, p, _ in pairs)
    ols_slope: float | None = None
    ols_intercept: float | None = None
    if var_p > 1e-12:
        cov_py = sum((p - mean_p) * (t - eval_mean_y) for t, p, _ in pairs)
        s_val = cov_py / var_p
        ols_slope = s_val
        ols_intercept = eval_mean_y - s_val * mean_p

    # Reliability diagram bins with exact count conservation
    bins_out: list[dict[str, Any]] = []
    bin_total_count = 0
    for bi in range(n_bins):
        lo = bi / n_bins
        hi = (bi + 1) / n_bins
        in_bin = [
            (t, p)
            for t, p, _ in pairs
            if (lo <= p < hi) or (bi == n_bins - 1 and p == 1.0)
        ]
        if in_bin:
            bin_total_count += len(in_bin)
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
    assert bin_total_count == n

    return {
        "status": "COMPUTED",
        "n_valid": n,
        "n_missing_skipped": n_missing_skipped,
        "n_positive": n_pos,
        "n_negative": n_neg,
        "is_calibrated_probability": is_calibrated_probability,
        "raw_ensemble_fraction_equals_calibrated_probability": False,
        "log_loss_epsilon": LOG_LOSS_EPSILON,
        "log_loss_epsilon_policy": "CLIP_EXTREME_0_1_PROBABILITIES_BY_EPSILON_1E_12",
        "brier_score": round(brier, 6),
        "reference_brier_score": round(ref_brier, 6) if ref_brier is not None else None,
        "brier_skill_score": round(bss, 6) if bss is not None else None,
        "brier_skill_score_status": bss_status,
        "in_sample_evaluation_base_rate_used_for_bss": False,
        "reference_artifact_id": reference_artifact_id if has_valid_ref_provenance else None,
        "reference_baseline_version": reference_baseline_version if has_valid_ref_provenance else None,
        "log_loss": round(log_loss, 6),
        "roc_auc": round(roc_auc, 6),
        "average_precision": round(average_precision, 6),
        "pr_auc_trapezoidal": round(pr_auc_trapezoidal, 6),
        "pr_auc": round(average_precision, 6),
        "pr_auc_definition": "AVERAGE_PRECISION_TIE_AWARE_SCORE_GROUPED",
        "probability_scale_ols_slope": round(ols_slope, 6) if ols_slope is not None else None,
        "probability_scale_ols_intercept": round(ols_intercept, 6) if ols_intercept is not None else None,
        "logistic_calibration_slope": None,
        "logistic_calibration_intercept": None,
        "logistic_calibration_executed": False,
        "reliability_bin_total_count": bin_total_count,
        "reliability_diagram": bins_out,
    }


# ---------------------------------------------------------------------------
# 7. Cluster / Block Bootstrap Uncertainty (AV-8R R12)
# ---------------------------------------------------------------------------
def compute_cluster_bootstrap_ci(
    grouped_values: Mapping[str, Sequence[float]],
    *,
    bootstrap_scheme: Literal["EVENT_GROUP_BOOTSTRAP", "SEASON_BLOCK_BOOTSTRAP", "SPATIAL_BLOCK_BOOTSTRAP"],
    estimator_weighting: Literal["POOLED_SAMPLE_MEAN", "EQUAL_WEIGHT_GROUP_MEAN"] = "POOLED_SAMPLE_MEAN",
    metric_fn: Callable[[list[float]], float | None] | None = None,
    n_bootstrap: int = 500,
    min_independent_groups: int = 10,
    seed: int = 42,
) -> dict[str, Any]:
    """Compute 95% percentile cluster/block bootstrap CI with strict input, weighting & replicate QA.

    - Rejects invalid n_bootstrap / min_independent_groups, empty group IDs, bools, and non-finite values.
    - Separates POOLED_SAMPLE_MEAN from EQUAL_WEIGHT_GROUP_MEAN when group sizes differ.
    - Tracks valid_replicates_count when custom metric_fn returns None/non-finite.
    - Tags min_independent_groups as AFET360_CANDIDATE_RESEARCH_GATE_NOT_UNIVERSAL_STANDARD.
    """
    if isinstance(n_bootstrap, bool) or not isinstance(n_bootstrap, int) or n_bootstrap < 10:
        raise ValueError(f"n_bootstrap must be an integer >= 10, got {n_bootstrap!r}")
    if isinstance(min_independent_groups, bool) or not isinstance(min_independent_groups, int) or min_independent_groups < 2:
        raise ValueError(f"min_independent_groups must be an integer >= 2, got {min_independent_groups!r}")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError(f"seed must be an integer, got {seed!r}")

    clean_groups: dict[str, list[float]] = {}
    empty_groups_excluded: list[str] = []
    for raw_k, vals in grouped_values.items():
        k = str(raw_k).strip()
        if not k:
            raise ValueError("Group ID must be a non-empty string")
        if k in clean_groups or k in empty_groups_excluded:
            raise ValueError(f"Duplicate normalized group ID detected: {k!r}")
        if len(vals) == 0:
            empty_groups_excluded.append(k)
            continue
        clean_groups[k] = [_validate_finite_float(v, field_name=f"grouped_values[{k!r}]") for v in vals]

    group_keys = sorted(clean_groups.keys())
    group_sizes = [len(clean_groups[k]) for k in group_keys]
    unequal_sizes = len(set(group_sizes)) > 1 if group_sizes else False

    common_meta: dict[str, Any] = {
        "bootstrap_scheme": bootstrap_scheme,
        "method_name": "PERCENTILE_CLUSTER_BOOTSTRAP",
        "estimator_weighting": estimator_weighting if metric_fn is None else "CUSTOM_METRIC_FN_POOLED",
        "independent_group_count": len(group_keys),
        "empty_groups_excluded_count": len(empty_groups_excluded),
        "total_observation_count": sum(group_sizes),
        "group_size_min": min(group_sizes) if group_sizes else 0,
        "group_size_max": max(group_sizes) if group_sizes else 0,
        "unequal_group_sizes_detected": unequal_sizes,
        "min_independent_groups": min_independent_groups,
        "threshold_governance": "AFET360_CANDIDATE_RESEARCH_GATE_NOT_UNIVERSAL_STANDARD",
        "n_bootstrap": n_bootstrap,
        "seed": seed,
        "pixel_count_inflation_prohibited": True,
        "sample_size_limitation_note": (
            f"Candidate research gate requires >= {min_independent_groups} independent groups; "
            "this gate does not guarantee universal statistical sufficiency."
        ),
    }

    if len(group_keys) < min_independent_groups:
        return {
            "status": "INSUFFICIENT_INDEPENDENT_SAMPLES",
            **common_meta,
            "valid_replicates_count": 0,
            "point_estimate": None,
            "ci_95_lower": None,
            "ci_95_upper": None,
        }

    def _eval_sample(sampled_keys: list[str]) -> float | None:
        if metric_fn is not None:
            pooled = [v for k in sampled_keys for v in clean_groups[k]]
            res = metric_fn(pooled)
            if res is None:
                return None
            f = float(res)
            return f if math.isfinite(f) else None
        if estimator_weighting == "EQUAL_WEIGHT_GROUP_MEAN":
            g_means = [sum(clean_groups[k]) / len(clean_groups[k]) for k in sampled_keys]
            return sum(g_means) / len(g_means)
        pooled = [v for k in sampled_keys for v in clean_groups[k]]
        return sum(pooled) / len(pooled)

    pt_est = _eval_sample(group_keys)
    if pt_est is None:
        return {
            "status": "UNDEFINED_METRIC_ON_POINT_ESTIMATE",
            **common_meta,
            "valid_replicates_count": 0,
            "point_estimate": None,
            "ci_95_lower": None,
            "ci_95_upper": None,
        }

    rng = random.Random(seed)
    n_g = len(group_keys)
    boot_stats: list[float] = []
    for _ in range(n_bootstrap):
        sampled_keys = [group_keys[rng.randrange(n_g)] for _ in range(n_g)]
        val = _eval_sample(sampled_keys)
        if val is not None:
            boot_stats.append(val)

    if not boot_stats:
        return {
            "status": "UNDEFINED_METRIC_IN_BOOTSTRAP",
            **common_meta,
            "valid_replicates_count": 0,
            "point_estimate": round(pt_est, 6),
            "ci_95_lower": None,
            "ci_95_upper": None,
        }

    boot_stats.sort()
    n_valid_rep = len(boot_stats)
    lo_idx = max(0, int(math.floor(0.025 * (n_valid_rep - 1))))
    hi_idx = min(n_valid_rep - 1, int(math.ceil(0.975 * (n_valid_rep - 1))))
    return {
        "status": "COMPUTED",
        **common_meta,
        "valid_replicates_count": n_valid_rep,
        "point_estimate": round(pt_est, 6),
        "ci_95_lower": round(boot_stats[lo_idx], 6),
        "ci_95_upper": round(boot_stats[hi_idx], 6),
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
        "required_data_for_validation": "AFET360 candidate research gate (not a universal standard): >= 50 independent verified positive events + >= 30 verified negative labels + strict-as-of predictors.",
        "threshold_governance": "AFET360_CANDIDATE_RESEARCH_GATE_NOT_UNIVERSAL_STANDARD",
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


def build_model_readiness_matrix_12_dimensions(
    measured_metrics: Mapping[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Build 12-dimension scientific readiness matrix for all 6 avalanche products (NO composite %).

    Explicitly separates fixed scientific policy dimensions from dynamically measured artifact metrics
    when `measured_metrics` is supplied by the real-artifact pipeline.
    """
    m = dict(measured_metrics) if measured_metrics else {}
    has_measured = bool(m)
    measured_meta_source = "DERIVED_FROM_REAL_ARTIFACTS" if has_measured else "POLICY_BASELINE_CONTRACT"

    def _entry(
        product_id: str,
        phase_origin: str,
        dimensions: dict[str, str],
        root_cause: str,
        required_future_data: list[str],
        measured_snapshot: dict[str, Any],
    ) -> dict[str, Any]:
        return {
            "product_id": product_id,
            "phase_origin": phase_origin,
            "composite_percentage_prohibited": True,
            "metrics_provenance": measured_meta_source,
            "policy_dimensions": dimensions,
            "dimensions": dimensions,
            "measured_data_metrics": measured_snapshot,
            "root_cause_of_inadequacy": root_cause,
            "required_future_data": required_future_data,
        }

    return [
        _entry(
            "POTENTIAL_RELEASE_AREA_MODEL",
            "AV-4R",
            {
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
            "Zero verified OBSERVED_RELEASE_POLYGON records in Turkiye and 85.52% unassessed national terrain.",
            ["Remaining 99 Copernicus DEM GLO-30 tiles", "Mapped Turkiye avalanche release polygons (AFAD/academic/optical SAR)"],
            {
                "total_pra_candidates": m.get("total_pras"),
                "observed_release_polygons": m.get("observed_release_polygons", 0),
                "verified_negative_labels": m.get("verified_negative_labels", 0),
            },
        ),
        _entry(
            "METEOROLOGICAL_TRIGGER_RESEARCH_ENGINE",
            "AV-5R",
            {
                "source_accessibility": "OPEN_ERA5_LAND_AND_BLOCKED_MGM_HIGH_ALTITUDE",
                "real_data_acquisition": "PILOT_HOURLY_ERA5_LAND_ACQUIRED",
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
            "Only 6/26 linked ERA5-Land cells have hourly series, zero high-altitude MGM stations, zero HN24/48/72 measurements, and retrospective reanalysis fails strict-as-of.",
            ["MGM high-altitude hourly stations", "Continuous pre-event NWP archive", "Time-stamped avalanche trigger catalog"],
            {
                "pilot_episodes_evaluated": m.get("pilot_episodes_evaluated"),
                "hourly_observations_count": m.get("hourly_observations_count"),
                "geometrically_linked_era5_cells": m.get("geometrically_linked_era5_cells"),
                "acquired_hourly_series_cells": m.get("acquired_hourly_series_cells"),
                "pras_with_actual_hourly_support": m.get("pras_with_actual_hourly_support"),
                "total_pras": m.get("total_pras"),
            },
        ),
        _entry(
            "SNOWPACK_AND_SNOW_COVER_INDICATORS",
            "AV-3R",
            {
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
            "No ground-truth snow depth/SWE stations, no snowpack stratigraphy/weak-layer observations, and Sentinel-1 RTC wet-snow processing not ready.",
            ["High-altitude snow depth/SWE stations", "CAAML snowpack profiles & ECT/PST tests", "Sentinel-1 RTC processing pipeline"],
            {
                "ground_truth_snow_profiles": 0,
                "weak_layer_observed": False,
                "snowpack_stability_validated": False,
            },
        ),
        _entry(
            "GEOMETRIC_RUNOUT_RESEARCH_MODEL",
            "AV-6R V2",
            {
                "source_accessibility": "OPEN_DEM_AND_AVAFRAME_PENDING_ENV_LICENSE",
                "real_data_acquisition": "PILOT_GEOMETRIC_RUNOUT_ENVELOPES",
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
            "Zero observed avalanche runout footprints in Turkiye; Bakkehoi et al. (1983) is Norwegian; dynamic physics solver (AvaFrame com1DFA) not run.",
            ["Mapped historical avalanche runout footprints (e.g. Bahcesaray, Uzengili, Yaylaonu)", "Approved isolated dynamic solver environment"],
            {
                "total_pra_candidates": m.get("total_pras"),
                "observed_runout_footprints": m.get("observed_runout_footprints", 0),
                "dynamic_solver_run": False,
            },
        ),
        _entry(
            "SPATIAL_EXPOSURE_ENGINE",
            "AV-7R V2",
            {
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
            "OSM rural completeness unknown (Hakkari Cilo 0 mapped buildings), WorldPop 2020 is resident estimate (not occupancy), and vulnerability/damage modeling is prohibited without dynamic impact pressures.",
            ["National building/road completeness audit", "Dynamic impact pressure (kPa) + empirical fragility curves"],
            {
                "osm_query_coverage_pct": m.get("osm_query_coverage_pct"),
                "canonical_historical_events": m.get("canonical_events_count"),
                "verified_documented_impacts": m.get("verified_documented_impacts"),
            },
        ),
        _entry(
            "FUTURE_PROBABILISTIC_AVALANCHE_FORECAST_MODEL",
            "PLANNED_FUTURE",
            {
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
            "Requires multi-season prospective strict-as-of NWP/ensemble archive, high-altitude station network, snowpack profiles, and verified positive + negative avalanche labels.",
            ["All 9 prospective capture streams in AV8_PROSPECTIVE_CAPTURE_PLAN"],
            {
                "canonical_historical_events": m.get("canonical_events_count"),
                "raw_source_records": m.get("source_records_count"),
                "verified_negative_labels": m.get("verified_negative_labels", 0),
                "strict_as_of_reanalysis_eligible": False,
            },
        ),
    ]
