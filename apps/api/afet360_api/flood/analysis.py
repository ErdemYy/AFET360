"""FL-3R-FINAL-QA Precision-Aware Spatiotemporal Flood Analysis, Canonical Accounting & Adequacy Guards.

Scientific guardrails:
- Missing coordinates (`None`), NULL/empty geometry, non-point geometry with point precision,
  non-finite (`NaN`/`Inf`), out-of-range WGS84 coordinates, missing/`UNKNOWN` precision, and
  coarse/AOI geometry roles are fail-closed excluded (NEVER coerced to `0.0` sentinel!).
- Real valid `(0.0, 0.0)` point coordinates are distinct from missing coordinates.
- Eligibility and exclusion accounting derive from ONE unified validator (`classify_point_eligibility`)
  guaranteeing `analyzed_count == eligible_count + excluded_count` and
  `excluded_count == sum(exclusion_reasons.values())`.
- Zero unresolved duplicate rows does NOT prove canonical physical event independence without
  explicit verification evidence.
- `EXACT_POINT` and `APPROXIMATE_POINT` cohorts are never mixed; lowering `min_samples` below
  preregistered baseline (`3`) is explicitly flagged as an exploratory override and NEVER creates
  physical flood hotspots or changes model readiness / adequacy gates.
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Any


class AnalysisOutputClass(StrEnum):
    HISTORICAL_OBSERVATION = "HISTORICAL_OBSERVATION"
    DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS = "DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS"
    EXPLORATORY_CLUSTERING = "EXPLORATORY_CLUSTERING"
    MODEL_OUTPUT = "MODEL_OUTPUT"
    FORECAST = "FORECAST"


class ModelReadinessState(StrEnum):
    TRAINED_AND_VALIDATED = "TRAINED_AND_VALIDATED"
    EXPLORATORY_ONLY = "EXPLORATORY_ONLY"
    MODEL_NOT_TRAINED = "MODEL_NOT_TRAINED"


class ClusteringAnalysisStatus(StrEnum):
    COMPLETED = "COMPLETED"
    CLUSTERING_NOT_RUN = "CLUSTERING_NOT_RUN"


class PrecisionCohort(StrEnum):
    EXACT_POINT = "EXACT_POINT"
    APPROXIMATE_POINT = "APPROXIMATE_POINT"


# Pre-written, fixed adequacy & baseline clustering thresholds (never altered post-hoc)
MIN_EVENTS_FOR_SUPERVISED_MODEL = 300
MIN_EXACT_GEOM_SHARE = 0.50
MIN_CROSS_SOURCE_VERIFIED_SHARE = 0.25
PREREGISTERED_BASELINE_EPS_KM = 120.0
PREREGISTERED_BASELINE_MIN_SAMPLES = 3
ANALYSIS_ROW_LIMIT = 2000

EXCLUDED_POINT_CLUSTERING_ROLES: frozenset[str] = frozenset(
    {
        "COARSE_REGION_POLYGON",
        "ACTIVATION_AOI",
        "ACTIVATION_EXTENT",
        "ADMIN_BOUNDARY",
    }
)


@dataclass(frozen=True)
class AdequacyCriterion:
    criterion_id: str
    description: str
    required_threshold: str
    observed_value: str
    passed: bool
    blocking: bool = True


@dataclass
class DataAdequacyReport:
    output_class: AnalysisOutputClass
    model_readiness: ModelReadinessState
    supervised_training_permitted: bool
    total_real_events: int
    criteria: list[AdequacyCriterion]
    unmet_reasons: list[str]
    recommended_next_methods: list[str]
    assessment_scope: str = "UNSPECIFIED"
    persisted_historical_event_rows: int = 0
    persisted_production_source_records: int = 0
    source_record_count: int = 0
    confirmed_independent_events: int | None = None
    canonical_assessment_status: str = "UNASSESSED"
    canonical_event_ambiguity_status: str = "UNASSESSED"
    unresolved_duplicate_count: int = 0
    cross_scope_license_blocked_duplicate_links: int = 0
    negative_label_policy: str = (
        "Absence of a flood record is NOT a verified negative label; "
        "random synthetic negatives are prohibited."
    )


def evaluate_data_adequacy(
    *,
    total_real_events: int,
    exact_geometry_events: int,
    cross_source_verified_events: int,
    verified_negative_labels: int = 0,
    hydromet_covariates_aligned: bool = False,
    source_record_count: int | None = None,
    persisted_historical_event_rows: int | None = None,
    persisted_production_source_records: int | None = None,
    confirmed_independent_events: int | None = None,
    canonical_event_ambiguity_status: str | None = None,
    unresolved_duplicate_count: int = 0,
    cross_scope_license_blocked_duplicate_links: int = 0,
    assessment_scope: str = "UNSPECIFIED",
) -> DataAdequacyReport:
    """Evaluate pre-specified scientific adequacy criteria before any ML training.

    NEVER infers `confirmed_independent_events = total_real_events` solely because
    `unresolved_duplicate_count == 0`. Confirmed independence requires explicit verification.
    """
    eff_event_rows = (
        persisted_historical_event_rows
        if persisted_historical_event_rows is not None
        else total_real_events
    )
    eff_source_records = (
        source_record_count
        if source_record_count is not None
        else (
            persisted_production_source_records
            if persisted_production_source_records is not None
            else total_real_events
        )
    )
    eff_prod_source_records = (
        persisted_production_source_records
        if persisted_production_source_records is not None
        else eff_source_records
    )

    # Canonical status: zero unresolved duplicates does NOT prove canonical independence!
    if canonical_event_ambiguity_status is not None:
        eff_canonical_status = canonical_event_ambiguity_status
    elif eff_event_rows == 0 and eff_source_records == 0:
        eff_canonical_status = "UNASSESSED"
    elif (
        unresolved_duplicate_count > 0
        or cross_scope_license_blocked_duplicate_links > 0
    ):
        eff_canonical_status = "UNRESOLVED_MANUAL_REVIEW"
    elif confirmed_independent_events is not None:
        eff_canonical_status = "EXPLICITLY_VERIFIED"
    else:
        eff_canonical_status = "UNVERIFIED_CANONICAL_INDEPENDENCE"

    eff_confirmed: int | None = confirmed_independent_events
    if eff_canonical_status in (
        "UNRESOLVED_MANUAL_REVIEW",
        "UNASSESSED",
        "UNVERIFIED_CANONICAL_INDEPENDENCE",
    ):
        eff_confirmed = None

    denom = (
        eff_confirmed
        if (eff_confirmed is not None and eff_confirmed > 0)
        else max(eff_event_rows, eff_source_records)
    )
    exact_share = exact_geometry_events / denom if denom > 0 else 0.0
    cross_share = cross_source_verified_events / denom if denom > 0 else 0.0

    if eff_confirmed is None:
        adeq_01_obs = (
            f"{eff_canonical_status} (event_rows={eff_event_rows}, "
            f"source_records={eff_source_records}, "
            f"unresolved_duplicates={unresolved_duplicate_count}, "
            f"cross_scope_blocked_links={cross_scope_license_blocked_duplicate_links}, "
            f"confirmed_independent=NULL)"
        )
        adeq_01_pass = False
    else:
        adeq_01_obs = (
            f"{eff_confirmed} confirmed independent "
            f"(event_rows={eff_event_rows}, source_records={eff_source_records})"
        )
        adeq_01_pass = eff_confirmed >= MIN_EVENTS_FOR_SUPERVISED_MODEL

    criteria = [
        AdequacyCriterion(
            criterion_id="FL3-ADEQ-01",
            description="Minimum confirmed independent canonical real flood events for national supervised ML",
            required_threshold=f">= {MIN_EVENTS_FOR_SUPERVISED_MODEL}",
            observed_value=adeq_01_obs,
            passed=adeq_01_pass,
        ),
        AdequacyCriterion(
            criterion_id="FL3-ADEQ-02",
            description="Verified observation coverage & true negative labels (missing record != no flood)",
            required_threshold="> 0 verified negative labels with known observation coverage",
            observed_value=f"{verified_negative_labels} verified negatives (coverage=UNKNOWN)",
            passed=verified_negative_labels > 0,
        ),
        AdequacyCriterion(
            criterion_id="FL3-ADEQ-03",
            description="High-precision footprint share (EXACT_POLYGON / EXACT_POINT)",
            required_threshold=f">= {MIN_EXACT_GEOM_SHARE:.0%}",
            observed_value=f"{exact_share:.1%} ({exact_geometry_events}/{denom})",
            passed=exact_share >= MIN_EXACT_GEOM_SHARE,
        ),
        AdequacyCriterion(
            criterion_id="FL3-ADEQ-04",
            description="Cross-source independent verification rate",
            required_threshold=f">= {MIN_CROSS_SOURCE_VERIFIED_SHARE:.0%}",
            observed_value=f"{cross_share:.1%} ({cross_source_verified_events}/{denom})",
            passed=cross_share >= MIN_CROSS_SOURCE_VERIFIED_SHARE,
        ),
        AdequacyCriterion(
            criterion_id="FL3-ADEQ-05",
            description="Co-located historical hydrometeorological covariates aligned to event times",
            required_threshold="ALIGNED (ERA5-Land / gauge / discharge)",
            observed_value="ALIGNED" if hydromet_covariates_aligned else "NOT_ACQUIRED",
            passed=hydromet_covariates_aligned,
        ),
    ]

    unmet = [
        f"{c.criterion_id}: {c.description} (observed={c.observed_value})"
        for c in criteria
        if not c.passed
    ]
    permitted = len(unmet) == 0
    return DataAdequacyReport(
        output_class=AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS,
        model_readiness=ModelReadinessState.EXPLORATORY_ONLY
        if not permitted and max(eff_event_rows, eff_source_records) > 0
        else (
            ModelReadinessState.MODEL_NOT_TRAINED
            if not permitted
            else ModelReadinessState.TRAINED_AND_VALIDATED
        ),
        supervised_training_permitted=permitted,
        total_real_events=eff_event_rows,
        assessment_scope=assessment_scope,
        persisted_historical_event_rows=eff_event_rows,
        persisted_production_source_records=eff_prod_source_records,
        source_record_count=eff_source_records,
        confirmed_independent_events=eff_confirmed,
        canonical_assessment_status=eff_canonical_status,
        canonical_event_ambiguity_status=eff_canonical_status,
        unresolved_duplicate_count=unresolved_duplicate_count,
        cross_scope_license_blocked_duplicate_links=cross_scope_license_blocked_duplicate_links,
        criteria=criteria,
        unmet_reasons=unmet,
        recommended_next_methods=[
            "Resolve DFO Global Flood Records v0.9.0 license ambiguity (Zenodo cc-by-4.0 vs LICENSE.txt CC0 1.0)",
            "Complete human review of unresolved cross-source MANUAL_REVIEW pairs (e.g., DFO-4764 / EMSR364)",
            "Use coarse-region descriptive summaries (NOT point hotspots) until high-precision footprints are acquired",
            "Acquire national gauge/official archives (AFAD/DSİ/MGM) + ERA5-Land covariates before supervised modeling",
        ],
    )


def haversine_km(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Great-circle distance in kilometers on WGS84 mean sphere."""
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2.0 * r * math.asin(min(1.0, math.sqrt(a)))


