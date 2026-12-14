"""FL-3 Spatiotemporal Flood Analysis, Data Adequacy Assessment, and Modeling Readiness Guards.

Scientific guardrails:
- Absence of a historical flood record is NEVER treated as a negative label (`no flood`).
- Every output is explicitly classified: `HISTORICAL_OBSERVATION`,
  `DESCRIPTIVE_SPATIOTEMPORAL_ANALYSIS`, `EXPLORATORY_CLUSTERING`, `MODEL_OUTPUT`, or `FORECAST`.
- Pre-written data adequacy gates decide whether supervised modeling is scientifically justified;
  when unmet, `ModelReadinessState.MODEL_NOT_TRAINED` is returned without fabricated metrics.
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


# Pre-written, fixed adequacy thresholds (never altered post-hoc)
MIN_EVENTS_FOR_SUPERVISED_MODEL = 300
MIN_EXACT_GEOM_SHARE = 0.50
MIN_CROSS_SOURCE_VERIFIED_SHARE = 0.25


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
) -> DataAdequacyReport:
    """Evaluate pre-specified scientific adequacy criteria before any ML training."""
    exact_share = (
        exact_geometry_events / total_real_events if total_real_events > 0 else 0.0
    )
    cross_share = (
        cross_source_verified_events / total_real_events
        if total_real_events > 0
        else 0.0
    )

    criteria = [
        AdequacyCriterion(
            criterion_id="FL3-ADEQ-01",
            description="Minimum independent canonical real flood events for national supervised ML",
            required_threshold=f">= {MIN_EVENTS_FOR_SUPERVISED_MODEL}",
            observed_value=str(total_real_events),
            passed=total_real_events >= MIN_EVENTS_FOR_SUPERVISED_MODEL,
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
            observed_value=f"{exact_share:.1%} ({exact_geometry_events}/{total_real_events})",
            passed=exact_share >= MIN_EXACT_GEOM_SHARE,
        ),
        AdequacyCriterion(
            criterion_id="FL3-ADEQ-04",
            description="Cross-source independent verification rate",
            required_threshold=f">= {MIN_CROSS_SOURCE_VERIFIED_SHARE:.0%}",
            observed_value=f"{cross_share:.1%} ({cross_source_verified_events}/{total_real_events})",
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
        if not permitted and total_real_events > 0
        else (
            ModelReadinessState.MODEL_NOT_TRAINED
            if not permitted
            else ModelReadinessState.TRAINED_AND_VALIDATED
        ),
        supervised_training_permitted=permitted,
        total_real_events=total_real_events,
        criteria=criteria,
        unmet_reasons=unmet,
        recommended_next_methods=[
            "Descriptive spatiotemporal frequency & seasonality analysis (reporting-bias aware)",
            "Exploratory Haversine DBSCAN spatial hotspot clustering (not flood probability)",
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
    lon: float
    lat: float
    start_time: datetime | None
    event_type: str
    spatial_precision: str
    basin_code: str | None = None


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
    disclaimer: str = (
        "Exploratory historical clustering only — reflects reported event density "
        "subject to reporting bias, NOT physical flood probability or forecast."
    )


def run_haversine_dbscan(
    points: list[GeoEventPoint], *, eps_km: float = 120.0, min_samples: int = 3
) -> ExploratoryClusterSummary:
    """Deterministic Haversine-metric DBSCAN for exploratory historical flood hotspot analysis."""
    n = len(points)
    labels = [-2] * n  # -2 unvisited, -1 noise, >=0 cluster id

    def _neighbors(idx: int) -> list[int]:
        p = points[idx]
        return [
            j
            for j, q in enumerate(points)
            if haversine_km(p.lon, p.lat, q.lon, q.lat) <= eps_km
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
        members = [points[i] for i in range(n) if labels[i] == cid]
        mean_lon = round(sum(m.lon for m in members) / len(members), 4)
        mean_lat = round(sum(m.lat for m in members) / len(members), 4)
        years = sorted(m.start_time.year for m in members if m.start_time is not None)
        types = dict(Counter(m.event_type for m in members))
        clusters.append(
            {
                "cluster_id": cid,
                "event_count": len(members),
                "centroid_wgs84": [mean_lon, mean_lat],
                "year_range": [years[0], years[-1]] if years else None,
                "event_types": types,
            }
        )
    clusters.sort(key=lambda c: -int(c["event_count"]))

    return ExploratoryClusterSummary(
        output_class=AnalysisOutputClass.EXPLORATORY_CLUSTERING,
        algorithm="HAVERSINE_DBSCAN",
        eps_km=eps_km,
        min_samples=min_samples,
        total_points=n,
        cluster_count=cluster_id,
        noise_count=sum(1 for lb in labels if lb == -1),
        clusters=clusters,
    )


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
