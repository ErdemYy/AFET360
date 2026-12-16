"""LS-3 Deterministic, memory-bounded terrain conditioning, hydrology, and slope-unit engine.

Scientific & mathematical specifications:
- Primary topographic derivatives:
  * Elevation (m, Copernicus DEM GLO-30 DSM — NOT bare-earth DTM; EGM2008 vertical datum)
  * Slope (Horn 1981 3x3 weighted finite differences, degrees [0, 90])
  * Aspect (Horn 1981 3x3, clockwise degrees from North [0, 360); strictly NaN on flat terrain < 0.01 deg)
  * Northness = cos(aspect_rad), Eastness = sin(aspect_rad) (NaN on flat terrain)
  * Plan & Profile Curvature (Zevenbergen & Thorne 1987 3x3):
      - Plan curvature: positive = laterally convex (divergent ridge), negative = laterally concave (convergent hollow)
      - Profile curvature: positive = downwardly convex (accelerating), negative = downwardly concave (decelerating)
  * TRI (Riley et al. 1999 3x3 root-mean-square elevation difference, m)
  * TPI (Weiss 2001 3x3 center minus 8-neighbor mean, m)
  * Relative Relief (5x5 window max - min, m)
- Hydrological conditioning & indicators:
  * Barnes et al. (2014) Priority-Flood depression filling (separately tracked from raw DSM)
  * D8 flow direction & topological-order flow accumulation
  * Specific Catchment Area (SCA = FA * cell_size, m^2/m)
  * Topographic Wetness Index (TWI = ln(SCA / tan(max(slope, 0.001 rad)))) — NOT observed soil moisture
  * Stream Power Index (SPI = SCA * tan(slope)) — NOT observed river discharge
  * Drainage channel distance (m) & drainage density (km/km^2)
- Slope unit feasibility:
  * Alvioli et al. (2016) r.slopeunits (GRASS GIS) is NOT installed in this runtime environment.
  * Implements a documented watershed/divide-based sub-basin & valley-side slope-unit segmentation
    with explicit area bounds, circular aspect variance, slope homogeneity, and topological QA.
"""

from __future__ import annotations

import heapq
import math
from dataclasses import dataclass
from typing import Any, Literal

import numpy as np
from shapely.geometry import Polygon, shape  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]

from ..science.common import Contract

FLAT_SLOPE_THRESHOLD_DEG = 0.01
TWI_MIN_TAN_SLOPE = math.tan(0.001)  # ~0.057 deg guard against log(inf) / div-by-zero


class TerrainFactorDefinition(Contract):
    factor_id: str
    category: Literal["TOPOGRAPHIC", "HYDROLOGICAL", "SOIL_COVARIATE"]
    mathematical_definition: str
    algorithm: str
    kernel_window: str
    units: str
    expected_range: str
    sign_convention: str | None = None
    edge_handling: str
    nodata_handling: str
    source_resolution_m: float
    resampling_policy: str
    scientific_limitation: str
    covariate_temporal_class: Literal["STATIC_TERRAIN", "STATIC_SOIL"] = (
        "STATIC_TERRAIN"
    )