@dataclass(frozen=True)
class GeoEventPoint:
    event_uid: str
    lon: float | None
    lat: float | None
    start_time: datetime | None
    event_type: str
    spatial_precision: str
    basin_code: str | None = None
    geometry_role: str = "UNKNOWN"
    source_id: str = "unknown"
    geometry_type: str | None = None
    has_geometry: bool = True
    is_empty_geometry: bool = False


@dataclass
class ExploratoryClusterSummary:
    output_class: AnalysisOutputClass
    algorithm: str
    eps_km: float
    min_samples: int
    total_points: int
    cluster_count: int
    noise_count: int
    clusters: list[dict[str, Any]] = field(default_factory=list)
    analysis_status: str = ClusteringAnalysisStatus.COMPLETED.value
    status_reason: str | None = None
    precision_filter: str = PrecisionCohort.EXACT_POINT.value
    cohort_classification: str = "EXPLORATORY_EXACT_POINT_COHORT"
    eligible_count: int = 0
    excluded_count: int = 0
    exclusion_reasons: dict[str, int] = field(default_factory=dict)
    spatial_precision_distribution: dict[str, int] = field(default_factory=dict)
    preregistered_baseline: dict[str, Any] = field(
        default_factory=lambda: {
            "eps_km": PREREGISTERED_BASELINE_EPS_KM,
            "min_samples": PREREGISTERED_BASELINE_MIN_SAMPLES,
        }
    )
    exploratory_parameter_override: bool = False
    override_warning: str | None = None
    disclaimer: str = (
        "Precision-aware exploratory historical clustering only — strictly excludes missing/invalid "
        "coordinates and coarse polygons (COARSE_REGION/BASIN_AREA/ADMIN_AREA/ACTIVATION_AOI); "
        "reflects reported event density subject to reporting bias, NOT physical flood probability or forecast."
    )


