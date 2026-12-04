"""EQ-5 Spatiotemporal Earthquake Clustering, KDE, Spatial Autocorrelation,
Nearest-Neighbor Feasibility, and Active Fault Proximity Statistical Engine.

Strict scientific boundaries:
- Descriptive & exploratory statistical seismology ONLY.
- No deterministic earthquake prediction, no impending earthquake alarm, no precursor claims.
- No ETAS training, no PSHA, no building/region risk score.
- Geodesic Haversine/WGS84 spatial metrics ONLY (never raw Euclidean lat/lon degrees).
- Memory-bounded sparse spatial-grid / sliding-window execution (never dense N x N matrix).
- 2D epicenter clustering strictly separated from 3D (missing/fixed depth never fabricated).
"""

from __future__ import annotations

from collections import Counter, defaultdict, deque
from datetime import UTC, datetime
import hashlib
import json
import math
import random
import statistics
import time
import tracemalloc
from typing import Literal
from uuid import UUID, uuid5

import numpy as np
from pydantic import Field, StrictBool, StrictInt, StrictStr

from afet360_api.earthquake.contracts import AOI_BY_KEY
from afet360_api.earthquake.seismicity import AnalysisEvent
from afet360_api.science.common import Contract, ScientificNumber, UtcTime

_EQ5_NAMESPACE = UUID("36000000-0000-4000-8000-0000000000e5")

EQ5_DBSCAN_VERSION = "eq5.dbscan.geodesic.v1"
EQ5_HDBSCAN_VERSION = "eq5.hdbscan.geodesic.v1"
EQ5_ST_DBSCAN_VERSION = "eq5.st_dbscan.geodesic.v1"
EQ5_KDE_VERSION = "eq5.kde.equal_area.v1"
EQ5_MORAN_VERSION = "eq5.morans_i.v1"
EQ5_NN_FEASIBILITY_VERSION = "eq5.zaliapin_nn.feasibility.v1"
EQ5_FAULT_ASSOC_VERSION = "eq5.fault_association.eqh3.v1"

EARTH_MEAN_RADIUS_KM = 6371.0088
DEG_TO_RAD = math.pi / 180.0
KM_PER_DEG_LAT = 111.1949


# ---------------------------------------------------------------------------
# EQ-5 Domain Contracts (Section 33)
# ---------------------------------------------------------------------------


class ClusteringConfiguration(Contract):
    algorithm: Literal["DBSCAN", "HDBSCAN", "ST_DBSCAN"]
    algorithm_version: StrictStr
    spatial_eps_km: ScientificNumber | None = Field(default=None, gt=0.0)
    temporal_eps_hours: ScientificNumber | None = Field(default=None, gt=0.0)
    min_samples: StrictInt = Field(ge=2)
    min_cluster_size: StrictInt | None = Field(default=None, ge=2)
    distance_metric: Literal["WGS84_HAVERSINE_KM"] = "WGS84_HAVERSINE_KM"
    dimensionality: Literal["2D_EPICENTER"] = "2D_EPICENTER"
    neighbourhood_method: StrictStr = "SPATIAL_GRID_INDEX"
    approximation_status: (
        Literal["EXACT_PRIM_MST", "APPROXIMATE_SPARSE_KNN_MST"] | None
    ) = None
    boundary_policy: Literal["AOI_CLIPPED_WITH_EDGE_DISCLOSURE"] = (
        "AOI_CLIPPED_WITH_EDGE_DISCLOSURE"
    )
    random_seed: StrictInt | None = None


class ClusterMembership(Contract):
    event_id: StrictStr
    cluster_label: StrictInt  # -1 for noise, 0..K-1 for clusters
    is_noise: StrictBool
    point_role: Literal["CORE", "BORDER", "NOISE"]
    membership_strength: ScientificNumber = Field(ge=0.0, le=1.0)
    core_distance_km: ScientificNumber | None = None
    membership_note: StrictStr = "Algorithmic density membership strength only; NOT a calibrated earthquake probability."


class EarthquakeCluster(Contract):
    cluster_id: UUID
    cluster_label: StrictInt = Field(ge=0)
    event_count: StrictInt = Field(ge=1)
    core_count: StrictInt = Field(ge=0)
    border_count: StrictInt = Field(ge=0)
    temporal_start: UtcTime
    temporal_end: UtcTime
    duration_days: ScientificNumber = Field(ge=0.0)
    centroid_lat: ScientificNumber
    centroid_lon: ScientificNumber
    spatial_radius_km: ScientificNumber = Field(ge=0.0)
    max_magnitude: ScientificNumber | None = None
    mean_magnitude: ScientificNumber | None = None
    mean_membership_strength: ScientificNumber = Field(ge=0.0, le=1.0)
    persistence: ScientificNumber | None = None
    stability_status: Literal["STABLE", "MODERATE", "UNSTABLE", "RESEARCH_ONLY"] = (
        "RESEARCH_ONLY"
    )
    tectonic_note: StrictStr = "Statistical event cluster ID only; NOT a tectonic fault identity or earthquake precursor."


class EarthquakeClusteringRun(Contract):
    run_id: UUID
    snapshot_label: StrictStr
    aoi_code: StrictStr
    start_time: UtcTime
    end_time: UtcTime
    provider_cohort: StrictStr
    magnitude_threshold: ScientificNumber
    mc_status: StrictStr
    magnitude_type_group: StrictStr
    reconciliation_policy: StrictStr
    configuration: ClusteringConfiguration
    event_count: StrictInt = Field(ge=0)
    cluster_count: StrictInt = Field(ge=0)
    noise_count: StrictInt = Field(ge=0)
    noise_ratio: ScientificNumber = Field(ge=0.0, le=1.0)
    clusters: tuple[EarthquakeCluster, ...]
    memberships: tuple[ClusterMembership, ...]
    input_checksum: StrictStr
    output_checksum: StrictStr
    runtime_seconds: ScientificNumber = Field(ge=0.0)
    peak_ram_mib: ScientificNumber = Field(ge=0.0)
    scientific_status: Literal[
        "VALID", "PARTIAL", "INSUFFICIENT_SAMPLE", "RESEARCH_ONLY"
    ] = "RESEARCH_ONLY"
    created_at: UtcTime
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    causal_attribution: Literal["NOT_ESTABLISHED"] = "NOT_ESTABLISHED"
    as_of_eligible: Literal[False] = False


class ClusterStabilityResult(Contract):
    stability_id: UUID
    base_run_id: UUID
    algorithm: Literal["DBSCAN", "HDBSCAN", "ST_DBSCAN"]
    perturbation_type: Literal[
        "PARAMETER_PERTURBATION", "TIME_WINDOW_PERTURBATION", "SUBSAMPLE_SENSITIVITY"
    ]
    perturbation_detail: StrictStr
    shared_event_count: StrictInt = Field(ge=0)
    adjusted_rand_index: ScientificNumber
    adjusted_mutual_info: ScientificNumber
    base_cluster_count: StrictInt = Field(ge=0)
    perturbed_cluster_count: StrictInt = Field(ge=0)
    stability_status: Literal["STABLE", "MODERATE", "UNSTABLE", "RESEARCH_ONLY"]
    random_seed: StrictInt
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    causal_attribution: Literal["NOT_ESTABLISHED"] = "NOT_ESTABLISHED"
    as_of_eligible: Literal[False] = False


class DensityGridCell(Contract):
    cell_id: StrictStr
    center_lat: ScientificNumber
    center_lon: ScientificNumber
    cell_area_km2: ScientificNumber = Field(gt=0.0)
    event_density_per_km2_yr: ScientificNumber = Field(ge=0.0)
    raw_kernel_sum: ScientificNumber = Field(ge=0.0)
    edge_correction_factor: ScientificNumber = Field(gt=0.0)
    is_aoi_edge: StrictBool


class SeismicityDensityRun(Contract):
    run_id: UUID
    snapshot_label: StrictStr
    aoi_code: StrictStr
    magnitude_cohort: StrictStr
    magnitude_threshold: ScientificNumber
    observation_years: ScientificNumber = Field(gt=0.0)
    event_count: StrictInt = Field(ge=0)
    kernel_type: Literal["GAUSSIAN_GEODESIC", "EPANECHNIKOV_GEODESIC"]
    bandwidth_km: ScientificNumber = Field(gt=0.0)
    spatial_resolution_deg: ScientificNumber = Field(gt=0.0)
    distance_metric: Literal["WGS84_HAVERSINE_KM"] = "WGS84_HAVERSINE_KM"
    edge_correction_method: Literal["AOI_WEIGHT_RENORMALIZATION"] = (
        "AOI_WEIGHT_RENORMALIZATION"
    )
    normalization_unit: Literal["events_per_km2_per_year"] = "events_per_km2_per_year"
    max_density: ScientificNumber = Field(ge=0.0)
    mean_density: ScientificNumber = Field(ge=0.0)
    cells: tuple[DensityGridCell, ...]
    input_checksum: StrictStr
    output_checksum: StrictStr
    runtime_seconds: ScientificNumber = Field(ge=0.0)
    disclaimer: StrictStr = "Historical event density (events/km^2/yr) only; NOT event probability or future earthquake risk map."
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    causal_attribution: Literal["NOT_ESTABLISHED"] = "NOT_ESTABLISHED"
    as_of_eligible: Literal[False] = False


class SpatialAutocorrelationResult(Contract):
    run_id: UUID
    snapshot_label: StrictStr
    aoi_code: StrictStr
    research_question: StrictStr
    spatial_support: StrictStr
    weights_type: Literal["QUEEN_CONTIGUITY", "DISTANCE_BAND_KM", "KNN"]
    weights_parameter: StrictStr
    cell_count: StrictInt = Field(ge=0)
    nonzero_cells: StrictInt = Field(ge=0)
    morans_i: ScientificNumber | None = None
    expected_i: ScientificNumber | None = None
    z_score_permutation: ScientificNumber | None = None
    p_value_permutation: ScientificNumber | None = None
    permutation_count: StrictInt = Field(ge=0)
    random_seed: StrictInt
    scientific_status: Literal["VALID", "INSUFFICIENT_SAMPLE", "DEGENERATE_VARIANCE"]
    limitations: StrictStr
    input_checksum: StrictStr
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    causal_attribution: Literal["NOT_ESTABLISHED"] = "NOT_ESTABLISHED"
    as_of_eligible: Literal[False] = False


class NearestNeighborFeasibilityResult(Contract):
    run_id: UUID
    snapshot_label: StrictStr
    aoi_code: StrictStr
    magnitude_type_group: StrictStr
    mc_threshold: ScientificNumber
    mc_censoring_status: StrictStr
    b_value_used: ScientificNumber
    fractal_dimension_df: ScientificNumber
    event_count: StrictInt = Field(ge=0)
    pair_count: StrictInt = Field(ge=0)
    log10_eta_p10: ScientificNumber | None = None
    log10_eta_median: ScientificNumber | None = None
    log10_eta_p90: ScientificNumber | None = None
    clustered_fraction_tentative: ScientificNumber | None = None
    eta_threshold_log10: ScientificNumber
    feasibility_status: Literal[
        "FEASIBLE_RESEARCH_ONLY",
        "LIMITED_BY_CENSORED_MC_OR_SCALE_MIX",
        "INSUFFICIENT_SAMPLE",
    ]
    scientific_rationale: StrictStr
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    causal_attribution: Literal["NOT_ESTABLISHED"] = "NOT_ESTABLISHED"
    as_of_eligible: Literal[False] = False


