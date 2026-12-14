"""Reproducible hydrological terrain conditioning & feature derivation (Priority-Flood, D8, HAND, TWI)."""

from __future__ import annotations

import heapq
import math
from collections import deque
from dataclasses import dataclass, field
from typing import Any

import numpy as np

# ESRI D8 encoding: 1=E, 2=SE, 4=S, 8=SW, 16=W, 32=NW, 64=N, 128=NE; 0=outlet/flat-pit; 255=nodata
D8_CODES = (1, 2, 4, 8, 16, 32, 64, 128)
D8_OFFSETS: tuple[tuple[int, int, int, float], ...] = (
    (0, 1, 1, 1.0),
    (1, 1, 2, math.sqrt(2.0)),
    (1, 0, 4, 1.0),
    (1, -1, 8, math.sqrt(2.0)),
    (0, -1, 16, 1.0),
    (-1, -1, 32, math.sqrt(2.0)),
    (-1, 0, 64, 1.0),
    (-1, 1, 128, math.sqrt(2.0)),
)
D8_CODE_TO_OFFSET: dict[int, tuple[int, int]] = {
    code: (dr, dc) for dr, dc, code, _ in D8_OFFSETS
}

TERRAIN_ALGORITHM_VERSION = "afet360-flood-terrain-v1.0"
MIN_TWI_TAN_SLOPE = (
    1e-4  # Documented flat-slope floor for numerical stability in ln(a / tan(beta))
)


@dataclass(frozen=True)
class TerrainParameters:
    cell_size_m: float
    stream_area_threshold_km2: float = 0.5
    flat_epsilon_m: float = 1e-4
    twi_min_tan_slope: float = MIN_TWI_TAN_SLOPE
    nodata: float = -9999.0


@dataclass
class TerrainDerivationResult:
    elevation_m: np.ndarray
    conditioned_dem_m: np.ndarray
    slope_deg: np.ndarray
    slope_pct: np.ndarray
    flow_direction: np.ndarray  # uint8 ESRI D8
    flow_accumulation_cells: np.ndarray  # int32
    contributing_area_m2: np.ndarray  # float32
    drainage_network: np.ndarray  # uint8 (1=stream, 0=hillslope, 255=nodata)
    hand_m: np.ndarray  # float32 (NaN where nodata or unresolved)
    twi: np.ndarray  # float32 (NaN where nodata)
    distance_to_river_m: np.ndarray  # float32 (NaN where nodata or no stream)
    diagnostics: dict[str, Any] = field(default_factory=dict)


def priority_flood_fill(
    dem: np.ndarray,
    valid_mask: np.ndarray,
    *,
    flat_epsilon_m: float = 1e-4,
) -> tuple[np.ndarray, int]:
    """Barnes et al. (2014) Priority-Flood depression filling with gentle flat-resolution gradient."""
    rows, cols = dem.shape
    filled = dem.astype(np.float64, copy=True)
    visited = np.zeros((rows, cols), dtype=np.bool_)
    pq: list[tuple[float, int, int]] = []

    # Seed boundary valid cells and cells adjacent to nodata
    for r in range(rows):
        for c in range(cols):
            if not valid_mask[r, c]:
                visited[r, c] = True
                continue
            is_edge = r == 0 or r == rows - 1 or c == 0 or c == cols - 1
            if not is_edge:
                # Check 4-neighbors for nodata boundary
                if not (
                    valid_mask[r - 1, c]
                    and valid_mask[r + 1, c]
                    and valid_mask[r, c - 1]
                    and valid_mask[r, c + 1]
                ):
                    is_edge = True
            if is_edge:
                visited[r, c] = True
                heapq.heappush(pq, (float(filled[r, c]), r, c))

    filled_cells = 0
    while pq:
        elev, r, c = heapq.heappop(pq)
        for dr, dc, _code, _dist in D8_OFFSETS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and not visited[nr, nc]:
                visited[nr, nc] = True
                ne = float(filled[nr, nc])
                if ne <= elev:
                    ne = elev + flat_epsilon_m
                    filled[nr, nc] = ne
                    filled_cells += 1
                heapq.heappush(pq, (ne, nr, nc))

    out = filled.astype(np.float32)
    out[~valid_mask] = np.nan
    return out, filled_cells