def classify_point_eligibility(
    pt: GeoEventPoint, cohort: PrecisionCohort | None = None
) -> tuple[bool, str | None]:
    """Single canonical fail-closed validator returning mutually exclusive primary exclusion reason.

    When `cohort` is provided, also enforces cohort match (`EXACT_POINT` vs `APPROXIMATE_POINT`).
    When `cohort` is `None`, checks whether the record is eligible for EITHER isolated point cohort.
    Real valid `(0.0, 0.0)` point coordinates are accepted; `None`, `NaN`, `Inf`, missing/empty
    geometry, and non-point geometry with point precision are fail-closed excluded.
    """
    sp = (pt.spatial_precision or "").strip().upper()
    role = (pt.geometry_role or "UNKNOWN").strip().upper()
    gtype = (pt.geometry_type or "").strip().upper()

    if not sp or sp == "UNKNOWN":
        return False, "MISSING_OR_UNKNOWN_PRECISION_FAIL_CLOSED"
    if not pt.has_geometry:
        return False, "MISSING_GEOMETRY"
    if pt.is_empty_geometry:
        return False, "EMPTY_GEOMETRY"
    if role in EXCLUDED_POINT_CLUSTERING_ROLES:
        return False, f"EXCLUDED_GEOMETRY_ROLE_{role}"
    if sp == "COARSE_REGION":
        return False, "COARSE_REGION_EXCLUDED_FROM_POINT_CLUSTERING"
    if sp == "BASIN_AREA":
        return False, "BASIN_AREA_EXCLUDED_FROM_POINT_CLUSTERING"
    if sp == "ADMIN_AREA":
        return False, "ADMIN_AREA_EXCLUDED_FROM_POINT_CLUSTERING"
    if sp == "EXACT_POLYGON":
        return False, "POLYGON_EXCLUDED_FROM_POINT_CLUSTERING"
    if sp not in (
        PrecisionCohort.EXACT_POINT.value,
        PrecisionCohort.APPROXIMATE_POINT.value,
    ):
        return False, f"UNSUPPORTED_PRECISION_{sp}"
    if gtype and gtype != "POINT":
        return False, "NON_POINT_GEOMETRY_WITH_POINT_PRECISION"
    if sp == PrecisionCohort.EXACT_POINT.value and role == "ACTIVATION_CENTROID":
        return False, "GEOMETRY_ROLE_PRECISION_MISMATCH"
    if pt.lon is None or pt.lat is None:
        return False, "MISSING_COORDINATES"
    if not (math.isfinite(pt.lon) and math.isfinite(pt.lat)):
        return False, "NON_FINITE_COORDINATES"
    if not (-180.0 <= pt.lon <= 180.0 and -90.0 <= pt.lat <= 90.0):
        return False, "INVALID_WGS84_COORDINATES"
    if cohort is not None and sp != cohort.value:
        return False, f"COHORT_MISMATCH_EXPECTED_{cohort.value}_GOT_{sp}"
    return True, None