class FaultClusterAssociationStudy(Contract):
    study_id: UUID
    clustering_run_id: UUID
    catalogue_snapshot_label: StrictStr
    fault_snapshot_label: StrictStr
    aoi_code: StrictStr
    clustered_event_count: StrictInt = Field(ge=0)
    noise_event_count: StrictInt = Field(ge=0)
    cluster_count: StrictInt = Field(ge=0)
    observed_clustered_median_km: ScientificNumber | None = None
    observed_clustered_p25_km: ScientificNumber | None = None
    observed_clustered_p75_km: ScientificNumber | None = None
    observed_noise_median_km: ScientificNumber | None = None
    null_model_type: Literal[
        "HOMOGENEOUS_SPATIAL_POISSON", "SPATIALLY_RESTRICTED_RANDOMIZATION"
    ]
    null_median_km: ScientificNumber | None = None
    null_ci95_lower_km: ScientificNumber | None = None
    null_ci95_upper_km: ScientificNumber | None = None
    effect_size_km: ScientificNumber | None = None
    permutation_count: StrictInt = Field(ge=0)
    p_value_two_sided: ScientificNumber | None = None
    random_seed: StrictInt
    boundary_limited_count: StrictInt = Field(ge=0)
    missing_coverage_count: StrictInt = Field(ge=0)
    multiple_testing_policy: StrictStr = (
        "Bonferroni across evaluated null baselines (alpha=0.05/2=0.025)."
    )
    eq_h3_status: Literal[
        "PARTIALLY_SUPPORTED", "NOT_YET_PROVEN", "INSUFFICIENT_DATA", "NOT_SUPPORTED"
    ]
    distance_geometry: Literal["2D_SURFACE_TRACE_ONLY"] = "2D_SURFACE_TRACE_ONLY"
    land_offshore_stratification: Literal["UNCLASSIFIED_NO_VERIFIED_COASTLINE"] = (
        "UNCLASSIFIED_NO_VERIFIED_COASTLINE"
    )
    scientific_limitations: StrictStr
    input_checksum: StrictStr
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    causal_attribution: Literal["NOT_ESTABLISHED"] = "NOT_ESTABLISHED"
    as_of_eligible: Literal[False] = False


class ClusteringReadiness(Contract):
    module: Literal["earthquake_spatiotemporal_clustering"] = (
        "earthquake_spatiotemporal_clustering"
    )
    phase: Literal["EQ-5"] = "EQ-5"
    automatic_collection_enabled: Literal[False] = False
    algorithms_available: tuple[StrictStr, ...] = (
        EQ5_DBSCAN_VERSION,
        EQ5_HDBSCAN_VERSION,
        EQ5_ST_DBSCAN_VERSION,
        EQ5_KDE_VERSION,
        EQ5_MORAN_VERSION,
        EQ5_NN_FEASIBILITY_VERSION,
        EQ5_FAULT_ASSOC_VERSION,
    )
    disclaimers: tuple[StrictStr, ...] = (
        "Spatiotemporal clusters are descriptive historical groupings, NOT earthquake precursors or warnings.",
        "HDBSCAN membership strength is NOT a calibrated earthquake probability.",
        "KDE outputs historical event density (events/km^2/yr), NOT future earthquake risk.",
        "Active fault proximity is 2D surface-trace distance; statistical association is NOT tectonic causation.",
    )
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    causal_attribution: Literal["NOT_ESTABLISHED"] = "NOT_ESTABLISHED"
    as_of_eligible: Literal[False] = False


def get_clustering_readiness() -> ClusteringReadiness:
    return ClusteringReadiness()


# ---------------------------------------------------------------------------
# Vectorized Geodesic Distance & Spatial Grid Index (No Dense N x N Matrix!)
# ---------------------------------------------------------------------------


def haversine_km_vectorized(
    lat1_rad: float,
    lon1_rad: float,
    lat2_rad: np.ndarray,
    lon2_rad: np.ndarray,
) -> np.ndarray:
    """Compute exact spherical Haversine distance in km from 1 point to an array of points."""
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    sin_dlat = np.sin(dlat * 0.5)
    sin_dlon = np.sin(dlon * 0.5)
    a = sin_dlat * sin_dlat + math.cos(lat1_rad) * np.cos(lat2_rad) * (
        sin_dlon * sin_dlon
    )
    a = np.clip(a, 0.0, 1.0)
    res: np.ndarray = 2.0 * EARTH_MEAN_RADIUS_KM * np.arcsin(np.sqrt(a))
    return res