TERRAIN_FACTOR_CATALOG: tuple[TerrainFactorDefinition, ...] = (
    TerrainFactorDefinition(
        factor_id="elevation",
        category="TOPOGRAPHIC",
        mathematical_definition="z(x, y) orthometric height above EGM2008 geoid",
        algorithm="Copernicus DEM GLO-30 bilinear reprojection to local UTM",
        kernel_window="1x1 (30 m target pixel)",
        units="m",
        expected_range="[-10, 5137] in Türkiye; [0, 3932] in Eastern Black Sea",
        edge_handling="20-pixel (600 m) buffered processing crop",
        nodata_handling="Explicit NaN float32; never zero-filled",
        source_resolution_m=30.0,
        resampling_policy="bilinear (continuous elevation DSM)",
        scientific_limitation="DSM (includes canopy and buildings), NOT bare-earth DTM.",
    ),
    TerrainFactorDefinition(
        factor_id="slope_deg",
        category="TOPOGRAPHIC",
        mathematical_definition="atan(sqrt((dz/dx)^2 + (dz/dy)^2)) * 180 / pi",
        algorithm="Horn (1981) 3x3 weighted finite difference",
        kernel_window="3x3 (90 m x 90 m)",
        units="degrees",
        expected_range="[0, 90]",
        edge_handling="1-pixel perimeter masked to NaN to prevent border convolution artifacts",
        nodata_handling="Any NaN in 3x3 neighborhood propagates NaN",
        source_resolution_m=30.0,
        resampling_policy="derived on projected 30 m UTM grid",
        scientific_limitation="30 m DSM smooths steep micro-scarps (<30 m) and reflects canopy-top gradients.",
    ),
    TerrainFactorDefinition(
        factor_id="aspect_deg",
        category="TOPOGRAPHIC",
        mathematical_definition="(atan2(dz/dx, -dz/dy) * 180 / pi) mod 360 (0=N, 90=E, 180=S, 270=W)",
        algorithm="Horn (1981) 3x3 gradient components",
        kernel_window="3x3 (90 m x 90 m)",
        units="degrees",
        expected_range="[0, 360) or NaN on flat terrain",
        edge_handling="1-pixel perimeter masked to NaN",
        nodata_handling="Undefined (NaN) where slope_deg < 0.01 deg or any neighbor is NaN",
        source_resolution_m=30.0,
        resampling_policy="derived on projected 30 m UTM grid; circular mean only for aggregation",
        scientific_limitation="Circular discontinuity at 0/360 deg; use northness/eastness for ML.",
    ),
    TerrainFactorDefinition(
        factor_id="northness",
        category="TOPOGRAPHIC",
        mathematical_definition="cos(aspect_rad)",
        algorithm="Circular trigonometric transform of Horn aspect",
        kernel_window="3x3",
        units="dimensionless",
        expected_range="[-1, 1]",
        edge_handling="Inherits aspect NaN mask",
        nodata_handling="NaN on flat terrain (<0.01 deg) and nodata cells",
        source_resolution_m=30.0,
        resampling_policy="derived on projected 30 m UTM grid",
        scientific_limitation="Undefined on flat terrain.",
    ),
    TerrainFactorDefinition(
        factor_id="eastness",
        category="TOPOGRAPHIC",
        mathematical_definition="sin(aspect_rad)",
        algorithm="Circular trigonometric transform of Horn aspect",
        kernel_window="3x3",
        units="dimensionless",
        expected_range="[-1, 1]",
        edge_handling="Inherits aspect NaN mask",
        nodata_handling="NaN on flat terrain (<0.01 deg) and nodata cells",
        source_resolution_m=30.0,
        resampling_policy="derived on projected 30 m UTM grid",
        scientific_limitation="Undefined on flat terrain.",
    ),
    TerrainFactorDefinition(
        factor_id="plan_curvature",
        category="TOPOGRAPHIC",
        mathematical_definition="-2 * (D*H^2 + E*G^2 - F*G*H) / (G^2 + H^2)",
        algorithm="Zevenbergen & Thorne (1987) 3x3 quadratic surface fit",
        kernel_window="3x3 (90 m x 90 m)",
        units="m^-1",
        expected_range="[-0.1, 0.1] typical at 30 m",
        sign_convention="Positive = laterally convex (divergent ridge); Negative = laterally concave (convergent hollow)",
        edge_handling="1-pixel perimeter masked to NaN",
        nodata_handling="Zero-gradient cells set to 0.0; any NaN neighbor propagates NaN",
        source_resolution_m=30.0,
        resampling_policy="derived on projected 30 m UTM grid",
        scientific_limitation="Sensitive to DSM noise and canopy edges at 30 m scale.",
    ),
    TerrainFactorDefinition(
        factor_id="profile_curvature",
        category="TOPOGRAPHIC",
        mathematical_definition="-2 * (D*G^2 + E*H^2 + F*G*H) / (G^2 + H^2)",
        algorithm="Zevenbergen & Thorne (1987) 3x3 quadratic surface fit",
        kernel_window="3x3 (90 m x 90 m)",
        units="m^-1",
        expected_range="[-0.1, 0.1] typical at 30 m",
        sign_convention="Positive = downwardly convex (accelerating); Negative = downwardly concave (decelerating)",
        edge_handling="1-pixel perimeter masked to NaN",
        nodata_handling="Zero-gradient cells set to 0.0; any NaN neighbor propagates NaN",
        source_resolution_m=30.0,
        resampling_policy="derived on projected 30 m UTM grid",
        scientific_limitation="Sensitive to DSM noise and canopy edges at 30 m scale.",
    ),
    TerrainFactorDefinition(
        factor_id="tri",
        category="TOPOGRAPHIC",
        mathematical_definition="sqrt(sum((z_neighbor - z_center)^2)) over 8 neighbors",
        algorithm="Riley et al. (1999) Terrain Ruggedness Index",
        kernel_window="3x3 (90 m x 90 m)",
        units="m",
        expected_range="[0, 500]",
        edge_handling="1-pixel perimeter masked to NaN",
        nodata_handling="Any NaN in 3x3 window propagates NaN",
        source_resolution_m=30.0,
        resampling_policy="derived on projected 30 m UTM grid",
        scientific_limitation="Scale-dependent; reflects 30 m DSM roughness including forest canopy.",
    ),
    TerrainFactorDefinition(
        factor_id="tpi",
        category="TOPOGRAPHIC",
        mathematical_definition="z_center - mean(z_8_neighbors)",
        algorithm="Weiss (2001) Topographic Position Index",
        kernel_window="3x3 (90 m x 90 m)",
        units="m",
        expected_range="[-100, 100]",
        sign_convention="Positive = local ridge/crest; Negative = local valley/hollow",
        edge_handling="1-pixel perimeter masked to NaN",
        nodata_handling="Any NaN in 3x3 window propagates NaN",
        source_resolution_m=30.0,
        resampling_policy="derived on projected 30 m UTM grid",
        scientific_limitation="Strongly sensitive to analysis window size.",
    ),
    TerrainFactorDefinition(
        factor_id="relative_relief",
        category="TOPOGRAPHIC",
        mathematical_definition="max(z_5x5) - min(z_5x5)",
        algorithm="Local elevation range over 5x5 neighborhood",
        kernel_window="5x5 (150 m x 150 m)",
        units="m",
        expected_range="[0, 600]",
        edge_handling="2-pixel perimeter masked to NaN",
        nodata_handling="Any NaN in 5x5 window propagates NaN",
        source_resolution_m=30.0,
        resampling_policy="derived on projected 30 m UTM grid",
        scientific_limitation="Local relief only; does not capture basin-scale headwall drop.",
    ),
    TerrainFactorDefinition(
        factor_id="twi",
        category="HYDROLOGICAL",
        mathematical_definition="ln(SCA / tan(max(slope_rad, 0.001)))",
        algorithm="Beven & Kirkby (1979) on Priority-Flood conditioned D8 DEM",
        kernel_window="Basin-connected D8 network (30 m grid)",
        units="dimensionless (ln(m))",
        expected_range="[2, 25]",
        edge_handling="Upstream catchments truncated at pilot boundary flagged as edge-affected",
        nodata_handling="NaN on nodata/ocean cells; slope floored at 0.001 rad to avoid log(inf)",
        source_resolution_m=30.0,
        resampling_policy="derived from hydrologically conditioned 30 m DSM",
        scientific_limitation="Topographic wetness index only; NOT observed soil moisture, pore pressure, or landslide probability.",
    ),
    TerrainFactorDefinition(
        factor_id="spi",
        category="HYDROLOGICAL",
        mathematical_definition="SCA * tan(slope_rad)",
        algorithm="Moore et al. (1991) Stream Power Index on Priority-Flood conditioned D8 DEM",
        kernel_window="Basin-connected D8 network (30 m grid)",
        units="m^2/m",
        expected_range="[0, 1e6]",
        edge_handling="Upstream catchments truncated at pilot boundary flagged as edge-affected",
        nodata_handling="NaN on nodata/ocean cells",
        source_resolution_m=30.0,
        resampling_policy="derived from hydrologically conditioned 30 m DSM",
        scientific_limitation="Topographic proxy for erosive power; NOT observed river discharge.",
    ),
    TerrainFactorDefinition(
        factor_id="drainage_distance_m",
        category="HYDROLOGICAL",
        mathematical_definition="Two-pass 3x3 chamfer approximation to Euclidean distance from nearest D8 channel cell (FA >= threshold); max ~5.5% diagonal error vs exact Euclidean",
        algorithm="Two-pass chamfer approximate Euclidean distance transform (d1=cell_size, d2=sqrt(2)*cell_size) on D8 channel mask",
        kernel_window="Pilot grid (30 m)",
        units="m (chamfer_approx_euclidean_m)",
        expected_range="[0, 5000]",
        edge_handling="Pilot boundary truncation and upstream uncertainty tracked via hydro_edge_status",
        nodata_handling="NaN on ocean/water/nodata cells",
        source_resolution_m=30.0,
        resampling_policy="derived on projected 30 m UTM grid",
        scientific_limitation="Approximate chamfer distance (not exact Euclidean) and sensitive to channel initiation threshold (100 cells = 0.09 km^2).",
    ),
    TerrainFactorDefinition(
        factor_id="drainage_density_km_per_km2",
        category="HYDROLOGICAL",
        mathematical_definition="Total channel length (km) / window area (km^2)",
        algorithm="Moving-window channel cell density (17x17 = 510 m x 510 m)",
        kernel_window="17x17 (~0.26 km^2)",
        units="km/km^2",
        expected_range="[0, 20]",
        edge_handling="8-pixel border masked to NaN",
        nodata_handling="NaN on ocean/nodata cells",
        source_resolution_m=30.0,
        resampling_policy="derived on projected 30 m UTM grid",
        scientific_limitation="Depends on channel initiation threshold and 30 m DSM resolution.",
    ),
    TerrainFactorDefinition(
        factor_id="soilgrids_clay_sand_silt_bdod",
        category="SOIL_COVARIATE",
        mathematical_definition="SoilGrids 2.0 250 m statistical predictions (mean, Q0.05, Q0.95) at 0-5 cm & 30-60 cm",
        algorithm="Native 250 m raster sampling (NO 30 m resampling)",
        kernel_window="Native 250 m pixel support",
        units="% (clay/sand/silt), g/cm^3 (bdod)",
        expected_range="clay/sand/silt [0, 100]%; bdod (0, 2.65] g/cm^3",
        edge_handling="Only valid soil pixels sampled; unresolved zero-coded pixels excluded",
        nodata_handling="Zero-coded pixels with nodata=None excluded unless verified",
        source_resolution_m=250.0,
        resampling_policy="NONE — native 250 m preserved",
        scientific_limitation="Statistical soil covariates only; NEVER convert to measured cohesion, friction angle, or slope stability parameters.",
        covariate_temporal_class="STATIC_SOIL",
    ),
)