def assess_point_clustering_scope(points: list[GeoEventPoint]) -> dict[str, Any]:
    """Compute exact, mutually exclusive eligibility & exclusion accounting across all analyzed records."""
    eligible_exact = 0
    eligible_approx = 0
    exclusion_reasons: Counter[str] = Counter()
    precision_dist: Counter[str] = Counter()

    for pt in points:
        precision_dist[
            (pt.spatial_precision or "UNKNOWN").strip().upper() or "UNKNOWN"
        ] += 1
        ok, reason = classify_point_eligibility(pt, cohort=None)
        if ok:
            if (
                pt.spatial_precision.strip().upper()
                == PrecisionCohort.EXACT_POINT.value
            ):
                eligible_exact += 1
            else:
                eligible_approx += 1
        elif reason:
            exclusion_reasons[reason] += 1

    eligible_total = eligible_exact + eligible_approx
    excluded_total = len(points) - eligible_total
    return {
        "analyzed_count": len(points),
        "eligible_count": eligible_total,
        "eligible_exact_point_count": eligible_exact,
        "eligible_approximate_point_count": eligible_approx,
        "excluded_count": excluded_total,
        "exclusion_reasons": dict(sorted(exclusion_reasons.items())),
        "spatial_precision_distribution": dict(sorted(precision_dist.items())),
    }