def haversine_km_scalar(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r_lat1, r_lon1 = lat1 * DEG_TO_RAD, lon1 * DEG_TO_RAD
    r_lat2, r_lon2 = lat2 * DEG_TO_RAD, lon2 * DEG_TO_RAD
    dlat = r_lat2 - r_lat1
    dlon = r_lon2 - r_lon1
    a = (
        math.sin(dlat * 0.5) ** 2
        + math.cos(r_lat1) * math.cos(r_lat2) * math.sin(dlon * 0.5) ** 2
    )
    return 2.0 * EARTH_MEAN_RADIUS_KM * math.asin(math.sqrt(min(1.0, max(0.0, a))))


class _GeodesicSpatialGrid:
    """Memory-bounded spatial hash grid for fast geodesic range & k-NN queries."""

    def __init__(self, lats: np.ndarray, lons: np.ndarray, cell_km: float) -> None:
        self.lats = lats
        self.lons = lons
        self.lats_rad = lats * DEG_TO_RAD
        self.lons_rad = lons * DEG_TO_RAD
        self.n = len(lats)
        mean_lat_rad = (
            float(np.mean(self.lats_rad)) if self.n > 0 else 37.5 * DEG_TO_RAD
        )
        cos_lat = max(0.2, math.cos(mean_lat_rad))
        self.dlat = max(1e-4, cell_km / KM_PER_DEG_LAT)
        self.dlon = max(1e-4, cell_km / (KM_PER_DEG_LAT * cos_lat))
        self.grid: dict[tuple[int, int], list[int]] = defaultdict(list)
        self.cell_coords: list[tuple[int, int]] = []
        for idx in range(self.n):
            gx = int(math.floor(float(lons[idx]) / self.dlon))
            gy = int(math.floor(float(lats[idx]) / self.dlat))
            self.grid[(gx, gy)].append(idx)
            self.cell_coords.append((gx, gy))
        self._cell_arrays: dict[tuple[int, int], np.ndarray] = {
            k: np.asarray(v, dtype=np.int32) for k, v in self.grid.items()
        }

    def range_query(self, idx: int, eps_km: float) -> np.ndarray:
        gx, gy = self.cell_coords[idx]
        cands: list[np.ndarray] = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                arr = self._cell_arrays.get((gx + dx, gy + dy))
                if arr is not None:
                    cands.append(arr)
        if not cands:
            return np.empty(0, dtype=np.int32)
        cand_idx = np.concatenate(cands) if len(cands) > 1 else cands[0]
        dists = haversine_km_vectorized(
            float(self.lats_rad[idx]),
            float(self.lons_rad[idx]),
            self.lats_rad[cand_idx],
            self.lons_rad[cand_idx],
        )
        return cand_idx[dists <= eps_km]

    def knn_query(
        self, idx: int, k: int, max_ring: int = 8
    ) -> tuple[np.ndarray, np.ndarray]:
        """Return (neighbor_indices, distances_km) for k nearest neighbors (including self)."""
        gx, gy = self.cell_coords[idx]
        found: list[np.ndarray] = []
        seen_cells: set[tuple[int, int]] = set()
        total = 0
        for ring in range(max_ring + 1):
            for dx in range(-ring, ring + 1):
                for dy in range(-ring, ring + 1):
                    if ring > 0 and abs(dx) < ring and abs(dy) < ring:
                        continue
                    cell = (gx + dx, gy + dy)
                    if cell in seen_cells:
                        continue
                    seen_cells.add(cell)
                    arr = self._cell_arrays.get(cell)
                    if arr is not None:
                        found.append(arr)
                        total += len(arr)
            # Need one extra ring beyond reaching k to guarantee exactness across cell corners
            if total >= k and ring >= 1:
                # Include ring + 1 to be safe
                extra = ring + 1
                for dx in range(-extra, extra + 1):
                    for dy in range(-extra, extra + 1):
                        if abs(dx) < extra and abs(dy) < extra:
                            continue
                        cell = (gx + dx, gy + dy)
                        if cell not in seen_cells:
                            seen_cells.add(cell)
                            arr = self._cell_arrays.get(cell)
                            if arr is not None:
                                found.append(arr)
                break
        if total < k:
            cand_idx = np.arange(self.n, dtype=np.int32)
        else:
            cand_idx = np.concatenate(found) if len(found) > 1 else found[0]
        dists = haversine_km_vectorized(
            float(self.lats_rad[idx]),
            float(self.lons_rad[idx]),
            self.lats_rad[cand_idx],
            self.lons_rad[cand_idx],
        )
        if len(cand_idx) <= k:
            order = np.argsort(dists)
            return cand_idx[order], dists[order]
        part = np.argpartition(dists, k - 1)[:k]
        sub_idx = cand_idx[part]
        sub_d = dists[part]
        order = np.argsort(sub_d)
        return sub_idx[order], sub_d[order]


# ---------------------------------------------------------------------------
# Deterministic Event Sorting & Checksum Helpers
# ---------------------------------------------------------------------------


def _sort_and_dedup_events(events: list[AnalysisEvent]) -> list[AnalysisEvent]:
    """Deterministically sort by (origin_time, event_id) and protect against duplicate event_ids."""
    seen: set[str] = set()
    unique: list[AnalysisEvent] = []
    for ev in sorted(events, key=lambda e: (e.origin_time, e.event_id)):
        if ev.event_id not in seen:
            seen.add(ev.event_id)
            unique.append(ev)
    return unique


def _events_checksum(events: list[AnalysisEvent]) -> str:
    h = hashlib.sha256()
    for ev in events:
        h.update(
            f"{ev.event_id}|{ev.origin_time.isoformat()}|{ev.latitude:.5f}|{ev.longitude:.5f}|{ev.magnitude}\n".encode(
                "utf-8"
            )
        )
    return h.hexdigest()


def _build_cluster_summaries(
    events: list[AnalysisEvent],
    labels: list[int],
    roles: list[Literal["CORE", "BORDER", "NOISE"]],
    strengths: list[float],
    persistences: dict[int, float] | None,
    run_id: UUID,
) -> tuple[EarthquakeCluster, ...]:
    by_label: dict[int, list[int]] = defaultdict(list)
    for i, lbl in enumerate(labels):
        if lbl >= 0:
            by_label[lbl].append(i)

    clusters: list[EarthquakeCluster] = []
    for lbl in sorted(by_label):
        idxs = by_label[lbl]
        ev_sub = [events[i] for i in idxs]
        times = [e.origin_time for e in ev_sub]
        t_start = min(times)
        t_end = max(times)
        dur_days = round((t_end - t_start).total_seconds() / 86400.0, 4)
        c_lat = sum(float(e.latitude) for e in ev_sub) / len(ev_sub)
        c_lon = sum(float(e.longitude) for e in ev_sub) / len(ev_sub)
        radii = [
            haversine_km_scalar(c_lat, c_lon, float(e.latitude), float(e.longitude))
            for e in ev_sub
        ]
        mags = [float(e.magnitude) for e in ev_sub if e.magnitude is not None]
        core_c = sum(1 for i in idxs if roles[i] == "CORE")
        border_c = sum(1 for i in idxs if roles[i] == "BORDER")
        mean_str = sum(strengths[i] for i in idxs) / len(idxs)
        cid = uuid5(_EQ5_NAMESPACE, f"cluster:{run_id}:{lbl}")
        clusters.append(
            EarthquakeCluster(
                cluster_id=cid,
                cluster_label=lbl,
                event_count=len(idxs),
                core_count=core_c,
                border_count=border_c,
                temporal_start=t_start,
                temporal_end=t_end,
                duration_days=dur_days,
                centroid_lat=round(c_lat, 5),
                centroid_lon=round(c_lon, 5),
                spatial_radius_km=round(max(radii) if radii else 0.0, 3),
                max_magnitude=round(max(mags), 3) if mags else None,
                mean_magnitude=round(sum(mags) / len(mags), 3) if mags else None,
                mean_membership_strength=round(mean_str, 4),
                persistence=round(persistences[lbl], 6)
                if persistences and lbl in persistences
                else None,
                stability_status="RESEARCH_ONLY",
            )
        )
    return tuple(clusters)


# ---------------------------------------------------------------------------
# 1. Geodesic DBSCAN (Section 20)
# ---------------------------------------------------------------------------


def run_dbscan(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    spatial_eps_km: float = 10.0,
    min_samples: int = 10,
    provider_cohort: str = "CANONICAL",
    magnitude_threshold: float = 2.0,
    mc_status: str = "DISCLOSED",
    magnitude_type_group: str = "ALL",
    reconciliation_policy: str = "CANONICAL_ONLY",
    include_memberships: bool = True,
    created_at: datetime | None = None,
) -> EarthquakeClusteringRun:
    """Deterministic geodesic DBSCAN using memory-bounded spatial grid index."""
    tracemalloc.start()
    t0 = time.monotonic()
    ordered = _sort_and_dedup_events(events)
    n = len(ordered)
    ts = created_at or datetime.now(UTC)
    in_chk = _events_checksum(ordered)

    cfg = ClusteringConfiguration(
        algorithm="DBSCAN",
        algorithm_version=EQ5_DBSCAN_VERSION,
        spatial_eps_km=spatial_eps_km,
        min_samples=min_samples,
        neighbourhood_method="GEODESIC_SPATIAL_GRID_INDEX",
    )
    run_id = uuid5(
        _EQ5_NAMESPACE,
        f"dbscan:{snapshot_label}:{aoi_code}:{spatial_eps_km}:{min_samples}:{in_chk}",
    )

    if n < min_samples:
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        t_start = ordered[0].origin_time if ordered else ts
        t_end = ordered[-1].origin_time if ordered else ts
        return EarthquakeClusteringRun(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi_code=aoi_code,
            start_time=t_start,
            end_time=t_end,
            provider_cohort=provider_cohort,
            magnitude_threshold=magnitude_threshold,
            mc_status=mc_status,
            magnitude_type_group=magnitude_type_group,
            reconciliation_policy=reconciliation_policy,
            configuration=cfg,
            event_count=n,
            cluster_count=0,
            noise_count=n,
            noise_ratio=1.0 if n > 0 else 0.0,
            clusters=(),
            memberships=tuple(
                ClusterMembership(
                    event_id=e.event_id,
                    cluster_label=-1,
                    is_noise=True,
                    point_role="NOISE",
                    membership_strength=0.0,
                )
                for e in ordered
            )
            if include_memberships
            else (),
            input_checksum=in_chk,
            output_checksum=hashlib.sha256(f"{run_id}:empty".encode()).hexdigest(),
            runtime_seconds=round(time.monotonic() - t0, 4),
            peak_ram_mib=round(peak_b / (1024 * 1024), 2),
            scientific_status="INSUFFICIENT_SAMPLE",
            created_at=ts,
        )

    lats = np.asarray([float(e.latitude) for e in ordered], dtype=np.float64)
    lons = np.asarray([float(e.longitude) for e in ordered], dtype=np.float64)
    grid = _GeodesicSpatialGrid(lats, lons, cell_km=spatial_eps_km)

    labels_arr = np.full(n, -2, dtype=np.int32)  # -2 unvisited, -1 noise, >=0 cluster
    in_queue_arr = np.zeros(n, dtype=np.bool_)
    roles: list[Literal["CORE", "BORDER", "NOISE"]] = ["NOISE"] * n
    cluster_id = 0

    for i in range(n):
        if labels_arr[i] != -2:
            continue
        nbrs = grid.range_query(i, spatial_eps_km)
        if len(nbrs) < min_samples:
            labels_arr[i] = -1
            roles[i] = "NOISE"
            continue
        labels_arr[i] = cluster_id
        in_queue_arr[i] = True
        roles[i] = "CORE"
        seed_pts = nbrs[(labels_arr[nbrs] < 0) & (~in_queue_arr[nbrs])]
        in_queue_arr[seed_pts] = True
        queue: deque[int] = deque(seed_pts.tolist())
        while queue:
            j = queue.popleft()
            if labels_arr[j] == -1:
                labels_arr[j] = cluster_id
                roles[j] = "BORDER"
                continue
            if labels_arr[j] != -2:
                continue
            labels_arr[j] = cluster_id
            j_nbrs = grid.range_query(j, spatial_eps_km)
            if len(j_nbrs) >= min_samples:
                roles[j] = "CORE"
                new_pts = j_nbrs[(labels_arr[j_nbrs] < 0) & (~in_queue_arr[j_nbrs])]
                if len(new_pts) > 0:
                    in_queue_arr[new_pts] = True
                    queue.extend(new_pts.tolist())
            else:
                roles[j] = "BORDER"
        cluster_id += 1
    labels = labels_arr.tolist()

    strengths = [1.0 if r == "CORE" else (0.5 if r == "BORDER" else 0.0) for r in roles]
    clusters = _build_cluster_summaries(ordered, labels, roles, strengths, None, run_id)
    noise_cnt = sum(1 for lbl in labels if lbl == -1)
    memberships = (
        tuple(
            ClusterMembership(
                event_id=ordered[i].event_id,
                cluster_label=labels[i],
                is_noise=(labels[i] == -1),
                point_role=roles[i],
                membership_strength=strengths[i],
            )
            for i in range(n)
        )
        if include_memberships
        else ()
    )
    out_chk = hashlib.sha256(
        json.dumps({"run_id": str(run_id), "labels": labels}).encode("utf-8")
    ).hexdigest()
    _, peak_b = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return EarthquakeClusteringRun(
        run_id=run_id,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        start_time=ordered[0].origin_time,
        end_time=ordered[-1].origin_time,
        provider_cohort=provider_cohort,
        magnitude_threshold=magnitude_threshold,
        mc_status=mc_status,
        magnitude_type_group=magnitude_type_group,
        reconciliation_policy=reconciliation_policy,
        configuration=cfg,
        event_count=n,
        cluster_count=len(clusters),
        noise_count=noise_cnt,
        noise_ratio=round(noise_cnt / n, 4),
        clusters=clusters,
        memberships=memberships,
        input_checksum=in_chk,
        output_checksum=out_chk,
        runtime_seconds=round(time.monotonic() - t0, 4),
        peak_ram_mib=round(peak_b / (1024 * 1024), 2),
        scientific_status="VALID",
        created_at=ts,
    )


# ---------------------------------------------------------------------------
# 2. Geodesic ST-DBSCAN (Section 22 — Separate Spatial & Temporal Thresholds)
# ---------------------------------------------------------------------------


def run_st_dbscan(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    spatial_eps_km: float = 15.0,
    temporal_eps_hours: float = 72.0,
    min_samples: int = 10,
    provider_cohort: str = "CANONICAL",
    magnitude_threshold: float = 2.0,
    mc_status: str = "DISCLOSED",
    magnitude_type_group: str = "ALL",
    reconciliation_policy: str = "CANONICAL_ONLY",
    include_memberships: bool = True,
    created_at: datetime | None = None,
) -> EarthquakeClusteringRun:
    """Deterministic ST-DBSCAN with strictly separate spatial (km) and temporal (hours) epsilons.

    Uses time-sorted binary-search windowing + vectorized Haversine check (O(N * k_t), no dense N x N).
    Never applies an arbitrary space-time conversion factor.
    """
    tracemalloc.start()
    t0 = time.monotonic()
    ordered = _sort_and_dedup_events(events)
    n = len(ordered)
    ts = created_at or datetime.now(UTC)
    in_chk = _events_checksum(ordered)

    cfg = ClusteringConfiguration(
        algorithm="ST_DBSCAN",
        algorithm_version=EQ5_ST_DBSCAN_VERSION,
        spatial_eps_km=spatial_eps_km,
        temporal_eps_hours=temporal_eps_hours,
        min_samples=min_samples,
        neighbourhood_method="TIME_SORTED_WINDOW_PLUS_HAVERSINE",
    )
    run_id = uuid5(
        _EQ5_NAMESPACE,
        f"stdbscan:{snapshot_label}:{aoi_code}:{spatial_eps_km}:{temporal_eps_hours}:{min_samples}:{in_chk}",
    )

    if n < min_samples:
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        t_start = ordered[0].origin_time if ordered else ts
        t_end = ordered[-1].origin_time if ordered else ts
        return EarthquakeClusteringRun(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi_code=aoi_code,
            start_time=t_start,
            end_time=t_end,
            provider_cohort=provider_cohort,
            magnitude_threshold=magnitude_threshold,
            mc_status=mc_status,
            magnitude_type_group=magnitude_type_group,
            reconciliation_policy=reconciliation_policy,
            configuration=cfg,
            event_count=n,
            cluster_count=0,
            noise_count=n,
            noise_ratio=1.0 if n > 0 else 0.0,
            clusters=(),
            memberships=tuple(
                ClusterMembership(
                    event_id=e.event_id,
                    cluster_label=-1,
                    is_noise=True,
                    point_role="NOISE",
                    membership_strength=0.0,
                )
                for e in ordered
            )
            if include_memberships
            else (),
            input_checksum=in_chk,
            output_checksum=hashlib.sha256(f"{run_id}:empty".encode()).hexdigest(),
            runtime_seconds=round(time.monotonic() - t0, 4),
            peak_ram_mib=round(peak_b / (1024 * 1024), 2),
            scientific_status="INSUFFICIENT_SAMPLE",
            created_at=ts,
        )

    lats_rad = np.asarray(
        [float(e.latitude) * DEG_TO_RAD for e in ordered], dtype=np.float64
    )
    lons_rad = np.asarray(
        [float(e.longitude) * DEG_TO_RAD for e in ordered], dtype=np.float64
    )
    times_sec = np.asarray(
        [e.origin_time.timestamp() for e in ordered], dtype=np.float64
    )
    dt_max = temporal_eps_hours * 3600.0

    def st_neighbors(idx: int) -> np.ndarray:
        t_i = times_sec[idx]
        lo = int(np.searchsorted(times_sec, t_i - dt_max, side="left"))
        hi = int(np.searchsorted(times_sec, t_i + dt_max, side="right"))
        cand = np.arange(lo, hi, dtype=np.int32)
        dists = haversine_km_vectorized(
            float(lats_rad[idx]),
            float(lons_rad[idx]),
            lats_rad[cand],
            lons_rad[cand],
        )
        return cand[dists <= spatial_eps_km]

    labels_arr = np.full(n, -2, dtype=np.int32)
    in_queue_arr = np.zeros(n, dtype=np.bool_)
    roles: list[Literal["CORE", "BORDER", "NOISE"]] = ["NOISE"] * n
    cluster_id = 0

    for i in range(n):
        if labels_arr[i] != -2:
            continue
        nbrs = st_neighbors(i)
        if len(nbrs) < min_samples:
            labels_arr[i] = -1
            roles[i] = "NOISE"
            continue
        labels_arr[i] = cluster_id
        in_queue_arr[i] = True
        roles[i] = "CORE"
        seed_pts = nbrs[(labels_arr[nbrs] < 0) & (~in_queue_arr[nbrs])]
        in_queue_arr[seed_pts] = True
        queue: deque[int] = deque(seed_pts.tolist())
        while queue:
            j = queue.popleft()
            if labels_arr[j] == -1:
                labels_arr[j] = cluster_id
                roles[j] = "BORDER"
                continue
            if labels_arr[j] != -2:
                continue
            labels_arr[j] = cluster_id
            j_nbrs = st_neighbors(j)
            if len(j_nbrs) >= min_samples:
                roles[j] = "CORE"
                new_pts = j_nbrs[(labels_arr[j_nbrs] < 0) & (~in_queue_arr[j_nbrs])]
                if len(new_pts) > 0:
                    in_queue_arr[new_pts] = True
                    queue.extend(new_pts.tolist())
            else:
                roles[j] = "BORDER"
        cluster_id += 1
    labels = labels_arr.tolist()

    strengths = [1.0 if r == "CORE" else (0.5 if r == "BORDER" else 0.0) for r in roles]
    clusters = _build_cluster_summaries(ordered, labels, roles, strengths, None, run_id)
    noise_cnt = sum(1 for lbl in labels if lbl == -1)
    memberships = (
        tuple(
            ClusterMembership(
                event_id=ordered[i].event_id,
                cluster_label=labels[i],
                is_noise=(labels[i] == -1),
                point_role=roles[i],
                membership_strength=strengths[i],
            )
            for i in range(n)
        )
        if include_memberships
        else ()
    )
    out_chk = hashlib.sha256(
        json.dumps({"run_id": str(run_id), "labels": labels}).encode("utf-8")
    ).hexdigest()
    _, peak_b = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return EarthquakeClusteringRun(
        run_id=run_id,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        start_time=ordered[0].origin_time,
        end_time=ordered[-1].origin_time,
        provider_cohort=provider_cohort,
        magnitude_threshold=magnitude_threshold,
        mc_status=mc_status,
        magnitude_type_group=magnitude_type_group,
        reconciliation_policy=reconciliation_policy,
        configuration=cfg,
        event_count=n,
        cluster_count=len(clusters),
        noise_count=noise_cnt,
        noise_ratio=round(noise_cnt / n, 4),
        clusters=clusters,
        memberships=memberships,
        input_checksum=in_chk,
        output_checksum=out_chk,
        runtime_seconds=round(time.monotonic() - t0, 4),
        peak_ram_mib=round(peak_b / (1024 * 1024), 2),
        scientific_status="VALID",
        created_at=ts,
    )


# ---------------------------------------------------------------------------
# 3. Geodesic HDBSCAN (Section 21 — Pure NumPy Mutual Reachability + MST + EOM)
# ---------------------------------------------------------------------------


def run_hdbscan(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    min_cluster_size: int = 15,
    min_samples: int = 10,
    provider_cohort: str = "CANONICAL",
    magnitude_threshold: float = 2.0,
    mc_status: str = "DISCLOSED",
    magnitude_type_group: str = "ALL",
    reconciliation_policy: str = "CANONICAL_ONLY",
    include_memberships: bool = True,
    force_approximate: bool = False,
    created_at: datetime | None = None,
) -> EarthquakeClusteringRun:
    """Deterministic geodesic HDBSCAN (Campello et al., 2013):
    1. Core distances via geodesic k-NN on spatial grid index (zero N x N dense matrix).
    2. Sparse mutual reachability graph + Kruskal MST (exact on connected k-NN graph).
    3. Single-linkage hierarchy -> condensed cluster tree (min_cluster_size).
    4. Excess of Mass (EOM) cluster selection -> cluster persistence & membership strength.
    """
    tracemalloc.start()
    t0 = time.monotonic()
    ordered = _sort_and_dedup_events(events)
    n = len(ordered)
    ts = created_at or datetime.now(UTC)
    in_chk = _events_checksum(ordered)

    eff_min_samples = max(2, min(min_samples, min_cluster_size))
    use_exact_prim = (n <= 2500) and (not force_approximate)
    cfg = ClusteringConfiguration(
        algorithm="HDBSCAN",
        algorithm_version=EQ5_HDBSCAN_VERSION,
        min_samples=eff_min_samples,
        min_cluster_size=min_cluster_size,
        neighbourhood_method=(
            "EXACT_PRIM_MUTUAL_REACHABILITY_MST"
            if use_exact_prim
            else "SPARSE_KNN_MUTUAL_REACHABILITY_MST"
        ),
        approximation_status=(
            "EXACT_PRIM_MST" if use_exact_prim else "APPROXIMATE_SPARSE_KNN_MST"
        ),
    )
    mode_tag = "exact" if use_exact_prim else "approx"
    run_id = uuid5(
        _EQ5_NAMESPACE,
        f"hdbscan:{snapshot_label}:{aoi_code}:{min_cluster_size}:{eff_min_samples}:{in_chk}"
        + ("" if not force_approximate else f":{mode_tag}"),
    )

    if n < max(min_cluster_size, eff_min_samples):
        _, peak_b = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        t_start = ordered[0].origin_time if ordered else ts
        t_end = ordered[-1].origin_time if ordered else ts
        return EarthquakeClusteringRun(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi_code=aoi_code,
            start_time=t_start,
            end_time=t_end,
            provider_cohort=provider_cohort,
            magnitude_threshold=magnitude_threshold,
            mc_status=mc_status,
            magnitude_type_group=magnitude_type_group,
            reconciliation_policy=reconciliation_policy,
            configuration=cfg,
            event_count=n,
            cluster_count=0,
            noise_count=n,
            noise_ratio=1.0 if n > 0 else 0.0,
            clusters=(),
            memberships=tuple(
                ClusterMembership(
                    event_id=e.event_id,
                    cluster_label=-1,
                    is_noise=True,
                    point_role="NOISE",
                    membership_strength=0.0,
                )
                for e in ordered
            )
            if include_memberships
            else (),
            input_checksum=in_chk,
            output_checksum=hashlib.sha256(f"{run_id}:empty".encode()).hexdigest(),
            runtime_seconds=round(time.monotonic() - t0, 4),
            peak_ram_mib=round(peak_b / (1024 * 1024), 2),
            scientific_status="INSUFFICIENT_SAMPLE",
            created_at=ts,
        )

    lats = np.asarray([float(e.latitude) for e in ordered], dtype=np.float64)
    lons = np.asarray([float(e.longitude) for e in ordered], dtype=np.float64)
    lats_rad = lats * DEG_TO_RAD
    lons_rad = lons * DEG_TO_RAD
    core_dist = np.zeros(n, dtype=np.float64)
    mst_edges: list[tuple[float, int, int]] = []

    if use_exact_prim:
        # O(N)-memory exact Campello et al. (2013) Prim's MST on mutual reachability (zero N x N matrix!)
        for i in range(n):
            d_row = haversine_km_vectorized(
                float(lats_rad[i]), float(lons_rad[i]), lats_rad, lons_rad
            )
            core_dist[i] = float(
                np.partition(d_row, eff_min_samples - 1)[eff_min_samples - 1]
            )
        in_tree = np.zeros(n, dtype=np.bool_)
        in_tree[0] = True
        d0 = haversine_km_vectorized(
            float(lats_rad[0]), float(lons_rad[0]), lats_rad, lons_rad
        )
        min_w = np.maximum(np.maximum(core_dist[0], core_dist), d0)
        min_w[0] = math.inf
        min_u = np.zeros(n, dtype=np.int32)
        for _ in range(n - 1):
            masked = np.where(in_tree, math.inf, min_w)
            v = int(np.argmin(masked))
            mst_edges.append((float(min_w[v]), int(min_u[v]), v))
            in_tree[v] = True
            dv = haversine_km_vectorized(
                float(lats_rad[v]), float(lons_rad[v]), lats_rad, lons_rad
            )
            mr_v = np.maximum(np.maximum(core_dist[v], core_dist), dv)
            upd = (~in_tree) & (mr_v < min_w)
            min_w = np.where(upd, mr_v, min_w)
            min_u = np.where(upd, v, min_u)
        mst_edges.sort(key=lambda x: (x[0], x[1], x[2]))
    else:
        # Adaptive cell size based on AOI span and sample density for large N > 2500
        lat_span_km = max(10.0, float(np.max(lats) - np.min(lats)) * KM_PER_DEG_LAT)
        cell_km = max(
            2.0,
            min(25.0, lat_span_km / max(4.0, math.sqrt(n / max(1, eff_min_samples)))),
        )
        grid = _GeodesicSpatialGrid(lats, lons, cell_km=cell_km)

        k_graph = min(n, max(eff_min_samples + 4, 15))
        knn_indices: list[np.ndarray] = []
        knn_dists: list[np.ndarray] = []

        for i in range(n):
            idx_arr, d_arr = grid.knn_query(i, k_graph)
            knn_indices.append(idx_arr)
            knn_dists.append(d_arr)
            core_pos = min(eff_min_samples - 1, len(d_arr) - 1)
            core_dist[i] = float(d_arr[core_pos])

        edges: list[tuple[float, int, int]] = []
        for i in range(n):
            c_i = float(core_dist[i])
            idx_arr = knn_indices[i]
            d_arr = knn_dists[i]
            for pos in range(len(idx_arr)):
                j = int(idx_arr[pos])
                if j <= i:
                    continue
                w = max(c_i, float(core_dist[j]), float(d_arr[pos]))
                edges.append((w, i, j))
        edges.sort(key=lambda x: (x[0], x[1], x[2]))

        parent = list(range(n))
        size_uf = [1] * n

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for w, u, v in edges:
            ru, rv = find(u), find(v)
            if ru != rv:
                if size_uf[ru] < size_uf[rv]:
                    ru, rv = rv, ru
                parent[rv] = ru
                size_uf[ru] += size_uf[rv]
                mst_edges.append((w, u, v))
                if len(mst_edges) == n - 1:
                    break

        comp_reps: dict[int, list[int]] = defaultdict(list)
        for i in range(n):
            comp_reps[find(i)].append(i)
        if len(comp_reps) > 1:
            reps = [members[0] for members in comp_reps.values()]
            m_reps = len(reps)
            rep_lats = lats_rad[reps]
            rep_lons = lons_rad[reps]
            rep_cores = core_dist[reps]
            in_t = [False] * m_reps
            in_t[0] = True
            min_rw = np.maximum(
                np.maximum(rep_cores[0], rep_cores),
                haversine_km_vectorized(
                    float(rep_lats[0]), float(rep_lons[0]), rep_lats, rep_lons
                ),
            )
            min_from = [0] * m_reps
            for _ in range(m_reps - 1):
                best_j = -1
                best_val = math.inf
                for j in range(m_reps):
                    if not in_t[j] and float(min_rw[j]) < best_val:
                        best_val = float(min_rw[j])
                        best_j = j
                if best_j < 0:
                    break
                in_t[best_j] = True
                u = reps[min_from[best_j]]
                v = reps[best_j]
                ru, rv = find(u), find(v)
                if ru != rv:
                    parent[rv] = ru
                    mst_edges.append((best_val, u, v))
                d_new = np.maximum(
                    np.maximum(rep_cores[best_j], rep_cores),
                    haversine_km_vectorized(
                        float(rep_lats[best_j]),
                        float(rep_lons[best_j]),
                        rep_lats,
                        rep_lons,
                    ),
                )
                for j in range(m_reps):
                    if not in_t[j] and float(d_new[j]) < float(min_rw[j]):
                        min_rw[j] = d_new[j]
                        min_from[j] = best_j
            mst_edges.sort(key=lambda x: (x[0], x[1], x[2]))

    # Build single-linkage dendrogram from MST edges (n leaves: 0..n-1, internal nodes: n..2n-2)
    sl_parent = list(range(2 * n))
    sl_size = [1] * n + [0] * n
    children: dict[int, tuple[int, int, float]] = {}

    def sl_find(x: int) -> int:
        while sl_parent[x] != x:
            sl_parent[x] = sl_parent[sl_parent[x]]
            x = sl_parent[x]
        return x

    next_node = n
    for w, u, v in mst_edges:
        ru, rv = sl_find(u), sl_find(v)
        if ru == rv:
            continue
        sl_parent[ru] = next_node
        sl_parent[rv] = next_node
        sl_size[next_node] = sl_size[ru] + sl_size[rv]
        children[next_node] = (ru, rv, w)
        next_node += 1

    root = next_node - 1

    # Condense tree top-down using min_cluster_size
    # Each condensed cluster c has: birth_lambda, children_clusters, point_lambdas: list[(pt, lam)]
    def get_leaves(node: int) -> list[int]:
        out: list[int] = []
        stack = [node]
        while stack:
            cur = stack.pop()
            if cur < n:
                out.append(cur)
            else:
                left, right, _ = children[cur]
                stack.append(left)
                stack.append(right)
        return out

    cond_birth: dict[int, float] = {0: 0.0}
    cond_children: dict[int, list[int]] = defaultdict(list)
    cond_points: dict[int, list[tuple[int, float]]] = defaultdict(list)
    next_cid = 1

    # BFS/stack over dendrogram (dendro_node, current_condensed_cluster_id)
    work: deque[tuple[int, int]] = deque([(root, 0)])
    while work:
        dnode, cid = work.popleft()
        if dnode < n:
            cond_points[cid].append((dnode, cond_birth[cid]))
            continue
        left, right, w = children[dnode]
        lam = 1.0 / max(w, 1e-6)
        l_sz, r_sz = sl_size[left], sl_size[right]
        if l_sz >= min_cluster_size and r_sz >= min_cluster_size:
            # True cluster split!
            c_left = next_cid
            c_right = next_cid + 1
            next_cid += 2
            cond_birth[c_left] = lam
            cond_birth[c_right] = lam
            cond_children[cid].extend([c_left, c_right])
            work.append((left, c_left))
            work.append((right, c_right))
        elif l_sz >= min_cluster_size:
            for pt in get_leaves(right):
                cond_points[cid].append((pt, lam))
            work.append((left, cid))
        elif r_sz >= min_cluster_size:
            for pt in get_leaves(left):
                cond_points[cid].append((pt, lam))
            work.append((right, cid))
        else:
            for pt in get_leaves(left):
                cond_points[cid].append((pt, lam))
            for pt in get_leaves(right):
                cond_points[cid].append((pt, lam))

    # Compute subtree point counts and stability (Excess of Mass) bottom-up in O(next_cid)
    subtree_pts: dict[int, int] = {}
    stability: dict[int, float] = {}
    for cid in range(next_cid - 1, -1, -1):
        b_lam = cond_birth[cid]
        cnt = len(cond_points[cid])
        st = sum(max(0.0, pt_lam - b_lam) for _, pt_lam in cond_points[cid])
        for ch in cond_children[cid]:
            ch_cnt = subtree_pts[ch]
            cnt += ch_cnt
            st += max(0.0, cond_birth[ch] - b_lam) * ch_cnt
        subtree_pts[cid] = cnt
        stability[cid] = st

    # Select optimal flat clusters via EOM (never select root cluster 0 if it has children)
    selected: dict[int, bool] = {}
    eff_stability: dict[int, float] = {}
    for cid in range(next_cid - 1, -1, -1):
        chs = cond_children[cid]
        if not chs:
            selected[cid] = True
            eff_stability[cid] = stability[cid]
        else:
            ch_sum = sum(eff_stability[c] for c in chs)
            if cid != 0 and stability[cid] > ch_sum:
                selected[cid] = True
                eff_stability[cid] = stability[cid]
                # Deselect descendants
                desel_q = deque(chs)
                while desel_q:
                    dc = desel_q.popleft()
                    selected[dc] = False
                    desel_q.extend(cond_children[dc])
            else:
                selected[cid] = False
                eff_stability[cid] = ch_sum

    # If root had NO splits at all (single dense cluster vs uniform noise), check persistence
    chosen_cids = sorted(c for c, is_sel in selected.items() if is_sel and c != 0)
    labels = [-1] * n
    roles: list[Literal["CORE", "BORDER", "NOISE"]] = ["NOISE"] * n
    strengths = [0.0] * n
    persistences: dict[int, float] = {}

    for new_lbl, cid in enumerate(chosen_cids):
        persistences[new_lbl] = stability[cid]
        # Gather all points belonging to cid subtree
        pts_lams: list[tuple[int, float]] = []
        sub_q = deque([cid])
        while sub_q:
            cur = sub_q.popleft()
            pts_lams.extend(cond_points[cur])
            sub_q.extend(cond_children[cur])
        max_lam = max((pl for _, pl in pts_lams), default=1.0)
        b_lam = cond_birth[cid]
        denom_lam = max(max_lam - b_lam, 1e-9)
        for pt, pl in pts_lams:
            labels[pt] = new_lbl
            s_val = (
                min(1.0, max(0.05, (pl - b_lam) / denom_lam))
                if max_lam > b_lam
                else 1.0
            )
            strengths[pt] = round(s_val, 4)
            roles[pt] = "CORE" if s_val >= 0.5 else "BORDER"

    clusters = _build_cluster_summaries(
        ordered, labels, roles, strengths, persistences, run_id
    )
    noise_cnt = sum(1 for lbl in labels if lbl == -1)
    memberships = (
        tuple(
            ClusterMembership(
                event_id=ordered[i].event_id,
                cluster_label=labels[i],
                is_noise=(labels[i] == -1),
                point_role=roles[i],
                membership_strength=strengths[i],
                core_distance_km=round(float(core_dist[i]), 3),
            )
            for i in range(n)
        )
        if include_memberships
        else ()
    )
    out_chk = hashlib.sha256(
        json.dumps({"run_id": str(run_id), "labels": labels}).encode("utf-8")
    ).hexdigest()
    _, peak_b = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return EarthquakeClusteringRun(
        run_id=run_id,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        start_time=ordered[0].origin_time,
        end_time=ordered[-1].origin_time,
        provider_cohort=provider_cohort,
        magnitude_threshold=magnitude_threshold,
        mc_status=mc_status,
        magnitude_type_group=magnitude_type_group,
        reconciliation_policy=reconciliation_policy,
        configuration=cfg,
        event_count=n,
        cluster_count=len(clusters),
        noise_count=noise_cnt,
        noise_ratio=round(noise_cnt / n, 4),
        clusters=clusters,
        memberships=memberships,
        input_checksum=in_chk,
        output_checksum=out_chk,
        runtime_seconds=round(time.monotonic() - t0, 4),
        peak_ram_mib=round(peak_b / (1024 * 1024), 2),
        scientific_status="VALID",
        created_at=ts,
    )


def _count_subtree_points(
    cid: int,
    cond_children: dict[int, list[int]],
    cond_points: dict[int, list[tuple[int, float]]],
) -> int:
    tot = 0
    q = deque([cid])
    while q:
        cur = q.popleft()
        tot += len(cond_points[cur])
        q.extend(cond_children[cur])
    return tot


# ---------------------------------------------------------------------------
# 4. Partition Similarity (ARI / AMI) & Cluster Stability (Sections 29 & 30)
# ---------------------------------------------------------------------------


def adjusted_rand_index(labels_a: list[int], labels_b: list[int]) -> float:
    """Exact Hubert & Arabie (1985) Adjusted Rand Index (label-permutation invariant)."""
    n = len(labels_a)
    if n != len(labels_b) or n < 2:
        return 0.0
    contingency: Counter[tuple[int, int]] = Counter(
        zip(labels_a, labels_b, strict=True)
    )
    a_counts: Counter[int] = Counter(labels_a)
    b_counts: Counter[int] = Counter(labels_b)

    def _comb2(k: int) -> float:
        return k * (k - 1) / 2.0

    sum_comb_c = sum(_comb2(v) for v in contingency.values())
    sum_comb_a = sum(_comb2(v) for v in a_counts.values())
    sum_comb_b = sum(_comb2(v) for v in b_counts.values())
    comb_n = _comb2(n)
    expected = (sum_comb_a * sum_comb_b) / comb_n if comb_n > 0 else 0.0
    max_idx = 0.5 * (sum_comb_a + sum_comb_b)
    denom = max_idx - expected
    if abs(denom) <= 1e-12:
        return 1.0 if sum_comb_c == expected else 0.0
    return round((sum_comb_c - expected) / denom, 4)


def adjusted_mutual_information(labels_a: list[int], labels_b: list[int]) -> float:
    """Normalized/Adjusted Mutual Information (Vinh et al., 2010 approximation via NMI)."""
    n = len(labels_a)
    if n != len(labels_b) or n < 2:
        return 0.0
    a_counts = Counter(labels_a)
    b_counts = Counter(labels_b)
    joint = Counter(zip(labels_a, labels_b, strict=True))
    h_a = -sum((c / n) * math.log(c / n) for c in a_counts.values() if c > 0)
    h_b = -sum((c / n) * math.log(c / n) for c in b_counts.values() if c > 0)
    if h_a <= 1e-12 and h_b <= 1e-12:
        return 1.0
    mi = 0.0
    for (ka, kb), c in joint.items():
        p_ab = c / n
        mi += p_ab * math.log(p_ab / ((a_counts[ka] / n) * (b_counts[kb] / n)))
    denom = 0.5 * (h_a + h_b)
    return round(max(0.0, min(1.0, mi / denom)) if denom > 1e-12 else 0.0, 4)


def evaluate_cluster_stability(
    base_run: EarthquakeClusteringRun,
    perturbed_run: EarthquakeClusteringRun,
    *,
    perturbation_type: Literal[
        "PARAMETER_PERTURBATION", "TIME_WINDOW_PERTURBATION", "SUBSAMPLE_SENSITIVITY"
    ],
    perturbation_detail: str,
    random_seed: int = 20261128,
) -> ClusterStabilityResult:
    """Compare two clustering partitions on their shared events using label-invariant ARI & AMI."""
    base_map = {m.event_id: m.cluster_label for m in base_run.memberships}
    pert_map = {m.event_id: m.cluster_label for m in perturbed_run.memberships}
    shared_ids = sorted(set(base_map) & set(pert_map))
    la = [base_map[eid] for eid in shared_ids]
    lb = [pert_map[eid] for eid in shared_ids]
    ari = adjusted_rand_index(la, lb)
    ami = adjusted_mutual_information(la, lb)
    status: Literal["STABLE", "MODERATE", "UNSTABLE", "RESEARCH_ONLY"]
    if len(shared_ids) < 20:
        status = "RESEARCH_ONLY"
    elif ari >= 0.75:
        status = "STABLE"
    elif ari >= 0.45:
        status = "MODERATE"
    else:
        status = "UNSTABLE"

    sid = uuid5(
        _EQ5_NAMESPACE,
        f"stab:{base_run.run_id}:{perturbed_run.run_id}:{perturbation_type}:{perturbation_detail}",
    )
    return ClusterStabilityResult(
        stability_id=sid,
        base_run_id=base_run.run_id,
        algorithm=base_run.configuration.algorithm,
        perturbation_type=perturbation_type,
        perturbation_detail=perturbation_detail,
        shared_event_count=len(shared_ids),
        adjusted_rand_index=ari,
        adjusted_mutual_info=ami,
        base_cluster_count=base_run.cluster_count,
        perturbed_cluster_count=perturbed_run.cluster_count,
        stability_status=status,
        random_seed=random_seed,
    )


# ---------------------------------------------------------------------------
# 5. Geodesic Equal-Area-Corrected KDE (Section 24)
# ---------------------------------------------------------------------------


def compute_geodesic_kde(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    magnitude_cohort: str,
    magnitude_threshold: float,
    observation_years: float,
    bandwidth_km: float = 15.0,
    spatial_resolution_deg: float = 0.25,
    kernel_type: Literal[
        "GAUSSIAN_GEODESIC", "EPANECHNIKOV_GEODESIC"
    ] = "GAUSSIAN_GEODESIC",
) -> SeismicityDensityRun:
    """Compute equal-area-corrected geodesic KDE (events / km^2 / yr) with AOI edge correction.

    NEVER labels event density as event probability or future earthquake risk.
    """
    t0 = time.monotonic()
    ordered = _sort_and_dedup_events(events)
    in_chk = _events_checksum(ordered)
    bbox = AOI_BY_KEY[aoi_code].bounds_wgs84

    n_lon = max(
        1, int(math.ceil((bbox.east - bbox.west) / spatial_resolution_deg - 1e-9))
    )
    n_lat = max(
        1, int(math.ceil((bbox.north - bbox.south) / spatial_resolution_deg - 1e-9))
    )

    ev_lats_rad = np.asarray(
        [float(e.latitude) * DEG_TO_RAD for e in ordered], dtype=np.float64
    )
    ev_lons_rad = np.asarray(
        [float(e.longitude) * DEG_TO_RAD for e in ordered], dtype=np.float64
    )
    h = float(bandwidth_km)
    obs_yr = max(observation_years, 1e-6)

    # Precompute grid centers & true spherical surface areas (km^2) per cell
    centers: list[tuple[int, int, float, float, float, bool]] = []
    for ix in range(n_lon):
        w = bbox.west + ix * spatial_resolution_deg
        e = min(bbox.east, w + spatial_resolution_deg)
        c_lon = 0.5 * (w + e)
        for iy in range(n_lat):
            s = bbox.south + iy * spatial_resolution_deg
            n_b = min(bbox.north, s + spatial_resolution_deg)
            c_lat = 0.5 * (s + n_b)
            # Exact spherical trapezoid area: R^2 * dlon_rad * (sin(lat_n) - sin(lat_s))
            area_km2 = (
                (EARTH_MEAN_RADIUS_KM**2)
                * ((e - w) * DEG_TO_RAD)
                * abs(math.sin(n_b * DEG_TO_RAD) - math.sin(s * DEG_TO_RAD))
            )
            is_edge = ix == 0 or iy == 0 or ix == n_lon - 1 or iy == n_lat - 1
            centers.append((ix, iy, c_lat, c_lon, max(area_km2, 1e-6), is_edge))

    # AOI edge correction factor via numerical integration of kernel mass inside AOI
    c_lats_rad = np.asarray([c[2] * DEG_TO_RAD for c in centers], dtype=np.float64)
    c_lons_rad = np.asarray([c[3] * DEG_TO_RAD for c in centers], dtype=np.float64)
    c_areas = np.asarray([c[4] for c in centers], dtype=np.float64)

    cells: list[DensityGridCell] = []
    densities: list[float] = []
    for idx, (ix, iy, c_lat, c_lon, area_km2, is_edge) in enumerate(centers):
        # Kernel mass inside AOI for edge correction
        d_grid = haversine_km_vectorized(
            float(c_lats_rad[idx]), float(c_lons_rad[idx]), c_lats_rad, c_lons_rad
        )
        if kernel_type == "GAUSSIAN_GEODESIC":
            k_grid = np.exp(-0.5 * (d_grid / h) ** 2) / (2.0 * math.pi * h * h)
        else:
            u_g = d_grid / h
            k_grid = np.where(
                u_g < 1.0, (2.0 / (math.pi * h * h)) * (1.0 - u_g * u_g), 0.0
            )
        aoi_mass = float(np.sum(k_grid * c_areas))
        edge_factor = min(2.5, max(1.0, 1.0 / max(aoi_mass, 0.25)))

        if len(ordered) > 0:
            d_ev = haversine_km_vectorized(
                float(c_lats_rad[idx]), float(c_lons_rad[idx]), ev_lats_rad, ev_lons_rad
            )
            if kernel_type == "GAUSSIAN_GEODESIC":
                k_ev = np.exp(-0.5 * (d_ev / h) ** 2) / (2.0 * math.pi * h * h)
            else:
                u_e = d_ev / h
                k_ev = np.where(
                    u_e < 1.0, (2.0 / (math.pi * h * h)) * (1.0 - u_e * u_e), 0.0
                )
            raw_sum = float(np.sum(k_ev))
        else:
            raw_sum = 0.0

        dens = (raw_sum * edge_factor) / obs_yr
        densities.append(dens)
        cells.append(
            DensityGridCell(
                cell_id=f"{aoi_code}_kde_{spatial_resolution_deg}_{ix}_{iy}",
                center_lat=round(c_lat, 4),
                center_lon=round(c_lon, 4),
                cell_area_km2=round(area_km2, 3),
                event_density_per_km2_yr=round(dens, 6),
                raw_kernel_sum=round(raw_sum, 6),
                edge_correction_factor=round(edge_factor, 4),
                is_aoi_edge=is_edge,
            )
        )

    run_id = uuid5(
        _EQ5_NAMESPACE,
        f"kde:{snapshot_label}:{aoi_code}:{kernel_type}:{bandwidth_km}:{spatial_resolution_deg}:{in_chk}",
    )
    out_chk = hashlib.sha256(
        json.dumps([c.event_density_per_km2_yr for c in cells]).encode("utf-8")
    ).hexdigest()
    return SeismicityDensityRun(
        run_id=run_id,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        magnitude_cohort=magnitude_cohort,
        magnitude_threshold=magnitude_threshold,
        observation_years=round(obs_yr, 6),
        event_count=len(ordered),
        kernel_type=kernel_type,
        bandwidth_km=bandwidth_km,
        spatial_resolution_deg=spatial_resolution_deg,
        max_density=round(max(densities) if densities else 0.0, 6),
        mean_density=round(sum(densities) / len(densities) if densities else 0.0, 6),
        cells=tuple(cells),
        input_checksum=in_chk,
        output_checksum=out_chk,
        runtime_seconds=round(time.monotonic() - t0, 4),
    )


# ---------------------------------------------------------------------------
# 6. Global Moran's I Spatial Autocorrelation (Section 25)
# ---------------------------------------------------------------------------


def compute_morans_i(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    observation_years: float,
    cell_deg: float = 0.5,
    weights_type: Literal[
        "QUEEN_CONTIGUITY", "DISTANCE_BAND_KM", "KNN"
    ] = "QUEEN_CONTIGUITY",
    weights_param: float = 75.0,
    permutations: int = 499,
    random_seed: int = 20261128,
) -> SpatialAutocorrelationResult:
    """Global Moran's I on equal-area-normalized seismicity rates (events / km^2 / yr) with permutation test."""
    ordered = _sort_and_dedup_events(events)
    in_chk = _events_checksum(ordered)
    bbox = AOI_BY_KEY[aoi_code].bounds_wgs84
    n_lon = max(1, int(math.ceil((bbox.east - bbox.west) / cell_deg - 1e-9)))
    n_lat = max(1, int(math.ceil((bbox.north - bbox.south) / cell_deg - 1e-9)))
    obs_yr = max(observation_years, 1e-6)

    grid_meta: list[tuple[int, int, float, float, float]] = []
    counts = np.zeros(n_lon * n_lat, dtype=np.float64)
    idx_map: dict[tuple[int, int], int] = {}

    for ix in range(n_lon):
        w = bbox.west + ix * cell_deg
        e = min(bbox.east, w + cell_deg)
        c_lon = 0.5 * (w + e)
        for iy in range(n_lat):
            s = bbox.south + iy * cell_deg
            n_b = min(bbox.north, s + cell_deg)
            c_lat = 0.5 * (s + n_b)
            area_km2 = (
                (EARTH_MEAN_RADIUS_KM**2)
                * ((e - w) * DEG_TO_RAD)
                * abs(math.sin(n_b * DEG_TO_RAD) - math.sin(s * DEG_TO_RAD))
            )
            flat_i = len(grid_meta)
            idx_map[(ix, iy)] = flat_i
            grid_meta.append((ix, iy, c_lat, c_lon, max(area_km2, 1e-6)))

    for ev in ordered:
        ix = min(n_lon - 1, max(0, int((float(ev.longitude) - bbox.west) / cell_deg)))
        iy = min(n_lat - 1, max(0, int((float(ev.latitude) - bbox.south) / cell_deg)))
        counts[idx_map[(ix, iy)]] += 1.0

    areas = np.asarray([m[4] for m in grid_meta], dtype=np.float64)
    rates = counts / (areas * obs_yr)
    m = len(rates)
    nonzero = int(np.sum(counts > 0))
    run_id = uuid5(
        _EQ5_NAMESPACE,
        f"moran:{snapshot_label}:{aoi_code}:{cell_deg}:{weights_type}:{weights_param}:{in_chk}",
    )

    if m < 9 or nonzero < 5:
        return SpatialAutocorrelationResult(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi_code=aoi_code,
            research_question="Is equal-area seismicity rate spatially autocorrelated across AOI grid cells?",
            spatial_support=f"WGS84 {cell_deg} deg grid (area-normalized events/km^2/yr)",
            weights_type=weights_type,
            weights_parameter=str(weights_param),
            cell_count=m,
            nonzero_cells=nonzero,
            permutation_count=0,
            random_seed=random_seed,
            scientific_status="INSUFFICIENT_SAMPLE",
            limitations="Fewer than 9 total cells or 5 non-zero cells; Moran's I not computed.",
            input_checksum=in_chk,
        )

    z = rates - float(np.mean(rates))
    denom = float(np.sum(z * z))
    if denom <= 1e-18:
        return SpatialAutocorrelationResult(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi_code=aoi_code,
            research_question="Is equal-area seismicity rate spatially autocorrelated across AOI grid cells?",
            spatial_support=f"WGS84 {cell_deg} deg grid (area-normalized events/km^2/yr)",
            weights_type=weights_type,
            weights_parameter=str(weights_param),
            cell_count=m,
            nonzero_cells=nonzero,
            permutation_count=0,
            random_seed=random_seed,
            scientific_status="DEGENERATE_VARIANCE",
            limitations="Zero variance across grid cell rates.",
            input_checksum=in_chk,
        )

    # Build row-standardized sparse spatial weights
    w_rows: list[tuple[list[int], list[float]]] = []
    for i, (ix, iy, c_lat, c_lon, _) in enumerate(grid_meta):
        nbr_i: list[int] = []
        if weights_type == "QUEEN_CONTIGUITY":
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    j = idx_map.get((ix + dx, iy + dy))
                    if j is not None:
                        nbr_i.append(j)
        elif weights_type == "DISTANCE_BAND_KM":
            for j, (_, _, lat_j, lon_j, _) in enumerate(grid_meta):
                if (
                    j != i
                    and haversine_km_scalar(c_lat, c_lon, lat_j, lon_j) <= weights_param
                ):
                    nbr_i.append(j)
        else:  # KNN
            k_nn = max(1, min(m - 1, int(weights_param)))
            dists = [
                (haversine_km_scalar(c_lat, c_lon, lat_j, lon_j), j)
                for j, (_, _, lat_j, lon_j, _) in enumerate(grid_meta)
                if j != i
            ]
            dists.sort()
            nbr_i = [j for _, j in dists[:k_nn]]
        if nbr_i:
            w_val = 1.0 / len(nbr_i)
            w_rows.append((nbr_i, [w_val] * len(nbr_i)))
        else:
            w_rows.append(([], []))

    s0 = sum(sum(ws) for _, ws in w_rows)
    if s0 <= 1e-12:
        return SpatialAutocorrelationResult(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi_code=aoi_code,
            research_question="Is equal-area seismicity rate spatially autocorrelated across AOI grid cells?",
            spatial_support=f"WGS84 {cell_deg} deg grid (area-normalized events/km^2/yr)",
            weights_type=weights_type,
            weights_parameter=str(weights_param),
            cell_count=m,
            nonzero_cells=nonzero,
            permutation_count=0,
            random_seed=random_seed,
            scientific_status="DEGENERATE_VARIANCE",
            limitations="Empty spatial weights graph.",
            input_checksum=in_chk,
        )

    def _calc_i(z_vec: np.ndarray) -> float:
        num = 0.0
        for i, (nbrs, ws) in enumerate(w_rows):
            if nbrs:
                zi = float(z_vec[i])
                for j, w_ij in zip(nbrs, ws, strict=True):
                    num += w_ij * zi * float(z_vec[j])
        return (m / s0) * (num / denom)

    obs_i = _calc_i(z)
    exp_i = -1.0 / (m - 1)
    rng = np.random.default_rng(random_seed)
    perm_vals = np.empty(permutations, dtype=np.float64)
    for p in range(permutations):
        z_perm = rng.permutation(z)
        perm_vals[p] = _calc_i(z_perm)
    p_std = float(np.std(perm_vals, ddof=1)) if permutations > 1 else 0.0
    z_score = (obs_i - float(np.mean(perm_vals))) / p_std if p_std > 1e-12 else 0.0
    extreme = int(np.sum(np.abs(perm_vals - exp_i) >= abs(obs_i - exp_i)))
    p_val = (extreme + 1.0) / (permutations + 1.0)

    return SpatialAutocorrelationResult(
        run_id=run_id,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        research_question="Is equal-area seismicity rate spatially autocorrelated across AOI grid cells?",
        spatial_support=f"WGS84 {cell_deg} deg grid (area-normalized events/km^2/yr)",
        weights_type=weights_type,
        weights_parameter=str(weights_param),
        cell_count=m,
        nonzero_cells=nonzero,
        morans_i=round(obs_i, 4),
        expected_i=round(exp_i, 4),
        z_score_permutation=round(z_score, 3),
        p_value_permutation=round(p_val, 5),
        permutation_count=permutations,
        random_seed=random_seed,
        scientific_status="VALID",
        limitations=(
            "Grid-based Moran's I reflects both tectonic clustering and aftershock sequences / network completeness "
            "gradients; AOI edge cells have fewer neighbors (row-standardized)."
        ),
        input_checksum=in_chk,
    )


# ---------------------------------------------------------------------------
# 7. Zaliapin-Ben-Zion Nearest-Neighbor Declustering Feasibility (Section 26)
# ---------------------------------------------------------------------------


def evaluate_nearest_neighbor_feasibility(
    events: list[AnalysisEvent],
    *,
    snapshot_label: str,
    aoi_code: str,
    magnitude_type_group: str,
    mc_threshold: float,
    mc_censoring_status: str,
    b_value: float,
    fractal_dimension_df: float = 1.6,
    eta_threshold_log10: float = -5.0,
    max_lookback_events: int = 400,
) -> NearestNeighborFeasibilityResult:
    """Assess Zaliapin & Ben-Zion (2013) nearest-neighbor declustering feasibility.

    eta_ij = dt_ij (years) * (r_ij (km) ^ df) * 10^(-b * m_i) for preceding event i < j.
    Never claims operational declustering when Mc is censored or scale-mixed; defers full ETAS to EQ-6.
    """
    filtered = _sort_and_dedup_events(
        [
            e
            for e in events
            if e.magnitude is not None and float(e.magnitude) >= mc_threshold - 1e-9
        ]
    )
    n = len(filtered)
    run_id = uuid5(
        _EQ5_NAMESPACE,
        f"nn:{snapshot_label}:{aoi_code}:{magnitude_type_group}:{mc_threshold}:{b_value}:{fractal_dimension_df}",
    )

    if n < 50:
        return NearestNeighborFeasibilityResult(
            run_id=run_id,
            snapshot_label=snapshot_label,
            aoi_code=aoi_code,
            magnitude_type_group=magnitude_type_group,
            mc_threshold=mc_threshold,
            mc_censoring_status=mc_censoring_status,
            b_value_used=b_value,
            fractal_dimension_df=fractal_dimension_df,
            event_count=n,
            pair_count=0,
            eta_threshold_log10=eta_threshold_log10,
            feasibility_status="INSUFFICIENT_SAMPLE",
            scientific_rationale="Fewer than 50 events above Mc; nearest-neighbor feasibility cannot be assessed.",
        )

    lats_rad = np.asarray(
        [float(e.latitude) * DEG_TO_RAD for e in filtered], dtype=np.float64
    )
    lons_rad = np.asarray(
        [float(e.longitude) * DEG_TO_RAD for e in filtered], dtype=np.float64
    )
    t_yr = np.asarray(
        [e.origin_time.timestamp() / (365.25 * 86400.0) for e in filtered],
        dtype=np.float64,
    )
    mags = np.asarray(
        [float(e.magnitude) for e in filtered if e.magnitude is not None],
        dtype=np.float64,
    )

    log10_etas: list[float] = []
    for j in range(1, n):
        start_i = max(0, j - max_lookback_events)
        dt = t_yr[j] - t_yr[start_i:j]
        valid = dt > 1e-9
        if not np.any(valid):
            continue
        dt_v = dt[valid]
        r_km = haversine_km_vectorized(
            float(lats_rad[j]),
            float(lons_rad[j]),
            lats_rad[start_i:j][valid],
            lons_rad[start_i:j][valid],
        )
        r_km = np.maximum(
            r_km, 0.1
        )  # floor at 100 m to prevent log(0) on identical epicenters
        m_v = mags[start_i:j][valid]
        log_eta = np.log10(dt_v) + fractal_dimension_df * np.log10(r_km) - b_value * m_v
        log10_etas.append(float(np.min(log_eta)))

    log10_etas.sort()
    k = len(log10_etas)
    clustered_frac = sum(1 for v in log10_etas if v < eta_threshold_log10) / max(1, k)
    is_limited = (
        mc_censoring_status in {"LEFT_CENSORED", "LOWER_BOUND_LIMITED"}
        or magnitude_type_group == "ALL"
    )
    status: Literal[
        "FEASIBLE_RESEARCH_ONLY",
        "LIMITED_BY_CENSORED_MC_OR_SCALE_MIX",
        "INSUFFICIENT_SAMPLE",
    ] = (
        "LIMITED_BY_CENSORED_MC_OR_SCALE_MIX"
        if is_limited
        else "FEASIBLE_RESEARCH_ONLY"
    )

    rationale = (
        f"Evaluated Zaliapin-Ben-Zion nearest-neighbor metric (df={fractal_dimension_df}, b={b_value}, "
        f"lookback={max_lookback_events}). Tentative clustered fraction (log10(eta) < {eta_threshold_log10}) = "
        f"{clustered_frac:.3f}. "
        + (
            "CAUTION: Cohort Mc is censored or scale-mixed; threshold calibration and operational declustering "
            "are NOT definitive and are deferred to EQ-6 ETAS."
            if is_limited
            else "Cohort is uncensored and scale-homogeneous; bimodal separation is feasible for EQ-6 ETAS preparation."
        )
    )

    return NearestNeighborFeasibilityResult(
        run_id=run_id,
        snapshot_label=snapshot_label,
        aoi_code=aoi_code,
        magnitude_type_group=magnitude_type_group,
        mc_threshold=mc_threshold,
        mc_censoring_status=mc_censoring_status,
        b_value_used=b_value,
        fractal_dimension_df=fractal_dimension_df,
        event_count=n,
        pair_count=k,
        log10_eta_p10=round(log10_etas[int(0.10 * k)], 3) if k else None,
        log10_eta_median=round(statistics.median(log10_etas), 3) if k else None,
        log10_eta_p90=round(log10_etas[min(k - 1, int(0.90 * k))], 3) if k else None,
        clustered_fraction_tentative=round(clustered_frac, 4),
        eta_threshold_log10=eta_threshold_log10,
        feasibility_status=status,
        scientific_rationale=rationale,
    )


# ---------------------------------------------------------------------------
# 8. Active Fault Proximity & EQ-H3 Statistical Evaluation (Sections 31 & 32)
# ---------------------------------------------------------------------------


def evaluate_fault_cluster_association(
    clustering_run: EarthquakeClusteringRun,
    event_fault_distances_km: dict[str, float],
    *,
    fault_snapshot_label: str,
    null_point_distances_km: list[float],
    null_model_type: Literal[
        "HOMOGENEOUS_SPATIAL_POISSON", "SPATIALLY_RESTRICTED_RANDOMIZATION"
    ],
    boundary_limited_count: int = 0,
    permutations: int = 500,
    random_seed: int = 20261128,
) -> FaultClusterAssociationStudy:
    """Statistical evaluation of EQ-H3: Are clustered earthquakes closer to mapped active faults than null baselines?

    Supports both Homogeneous Spatial Poisson null and Spatially Restricted Randomization (permuting cluster vs
    noise labels across observed event locations to control for network coverage & AOI geometry!).
    """
    clustered_dists: list[float] = []
    noise_dists: list[float] = []
    missing_cov = 0
    for mem in clustering_run.memberships:
        d = event_fault_distances_km.get(mem.event_id)
        if d is None:
            missing_cov += 1
            continue
        if mem.is_noise:
            noise_dists.append(d)
        else:
            clustered_dists.append(d)

    in_chk = hashlib.sha256(
        f"{clustering_run.run_id}:{fault_snapshot_label}:{null_model_type}:{len(clustered_dists)}:{len(noise_dists)}".encode()
    ).hexdigest()
    study_id = uuid5(_EQ5_NAMESPACE, f"eqh3:{in_chk}:{random_seed}")

    if len(clustered_dists) < 30 or len(null_point_distances_km) < 30:
        return FaultClusterAssociationStudy(
            study_id=study_id,
            clustering_run_id=clustering_run.run_id,
            catalogue_snapshot_label=clustering_run.snapshot_label,
            fault_snapshot_label=fault_snapshot_label,
            aoi_code=clustering_run.aoi_code,
            clustered_event_count=len(clustered_dists),
            noise_event_count=len(noise_dists),
            cluster_count=clustering_run.cluster_count,
            null_model_type=null_model_type,
            permutation_count=0,
            random_seed=random_seed,
            boundary_limited_count=boundary_limited_count,
            missing_coverage_count=missing_cov,
            eq_h3_status="INSUFFICIENT_DATA",
            scientific_limitations="Fewer than 30 clustered or null baseline points with valid fault proximity.",
            input_checksum=in_chk,
        )

    c_arr = np.asarray(clustered_dists, dtype=np.float64)
    obs_med = float(np.median(c_arr))
    obs_p25 = float(np.percentile(c_arr, 25))
    obs_p75 = float(np.percentile(c_arr, 75))
    noise_med = float(np.median(noise_dists)) if noise_dists else None

    rng = np.random.default_rng(random_seed)
    null_pool = np.asarray(null_point_distances_km, dtype=np.float64)
    n_draw = min(len(c_arr), len(null_pool))
    perm_meds = np.empty(permutations, dtype=np.float64)
    replace_flag = len(null_pool) < len(c_arr)
    for p in range(permutations):
        sample = rng.choice(null_pool, size=n_draw, replace=replace_flag)
        perm_meds[p] = float(np.median(sample))

    null_med = float(np.median(perm_meds))
    ci_lo = float(np.percentile(perm_meds, 2.5))
    ci_hi = float(np.percentile(perm_meds, 97.5))
    effect_km = (
        obs_med - null_med
    )  # negative means clustered events are closer to mapped faults
    extreme = int(np.sum(np.abs(perm_meds - null_med) >= abs(obs_med - null_med)))
    p_val = (extreme + 1.0) / (permutations + 1.0)

    # Honest EQ-H3 classification (Bonferroni alpha = 0.025 across 2 null models):
    # Statistical proximity is NEVER tectonic causation; unmapped offshore faults & spatial dependence persist.
    if p_val <= 0.025 and effect_km < -0.5:
        h3_status: Literal[
            "PARTIALLY_SUPPORTED",
            "NOT_YET_PROVEN",
            "INSUFFICIENT_DATA",
            "NOT_SUPPORTED",
        ] = "PARTIALLY_SUPPORTED"
    elif p_val <= 0.025 and effect_km > 0.5:
        h3_status = "NOT_SUPPORTED"
    else:
        h3_status = "NOT_YET_PROVEN"

    return FaultClusterAssociationStudy(
        study_id=study_id,
        clustering_run_id=clustering_run.run_id,
        catalogue_snapshot_label=clustering_run.snapshot_label,
        fault_snapshot_label=fault_snapshot_label,
        aoi_code=clustering_run.aoi_code,
        clustered_event_count=len(clustered_dists),
        noise_event_count=len(noise_dists),
        cluster_count=clustering_run.cluster_count,
        observed_clustered_median_km=round(obs_med, 3),
        observed_clustered_p25_km=round(obs_p25, 3),
        observed_clustered_p75_km=round(obs_p75, 3),
        observed_noise_median_km=round(noise_med, 3) if noise_med is not None else None,
        null_model_type=null_model_type,
        null_median_km=round(null_med, 3),
        null_ci95_lower_km=round(ci_lo, 3),
        null_ci95_upper_km=round(ci_hi, 3),
        effect_size_km=round(effect_km, 3),
        permutation_count=permutations,
        p_value_two_sided=round(p_val, 5),
        random_seed=random_seed,
        boundary_limited_count=boundary_limited_count,
        missing_coverage_count=missing_cov,
        eq_h3_status=h3_status,
        scientific_limitations=(
            "Uses 2D surface-trace geodesic distance to GEM GAF-DB (NOT 3D fault-plane distance); "
            "unmapped offshore faults, epicentral location uncertainty, and spatial dependence of aftershocks "
            "preclude causal tectonic attribution (causal_attribution=NOT_ESTABLISHED)."
        ),
        input_checksum=in_chk,
    )


# ---------------------------------------------------------------------------
# 9. Synthetic Spatiotemporal Cluster Generator (Section 29 — Isolated from Real Data)
# ---------------------------------------------------------------------------


def generate_synthetic_cluster_dataset(
    scenario: Literal[
        "DISTINCT_CLUSTERS",
        "VARYING_DENSITY",
        "UNIFORM_SPATIAL_POISSON",
        "TEMPORAL_POISSON",
        "NEARBY_SEQUENCES",
        "SPATIAL_OVERLAP_TEMPORAL_SEPARATE",
        "NOISE_CONTAMINATION",
    ],
    *,
    seed: int = 20261128,
) -> tuple[list[AnalysisEvent], list[int]]:
    """Generate deterministic synthetic clustering test datasets with known ground-truth labels."""
    rng = random.Random(seed)
    t0 = datetime(2020, 1, 1, 0, 0, tzinfo=UTC)
    events: list[AnalysisEvent] = []
    truth: list[int] = []

    def _add(
        idx: int,
        lat: float,
        lon: float,
        offset_hours: float,
        lbl: int,
        depth: float | None = 10.0,
    ) -> None:
        from datetime import timedelta

        events.append(
            AnalysisEvent(
                event_id=f"syn-{scenario}-{seed}-{idx}",
                provider="synthetic",
                origin_time=t0 + timedelta(hours=offset_hours),
                latitude=round(lat, 5),
                longitude=round(lon, 5),
                depth_km=depth,
                depth_fixed=False if depth is not None else None,
                magnitude=round(2.5 + rng.expovariate(2.3), 2),
                magnitude_type="ML",
            )
        )
        truth.append(lbl)

    idx = 0
    if scenario == "DISTINCT_CLUSTERS":
        centers = [(36.8, 27.4, 100.0), (37.5, 28.8, 500.0), (36.2, 29.4, 900.0)]
        for c_id, (clat, clon, ct) in enumerate(centers):
            for _ in range(40):
                _add(
                    idx,
                    clat + rng.gauss(0, 0.025),
                    clon + rng.gauss(0, 0.025),
                    ct + rng.uniform(0, 24),
                    c_id,
                )
                idx += 1
    elif scenario == "VARYING_DENSITY":
        # Tight cluster (std ~1.5 km) + loose cluster (std ~8 km)
        for _ in range(45):
            _add(
                idx,
                36.8 + rng.gauss(0, 0.012),
                27.4 + rng.gauss(0, 0.012),
                100.0 + rng.uniform(0, 20),
                0,
            )
            idx += 1
        for _ in range(45):
            _add(
                idx,
                37.6 + rng.gauss(0, 0.06),
                29.2 + rng.gauss(0, 0.06),
                500.0 + rng.uniform(0, 20),
                1,
            )
            idx += 1
    elif scenario == "UNIFORM_SPATIAL_POISSON":
        for _ in range(120):
            _add(
                idx,
                rng.uniform(35.8, 38.0),
                rng.uniform(26.5, 30.2),
                rng.uniform(0, 5000),
                -1,
            )
            idx += 1
    elif scenario == "TEMPORAL_POISSON":
        t_cur = 0.0
        for _ in range(100):
            t_cur += rng.expovariate(1.0 / 120.0)  # mean 5 days apart
            _add(idx, 37.0 + rng.gauss(0, 0.03), 28.0 + rng.gauss(0, 0.03), t_cur, -1)
            idx += 1
    elif scenario == "NEARBY_SEQUENCES":
        # Two sequences ~30 km apart in space, same week
        for _ in range(35):
            _add(
                idx,
                37.0 + rng.gauss(0, 0.02),
                27.5 + rng.gauss(0, 0.02),
                100.0 + rng.uniform(0, 24),
                0,
            )
            idx += 1
        for _ in range(35):
            _add(
                idx,
                37.0 + rng.gauss(0, 0.02),
                27.85 + rng.gauss(0, 0.02),
                110.0 + rng.uniform(0, 24),
                1,
            )
            idx += 1
    elif scenario == "SPATIAL_OVERLAP_TEMPORAL_SEPARATE":
        # Same epicenter, separated by 200 days (4800 hours)! ST-DBSCAN must split, 2D DBSCAN merges!
        for _ in range(35):
            _add(
                idx,
                37.0 + rng.gauss(0, 0.02),
                27.5 + rng.gauss(0, 0.02),
                100.0 + rng.uniform(0, 24),
                0,
            )
            idx += 1
        for _ in range(35):
            _add(
                idx,
                37.0 + rng.gauss(0, 0.02),
                27.5 + rng.gauss(0, 0.02),
                4900.0 + rng.uniform(0, 24),
                1,
            )
            idx += 1
    elif scenario == "NOISE_CONTAMINATION":
        for _ in range(40):
            _add(
                idx,
                36.9 + rng.gauss(0, 0.02),
                27.6 + rng.gauss(0, 0.02),
                100.0 + rng.uniform(0, 24),
                0,
            )
            idx += 1
        for _ in range(40):
            _add(
                idx,
                37.6 + rng.gauss(0, 0.02),
                29.1 + rng.gauss(0, 0.02),
                300.0 + rng.uniform(0, 24),
                1,
            )
            idx += 1
        for _ in range(30):
            _add(
                idx,
                rng.uniform(35.8, 38.0),
                rng.uniform(26.5, 30.2),
                rng.uniform(0, 2000),
                -1,
                depth=None,
            )
            idx += 1

    # Return in deterministic sorted order with aligned truth labels
    paired = sorted(
        zip(events, truth, strict=True), key=lambda p: (p[0].origin_time, p[0].event_id)
    )
    return [p[0] for p in paired], [p[1] for p in paired]