@dataclass(frozen=True)
class TerrainDerivatives:
    elevation: np.ndarray
    slope_deg: np.ndarray
    aspect_deg: np.ndarray
    northness: np.ndarray
    eastness: np.ndarray
    plan_curvature: np.ndarray
    profile_curvature: np.ndarray
    tri: np.ndarray
    tpi: np.ndarray
    relative_relief: np.ndarray


HYDRO_EDGE_NODATA_OR_WATER = 0
HYDRO_EDGE_INTERIOR_VALID = 1
HYDRO_EDGE_UPSTREAM_UNCERTAIN = 2
HYDRO_EDGE_BOUNDARY_AFFECTED = 3
HYDRO_EDGE_UNRESOLVED = 4


@dataclass(frozen=True)
class HydrologicalDerivatives:
    conditioned_dem: np.ndarray
    fill_depth_m: np.ndarray
    flow_direction_d8: np.ndarray
    flow_accumulation_cells: np.ndarray
    sca_m2_per_m: np.ndarray
    twi: np.ndarray
    spi: np.ndarray
    drainage_distance_m: np.ndarray
    drainage_distance_method: str
    drainage_density_km_per_km2: np.ndarray
    hydro_edge_status: np.ndarray
    hydro_edge_counts: dict[str, int]
    filled_cell_count: int
    max_fill_depth_m: float
    channel_cell_count: int
    channel_threshold_cells: int