def run_haversine_dbscan(
    points: list[GeoEventPoint],
    *,
    eps_km: float = PREREGISTERED_BASELINE_EPS_KM,
    min_samples: int = PREREGISTERED_BASELINE_MIN_SAMPLES,
    cohort: PrecisionCohort = PrecisionCohort.EXACT_POINT,
) -> ExploratoryClusterSummary:
    """Deterministic, precision-aware Haversine DBSCAN for a single isolated point cohort."""
    precision_dist = dict(
        sorted(
            Counter(
                (p.spatial_precision or "UNKNOWN").strip().upper() or "UNKNOWN"
                for p in points
            ).items()
        )
    )
    eligible: list[GeoEventPoint] = []
    exclusion_reasons: Counter[str] = Counter()

    for pt in points:
        ok, reason = classify_point_eligibility(pt, cohort=cohort)
        if ok:
            eligible.append(pt)
        elif reason:
            exclusion_reasons[reason] += 1

    # Deterministic ordering independent of input order (lon/lat guaranteed finite floats here)
    eligible.sort(
        key=lambda p: (
            p.event_uid,
            round(float(p.lon), 6) if p.lon is not None else 0.0,
            round(float(p.lat), 6) if p.lat is not None else 0.0,
        )
    )
    n = len(eligible)
    excluded_count = len(points) - n

    is_override = (
        min_samples != PREREGISTERED_BASELINE_MIN_SAMPLES
        or abs(eps_km - PREREGISTERED_BASELINE_EPS_KM) > 1e-9
    )
    override_warning: str | None = None
    if min_samples < PREREGISTERED_BASELINE_MIN_SAMPLES:
        override_warning = (
            f"EXPLORATORY_PARAMETER_OVERRIDE: min_samples={min_samples} is below preregistered baseline "
            f"({PREREGISTERED_BASELINE_MIN_SAMPLES}); output is strictly exploratory, NOT a physical flood "
            f"hotspot, and does NOT alter model readiness or FL3-ADEQ adequacy gates."
        )
    elif is_override:
        override_warning = (
            f"EXPLORATORY_PARAMETER_OVERRIDE: parameters (eps_km={eps_km}, min_samples={min_samples}) differ "
            f"from preregistered baseline (eps_km={PREREGISTERED_BASELINE_EPS_KM}, "
            f"min_samples={PREREGISTERED_BASELINE_MIN_SAMPLES}); exploratory-only."
        )

    cohort_cls = (
        "EXPLORATORY_EXACT_POINT_COHORT"
        if cohort == PrecisionCohort.EXACT_POINT
        else "EXPLORATORY_APPROXIMATE_CENTROID_ONLY_NOT_PHYSICAL_HOTSPOT"
    )

    if n < min_samples:
        return ExploratoryClusterSummary(
            output_class=AnalysisOutputClass.EXPLORATORY_CLUSTERING,
            algorithm="HAVERSINE_DBSCAN_PRECISION_AWARE",
            eps_km=eps_km,
            min_samples=min_samples,
            total_points=n,
            cluster_count=0,
            noise_count=0,
            clusters=[],
            analysis_status=ClusteringAnalysisStatus.CLUSTERING_NOT_RUN.value,
            status_reason="INSUFFICIENT_PRECISE_LOCATIONS",
            precision_filter=cohort.value,
            cohort_classification=cohort_cls,
            eligible_count=n,
            excluded_count=excluded_count,
            exclusion_reasons=dict(sorted(exclusion_reasons.items())),
            spatial_precision_distribution=precision_dist,
            exploratory_parameter_override=is_override,
            override_warning=override_warning,
        )

    labels = [-2] * n  # -2 unvisited, -1 noise, >=0 cluster id

    def _neighbors(idx: int) -> list[int]:
        p = eligible[idx]
        assert p.lon is not None and p.lat is not None
        return [
            j
            for j, q in enumerate(eligible)
            if q.lon is not None
            and q.lat is not None
            and haversine_km(p.lon, p.lat, q.lon, q.lat) <= eps_km
        ]

    cluster_id = 0
    for i in range(n):
        if labels[i] != -2:
            continue
        nbrs = _neighbors(i)
        if len(nbrs) < min_samples:
            labels[i] = -1
            continue
        labels[i] = cluster_id
        queue = list(nbrs)
        head = 0
        while head < len(queue):
            j = queue[head]
            head += 1
            if labels[j] == -1:
                labels[j] = cluster_id
            if labels[j] != -2:
                continue
            labels[j] = cluster_id
            j_nbrs = _neighbors(j)
            if len(j_nbrs) >= min_samples:
                queue.extend(j_nbrs)
        cluster_id += 1

    clusters: list[dict[str, Any]] = []
    for cid in range(cluster_id):
        members = [eligible[i] for i in range(n) if labels[i] == cid]
        mean_lon = round(
            sum(float(m.lon) for m in members if m.lon is not None) / len(members), 4
        )
        mean_lat = round(
            sum(float(m.lat) for m in members if m.lat is not None) / len(members), 4
        )
        years = sorted(m.start_time.year for m in members if m.start_time is not None)
        types = dict(sorted(Counter(m.event_type for m in members).items()))
        clusters.append(
            {
                "cluster_id": cid,
                "cohort": cohort.value,
                "cohort_classification": cohort_cls,
                "is_physical_flood_hotspot": False,
                "event_count": len(members),
                "centroid_wgs84": [mean_lon, mean_lat],
                "year_range": [years[0], years[-1]] if years else None,
                "event_types": types,
            }
        )
    clusters.sort(key=lambda c: (-int(c["event_count"]), int(c["cluster_id"])))

    return ExploratoryClusterSummary(
        output_class=AnalysisOutputClass.EXPLORATORY_CLUSTERING,
        algorithm="HAVERSINE_DBSCAN_PRECISION_AWARE",
        eps_km=eps_km,
        min_samples=min_samples,
        total_points=n,
        cluster_count=cluster_id,
        noise_count=sum(1 for lb in labels if lb == -1),
        clusters=clusters,
        analysis_status=ClusteringAnalysisStatus.COMPLETED.value,
        status_reason=None,
        precision_filter=cohort.value,
        cohort_classification=cohort_cls,
        eligible_count=n,
        excluded_count=excluded_count,
        exclusion_reasons=dict(sorted(exclusion_reasons.items())),
        spatial_precision_distribution=precision_dist,
        exploratory_parameter_override=is_override,
        override_warning=override_warning,
    )