def compute_horn_slope(
    dem: np.ndarray,
    valid_mask: np.ndarray,
    cell_size_m: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Horn's (1981) 3x3 slope algorithm in degrees and percent using metric cell size."""
    padded = np.pad(dem.astype(np.float64), 1, mode="edge")
    # Replace NaN in padded with local finite fallback for boundary cells only
    z1 = padded[:-2, :-2]
    z2 = padded[:-2, 1:-1]
    z3 = padded[:-2, 2:]
    z4 = padded[1:-1, :-2]
    z6 = padded[1:-1, 2:]
    z7 = padded[2:, :-2]
    z8 = padded[2:, 1:-1]
    z9 = padded[2:, 2:]

    dz_dx = ((z3 + 2.0 * z6 + z9) - (z1 + 2.0 * z4 + z7)) / (8.0 * cell_size_m)
    dz_dy = ((z7 + 2.0 * z8 + z9) - (z1 + 2.0 * z2 + z3)) / (8.0 * cell_size_m)
    tan_slope = np.hypot(dz_dx, dz_dy)
    slope_deg = np.degrees(np.arctan(tan_slope)).astype(np.float32)
    slope_pct = (tan_slope * 100.0).astype(np.float32)
    slope_deg[~valid_mask] = np.nan
    slope_pct[~valid_mask] = np.nan
    return slope_deg, slope_pct


def compute_d8_flow_direction(
    conditioned_dem: np.ndarray,
    valid_mask: np.ndarray,
    cell_size_m: float,
) -> np.ndarray:
    """Compute ESRI D8 flow direction from hydrologically conditioned DEM."""
    rows, cols = conditioned_dem.shape
    fdir = np.zeros((rows, cols), dtype=np.uint8)
    best_drop = np.zeros((rows, cols), dtype=np.float64)

    for dr, dc, code, dist_mult in D8_OFFSETS:
        dist_m = cell_size_m * dist_mult
        r0_src = max(0, -dr)
        r1_src = rows - max(0, dr)
        c0_src = max(0, -dc)
        c1_src = cols - max(0, dc)

        r0_dst = max(0, dr)
        r1_dst = rows - max(0, -dr)
        c0_dst = max(0, dc)
        c1_dst = cols - max(0, -dc)

        src_z = conditioned_dem[r0_src:r1_src, c0_src:c1_src]
        dst_z = conditioned_dem[r0_dst:r1_dst, c0_dst:c1_dst]
        both_valid = (
            valid_mask[r0_src:r1_src, c0_src:c1_src]
            & valid_mask[r0_dst:r1_dst, c0_dst:c1_dst]
        )
        drop = np.where(both_valid, (src_z - dst_z) / dist_m, -1.0)

        better = drop > best_drop[r0_src:r1_src, c0_src:c1_src]
        best_drop[r0_src:r1_src, c0_src:c1_src] = np.where(
            better, drop, best_drop[r0_src:r1_src, c0_src:c1_src]
        )
        fdir[r0_src:r1_src, c0_src:c1_src] = np.where(
            better, code, fdir[r0_src:r1_src, c0_src:c1_src]
        )

    fdir[~valid_mask] = 255
    return fdir


def compute_d8_flow_accumulation(
    fdir: np.ndarray,
    valid_mask: np.ndarray,
) -> np.ndarray:
    """Topological Kahn's sort D8 flow accumulation (returns contributing cell count incl. self)."""
    rows, cols = fdir.shape
    in_degree = np.zeros((rows, cols), dtype=np.int32)
    downstream_r = np.full((rows, cols), -1, dtype=np.int32)
    downstream_c = np.full((rows, cols), -1, dtype=np.int32)

    for code, (dr, dc) in D8_CODE_TO_OFFSET.items():
        mask = (fdir == code) & valid_mask
        rs, cs = np.nonzero(mask)
        nrs = rs + dr
        ncs = cs + dc
        inb = (nrs >= 0) & (nrs < rows) & (ncs >= 0) & (ncs < cols)
        rs, cs, nrs, ncs = rs[inb], cs[inb], nrs[inb], ncs[inb]
        valid_dst = valid_mask[nrs, ncs]
        rs, cs, nrs, ncs = rs[valid_dst], cs[valid_dst], nrs[valid_dst], ncs[valid_dst]
        downstream_r[rs, cs] = nrs
        downstream_c[rs, cs] = ncs
        np.add.at(in_degree, (nrs, ncs), 1)

    acc = np.where(valid_mask, 1, 0).astype(np.int32)
    q: deque[tuple[int, int]] = deque()
    zero_rs, zero_cs = np.nonzero(valid_mask & (in_degree == 0))
    for r, c in zip(zero_rs.tolist(), zero_cs.tolist(), strict=True):
        q.append((r, c))

    while q:
        r, c = q.popleft()
        nr = int(downstream_r[r, c])
        nc = int(downstream_c[r, c])
        if nr >= 0:
            acc[nr, nc] += acc[r, c]
            in_degree[nr, nc] -= 1
            if in_degree[nr, nc] == 0:
                q.append((nr, nc))

    return acc


def compute_hand(
    dem: np.ndarray,
    fdir: np.ndarray,
    stream_mask: np.ndarray,
    valid_mask: np.ndarray,
) -> tuple[np.ndarray, int]:
    """Compute hydrologically connected Height Above Nearest Drainage (Nobre et al., 2011)."""
    rows, cols = dem.shape
    hand = np.full((rows, cols), np.nan, dtype=np.float32)

    # Build reverse adjacency (upstream -> downstream) via BFS from stream cells upstream
    # A cell drains into neighbor (nr, nc) if fdir[r, c] points to (nr, nc)
    # Reverse map: from stream cells, walk upstream to all cells that drain to them
    drain_elev = np.full((rows, cols), np.nan, dtype=np.float64)
    q: deque[tuple[int, int]] = deque()

    s_rs, s_cs = np.nonzero(stream_mask & valid_mask)
    for r, c in zip(s_rs.tolist(), s_cs.tolist(), strict=True):
        drain_elev[r, c] = float(dem[r, c])
        hand[r, c] = 0.0
        q.append((r, c))

    # Precompute opposite D8 codes: if neighbor at (r - dr, c - dc) has fdir == code, it flows into (r, c)
    while q:
        r, c = q.popleft()
        ref_z = drain_elev[r, c]
        for dr, dc, code, _ in D8_OFFSETS:
            ur, uc = r - dr, c - dc
            if 0 <= ur < rows and 0 <= uc < cols and valid_mask[ur, uc]:
                if fdir[ur, uc] == code and math.isnan(drain_elev[ur, uc]):
                    drain_elev[ur, uc] = ref_z
                    diff = float(dem[ur, uc]) - ref_z
                    # Clamp tiny floating-point/fill negatives within numerical tolerance
                    hand[ur, uc] = max(0.0, diff)
                    q.append((ur, uc))

    unresolved = int(np.count_nonzero(valid_mask & np.isnan(hand)))
    return hand, unresolved


def compute_twi(
    contributing_area_m2: np.ndarray,
    slope_deg: np.ndarray,
    valid_mask: np.ndarray,
    cell_size_m: float,
    *,
    min_tan_slope: float = MIN_TWI_TAN_SLOPE,
) -> tuple[np.ndarray, int]:
    """Compute Topographic Wetness Index ln(a / tan(beta)) with explicit flat-slope clamping."""
    specific_area = contributing_area_m2.astype(np.float64) / cell_size_m
    tan_beta = np.tan(np.radians(slope_deg.astype(np.float64)))
    flat_clamped_mask = valid_mask & (tan_beta < min_tan_slope)
    flat_clamped_count = int(np.count_nonzero(flat_clamped_mask))
    safe_tan = np.where(valid_mask, np.maximum(tan_beta, min_tan_slope), np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        twi = np.log(specific_area / safe_tan).astype(np.float32)
    twi[~valid_mask] = np.nan
    return twi, flat_clamped_count


def compute_distance_to_river_m(
    stream_mask: np.ndarray,
    valid_mask: np.ndarray,
    cell_size_m: float,
) -> np.ndarray:
    """Metric distance to nearest stream cell via Dijkstra/8-connected geodesic grid propagation."""
    rows, cols = stream_mask.shape
    dist = np.full((rows, cols), np.inf, dtype=np.float64)
    pq: list[tuple[float, int, int]] = []
    s_rs, s_cs = np.nonzero(stream_mask & valid_mask)
    for r, c in zip(s_rs.tolist(), s_cs.tolist(), strict=True):
        dist[r, c] = 0.0
        heapq.heappush(pq, (0.0, r, c))

    while pq:
        d, r, c = heapq.heappop(pq)
        if d > dist[r, c]:
            continue
        for dr, dc, _code, mult in D8_OFFSETS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and valid_mask[nr, nc]:
                nd = d + cell_size_m * mult
                if nd < dist[nr, nc]:
                    dist[nr, nc] = nd
                    heapq.heappush(pq, (nd, nr, nc))

    out = dist.astype(np.float32)
    out[~valid_mask | np.isinf(out)] = np.nan
    return out


def derive_hydrological_terrain(
    dem: np.ndarray,
    params: TerrainParameters,
) -> TerrainDerivationResult:
    """Full deterministic hydrological terrain derivation pipeline."""
    arr = dem.astype(np.float32, copy=True)
    valid_mask = np.isfinite(arr) & (arr != params.nodata)
    arr[~valid_mask] = np.nan

    conditioned, filled_cells = priority_flood_fill(
        arr, valid_mask, flat_epsilon_m=params.flat_epsilon_m
    )
    slope_deg, slope_pct = compute_horn_slope(arr, valid_mask, params.cell_size_m)
    fdir = compute_d8_flow_direction(conditioned, valid_mask, params.cell_size_m)
    acc_cells = compute_d8_flow_accumulation(fdir, valid_mask)
    cell_area_m2 = params.cell_size_m * params.cell_size_m
    contrib_area_m2 = np.where(
        valid_mask, acc_cells.astype(np.float32) * cell_area_m2, np.nan
    )

    threshold_m2 = params.stream_area_threshold_km2 * 1_000_000.0
    stream_bool = valid_mask & (contrib_area_m2 >= threshold_m2)
    drainage = np.where(valid_mask, np.where(stream_bool, 1, 0), 255).astype(np.uint8)

    hand_m, hand_unresolved = compute_hand(arr, fdir, stream_bool, valid_mask)
    twi, twi_flat_clamped = compute_twi(
        contrib_area_m2,
        slope_deg,
        valid_mask,
        params.cell_size_m,
        min_tan_slope=params.twi_min_tan_slope,
    )
    dist_m = compute_distance_to_river_m(stream_bool, valid_mask, params.cell_size_m)

    valid_count = int(np.count_nonzero(valid_mask))
    total_count = int(arr.size)
    hand_valid = hand_m[np.isfinite(hand_m)]
    twi_valid = twi[np.isfinite(twi)]

    diagnostics: dict[str, Any] = {
        "algorithm_version": TERRAIN_ALGORITHM_VERSION,
        "shape": list(arr.shape),
        "cell_size_m": params.cell_size_m,
        "valid_pixel_count": valid_count,
        "nodata_fraction": round(1.0 - (valid_count / max(total_count, 1)), 6),
        "depression_filled_cells": filled_cells,
        "stream_cell_count": int(np.count_nonzero(stream_bool)),
        "stream_area_threshold_km2": params.stream_area_threshold_km2,
        "max_flow_accumulation_cells": int(np.max(acc_cells)) if valid_count else 0,
        "hand_unresolved_cells": hand_unresolved,
        "hand_min_m": round(float(np.min(hand_valid)), 4) if hand_valid.size else None,
        "hand_p50_m": round(float(np.median(hand_valid)), 4)
        if hand_valid.size
        else None,
        "hand_max_m": round(float(np.max(hand_valid)), 4) if hand_valid.size else None,
        "twi_flat_clamped_cells": twi_flat_clamped,
        "twi_min": round(float(np.min(twi_valid)), 4) if twi_valid.size else None,
        "twi_p50": round(float(np.median(twi_valid)), 4) if twi_valid.size else None,
        "twi_max": round(float(np.max(twi_valid)), 4) if twi_valid.size else None,
    }
    return TerrainDerivationResult(
        elevation_m=arr,
        conditioned_dem_m=conditioned,
        slope_deg=slope_deg,
        slope_pct=slope_pct,
        flow_direction=fdir,
        flow_accumulation_cells=acc_cells,
        contributing_area_m2=contrib_area_m2,
        drainage_network=drainage,
        hand_m=hand_m,
        twi=twi,
        distance_to_river_m=dist_m,
        diagnostics=diagnostics,
    )


# ---------------------------------------------------------------------------
# Deterministic Analytical Synthetic Fixtures (FOR UNIT TESTING ONLY)
# ---------------------------------------------------------------------------


def make_synthetic_uniform_slope(
    rows: int = 15, cols: int = 15, cell_m: float = 30.0
) -> np.ndarray:
    """SYNTHETIC_TEST_FIXTURE_ONLY: Plane sloping uniformly east-to-west at 10% grade."""
    c_idx = np.arange(cols, dtype=np.float32)
    return np.tile(100.0 + (cols - 1 - c_idx) * (0.10 * cell_m), (rows, 1))


def make_synthetic_v_valley(
    rows: int = 21, cols: int = 21, cell_m: float = 30.0
) -> np.ndarray:
    """SYNTHETIC_TEST_FIXTURE_ONLY: V-shaped valley draining north-to-south along center column."""
    r = np.arange(rows, dtype=np.float32)[:, None]
    c = np.arange(cols, dtype=np.float32)[None, :]
    mid = cols // 2
    valley_floor = 200.0 - r * (0.05 * cell_m)
    side_slope = np.abs(c - mid) * (0.20 * cell_m)
    return valley_floor + side_slope


def make_synthetic_depression_valley(
    rows: int = 21, cols: int = 21, cell_m: float = 30.0
) -> np.ndarray:
    """SYNTHETIC_TEST_FIXTURE_ONLY: V-valley with a 15 m interior closed depression."""
    dem = make_synthetic_v_valley(rows, cols, cell_m)
    mid = cols // 2
    dem[8:11, mid - 1 : mid + 2] -= 15.0
    return dem


def make_synthetic_nodata_barrier(
    rows: int = 21, cols: int = 21, cell_m: float = 30.0
) -> np.ndarray:
    """SYNTHETIC_TEST_FIXTURE_ONLY: V-valley with a nodata barrier across the channel."""
    dem = make_synthetic_v_valley(rows, cols, cell_m)
    dem[10, :] = -9999.0
    return dem