def compute_terrain_derivatives(
    dem: np.ndarray,
    cell_size_m: float,
) -> TerrainDerivatives:
    """Compute all 10 topographic conditioning layers deterministically in float32.

    Perimeter pixels affected by 3x3 (1 px) or 5x5 (2 px) kernels are explicitly set
    to NaN so convolution boundary artifacts are never presented as terrain features.
    """
    if cell_size_m <= 0:
        raise ValueError("cell_size_m must be positive")
    z = np.asarray(dem, dtype=np.float64)
    if z.ndim != 2 or z.shape[0] < 5 or z.shape[1] < 5:
        raise ValueError("DEM array must be 2D with shape at least 5x5")

    rows, cols = z.shape
    # 3x3 neighborhood slices (interior [1:-1, 1:-1])
    z1 = z[0:-2, 0:-2]  # NW
    z2 = z[0:-2, 1:-1]  # N
    z3 = z[0:-2, 2:]  # NE
    z4 = z[1:-1, 0:-2]  # W
    z5 = z[1:-1, 1:-1]  # Center
    z6 = z[1:-1, 2:]  # E
    z7 = z[2:, 0:-2]  # SW
    z8 = z[2:, 1:-1]  # S
    z9 = z[2:, 2:]  # SE

    valid_3x3 = (
        np.isfinite(z1)
        & np.isfinite(z2)
        & np.isfinite(z3)
        & np.isfinite(z4)
        & np.isfinite(z5)
        & np.isfinite(z6)
        & np.isfinite(z7)
        & np.isfinite(z8)
        & np.isfinite(z9)
    )

    # Horn (1981) weighted finite differences
    dz_dx = ((z3 + 2.0 * z6 + z9) - (z1 + 2.0 * z4 + z7)) / (8.0 * cell_size_m)
    dz_dy = ((z7 + 2.0 * z8 + z9) - (z1 + 2.0 * z2 + z3)) / (8.0 * cell_size_m)
    # Note: row index increases southward, so dz_dy > 0 means elevation increases southward
    # (downhill direction points North!). For standard math (y increasing North):
    dz_dy_north = -dz_dy

    grad_mag = np.hypot(dz_dx, dz_dy_north)
    slope_rad_inner = np.arctan(grad_mag)
    slope_deg_inner = np.degrees(slope_rad_inner)

    # Downhill vector is (-dz_dx, -dz_dy_north). Clockwise azimuth from North:
    # atan2(east_component, north_component) = atan2(-dz_dx, -dz_dy_north)
    aspect_rad_inner = np.arctan2(-dz_dx, -dz_dy_north)
    aspect_deg_inner = np.mod(np.degrees(aspect_rad_inner), 360.0)

    is_flat = slope_deg_inner < FLAT_SLOPE_THRESHOLD_DEG
    aspect_deg_inner = np.where(is_flat | ~valid_3x3, np.nan, aspect_deg_inner)
    northness_inner = np.where(
        np.isfinite(aspect_deg_inner), np.cos(np.radians(aspect_deg_inner)), np.nan
    )
    eastness_inner = np.where(
        np.isfinite(aspect_deg_inner), np.sin(np.radians(aspect_deg_inner)), np.nan
    )

    # Zevenbergen & Thorne (1987) quadratic coefficients on 3x3 window
    l2 = cell_size_m * cell_size_m
    d_coef = ((z4 + z6) / 2.0 - z5) / l2
    e_coef = ((z2 + z8) / 2.0 - z5) / l2
    f_coef = (-z1 + z3 + z7 - z9) / (4.0 * l2)
    g_coef = (-z4 + z6) / (2.0 * cell_size_m)
    h_coef = (z2 - z8) / (2.0 * cell_size_m)

    g2_h2 = g_coef * g_coef + h_coef * h_coef
    safe_denom = np.where(g2_h2 > 1e-12, g2_h2, np.nan)

    # Explicit sign convention:
    # Plan curvature: positive = laterally convex (ridge), negative = laterally concave (hollow)
    # Profile curvature: positive = downwardly convex (accelerating), negative = downwardly concave (decelerating)
    plan_inner = (
        -2.0
        * (
            d_coef * h_coef * h_coef
            + e_coef * g_coef * g_coef
            - f_coef * g_coef * h_coef
        )
        / safe_denom
    )
    prof_inner = (
        -2.0
        * (
            d_coef * g_coef * g_coef
            + e_coef * h_coef * h_coef
            + f_coef * g_coef * h_coef
        )
        / safe_denom
    )

    # On flat terrain (g2_h2 <= 1e-12) with valid 3x3 neighborhood, curvature is 0.0
    plan_inner = np.where(valid_3x3 & (g2_h2 <= 1e-12), 0.0, plan_inner)
    prof_inner = np.where(valid_3x3 & (g2_h2 <= 1e-12), 0.0, prof_inner)
    plan_inner = np.where(valid_3x3, plan_inner, np.nan)
    prof_inner = np.where(valid_3x3, prof_inner, np.nan)

    # TRI (Riley et al. 1999): sqrt(sum((z_i - z_5)^2))
    tri_inner = np.sqrt(
        (z1 - z5) ** 2
        + (z2 - z5) ** 2
        + (z3 - z5) ** 2
        + (z4 - z5) ** 2
        + (z6 - z5) ** 2
        + (z7 - z5) ** 2
        + (z8 - z5) ** 2
        + (z9 - z5) ** 2
    )
    tri_inner = np.where(valid_3x3, tri_inner, np.nan)

    # TPI (Weiss 2001): z_center - mean(8 neighbors)
    mean_nb = (z1 + z2 + z3 + z4 + z6 + z7 + z8 + z9) / 8.0
    tpi_inner = np.where(valid_3x3, z5 - mean_nb, np.nan)

    def _embed_3x3(inner: np.ndarray) -> np.ndarray:
        out = np.full((rows, cols), np.nan, dtype=np.float32)
        out[1:-1, 1:-1] = inner.astype(np.float32)
        return out

    # Relative relief (5x5 window max - min) without scipy
    rel_out = np.full((rows, cols), np.nan, dtype=np.float32)
    z_max = np.full((rows - 4, cols - 4), -np.inf, dtype=np.float64)
    z_min = np.full((rows - 4, cols - 4), np.inf, dtype=np.float64)
    valid_5x5 = np.ones((rows - 4, cols - 4), dtype=bool)
    for dr in range(5):
        for dc in range(5):
            win = z[dr : rows - 4 + dr, dc : cols - 4 + dc]
            valid_5x5 &= np.isfinite(win)
            z_max = np.maximum(z_max, win)
            z_min = np.minimum(z_min, win)
    rel_inner = np.where(valid_5x5, z_max - z_min, np.nan)
    rel_out[2:-2, 2:-2] = rel_inner.astype(np.float32)

    return TerrainDerivatives(
        elevation=z.astype(np.float32),
        slope_deg=_embed_3x3(np.where(valid_3x3, slope_deg_inner, np.nan)),
        aspect_deg=_embed_3x3(aspect_deg_inner),
        northness=_embed_3x3(northness_inner),
        eastness=_embed_3x3(eastness_inner),
        plan_curvature=_embed_3x3(plan_inner),
        profile_curvature=_embed_3x3(prof_inner),
        tri=_embed_3x3(tri_inner),
        tpi=_embed_3x3(tpi_inner),
        relative_relief=rel_out,
    )


# D8 neighbor offsets: E, SE, S, SW, W, NW, N, NE (codes 1..8)
_D8_OFFSETS: tuple[tuple[int, int, float], ...] = (
    (0, 1, 1.0),
    (1, 1, math.sqrt(2.0)),
    (1, 0, 1.0),
    (1, -1, math.sqrt(2.0)),
    (0, -1, 1.0),
    (-1, -1, math.sqrt(2.0)),
    (-1, 0, 1.0),
    (-1, 1, math.sqrt(2.0)),
)