def run_precision_aware_point_clustering(
    points: list[GeoEventPoint],
    *,
    eps_km: float = PREREGISTERED_BASELINE_EPS_KM,
    min_samples: int = PREREGISTERED_BASELINE_MIN_SAMPLES,
) -> dict[str, Any]:
    """Run isolated EXACT_POINT and APPROXIMATE_POINT DBSCAN cohorts without ever mixing them."""
    scope = assess_point_clustering_scope(points)
    exact_res = run_haversine_dbscan(
        points,
        eps_km=eps_km,
        min_samples=min_samples,
        cohort=PrecisionCohort.EXACT_POINT,
    )
    approx_res = run_haversine_dbscan(
        points,
        eps_km=eps_km,
        min_samples=min_samples,
        cohort=PrecisionCohort.APPROXIMATE_POINT,
    )
    overall_status = (
        ClusteringAnalysisStatus.COMPLETED.value
        if (
            exact_res.analysis_status == ClusteringAnalysisStatus.COMPLETED.value
            or approx_res.analysis_status == ClusteringAnalysisStatus.COMPLETED.value
        )
        else ClusteringAnalysisStatus.CLUSTERING_NOT_RUN.value
    )
    overall_reason = (
        None
        if overall_status == ClusteringAnalysisStatus.COMPLETED.value
        else "INSUFFICIENT_PRECISE_LOCATIONS"
    )
    is_override = exact_res.exploratory_parameter_override
    return {
        "analysis_status": overall_status,
        "status_reason": overall_reason,
        "precision_filter": "SEPARATED_COHORTS_EXACT_POINT_AND_APPROXIMATE_POINT_ONLY",
        "eps_km": eps_km,
        "min_samples": min_samples,
        "preregistered_baseline": {
            "eps_km": PREREGISTERED_BASELINE_EPS_KM,
            "min_samples": PREREGISTERED_BASELINE_MIN_SAMPLES,
        },
        "exploratory_parameter_override": is_override,
        "override_warning": exact_res.override_warning,
        "scope_accounting": scope,
        "spatial_precision_distribution": scope["spatial_precision_distribution"],
        "exact_point_cohort": exact_res,
        "approximate_point_cohort": approx_res,
        "superseded_legacy_artifact_note": (
            "SUPERSEDED — COARSE REPRESENTATIVE POINT ARTIFACT: prior 7-cluster output relied on "
            "ST_PointOnSurface of 61 coarse DFO regional polygons and is prohibited as a hotspot claim."
        ),
    }