def _priority_flood_fill(dem: np.ndarray, epsilon: float = 1e-4) -> np.ndarray:
    """Barnes et al. (2014) Priority-Flood depression filling with tiny gradient epsilon."""
    rows, cols = dem.shape
    filled = dem.astype(np.float64, copy=True)
    nodata_mask = ~np.isfinite(filled)
    closed = nodata_mask.copy()
    heap: list[tuple[float, int, int]] = []

    # Vectorized edge detection: perimeter + cells adjacent to nodata/sea
    edge_mask = np.zeros((rows, cols), dtype=bool)
    edge_mask[0, :] = True
    edge_mask[-1, :] = True
    edge_mask[:, 0] = True
    edge_mask[:, -1] = True
    edge_mask[1:, :] |= nodata_mask[:-1, :]
    edge_mask[:-1, :] |= nodata_mask[1:, :]
    edge_mask[:, 1:] |= nodata_mask[:, :-1]
    edge_mask[:, :-1] |= nodata_mask[:, 1:]
    edge_mask &= ~nodata_mask

    closed |= edge_mask
    er, ec = np.nonzero(edge_mask)
    ez = filled[er, ec]
    heap = list(zip(ez.tolist(), er.tolist(), ec.tolist(), strict=True))
    heapq.heapify(heap)

    # Flatten arrays for fast C-speed indexing inside Priority-Flood loop
    closed_flat = closed.ravel().tolist()
    filled_flat = filled.ravel().tolist()
    nbrs = (
        (-1, -1),
        (-1, 0),
        (-1, 1),
        (0, -1),
        (0, 1),
        (1, -1),
        (1, 0),
        (1, 1),
    )
    while heap:
        z_cur, r, c = heapq.heappop(heap)
        for dr, dc in nbrs:
            nr = r + dr
            nc = c + dc
            if 0 <= nr < rows and 0 <= nc < cols:
                nidx = nr * cols + nc
                if not closed_flat[nidx]:
                    closed_flat[nidx] = True
                    nz = filled_flat[nidx]
                    if nz <= z_cur:
                        nz = z_cur + epsilon
                        filled_flat[nidx] = nz
                    heapq.heappush(heap, (nz, nr, nc))

    return np.asarray(filled_flat, dtype=np.float64).reshape((rows, cols))


def compute_hydrological_indicators(
    dem: np.ndarray,
    slope_deg: np.ndarray,
    cell_size_m: float,
    *,
    channel_threshold_cells: int = 100,
    run_depression_fill: bool = True,
) -> HydrologicalDerivatives:
    """Compute Priority-Flood conditioned DEM, D8 flow accumulation, SCA, TWI, SPI, and drainage metrics."""
    rows, cols = dem.shape
    valid_mask = np.isfinite(dem)
    if run_depression_fill:
        cond = _priority_flood_fill(dem)
    else:
        cond = dem.astype(np.float64, copy=True)

    fill_depth = np.where(valid_mask, np.maximum(0.0, cond - dem), np.nan).astype(
        np.float32
    )
    filled_cells = int(np.sum(np.isfinite(fill_depth) & (fill_depth > 1e-5)))
    max_fill = float(np.nanmax(fill_depth)) if filled_cells > 0 else 0.0

    # Vectorized D8 steepest-descent flow direction (codes 1..8; 0 = sink/outlet/nodata)
    fdir = np.zeros((rows, cols), dtype=np.uint8)
    best_drop = np.zeros((rows, cols), dtype=np.float64)
    for code, (dr, dc, dist_mult) in enumerate(_D8_OFFSETS, start=1):
        r0 = max(0, -dr)
        r1 = rows - max(0, dr)
        c0 = max(0, -dc)
        c1 = cols - max(0, dc)
        src = cond[r0:r1, c0:c1]
        dst = cond[r0 + dr : r1 + dr, c0 + dc : c1 + dc]
        drop = (src - dst) / (dist_mult * cell_size_m)
        better = np.isfinite(src) & np.isfinite(dst) & (drop > best_drop[r0:r1, c0:c1])
        best_drop[r0:r1, c0:c1] = np.where(better, drop, best_drop[r0:r1, c0:c1])
        fdir[r0:r1, c0:c1] = np.where(better, code, fdir[r0:r1, c0:c1])

    # Exact O(N log N) D8 flow accumulation via elevation-sorted order (argsort + O(N) pass)
    # Also propagate outer-boundary contact downstream to identify UPSTREAM_COVERAGE_UNCERTAIN cells.
    acc = np.where(valid_mask, 1.0, 0.0)
    on_outer_boundary = np.zeros((rows, cols), dtype=bool)
    on_outer_boundary[0, :] = True
    on_outer_boundary[-1, :] = True
    on_outer_boundary[:, 0] = True
    on_outer_boundary[:, -1] = True
    on_outer_boundary &= valid_mask

    upstream_touches_boundary = on_outer_boundary.copy()
    flat_valid = np.flatnonzero(valid_mask)
    order = flat_valid[np.argsort(cond.ravel()[flat_valid])[::-1]]
    fdir_flat = fdir.ravel()
    acc_flat = acc.ravel()
    up_bnd_flat = upstream_touches_boundary.ravel()
    offsets_flat = [dr * cols + dc for dr, dc, _ in _D8_OFFSETS]
    for idx in order:
        code = int(fdir_flat[idx])
        if code > 0:
            nxt_idx = idx + offsets_flat[code - 1]
            acc_flat[nxt_idx] += acc_flat[idx]
            if up_bnd_flat[idx]:
                up_bnd_flat[nxt_idx] = True

    # Classify every cell into 5 explicit hydrological edge-status categories
    edge_status = np.full((rows, cols), HYDRO_EDGE_NODATA_OR_WATER, dtype=np.uint8)
    edge_status[valid_mask] = HYDRO_EDGE_INTERIOR_VALID
    edge_status[valid_mask & upstream_touches_boundary] = HYDRO_EDGE_UPSTREAM_UNCERTAIN
    edge_status[on_outer_boundary] = HYDRO_EDGE_BOUNDARY_AFFECTED
    # Interior valid cells with fdir == 0 (unresolved sink/flat not on outer edge)
    unresolved_sink = valid_mask & (~on_outer_boundary) & (fdir == 0)
    edge_status[unresolved_sink] = HYDRO_EDGE_UNRESOLVED

    edge_counts = {
        "nodata_or_water_excluded": int(
            (edge_status == HYDRO_EDGE_NODATA_OR_WATER).sum()
        ),
        "interior_valid": int((edge_status == HYDRO_EDGE_INTERIOR_VALID).sum()),
        "upstream_coverage_uncertain": int(
            (edge_status == HYDRO_EDGE_UPSTREAM_UNCERTAIN).sum()
        ),
        "boundary_affected": int((edge_status == HYDRO_EDGE_BOUNDARY_AFFECTED).sum()),
        "hydrologically_unresolved": int((edge_status == HYDRO_EDGE_UNRESOLVED).sum()),
    }

    acc_out = np.where(valid_mask, acc, np.nan).astype(np.float32)
    sca = np.where(valid_mask, acc * cell_size_m, np.nan).astype(np.float32)

    slope_rad = np.radians(slope_deg.astype(np.float64))
    tan_slope = np.tan(slope_rad)
    tan_slope_twi = np.maximum(tan_slope, TWI_MIN_TAN_SLOPE)

    twi = np.where(
        valid_mask & np.isfinite(slope_deg),
        np.log(np.maximum(sca.astype(np.float64), cell_size_m) / tan_slope_twi),
        np.nan,
    ).astype(np.float32)

    spi = np.where(
        valid_mask & np.isfinite(slope_deg),
        sca.astype(np.float64) * np.maximum(tan_slope, 0.0),
        np.nan,
    ).astype(np.float32)

    # Channel mask & vectorized two-pass chamfer distance transform (C-speed NumPy)
    channels = valid_mask & (acc >= float(channel_threshold_cells))
    channel_count = int(channels.sum())
    dist = np.full((rows, cols), np.inf, dtype=np.float32)
    dist[channels] = 0.0
    if channel_count > 0:
        d1 = np.float32(cell_size_m)
        d2 = np.float32(cell_size_m * math.sqrt(2.0))
        # Vectorized row-by-row forward pass
        for r in range(rows):
            if r > 0:
                prev = dist[r - 1]
                dist[r] = np.minimum(dist[r], prev + d1)
                dist[r, 1:] = np.minimum(dist[r, 1:], prev[:-1] + d2)
                dist[r, :-1] = np.minimum(dist[r, :-1], prev[1:] + d2)
            # Horizontal left-to-right & right-to-left scan via cumulative min
            row_arr = dist[r]
            for c in range(1, cols):
                cand = row_arr[c - 1] + d1
                if cand < row_arr[c]:
                    row_arr[c] = cand
            for c in range(cols - 2, -1, -1):
                cand = row_arr[c + 1] + d1
                if cand < row_arr[c]:
                    row_arr[c] = cand
        # Vectorized row-by-row backward pass
        for r in range(rows - 1, -1, -1):
            if r + 1 < rows:
                nxt = dist[r + 1]
                dist[r] = np.minimum(dist[r], nxt + d1)
                dist[r, 1:] = np.minimum(dist[r, 1:], nxt[:-1] + d2)
                dist[r, :-1] = np.minimum(dist[r, :-1], nxt[1:] + d2)
            row_arr = dist[r]
            for c in range(1, cols):
                cand = row_arr[c - 1] + d1
                if cand < row_arr[c]:
                    row_arr[c] = cand
            for c in range(cols - 2, -1, -1):
                cand = row_arr[c + 1] + d1
                if cand < row_arr[c]:
                    row_arr[c] = cand
    dist = np.where(valid_mask & np.isfinite(dist), dist, np.nan).astype(np.float32)

    # Drainage density via integral image over 17x17 window (km of channel per km^2)
    win_half = 8
    win_side = 2 * win_half + 1
    win_area_km2 = ((win_side * cell_size_m) ** 2) / 1_000_000.0
    ch_km = channels.astype(np.float64) * (cell_size_m / 1000.0)
    cs = np.pad(ch_km, ((1, 0), (1, 0)), mode="constant").cumsum(axis=0).cumsum(axis=1)
    dd = np.full((rows, cols), np.nan, dtype=np.float32)
    if rows > win_side and cols > win_side:
        sums = (
            cs[win_side:, win_side:]
            - cs[:-win_side, win_side:]
            - cs[win_side:, :-win_side]
            + cs[:-win_side, :-win_side]
        )
        dd_inner = (sums / win_area_km2).astype(np.float32)
        dd[win_half : rows - win_half, win_half : cols - win_half] = np.where(
            valid_mask[win_half : rows - win_half, win_half : cols - win_half],
            dd_inner,
            np.nan,
        )

    return HydrologicalDerivatives(
        conditioned_dem=cond.astype(np.float32),
        fill_depth_m=fill_depth,
        flow_direction_d8=fdir,
        flow_accumulation_cells=acc_out,
        sca_m2_per_m=sca,
        twi=twi,
        spi=spi,
        drainage_distance_m=dist,
        drainage_distance_method="two_pass_chamfer_approximate_euclidean",
        drainage_density_km_per_km2=dd,
        hydro_edge_status=edge_status,
        hydro_edge_counts=edge_counts,
        filled_cell_count=filled_cells,
        max_fill_depth_m=round(max_fill, 4),
        channel_cell_count=channel_count,
        channel_threshold_cells=channel_threshold_cells,
    )


def circular_aspect_stats(
    aspect_deg_values: np.ndarray,
) -> tuple[float | None, float | None]:
    """Return (circular_mean_deg [0, 360), circular_variance [0, 1]) for valid aspect angles."""
    valid = aspect_deg_values[np.isfinite(aspect_deg_values)]
    if valid.size == 0:
        return None, None
    rads = np.radians(valid.astype(np.float64))
    mean_sin = float(np.mean(np.sin(rads)))
    mean_cos = float(np.mean(np.cos(rads)))
    r_bar = math.hypot(mean_sin, mean_cos)
    circ_var = max(0.0, min(1.0, 1.0 - r_bar))
    mean_deg = math.degrees(math.atan2(mean_sin, mean_cos)) % 360.0
    return round(mean_deg, 4), round(circ_var, 4)