def run_coarse_region_descriptive_analysis(
    records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Source-level descriptive summary for coarse regional polygons (NEVER hotspot/probability/forecast)."""
    precision_dist: Counter[str] = Counter()
    role_dist: Counter[str] = Counter()
    source_dist: Counter[str] = Counter()
    year_dist: Counter[str] = Counter()
    missing_event_time_count = 0
    candidate_provs: Counter[str] = Counter()
    hybas_l6_candidates: set[int] = set()
    exclusion_reasons: Counter[str] = Counter()
    eligible_count = 0

    for rec in records:
        sp = str(rec.get("spatial_precision") or "UNKNOWN")
        role = str(rec.get("geometry_role") or "UNKNOWN")
        src = str(rec.get("source_id") or "unknown")
        precision_dist[sp] += 1
        role_dist[role] += 1
        source_dist[src] += 1
        st = rec.get("start_time")
        if isinstance(st, str) and len(st) >= 4:
            year_dist[st[:4]] += 1
        elif isinstance(st, datetime):
            year_dist[str(st.year)] += 1
        else:
            missing_event_time_count += 1

        if sp in ("COARSE_REGION", "BASIN_AREA", "ADMIN_AREA"):
            eligible_count += 1
            for pc in rec.get("province_codes") or []:
                candidate_provs[str(pc)] += 1
            raw_meta = rec.get("raw_metadata") or {}
            for hb in raw_meta.get("hydrobasins_l6_candidates") or []:
                try:
                    hybas_l6_candidates.add(int(hb))
                except (TypeError, ValueError):
                    pass
        else:
            exclusion_reasons[f"NON_COARSE_PRECISION_{sp}"] += 1

    return {
        "output_class": AnalysisOutputClass.DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS.value,
        "analysis_scope": "SOURCE_LEVEL_COARSE_REGION_DESCRIPTIVE_ONLY",
        "eligible_count": eligible_count,
        "excluded_count": len(records) - eligible_count,
        "exclusion_reasons": dict(sorted(exclusion_reasons.items())),
        "spatial_precision_distribution": dict(sorted(precision_dist.items())),
        "geometry_role_distribution": dict(sorted(role_dist.items())),
        "source_distribution": dict(sorted(source_dist.items())),
        "temporal_record_distribution_by_year": dict(sorted(year_dist.items())),
        "missing_event_time_count": missing_event_time_count,
        "candidate_province_intersections": {
            "relation_method": "COARSE_REGION_INTERSECTION_CANDIDATE",
            "distinct_candidate_provinces": len(candidate_provs),
            "verified_affected_provinces": 0,
            "top_10_candidate_provinces": candidate_provs.most_common(10),
        },
        "alternative_basin_intersections": {
            "relation_method": "HYDROBASINS_L6_CANDIDATE_INTERSECTION",
            "distinct_hydrobasins_l6_candidates": len(hybas_l6_candidates),
            "authoritative_official_basins_assigned": 0,
            "official_basin_geometry_status": "NOT_AVAILABLE",
        },
        "prohibited_interpretations": [
            "actual_flood_hotspot",
            "physical_flood_center",
            "verified_affected_province",
            "flood_probability",
            "forecast",
            "flood_depth",
            "return_period",
        ],
    }


def temporal_group_split_no_leakage(
    events: list[GeoEventPoint], *, cutoff_year: int
) -> tuple[list[GeoEventPoint], list[GeoEventPoint]]:
    """Strict chronological split preserving event_uid grouping (zero future/group leakage)."""
    train: list[GeoEventPoint] = []
    test: list[GeoEventPoint] = []
    for ev in events:
        if ev.start_time is None:
            continue
        if ev.start_time.year <= cutoff_year:
            train.append(ev)
        else:
            test.append(ev)
    train_uids = {e.event_uid for e in train}
    test_uids = {e.event_uid for e in test}
    if train_uids & test_uids:
        raise ValueError(
            "Data leakage detected: overlapping event_uid across train/test"
        )
    return train, test


FORBIDDEN_POST_EVENT_FEATURES: frozenset[str] = frozenset(
    {
        "fatalities",
        "injuries",
        "evacuated_people",
        "economic_loss",
        "cems_delineation_area_km2",
        "post_event_damage_grade",
    }
)


def validate_feature_set_no_post_event_leakage(feature_names: list[str]) -> list[str]:
    """Return any forbidden post-event target-leaking feature names."""
    return sorted(
        f for f in feature_names if f.lower() in FORBIDDEN_POST_EVENT_FEATURES
    )