def delineate_watershed_slope_units(
    fdir: np.ndarray,
    acc: np.ndarray,
    slope_deg: np.ndarray,
    aspect_deg: np.ndarray,
    elevation: np.ndarray,
    transform: Any,
    *,
    eligible_land_mask: np.ndarray | None = None,
    water_mask: np.ndarray | None = None,
    drainage_threshold_cells: int = 400,
    min_unit_area_km2: float = 0.05,
    max_unit_area_km2: float = 5.0,
) -> tuple[np.ndarray, list[dict[str, Any]], dict[str, Any]]:
    """Delineate candidate watershed/divide valley-side slope units (alternative to r.slopeunits).

    Scientific status: CANDIDATE_RESEARCH_SLOPE_UNITS_ALTERNATIVE (NOT GRASS r.slopeunits,
    NOT accepted for production modeling without independent scientific validation).

    Performs full LS-3R raster/vector QA:
    - Cycle-safe unbounded D8 path tracing (no arbitrary `rows + cols` truncation).
    - Explicit pixel accounting (eligible land, assigned, unassigned breakdown, water, unknown).
    - Actual Shapely STRtree pairwise vector overlap area check (never assumed from raster).
    - Gap area, coverage fraction, disconnected MultiPolygon components, and raster-vs-vector
      area parity check.
    """
    from rasterio.features import shapes
    from shapely.strtree import STRtree  # type: ignore[import-untyped]

    rows, cols = fdir.shape
    cell_size_m = abs(float(transform.a))
    cell_area_km2 = (cell_size_m * cell_size_m) / 1_000_000.0
    finite_elev = np.isfinite(elevation)

    if eligible_land_mask is not None:
        valid = finite_elev & eligible_land_mask.astype(bool)
        excluded_water_px = (
            int((finite_elev & water_mask.astype(bool)).sum())
            if water_mask is not None
            else int((finite_elev & (~valid)).sum())
        )
        unknown_mask_px = int((~finite_elev).sum())
        land_mask_source = "official_wbm_land_mask"
    else:
        valid = finite_elev & (elevation > 0.0)
        excluded_water_px = int((finite_elev & (elevation <= 0.0)).sum())
        unknown_mask_px = int((~finite_elev).sum())
        land_mask_source = "fallback_elevation_gt_0m_heuristic"

    total_eligible_land_px = int(valid.sum())
    channels = valid & np.isfinite(acc) & (acc >= float(drainage_threshold_cells))

    inflow_channel_count = np.zeros((rows, cols), dtype=np.uint8)
    ch_coords = np.argwhere(channels)
    for r, c in ch_coords:
        code = int(fdir[r, c])
        if code > 0:
            dr, dc, _ = _D8_OFFSETS[code - 1]
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and channels[nr, nc]:
                inflow_channel_count[nr, nc] += 1

    basin_id = np.zeros((rows, cols), dtype=np.int32)
    next_id = 1
    for r, c in ch_coords:
        if basin_id[r, c] != 0:
            continue
        if inflow_channel_count[r, c] != 1:
            rid = next_id
            next_id += 1
            cr, cc = int(r), int(c)
            while True:
                basin_id[cr, cc] = rid
                cd = int(fdir[cr, cc])
                if cd == 0:
                    break
                dr, dc, _ = _D8_OFFSETS[cd - 1]
                nr, nc = cr + dr, cc + dc
                if not (0 <= nr < rows and 0 <= nc < cols and channels[nr, nc]):
                    break
                if inflow_channel_count[nr, nc] > 1 or basin_id[nr, nc] != 0:
                    break
                cr, cc = nr, nc

    for r, c in ch_coords:
        if basin_id[r, c] == 0:
            basin_id[r, c] = next_id
            next_id += 1

    # Cycle-safe, memoized D8 downslope tracing with NO artificial `rows + cols` truncation.
    # Negative sentinel -1 marks cells verified to drain off-grid/sink without hitting a channel.
    truncated_path_count = 0
    cycle_detected_count = 0
    drains_without_channel_px = 0
    for r in range(rows):
        for c in range(cols):
            if not valid[r, c] or basin_id[r, c] != 0:
                continue
            path: list[tuple[int, int]] = []
            visited_in_path: set[tuple[int, int]] = set()
            cr, cc = r, c
            assigned = -1
            while True:
                bid_cur = int(basin_id[cr, cc])
                if bid_cur != 0:
                    assigned = bid_cur
                    break
                if (cr, cc) in visited_in_path:
                    cycle_detected_count += 1
                    assigned = -1
                    break
                visited_in_path.add((cr, cc))
                path.append((cr, cc))
                cd = int(fdir[cr, cc])
                if cd == 0:
                    assigned = -1
                    break
                dr, dc, _ = _D8_OFFSETS[cd - 1]
                nr, nc = cr + dr, cc + dc
                if not (0 <= nr < rows and 0 <= nc < cols) or not valid[nr, nc]:
                    assigned = -1
                    break
                cr, cc = nr, nc
            for pr, pc in path:
                basin_id[pr, pc] = assigned
            if assigned == -1:
                drains_without_channel_px += len(path)

    # Split each basin into opposing valley-side slope units
    unit_raster = np.zeros((rows, cols), dtype=np.int32)
    unique_basins = np.unique(basin_id[basin_id > 0])
    below_min_basin_px = 0
    next_unit = 1
    for bid in unique_basins:
        bmask = basin_id == bid
        b_px = int(bmask.sum())
        if b_px * cell_area_km2 < min_unit_area_km2:
            below_min_basin_px += b_px
            continue
        mean_asp, _ = circular_aspect_stats(aspect_deg[bmask])
        if mean_asp is None:
            unit_raster[bmask] = next_unit
            next_unit += 1
            continue
        diff = ((aspect_deg[bmask] - mean_asp + 180.0) % 360.0) - 180.0
        side_a = np.isnan(diff) | (diff >= 0.0)
        ids = np.where(side_a, next_unit, next_unit + 1).astype(np.int32)
        unit_raster[bmask] = ids
        next_unit += 2

    geoms_by_id: dict[int, list[Polygon]] = {}
    for geom_dict, val in shapes(
        unit_raster, mask=(unit_raster > 0), transform=transform
    ):
        uid = int(val)
        poly = shape(geom_dict)
        if not poly.is_empty:
            geoms_by_id.setdefault(uid, []).append(poly)

    units: list[dict[str, Any]] = []
    sliver_count = 0
    sliver_excluded_px = 0
    invalid_geom_count = 0
    over_max_area_count = 0
    disconnected_component_count = 0
    max_area_rel_diff = 0.0
    accepted_px_total = 0
    accepted_vector_area_km2 = 0.0

    for uid, poly_list in sorted(geoms_by_id.items()):
        merged = unary_union(poly_list)
        if not merged.is_valid:
            invalid_geom_count += 1
            continue
        um = unit_raster == uid
        px_count = int(um.sum())
        raster_area_km2 = round(px_count * cell_area_km2, 6)
        if raster_area_km2 < min_unit_area_km2:
            sliver_count += 1
            sliver_excluded_px += px_count
            continue
        if raster_area_km2 > max_unit_area_km2:
            over_max_area_count += 1

        vec_area_km2 = float(merged.area) / 1_000_000.0
        rel_diff = abs(vec_area_km2 - raster_area_km2) / max(raster_area_km2, 1e-9)
        max_area_rel_diff = max(max_area_rel_diff, rel_diff)
        if merged.geom_type == "MultiPolygon":
            disconnected_component_count += 1

        accepted_px_total += px_count
        accepted_vector_area_km2 += vec_area_km2

        sl = slope_deg[um]
        sl_valid = sl[np.isfinite(sl)]
        el = elevation[um]
        el_valid = el[np.isfinite(el)]
        asp_mean, asp_circ_var = circular_aspect_stats(aspect_deg[um])

        units.append(
            {
                "unit_id": f"su_rize_v1_{uid:05d}",
                "numeric_label": uid,
                "pixel_count": px_count,
                "area_km2": raster_area_km2,
                "vector_area_km2": round(vec_area_km2, 6),
                "is_disconnected_multipolygon": merged.geom_type == "MultiPolygon",
                "elevation_min_m": round(float(el_valid.min()), 2)
                if el_valid.size
                else None,
                "elevation_mean_m": round(float(el_valid.mean()), 2)
                if el_valid.size
                else None,
                "elevation_max_m": round(float(el_valid.max()), 2)
                if el_valid.size
                else None,
                "relief_m": round(float(el_valid.max() - el_valid.min()), 2)
                if el_valid.size
                else None,
                "slope_mean_deg": round(float(sl_valid.mean()), 2)
                if sl_valid.size
                else None,
                "slope_std_deg": round(float(sl_valid.std()), 2)
                if sl_valid.size
                else None,
                "slope_max_deg": round(float(sl_valid.max()), 2)
                if sl_valid.size
                else None,
                "aspect_circular_mean_deg": asp_mean,
                "aspect_circular_variance": asp_circ_var,
                "exceeds_max_area_policy": raster_area_km2 > max_unit_area_km2,
                "geom_utm": merged,
            }
        )

    # Actual vector geometry overlap verification via Shapely STRtree (NEVER assumed from raster)
    actual_overlap_area_m2 = 0.0
    overlap_pair_count = 0
    if len(units) >= 2:
        geoms_list = [u["geom_utm"] for u in units]
        tree = STRtree(geoms_list)
        for i, g in enumerate(geoms_list):
            for j in tree.query(g, predicate="intersects"):
                jj = int(j)
                if jj <= i:
                    continue
                inter_area = float(g.intersection(geoms_list[jj]).area)
                if inter_area > 1e-3:
                    actual_overlap_area_m2 += inter_area
                    overlap_pair_count += 1

    eligible_land_area_km2 = round(total_eligible_land_px * cell_area_km2, 6)
    sliver_excluded_area_km2 = round(sliver_excluded_px * cell_area_km2, 6)
    actual_overlap_area_km2 = round(actual_overlap_area_m2 / 1_000_000.0, 6)
    gap_area_km2 = round(max(0.0, eligible_land_area_km2 - accepted_vector_area_km2), 6)
    coverage_fraction = (
        round(accepted_vector_area_km2 / eligible_land_area_km2, 6)
        if eligible_land_area_km2 > 0
        else 0.0
    )
    unassigned_px = total_eligible_land_px - accepted_px_total

    qa = {
        "method": "WATERSHED_DIVIDE_VALLEY_SIDE_HALF_BASIN",
        "scientific_status": "CANDIDATE_RESEARCH_SLOPE_UNITS_ALTERNATIVE",
        "r_slopeunits_available": False,
        "r_slopeunits_equivalent": False,
        "r_slopeunits_blocker": "GRASS GIS and Alvioli et al. (2016) r.slopeunits addon are not installed in the lean Python/CI runtime environment.",
        "land_mask_source": land_mask_source,
        "drainage_threshold_cells": drainage_threshold_cells,
        "min_unit_area_km2": min_unit_area_km2,
        "max_unit_area_km2": max_unit_area_km2,
        "total_eligible_land_pixels": total_eligible_land_px,
        "assigned_pixels": accepted_px_total,
        "unassigned_pixels": unassigned_px,
        "unassigned_breakdown": {
            "drains_to_boundary_without_channel": drains_without_channel_px,
            "below_min_basin_area": below_min_basin_px,
            "sliver_excluded": sliver_excluded_px,
            "path_truncated": truncated_path_count,
            "cycle_detected": cycle_detected_count,
        },
        "excluded_water_pixels": excluded_water_px,
        "unknown_mask_pixels": unknown_mask_px,
        "accepted_unit_count": len(units),
        "sliver_filtered_count": sliver_count,
        "sliver_excluded_area_km2": sliver_excluded_area_km2,
        "over_max_area_count": over_max_area_count,
        "invalid_geometry_count": invalid_geom_count,
        "topological_overlap_count": overlap_pair_count,
        "actual_vector_overlap_area_km2": actual_overlap_area_km2,
        "eligible_land_area_km2": eligible_land_area_km2,
        "accepted_vector_area_km2": round(accepted_vector_area_km2, 6),
        "gap_area_km2": gap_area_km2,
        "coverage_fraction": coverage_fraction,
        "disconnected_component_count": disconnected_component_count,
        "unit_area_consistency_max_rel_diff": round(max_area_rel_diff, 6),
        "raster_vector_parity_passed": (
            invalid_geom_count == 0
            and actual_overlap_area_km2 == 0.0
            and max_area_rel_diff < 1e-3
        ),
    }
    return unit_raster, units, qa
