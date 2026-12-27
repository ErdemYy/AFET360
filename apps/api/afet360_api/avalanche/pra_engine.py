"""AVALANCHE-4: Physically Informed Potential Release Areas (PRA) & Static Susceptibility Engine.

Strictly enforces:
- Separation of 4 research product types:
  TERRAIN_ONLY_RELEASE_CANDIDATE, POTENTIAL_RELEASE_AREA_CANDIDATE,
  STATIC_AVALANCHE_SUSCEPTIBILITY, INSUFFICIENT_DATA_UNASSESSED.
- Explicit non-equivalence guards:
  PRA_IS_RESEARCH_CANDIDATE_ONLY, STATIC_SUSCEPTIBILITY_IS_NOT_EVENT_PROBABILITY,
  is_calibrated_probability=False, is_eaws_danger_scale=False,
  official_avalanche_warning=False, operational_avalanche_forecast=False.
- True 3D surface-normal Vector Ruggedness Measure (VRM; Sappington et al., 2007) — never renamed TRI.
- Terrain openness (Yokoyama et al., 2002) and static topographic Winstral Sx wind-shelter scenarios
  (Winstral et al., 2002) — never presented as current daily wind loading.
- Versioned binary & fuzzy slope membership filters (Broad 25-60, Standard 28-55, Core 30-50 deg).
- Native 10m ESA WorldCover aggregation with uncalibrated research attenuation (never hard-masking
  all forest as zero release; zero silent default or weight redistribution when missing).
- AV-3R 1991-2020 ERA5-Land snow climatological envelope (never physical 30m downscaling or daily stability).
- 5 explicit PRA scenarios (A..E) with strict missingness policy and no silent weight redistribution.
- Deterministic 4/8-neighbor connected components & polygonization with planimetric vs surface area.
- Empirical validation readiness gate: RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE when no verified
  release polygons exist (zero fabricated ROC-AUC / accuracy / F1).
"""

from __future__ import annotations

from collections import deque
from hashlib import sha256
import math
from typing import Any, Literal

import numpy as np
import rasterio.features
from pyproj import Geod
from pydantic import BaseModel, ConfigDict, Field, model_validator
from shapely.geometry import shape as shp_shape, mapping  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]

PRA_METHOD_VERSION: str = "av4r.pra_susceptibility.v2"
_WGS84_GEOD = Geod(ellps="WGS84")

ProductCategory = Literal[
    "CONTINUOUS_TERRAIN_RESEARCH_SCORE",
    "PHYSICAL_SLOPE_ELIGIBILITY",
    "TERRAIN_ONLY_RELEASE_CANDIDATE",
    "POTENTIAL_RELEASE_AREA_CANDIDATE",
    "STATIC_AVALANCHE_SUSCEPTIBILITY",
    "INSUFFICIENT_DATA_UNASSESSED",
]

SusceptibilityResearchClass = Literal[
    "VERY_LOW_RESEARCH_SCORE",
    "LOW_RESEARCH_SCORE",
    "MODERATE_RESEARCH_SCORE",
    "HIGH_RESEARCH_SCORE",
    "VERY_HIGH_RESEARCH_SCORE",
    "UNASSESSED",
]

FuzzyCombinationRule = Literal[
    "WEIGHTED_LINEAR_SUM",
    "FUZZY_GAMMA",
    "FUZZY_AND_MIN",
]

WindShelterStatus = Literal[
    "STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY",
    "WIND_SHELTER_PROCESSING_NOT_READY",
]


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class PraLiteratureReference(_StrictModel):
    ref_id: str
    authors: str
    year: int
    title: str
    journal: str
    doi: str
    scope_used_in_av4: str
    inspection_level: Literal["METADATA_AND_METHOD_FORMULATION_VERIFIED"] = (
        "METADATA_AND_METHOD_FORMULATION_VERIFIED"
    )
    validated_as_official_turkiye_threshold: Literal[False] = False


PRA_LITERATURE_REGISTRY: tuple[PraLiteratureReference, ...] = (
    PraLiteratureReference(
        ref_id="buhler_2018_nhess",
        authors="Bühler, Y., von Rickenbach, D., Stoffel, A., Margreth, S., Stoffel, L., & Christen, M.",
        year=2018,
        title="Automated snow avalanche release area delineation – validation of existing algorithms and proposition of a new object-based approach for large-scale hazard indication mapping",
        journal="Natural Hazards and Earth System Sciences (NHESS), 18(12), 3235–3251",
        doi="10.5194/nhess-18-3235-2018",
        scope_used_in_av4="Slope, curvature, ruggedness, forest context and fuzzy PRA conceptual framework (parameterized as uncalibrated research set for Turkiye).",
    ),
    PraLiteratureReference(
        ref_id="buhler_2013_nhess",
        authors="Bühler, Y., Kumar, S., Veitinger, J., Christen, M., Stoffel, A., & Snehmani",
        year=2013,
        title="Automated identification of potential snow avalanche release areas based on digital elevation models",
        journal="Natural Hazards and Earth System Sciences (NHESS), 13(5), 1321–1335",
        doi="10.5194/nhess-13-1321-2013",
        scope_used_in_av4="DEM-based slope (28–55 deg) and curvature release-area filtering rationale.",
    ),
    PraLiteratureReference(
        ref_id="sykes_2022_nhess",
        authors="Sykes, J., Haegeli, P., & Bühler, Y.",
        year=2022,
        title="Automated snow avalanche release area delineation in data-sparse, remote, and forested regions",
        journal="Natural Hazards and Earth System Sciences (NHESS), 22, 3247–3270",
        doi="10.5194/nhess-22-3247-2022",
        scope_used_in_av4="Fuzzy membership parameterization, data-sparse remote mountain PRA and forest attenuation context.",
    ),
    PraLiteratureReference(
        ref_id="sappington_2007_vrm",
        authors="Sappington, J. M., Longshore, K. M., & Thompson, D. B.",
        year=2007,
        title="Quantifying Landscape Ruggedness for Animal Habitat Analysis: A Case Study Using Bighorn Sheep in the Mojave Desert",
        journal="The Journal of Wildlife Management, 71(5), 1419–1426",
        doi="10.2193/2005-723",
        scope_used_in_av4="Exact 3D unit surface normal Vector Ruggedness Measure (VRM = 1 - |R|/n), strictly separated from TRI.",
    ),
    PraLiteratureReference(
        ref_id="riley_1999_tri",
        authors="Riley, S. J., DeGloria, S. D., & Elliot, R.",
        year=1999,
        title="A Terrain Ruggedness Index that Quantifies Topographic Heterogeneity",
        journal="Intermountain Journal of Sciences, 5(1–4), 23–27",
        doi="N/A (Intermountain Journal of Sciences 5(1-4):23-27)",
        scope_used_in_av4="Elevation-difference Terrain Ruggedness Index (TRI) from AV-1R, kept distinct from VRM.",
    ),
    PraLiteratureReference(
        ref_id="winstral_2002_sx",
        authors="Winstral, A., Elder, K., & Davis, R. E.",
        year=2002,
        title="Spatial Snow Modeling of Wind-Redistributed Snow Using Terrain-Based Parameters",
        journal="Journal of Hydrometeorology, 3(5), 524–538",
        doi="10.1175/1525-7541(2002)003<0524:SSMOWR>2.0.CO;2",
        scope_used_in_av4="Static directional topographic wind-shelter Sx index formulation (search distance, azimuth sector, boundary handling); NOT current daily wind loading.",
    ),
    PraLiteratureReference(
        ref_id="bebi_2009_forest",
        authors="Bebi, P., Kulakowski, D., & Rixen, C.",
        year=2009,
        title="Snow avalanche disturbances in forest ecosystems—State of research and implications for management",
        journal="Forest Ecology and Management, 257(9), 1883–1892",
        doi="10.1016/j.foreco.2009.01.045",
        scope_used_in_av4="Physical context of forest cover attenuation without claiming WorldCover tree-cover class equals canopy density or full release prevention.",
    ),
)


class SlopeFuzzyParams(_StrictModel):
    param_set_id: str
    label: Literal["BROAD", "STANDARD", "CORE"]
    binary_min_deg: float = Field(gt=0.0, lt=90.0)
    binary_max_deg: float = Field(gt=0.0, lt=90.0)
    fuzzy_low_zero_deg: float = Field(gt=0.0, lt=90.0)
    fuzzy_low_full_deg: float = Field(gt=0.0, lt=90.0)
    fuzzy_high_full_deg: float = Field(gt=0.0, lt=90.0)
    fuzzy_high_zero_deg: float = Field(gt=0.0, lt=90.0)
    method_version: str = PRA_METHOD_VERSION
    calibration_status: Literal["RESEARCH_PARAMETER_SET_NOT_CALIBRATED"] = (
        "RESEARCH_PARAMETER_SET_NOT_CALIBRATED"
    )
    is_calibrated_probability: Literal[False] = False
    literature_ref_ids: tuple[str, ...] = ("buhler_2018_nhess", "sykes_2022_nhess")

    @model_validator(mode="after")
    def _check_ordering(self) -> SlopeFuzzyParams:
        if not (self.binary_min_deg < self.binary_max_deg):
            raise ValueError("binary_min_deg must be strictly less than binary_max_deg")
        if not (
            self.fuzzy_low_zero_deg
            < self.fuzzy_low_full_deg
            < self.fuzzy_high_full_deg
            < self.fuzzy_high_zero_deg
        ):
            raise ValueError(
                "Invalid fuzzy slope parameters: require low_zero < low_full < high_full < high_zero"
            )
        return self


SLOPE_PARAMETER_SETS: dict[str, SlopeFuzzyParams] = {
    "BROAD": SlopeFuzzyParams(
        param_set_id="slope_broad_25_60_v1",
        label="BROAD",
        binary_min_deg=25.0,
        binary_max_deg=60.0,
        fuzzy_low_zero_deg=22.0,
        fuzzy_low_full_deg=28.0,
        fuzzy_high_full_deg=48.0,
        fuzzy_high_zero_deg=62.0,
    ),
    "STANDARD": SlopeFuzzyParams(
        param_set_id="slope_standard_28_55_v1",
        label="STANDARD",
        binary_min_deg=28.0,
        binary_max_deg=55.0,
        fuzzy_low_zero_deg=25.0,
        fuzzy_low_full_deg=30.0,
        fuzzy_high_full_deg=45.0,
        fuzzy_high_zero_deg=60.0,
    ),
    "CORE": SlopeFuzzyParams(
        param_set_id="slope_core_30_50_v1",
        label="CORE",
        binary_min_deg=30.0,
        binary_max_deg=50.0,
        fuzzy_low_zero_deg=28.0,
        fuzzy_low_full_deg=32.0,
        fuzzy_high_full_deg=43.0,
        fuzzy_high_zero_deg=52.0,
    ),
}


class PraScenarioDefinition(_StrictModel):
    scenario_id: str
    scenario_code: Literal["A", "B", "C", "D", "E"]
    product_category: ProductCategory
    required_variables: tuple[str, ...]
    optional_variables: tuple[str, ...] = ()
    weights: dict[str, float]
    combination_rule: FuzzyCombinationRule
    fuzzy_gamma: float | None = Field(default=None, ge=0.0, le=1.0)
    pra_candidate_threshold: float = Field(default=0.50, gt=0.0, lt=1.0)
    slope_param_set_label: Literal["BROAD", "STANDARD", "CORE"] = "STANDARD"
    requires_physical_slope_gate: Literal[True] = True
    missingness_policy: Literal["STRICT_NO_SILENT_WEIGHT_REDISTRIBUTION"] = (
        "STRICT_NO_SILENT_WEIGHT_REDISTRIBUTION"
    )
    calibration_status: Literal["RESEARCH_PARAMETER_SET_NOT_CALIBRATED"] = (
        "RESEARCH_PARAMETER_SET_NOT_CALIBRATED"
    )
    method_version: str = PRA_METHOD_VERSION
    scientific_rationale: str


PRA_SCENARIO_REGISTRY: tuple[PraScenarioDefinition, ...] = (
    PraScenarioDefinition(
        scenario_id="TERRAIN_SLOPE_BASELINE",
        scenario_code="A",
        product_category="TERRAIN_ONLY_RELEASE_CANDIDATE",
        required_variables=("slope_deg",),
        weights={"slope": 1.0},
        combination_rule="WEIGHTED_LINEAR_SUM",
        pra_candidate_threshold=0.50,
        scientific_rationale="Slope-only topographic baseline (Standard 28–55 deg fuzzy membership) isolating pure slope geometry.",
    ),
    PraScenarioDefinition(
        scenario_id="TERRAIN_MULTIVARIATE",
        scenario_code="B",
        product_category="TERRAIN_ONLY_RELEASE_CANDIDATE",
        required_variables=("slope_deg", "plan_curvature", "profile_curvature", "vrm", "local_relief_m"),
        weights={"slope": 0.55, "vrm": 0.25, "curvature": 0.12, "relief": 0.08},
        combination_rule="WEIGHTED_LINEAR_SUM",
        pra_candidate_threshold=0.50,
        scientific_rationale="Multivariate topography integrating slope, 3D surface-normal VRM ruggedness, plan/profile curvature, and local relief.",
    ),
    PraScenarioDefinition(
        scenario_id="TERRAIN_LAND_COVER_CONTEXT",
        scenario_code="C",
        product_category="POTENTIAL_RELEASE_AREA_CANDIDATE",
        required_variables=(
            "slope_deg",
            "plan_curvature",
            "profile_curvature",
            "vrm",
            "local_relief_m",
            "worldcover_valid_fraction",
            "worldcover_tree_fraction",
        ),
        weights={"slope": 0.45, "vrm": 0.20, "curvature": 0.10, "relief": 0.05, "forest": 0.20},
        combination_rule="WEIGHTED_LINEAR_SUM",
        pra_candidate_threshold=0.50,
        scientific_rationale="Multivariate terrain with ESA WorldCover 10m tree-cover attenuation (uncalibrated research scenario; strictly UNASSESSED where WorldCover is missing).",
    ),
    PraScenarioDefinition(
        scenario_id="TERRAIN_CLIMATOLOGICAL_SNOW_CONTEXT",
        scenario_code="D",
        product_category="POTENTIAL_RELEASE_AREA_CANDIDATE",
        required_variables=(
            "slope_deg",
            "plan_curvature",
            "profile_curvature",
            "vrm",
            "local_relief_m",
            "era5_jfm_swe_mm",
        ),
        weights={"slope": 0.45, "vrm": 0.20, "curvature": 0.10, "relief": 0.05, "snow_climate": 0.20},
        combination_rule="WEIGHTED_LINEAR_SUM",
        pra_candidate_threshold=0.50,
        scientific_rationale="Multivariate terrain with AV-3R 1991–2020 conservative ERA5-Land climatological snow envelope (excludes snow-free coastal/low-altitude cliffs).",
    ),
    PraScenarioDefinition(
        scenario_id="FULL_ELIGIBLE_PHYSICAL_RESEARCH_SCENARIO",
        scenario_code="E",
        product_category="POTENTIAL_RELEASE_AREA_CANDIDATE",
        required_variables=(
            "slope_deg",
            "plan_curvature",
            "profile_curvature",
            "vrm",
            "local_relief_m",
            "worldcover_valid_fraction",
            "worldcover_tree_fraction",
            "era5_jfm_swe_mm",
        ),
        weights={
            "slope": 0.40,
            "vrm": 0.18,
            "curvature": 0.08,
            "relief": 0.04,
            "forest": 0.15,
            "snow_climate": 0.15,
        },
        combination_rule="WEIGHTED_LINEAR_SUM",
        pra_candidate_threshold=0.50,
        scientific_rationale="Full eligible physical research scenario evaluated ONLY where DEM derivatives, native 10m WorldCover, and ERA5-Land snow climatology are all valid.",
    ),
)


def compute_vrm_3d_normals(
    slope_deg: np.ndarray,
    aspect_deg: np.ndarray,
    *,
    window_size: int = 3,
) -> np.ndarray:
    """Compute Sappington et al. (2007) Vector Ruggedness Measure (VRM) via 3D unit surface normals.

    - Strictly distinct from TRI (elevation difference).
    - Flat terrain (slope == 0) has well-defined unit normal (0, 0, 1) even when aspect is NaN.
    - Non-finite slope or incomplete neighborhood (border/nodata) yields NaN (never zero-filled).
    - Output lies strictly in [0.0, 1.0].
    """
    if window_size < 3 or window_size % 2 == 0:
        raise ValueError("window_size must be an odd integer >= 3")
    sl = np.asarray(slope_deg, dtype=np.float64)
    asp = np.asarray(aspect_deg, dtype=np.float64)
    if sl.shape != asp.shape:
        raise ValueError("slope_deg and aspect_deg must share identical shape")

    sl_valid = np.isfinite(sl) & (sl >= 0.0) & (sl <= 90.0)
    is_flat = sl_valid & (sl <= 1e-6)
    sl_rad = np.where(sl_valid, np.deg2rad(sl), np.nan)
    asp_rad = np.where(is_flat, 0.0, np.where(np.isfinite(asp), np.deg2rad(asp), np.nan))

    valid = sl_valid & (is_flat | np.isfinite(asp_rad))
    nx = np.where(valid, np.sin(sl_rad) * np.sin(asp_rad), 0.0)
    ny = np.where(valid, np.sin(sl_rad) * np.cos(asp_rad), 0.0)
    nz = np.where(valid, np.cos(sl_rad), 0.0)
    v_cnt = valid.astype(np.float64)

    def _box_sum(arr: np.ndarray, k: int) -> np.ndarray:
        """Exact k x k window sum with zero-padding via 2D summed-area table (pure NumPy)."""
        h, w = arr.shape
        r = k // 2
        padded = np.pad(arr, ((r, r), (r, r)), mode="constant", constant_values=0.0)
        cs = np.zeros((padded.shape[0] + 1, padded.shape[1] + 1), dtype=np.float64)
        cs[1:, 1:] = np.cumsum(np.cumsum(padded, axis=0), axis=1)
        return cs[k : k + h, k : k + w] - cs[0:h, k : k + w] - cs[k : k + h, 0:w] + cs[0:h, 0:w]

    n_expected = float(window_size * window_size)
    sx = _box_sum(nx, window_size)
    sy = _box_sum(ny, window_size)
    sz = _box_sum(nz, window_size)
    cnt = _box_sum(v_cnt, window_size)

    r_mag = np.sqrt(sx * sx + sy * sy + sz * sz)
    complete = cnt >= (n_expected - 1e-6)
    vrm = np.full(sl.shape, np.nan, dtype=np.float64)
    vrm[complete] = np.clip(1.0 - (r_mag[complete] / cnt[complete]), 0.0, 1.0)
    return vrm


def compute_terrain_openness(
    dem_m: np.ndarray,
    dx_m: float,
    dy_m: float,
    *,
    radius_px: int = 3,
) -> np.ndarray:
    """Compute positive topographic openness (Yokoyama et al., 2002) in degrees across 8 azimuths.

    Border pixels within radius_px or neighborhoods with nodata yield NaN.
    """
    z = np.asarray(dem_m, dtype=np.float64)
    h, w = z.shape
    out = np.full((h, w), np.nan, dtype=np.float64)
    if h <= 2 * radius_px or w <= 2 * radius_px:
        return out

    dirs = [
        (-1, 0), (-1, 1), (0, 1), (1, 1),
        (1, 0), (1, -1), (0, -1), (-1, -1),
    ]
    r0, r1 = radius_px, h - radius_px
    c0, c1 = radius_px, w - radius_px
    z_center = z[r0:r1, c0:c1]
    valid_all = np.isfinite(z_center).copy()
    zenith_sum = np.zeros_like(z_center, dtype=np.float64)

    for dr, dc in dirs:
        max_slope_tan = np.full_like(z_center, -np.inf, dtype=np.float64)
        for step in range(1, radius_px + 1):
            dist = math.hypot(step * dc * dx_m, step * dr * dy_m)
            zn = z[r0 + dr * step : r1 + dr * step, c0 + dc * step : c1 + dc * step]
            valid_all &= np.isfinite(zn)
            slope_tan = (zn - z_center) / dist
            np.maximum(max_slope_tan, slope_tan, out=max_slope_tan)
        zenith_deg = 90.0 - np.rad2deg(np.arctan(max_slope_tan))
        zenith_sum += zenith_deg

    mean_zenith = zenith_sum / 8.0
    out[r0:r1, c0:c1] = np.where(valid_all, mean_zenith, np.nan)
    return out


def compute_winstral_sx(
    dem_m: np.ndarray,
    dx_m: float,
    dy_m: float,
    *,
    wind_azimuth_deg: float = 270.0,
    max_search_dist_m: float = 300.0,
    sector_half_angle_deg: float = 15.0,
) -> dict[str, Any]:
    """Compute static Winstral et al. (2002) upwind terrain shelter index Sx (degrees).

    Positive Sx => sheltered (higher terrain upwind); negative Sx => wind-exposed.
    Strictly a static topographic shelter scenario for a reference wind direction,
    NEVER current daily wind loading. Pixels whose upwind search ray exits DEM or hits NaN yield NaN.
    """
    z = np.asarray(dem_m, dtype=np.float64)
    h, w = z.shape
    step_m = min(dx_m, dy_m)
    n_steps = max(1, int(round(max_search_dist_m / step_m)))
    sx_out = np.full((h, w), np.nan, dtype=np.float64)

    rays_deg = (
        (wind_azimuth_deg - sector_half_angle_deg) % 360.0,
        wind_azimuth_deg % 360.0,
        (wind_azimuth_deg + sector_half_angle_deg) % 360.0,
    )
    pad = n_steps + 1
    if h <= 2 * pad or w <= 2 * pad:
        return {
            "status": "WIND_SHELTER_PROCESSING_NOT_READY",
            "reason": "DEM_WINDOW_SMALLER_THAN_SEARCH_DISTANCE",
            "wind_azimuth_deg": wind_azimuth_deg,
            "max_search_dist_m": max_search_dist_m,
            "sx_deg": sx_out,
        }

    r0, r1 = pad, h - pad
    c0, c1 = pad, w - pad
    z_center = z[r0:r1, c0:c1]
    valid_all = np.isfinite(z_center).copy()
    ray_sum = np.zeros_like(z_center, dtype=np.float64)

    for az in rays_deg:
        az_rad = math.radians(az)
        # Geographic azimuth: 0=North (-row), 90=East (+col), 180=South (+row), 270=West (-col)
        dc_unit = math.sin(az_rad)
        dr_unit = -math.cos(az_rad)
        max_slope = np.full_like(z_center, -np.inf, dtype=np.float64)
        for s in range(1, n_steps + 1):
            dr = int(round(dr_unit * s))
            dc = int(round(dc_unit * s))
            if dr == 0 and dc == 0:
                continue
            dist = math.hypot(dc * dx_m, dr * dy_m)
            zn = z[r0 + dr : r1 + dr, c0 + dc : c1 + dc]
            valid_all &= np.isfinite(zn)
            ang = np.rad2deg(np.arctan((zn - z_center) / dist))
            max_slope = np.maximum(max_slope, ang)
        ray_sum += max_slope

    sx_out[r0:r1, c0:c1] = np.where(valid_all, ray_sum / len(rays_deg), np.nan)
    return {
        "status": "STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY",
        "wind_azimuth_deg": wind_azimuth_deg,
        "sector_half_angle_deg": sector_half_angle_deg,
        "max_search_dist_m": max_search_dist_m,
        "n_steps": n_steps,
        "is_current_wind_loading": False,
        "sx_deg": sx_out,
    }


def compute_slope_binary_and_fuzzy(
    slope_deg: np.ndarray,
    params: SlopeFuzzyParams,
) -> dict[str, np.ndarray]:
    """Compute separate binary slope candidate mask and fuzzy slope membership [0, 1]."""
    sl = np.asarray(slope_deg, dtype=np.float64)
    valid = np.isfinite(sl) & (sl >= 0.0) & (sl <= 90.0)

    binary = valid & (sl >= params.binary_min_deg) & (sl <= params.binary_max_deg)

    fuzzy = np.full(sl.shape, np.nan, dtype=np.float64)
    v_sl = sl[valid]
    mu = np.zeros_like(v_sl, dtype=np.float64)
    # Ramp up
    up = (v_sl > params.fuzzy_low_zero_deg) & (v_sl < params.fuzzy_low_full_deg)
    mu[up] = (v_sl[up] - params.fuzzy_low_zero_deg) / (
        params.fuzzy_low_full_deg - params.fuzzy_low_zero_deg
    )
    # Plateau
    plat = (v_sl >= params.fuzzy_low_full_deg) & (v_sl <= params.fuzzy_high_full_deg)
    mu[plat] = 1.0
    # Ramp down
    dn = (v_sl > params.fuzzy_high_full_deg) & (v_sl < params.fuzzy_high_zero_deg)
    mu[dn] = (params.fuzzy_high_zero_deg - v_sl[dn]) / (
        params.fuzzy_high_zero_deg - params.fuzzy_high_full_deg
    )
    fuzzy[valid] = np.clip(mu, 0.0, 1.0)
    return {"binary_mask": binary, "fuzzy_membership": fuzzy, "valid_mask": valid}


def compute_vrm_fuzzy_membership(
    vrm: np.ndarray,
    *,
    smooth_full: float = 0.005,
    rough_zero: float = 0.030,
) -> np.ndarray:
    """Fuzzy membership for 3D VRM ruggedness: smooth-to-moderate slopes favor slab continuity."""
    if not (0.0 <= smooth_full < rough_zero <= 1.0):
        raise ValueError("Require 0 <= smooth_full < rough_zero <= 1")
    arr = np.asarray(vrm, dtype=np.float64)
    valid = np.isfinite(arr) & (arr >= 0.0) & (arr <= 1.0)
    out = np.full(arr.shape, np.nan, dtype=np.float64)
    v = arr[valid]
    mu = np.where(
        v <= smooth_full,
        1.0,
        np.where(v >= rough_zero, 0.0, (rough_zero - v) / (rough_zero - smooth_full)),
    )
    out[valid] = np.clip(mu, 0.0, 1.0)
    return out


def compute_curvature_fuzzy_membership(
    plan_curv: np.ndarray,
    profile_curv: np.ndarray,
    *,
    abs_limit: float = 0.025,
) -> np.ndarray:
    """Fuzzy membership for plan/profile curvature (m^-1): avoids extreme jagged ridges/gullies.

    Preserves NaN on flat terrain or nodata (never zero-fills undefined curvature!).
    """
    if abs_limit <= 0.0:
        raise ValueError("abs_limit must be positive")
    pc = np.asarray(plan_curv, dtype=np.float64)
    prc = np.asarray(profile_curv, dtype=np.float64)
    valid = np.isfinite(pc) & np.isfinite(prc)
    out = np.full(pc.shape, np.nan, dtype=np.float64)
    mag = 0.5 * (np.abs(pc[valid]) + np.abs(prc[valid]))
    # Smooth planar to gently convex/concave slopes -> high membership; extreme sharp curvature -> lower
    mu = np.clip(1.0 - (mag / abs_limit), 0.15, 1.0)
    out[valid] = mu
    return out


def compute_relief_fuzzy_membership(
    local_relief_m: np.ndarray,
    *,
    low_m: float = 15.0,
    full_m: float = 60.0,
) -> np.ndarray:
    """Fuzzy membership for local relief (m) over 3x3 window: favors sustained mountain slope relief."""
    if not (0.0 <= low_m < full_m):
        raise ValueError("Require 0 <= low_m < full_m")
    arr = np.asarray(local_relief_m, dtype=np.float64)
    valid = np.isfinite(arr) & (arr >= 0.0)
    out = np.full(arr.shape, np.nan, dtype=np.float64)
    v = arr[valid]
    mu = np.where(
        v <= low_m,
        0.2,
        np.where(v >= full_m, 1.0, 0.2 + 0.8 * (v - low_m) / (full_m - low_m)),
    )
    out[valid] = np.clip(mu, 0.0, 1.0)
    return out


def compute_forest_attenuation_membership(
    tree_cover_fraction: np.ndarray,
    valid_land_cover_fraction: np.ndarray,
    *,
    attenuation_alpha: float = 0.60,
    min_valid_lc_fraction: float = 0.50,
) -> np.ndarray:
    """Uncalibrated research forest attenuation membership from native 10m WorldCover tree fraction.

    - Never hard-masks all forested terrain to 0 (attenuation_alpha < 1.0 by default).
    - Where valid_land_cover_fraction < min_valid_lc_fraction (missing WorldCover), returns NaN
      (NEVER fills silent default!).
    """
    if not (0.0 <= attenuation_alpha <= 1.0):
        raise ValueError("attenuation_alpha must lie in [0, 1]")
    tf = np.asarray(tree_cover_fraction, dtype=np.float64)
    vf = np.asarray(valid_land_cover_fraction, dtype=np.float64)
    valid = (
        np.isfinite(tf)
        & np.isfinite(vf)
        & (vf >= min_valid_lc_fraction)
        & (tf >= 0.0)
        & (tf <= 1.0)
    )
    out = np.full(tf.shape, np.nan, dtype=np.float64)
    out[valid] = np.clip(1.0 - attenuation_alpha * tf[valid], 0.0, 1.0)
    return out


def compute_snow_climate_envelope_membership(
    jfm_swe_mm: np.ndarray,
    *,
    swe_zero_mm: float = 2.0,
    swe_full_mm: float = 35.0,
) -> np.ndarray:
    """Climatological snow-support fuzzy envelope from AV-3R 1991-2020 ERA5-Land JFM SWE [mm].

    Missing snow data stays NaN (never treated as zero snow!).
    Coarse ~9 km ERA5-Land is macro-climatological envelope ONLY, NOT 30m physical downscaling.
    """
    if not (0.0 <= swe_zero_mm < swe_full_mm):
        raise ValueError("Require 0 <= swe_zero_mm < swe_full_mm")
    arr = np.asarray(jfm_swe_mm, dtype=np.float64)
    valid = np.isfinite(arr) & (arr >= 0.0)
    out = np.full(arr.shape, np.nan, dtype=np.float64)
    v = arr[valid]
    mu = np.where(
        v <= swe_zero_mm,
        0.0,
        np.where(v >= swe_full_mm, 1.0, (v - swe_zero_mm) / (swe_full_mm - swe_zero_mm)),
    )
    out[valid] = np.clip(mu, 0.0, 1.0)
    return out


def check_geospatial_grid_parity(
    grid_metadata: dict[str, dict[str, Any]],
    *,
    required_keys: list[str] | tuple[str, ...],
    tol: float = 1e-9,
) -> dict[str, Any]:
    """Fail-closed geospatial grid parity check (CRS, affine transform, shape, extent).

    Never accepts shape equality alone when CRS, origin, resolution, or transform differ.
    """
    if not required_keys:
        raise ValueError("required_keys must be non-empty for grid parity check")
    missing_meta = [k for k in required_keys if k not in grid_metadata]
    if missing_meta:
        raise ValueError(f"Missing geospatial grid metadata for layers: {missing_meta}")

    ref_key = required_keys[0]
    ref = grid_metadata[ref_key]
    ref_crs = str(ref.get("crs", "")).strip()
    ref_shape = tuple(ref.get("shape", ()))
    ref_tr = ref.get("transform")
    if not ref_crs or not ref_shape or ref_tr is None:
        raise ValueError(f"Incomplete geospatial metadata for reference layer '{ref_key}'")
    ref_tr_vals = tuple(float(v) for v in ref_tr)[:6]
    if len(ref_tr_vals) != 6 or not all(math.isfinite(v) for v in ref_tr_vals):
        raise ValueError(f"Invalid affine transform for reference layer '{ref_key}'")

    for k in required_keys[1:]:
        cur = grid_metadata[k]
        cur_crs = str(cur.get("crs", "")).strip()
        cur_shape = tuple(cur.get("shape", ()))
        cur_tr = cur.get("transform")
        if cur_crs != ref_crs:
            raise ValueError(f"CRS mismatch between '{ref_key}' ({ref_crs}) and '{k}' ({cur_crs})")
        if cur_shape != ref_shape:
            raise ValueError(
                f"Shape mismatch between '{ref_key}' ({ref_shape}) and '{k}' ({cur_shape})"
            )
        if cur_tr is None:
            raise ValueError(f"Missing affine transform for layer '{k}'")
        cur_tr_vals = tuple(float(v) for v in cur_tr)[:6]
        if len(cur_tr_vals) != 6 or not all(math.isfinite(v) for v in cur_tr_vals):
            raise ValueError(f"Invalid affine transform for layer '{k}'")
        if any(abs(a - b) > tol for a, b in zip(ref_tr_vals, cur_tr_vals, strict=True)):
            raise ValueError(
                f"Affine transform mismatch between '{ref_key}' ({ref_tr_vals}) and '{k}' ({cur_tr_vals})"
            )

    fp = sha256(repr((ref_crs, tuple(round(v, 9) for v in ref_tr_vals), ref_shape)).encode()).hexdigest()
    return {
        "grid_parity_verified": True,
        "crs": ref_crs,
        "shape": ref_shape,
        "transform": ref_tr_vals,
        "grid_fingerprint": fp,
    }


def combine_fuzzy_memberships(
    memberships: dict[str, np.ndarray],
    weights: dict[str, float],
    *,
    rule: FuzzyCombinationRule = "WEIGHTED_LINEAR_SUM",
    gamma: float = 0.80,
    pra_candidate_threshold: float | None = None,
    grid_metadata: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Combine required fuzzy membership layers with fail-closed validation and STRICT missingness.

    - Fail-closed checks: finite non-negative weights summing to 1.0, finite memberships in [0, 1]
      (NaN = missing/UNASSESSED; inf/-inf/<0/>1 raise ValueError), finite gamma in [0, 1],
      finite threshold in (0, 1) if given, and geospatial grid parity when grid_metadata is supplied.
    - ZERO silent weight redistribution: if ANY required layer is NaN at a pixel,
      the combined score is NaN (INSUFFICIENT_DATA_UNASSESSED).
    - Output `score` is strictly CONTINUOUS_TERRAIN_RESEARCH_SCORE — never a PRA candidate without
      passing the physical slope gate via `evaluate_pra_candidate_gate()`.
    """
    req_keys = list(weights.keys())
    if not req_keys:
        raise ValueError("weights must be non-empty")
    missing_keys = [k for k in req_keys if k not in memberships]
    if missing_keys:
        raise ValueError(f"Missing required membership layers: {missing_keys}")

    for k, w in weights.items():
        if not isinstance(w, (int, float)) or isinstance(w, bool) or not math.isfinite(float(w)):
            raise ValueError(f"Weight for '{k}' must be finite, got {w!r}")
        if float(w) < 0.0:
            raise ValueError(f"Weight for '{k}' must be non-negative, got {w!r}")

    w_sum = sum(float(weights[k]) for k in req_keys)
    if not math.isfinite(w_sum) or abs(w_sum - 1.0) > 1e-6:
        raise ValueError(f"weights must sum to 1.0, got {w_sum}")

    if not isinstance(gamma, (int, float)) or isinstance(gamma, bool) or not math.isfinite(float(gamma)):
        raise ValueError(f"gamma must be finite, got {gamma!r}")
    if not (0.0 <= float(gamma) <= 1.0):
        raise ValueError(f"gamma must lie in [0, 1], got {gamma!r}")

    if pra_candidate_threshold is not None:
        if (
            not isinstance(pra_candidate_threshold, (int, float))
            or isinstance(pra_candidate_threshold, bool)
            or not math.isfinite(float(pra_candidate_threshold))
            or not (0.0 < float(pra_candidate_threshold) < 1.0)
        ):
            raise ValueError(
                f"pra_candidate_threshold must be finite and in (0, 1), got {pra_candidate_threshold!r}"
            )

    parity_info: dict[str, Any] | None = None
    if grid_metadata is not None:
        parity_info = check_geospatial_grid_parity(grid_metadata, required_keys=req_keys)

    ref_shape = np.asarray(memberships[req_keys[0]]).shape
    valid_all = np.ones(ref_shape, dtype=bool)
    arrays: dict[str, np.ndarray] = {}
    for k in req_keys:
        a = np.asarray(memberships[k], dtype=np.float64)
        if a.shape != ref_shape:
            raise ValueError(f"Layer {k} shape {a.shape} != {ref_shape}")
        if parity_info is not None and a.shape != parity_info["shape"]:
            raise ValueError(
                f"Layer {k} array shape {a.shape} != grid_metadata shape {parity_info['shape']}"
            )
        not_nan = ~np.isnan(a)
        if np.any(not_nan & ~np.isfinite(a)):
            raise ValueError(f"Layer '{k}' contains non-finite (+/-inf) membership values")
        if np.any(not_nan & ((a < 0.0) | (a > 1.0))):
            bad_min = float(np.nanmin(a))
            bad_max = float(np.nanmax(a))
            raise ValueError(
                f"Layer '{k}' contains out-of-range membership values outside [0, 1] "
                f"(min={bad_min}, max={bad_max})"
            )
        arrays[k] = a
        valid_all &= not_nan

    score = np.full(ref_shape, np.nan, dtype=np.float64)
    if not np.any(valid_all):
        return {
            "product_category": "CONTINUOUS_TERRAIN_RESEARCH_SCORE",
            "score": score,
            "valid_mask": valid_all,
            "grid_parity": parity_info,
        }

    if rule == "WEIGHTED_LINEAR_SUM":
        acc = np.zeros(int(valid_all.sum()), dtype=np.float64)
        for k in req_keys:
            acc += float(weights[k]) * arrays[k][valid_all]
        score[valid_all] = np.clip(acc, 0.0, 1.0)
    elif rule == "FUZZY_AND_MIN":
        stack = np.stack([arrays[k][valid_all] for k in req_keys], axis=0)
        score[valid_all] = np.min(stack, axis=0)
    elif rule == "FUZZY_GAMMA":
        stack = np.stack([arrays[k][valid_all] for k in req_keys], axis=0)
        prod_and = np.prod(stack, axis=0)
        prod_or = 1.0 - np.prod(1.0 - stack, axis=0)
        score[valid_all] = np.clip((prod_and ** (1.0 - float(gamma))) * (prod_or ** float(gamma)), 0.0, 1.0)
    else:
        raise ValueError(f"Unsupported fuzzy combination rule: {rule}")

    return {
        "product_category": "CONTINUOUS_TERRAIN_RESEARCH_SCORE",
        "score": score,
        "valid_mask": valid_all,
        "grid_parity": parity_info,
    }


def evaluate_pra_candidate_gate(
    slope_deg: np.ndarray,
    slope_params: SlopeFuzzyParams,
    combined_score: np.ndarray,
    combined_valid_mask: np.ndarray,
    *,
    pra_candidate_threshold: float = 0.50,
    slope_gate_mode: Literal["BINARY_PHYSICAL_RANGE", "FUZZY_POSITIVE_BAND"] = "BINARY_PHYSICAL_RANGE",
) -> dict[str, Any]:
    """Enforce mandatory physical slope eligibility gate separating three distinct products:

    1. CONTINUOUS_TERRAIN_RESEARCH_SCORE: unmasked continuous research score [0, 1] on valid inputs.
    2. PHYSICAL_SLOPE_ELIGIBILITY: physical slope gate mask (explicitly separating binary range
       [binary_min_deg, binary_max_deg] from fuzzy positive support (fuzzy_low_zero, fuzzy_high_zero)).
    3. POTENTIAL_RELEASE_AREA_CANDIDATE: strictly requires ALL of:
       - combined_valid_mask (all scenario required inputs present — no silent redistribution),
       - physical_slope_eligibility (flat/gentle/cliff terrain NEVER becomes PRA even if other
         memberships equal 1.0),
       - slope_fuzzy_membership > 0.0,
       - combined_score >= pra_candidate_threshold.
    """
    if not math.isfinite(pra_candidate_threshold) or not (0.0 < pra_candidate_threshold < 1.0):
        raise ValueError(
            f"pra_candidate_threshold must be finite and in (0, 1), got {pra_candidate_threshold!r}"
        )
    sl = np.asarray(slope_deg, dtype=np.float64)
    sc = np.asarray(combined_score, dtype=np.float64)
    vm = np.asarray(combined_valid_mask, dtype=bool)
    if sl.shape != sc.shape or sl.shape != vm.shape:
        raise ValueError(
            f"Shape mismatch in PRA gate: slope={sl.shape}, score={sc.shape}, valid={vm.shape}"
        )

    sl_res = compute_slope_binary_and_fuzzy(sl, slope_params)
    binary_eligible = sl_res["binary_mask"]
    fuzzy_slope = sl_res["fuzzy_membership"]
    fuzzy_positive = sl_res["valid_mask"] & np.isfinite(fuzzy_slope) & (fuzzy_slope > 0.0)

    if slope_gate_mode == "BINARY_PHYSICAL_RANGE":
        physical_slope_eligible = binary_eligible & fuzzy_positive
    elif slope_gate_mode == "FUZZY_POSITIVE_BAND":
        physical_slope_eligible = fuzzy_positive
    else:
        raise ValueError(f"Unsupported slope_gate_mode: {slope_gate_mode}")

    score_above_threshold = vm & np.isfinite(sc) & (sc >= pra_candidate_threshold)
    pra_candidate_mask = score_above_threshold & physical_slope_eligible
    suppressed_by_slope_gate = score_above_threshold & (~physical_slope_eligible)

    return {
        "continuous_score_product": "CONTINUOUS_TERRAIN_RESEARCH_SCORE",
        "slope_eligibility_product": "PHYSICAL_SLOPE_ELIGIBILITY",
        "pra_candidate_product": "POTENTIAL_RELEASE_AREA_CANDIDATE",
        "slope_param_set_id": slope_params.param_set_id,
        "slope_gate_mode": slope_gate_mode,
        "binary_slope_eligible_mask": binary_eligible,
        "fuzzy_slope_positive_mask": fuzzy_positive,
        "physical_slope_eligible_mask": physical_slope_eligible,
        "pra_candidate_mask": pra_candidate_mask,
        "suppressed_by_slope_gate_mask": suppressed_by_slope_gate,
        "suppressed_pixel_count": int(suppressed_by_slope_gate.sum()),
    }


def classify_static_susceptibility_score(
    score: np.ndarray,
) -> dict[str, Any]:
    """Classify continuous static susceptibility research score [0, 1] into 5 research classes + UNASSESSED.

    Strictly NOT EAWS Level 1-5 avalanche danger scale and NOT event probability.
    """
    arr = np.asarray(score, dtype=np.float64)
    valid = np.isfinite(arr)
    cls = np.zeros(arr.shape, dtype=np.uint8)  # 0 = UNASSESSED
    cls[valid & (arr < 0.20)] = 1  # VERY_LOW_RESEARCH_SCORE
    cls[valid & (arr >= 0.20) & (arr < 0.40)] = 2  # LOW_RESEARCH_SCORE
    cls[valid & (arr >= 0.40) & (arr < 0.60)] = 3  # MODERATE_RESEARCH_SCORE
    cls[valid & (arr >= 0.60) & (arr < 0.80)] = 4  # HIGH_RESEARCH_SCORE
    cls[valid & (arr >= 0.80)] = 5  # VERY_HIGH_RESEARCH_SCORE

    labels = {
        0: "UNASSESSED",
        1: "VERY_LOW_RESEARCH_SCORE",
        2: "LOW_RESEARCH_SCORE",
        3: "MODERATE_RESEARCH_SCORE",
        4: "HIGH_RESEARCH_SCORE",
        5: "VERY_HIGH_RESEARCH_SCORE",
    }
    counts = {name: int((cls == code).sum()) for code, name in labels.items()}
    return {
        "class_array": cls,
        "class_pixel_counts": counts,
        "class_thresholds_version": "av4.static_classes.v1",
        "is_eaws_danger_scale": False,
        "is_event_probability": False,
    }


def extract_pra_candidate_polygons_with_inventory(
    candidate_mask: np.ndarray,
    score_array: np.ndarray,
    slope_deg: np.ndarray,
    elevation_m: np.ndarray,
    *,
    transform: Any,
    pixel_area_m2: float,
    tile_id: str,
    scenario_id: str,
    source_raster_revision: str = "av1r.terrain.v1r",
    crs: str = "EPSG:4326",
    connectivity: Literal[4, 8] = 8,
    min_patch_area_m2: float = 10_000.0,
    max_polygons: int = 500,
    window_col_off: int = 0,
    window_row_off: int = 0,
    dem_tile_width: int | None = None,
    dem_tile_height: int | None = None,
) -> dict[str, Any]:
    """Extract exact raster-polygonized POTENTIAL_RELEASE_AREA_CANDIDATE polygons + full inventory metadata.

    AV-4R geometric hardening:
    - ZERO convex_hull approximation: uses exact GDAL/rasterio.features.shapes raster polygonization
      for ALL components regardless of pixel count, preserving cell boundaries, interior voids/holes,
      concave shapes, and MultiPolygons.
    - Separates pixel_mask_planimetric_area_m2, surface_area_m2 (planimetric / cos(slope)), and
      polygon_geodesic_area_m2 (WGS84 ellipsoid geodesic area of polygon geometry).
    - Separates touches_pilot_aoi_boundary vs touches_dem_tile_boundary, sets
      geometry_is_spatially_truncated and cross_tile_reconciliation_status.
    - Reports exact component truncation accounting: total_component_count,
      minimum_area_eligible_count, persisted_component_count, truncated_component_count,
      retained_area_fraction.
    """
    mask = np.asarray(candidate_mask, dtype=bool)
    sc = np.asarray(score_array, dtype=np.float64)
    sl = np.asarray(slope_deg, dtype=np.float64)
    el = np.asarray(elevation_m, dtype=np.float64)
    h, w = mask.shape
    min_pixels = max(1, int(math.ceil(min_patch_area_m2 / pixel_area_m2)))

    tile_w = dem_tile_width if dem_tile_width is not None else w
    tile_h = dem_tile_height if dem_tile_height is not None else h

    # Deterministic connected-component labeling via BFS
    labels = np.zeros((h, w), dtype=np.int32)
    nbrs = (
        ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
        if connectivity == 8
        else ((-1, 0), (0, -1), (0, 1), (1, 0))
    )

    comp_pixels: dict[int, tuple[np.ndarray, np.ndarray]] = {}
    next_label = 1
    true_rows, true_cols = np.where(mask)
    for sr, sc_i in zip(true_rows.tolist(), true_cols.tolist(), strict=True):
        if labels[sr, sc_i] != 0:
            continue
        q: deque[tuple[int, int]] = deque([(sr, sc_i)])
        labels[sr, sc_i] = next_label
        comp_r: list[int] = []
        comp_c: list[int] = []
        while q:
            cr, cc = q.popleft()
            comp_r.append(cr)
            comp_c.append(cc)
            for dr, dc in nbrs:
                nr, nc = cr + dr, cc + dc
                if 0 <= nr < h and 0 <= nc < w and mask[nr, nc] and labels[nr, nc] == 0:
                    labels[nr, nc] = next_label
                    q.append((nr, nc))
        comp_pixels[next_label] = (
            np.array(comp_r, dtype=np.int32),
            np.array(comp_c, dtype=np.int32),
        )
        next_label += 1

    total_component_count = len(comp_pixels)

    # Keep only labels meeting min_pixels for raster polygonization
    eligible_labels = {
        lbl for lbl, (rr, _cc) in comp_pixels.items() if rr.size >= min_pixels
    }
    minimum_area_eligible_count = len(eligible_labels)

    # Exact raster polygonization in one vectorized GDAL pass over eligible component labels!
    geoms_by_label: dict[int, list[Any]] = {lbl: [] for lbl in eligible_labels}
    if eligible_labels:
        elig_label_arr = np.where(np.isin(labels, list(eligible_labels)), labels, 0).astype(np.int32)
        for geom_dict, val in rasterio.features.shapes(
            elig_label_arr,
            mask=elig_label_arr > 0,
            connectivity=connectivity,
            transform=transform,
        ):
            lbl_int = int(val)
            if lbl_int in geoms_by_label:
                geoms_by_label[lbl_int].append(shp_shape(geom_dict))

    all_eligible_candidates: list[dict[str, Any]] = []
    for lbl in sorted(eligible_labels):
        abs_r, abs_c = comp_pixels[lbl]
        px_cnt = int(abs_r.size)
        planimetric_m2 = px_cnt * pixel_area_m2
        sub_sl = sl[abs_r, abs_c]
        sub_sc = sc[abs_r, abs_c]
        sub_el = el[abs_r, abs_c]
        cos_sl = np.maximum(np.cos(np.deg2rad(np.clip(sub_sl, 0.0, 85.0))), 0.087)
        surface_m2 = float(np.sum(pixel_area_m2 / cos_sl))

        touches_pilot_aoi_boundary = bool(
            (abs_r == 0).any()
            or (abs_r == h - 1).any()
            or (abs_c == 0).any()
            or (abs_c == w - 1).any()
        )
        tile_r = abs_r + window_row_off
        tile_c = abs_c + window_col_off
        touches_dem_tile_boundary = bool(
            (tile_r == 0).any()
            or (tile_r == tile_h - 1).any()
            or (tile_c == 0).any()
            or (tile_c == tile_w - 1).any()
        )
        geometry_is_spatially_truncated = bool(
            touches_pilot_aoi_boundary or touches_dem_tile_boundary
        )
        if touches_dem_tile_boundary:
            recon_status = "TRUNCATED_AT_DEM_TILE_BOUNDARY_RECONCILIATION_PENDING"
        elif touches_pilot_aoi_boundary:
            recon_status = "TRUNCATED_AT_PILOT_AOI_BOUNDARY_RECONCILIATION_PENDING"
        else:
            recon_status = "INTERNAL_COMPLETE_WITHIN_WINDOW"

        parts = geoms_by_label[lbl]
        geom = unary_union(parts) if len(parts) > 1 else parts[0]
        if not geom.is_valid:
            geom = geom.buffer(0)

        # Count interior holes across Polygon or MultiPolygon
        if geom.geom_type == "Polygon":
            hole_count = len(geom.interiors)
        elif geom.geom_type == "MultiPolygon":
            hole_count = sum(len(poly.interiors) for poly in geom.geoms)
        else:
            hole_count = 0

        # Exact WGS84 geodesic polygon area (m^2)
        geod_area_signed, _geod_perim = _WGS84_GEOD.geometry_area_perimeter(geom)
        polygon_geodesic_area_m2 = abs(float(geod_area_signed))
        area_discrepancy_pct = (
            round(100.0 * (polygon_geodesic_area_m2 - planimetric_m2) / planimetric_m2, 3)
            if planimetric_m2 > 0
            else 0.0
        )

        geom_geojson = mapping(geom)
        geom_sha = sha256(
            repr((round(planimetric_m2, 2), geom.wkt)).encode("utf-8")
        ).hexdigest()

        c_lon = float(geom.centroid.x)
        c_lat = float(geom.centroid.y)
        cid_raw = f"{tile_id}|{scenario_id}|{connectivity}|{round(c_lon, 5)}|{round(c_lat, 5)}|{px_cnt}"
        candidate_id = f"av4pra_{sha256(cid_raw.encode('utf-8')).hexdigest()[:16]}"

        all_eligible_candidates.append(
            {
                "candidate_id": candidate_id,
                "record_type": "POTENTIAL_RELEASE_AREA_CANDIDATE",
                "tile_id": tile_id,
                "scenario_id": scenario_id,
                "method_version": PRA_METHOD_VERSION,
                "source_raster_revision": source_raster_revision,
                "crs": crs,
                "geometry_type": str(geom.geom_type),
                "polygonization_method": "EXACT_RASTER_POLYGONIZATION_RASTERIO_SHAPES",
                "convex_hull_used": False,
                "interior_hole_count": hole_count,
                "connectivity": connectivity,
                "min_patch_area_m2": min_patch_area_m2,
                "pixel_count": px_cnt,
                "planimetric_area_m2": round(planimetric_m2, 2),
                "polygon_geodesic_area_m2": round(polygon_geodesic_area_m2, 2),
                "polygon_vs_pixel_area_diff_pct": area_discrepancy_pct,
                "surface_area_m2": round(surface_m2, 2),
                "mean_susceptibility_score": round(float(np.nanmean(sub_sc)), 4),
                "max_susceptibility_score": round(float(np.nanmax(sub_sc)), 4),
                "mean_slope_deg": round(float(np.nanmean(sub_sl)), 2),
                "mean_elevation_m": round(float(np.nanmean(sub_el)), 1),
                "max_elevation_m": round(float(np.nanmax(sub_el)), 1),
                "centroid_lon": round(c_lon, 6),
                "centroid_lat": round(c_lat, 6),
                "touches_tile_boundary": touches_dem_tile_boundary,
                "touches_pilot_aoi_boundary": touches_pilot_aoi_boundary,
                "touches_dem_tile_boundary": touches_dem_tile_boundary,
                "geometry_is_spatially_truncated": geometry_is_spatially_truncated,
                "cross_tile_reconciliation_status": recon_status,
                "geometry_valid": bool(geom.is_valid),
                "geometry_sha256": geom_sha,
                "geometry_geojson": geom_geojson,
                "is_historical_release_polygon": False,
                "is_calibrated_probability": False,
            }
        )

    # Sort deterministically by descending planimetric area then candidate_id
    all_eligible_candidates.sort(key=lambda x: (-x["planimetric_area_m2"], x["candidate_id"]))
    persisted = all_eligible_candidates[:max_polygons]
    truncated_component_count = max(0, minimum_area_eligible_count - len(persisted))
    total_eligible_area = sum(c["planimetric_area_m2"] for c in all_eligible_candidates)
    retained_area = sum(c["planimetric_area_m2"] for c in persisted)
    retained_area_fraction = (
        round(retained_area / total_eligible_area, 6) if total_eligible_area > 0 else 1.0
    )

    return {
        "candidates": persisted,
        "inventory": {
            "total_component_count": total_component_count,
            "minimum_area_eligible_count": minimum_area_eligible_count,
            "persisted_component_count": len(persisted),
            "truncated_component_count": truncated_component_count,
            "retained_area_fraction": retained_area_fraction,
            "max_polygons_limit": max_polygons,
            "min_patch_area_m2": min_patch_area_m2,
            "connectivity": connectivity,
            "polygonization_method": "EXACT_RASTER_POLYGONIZATION_RASTERIO_SHAPES",
        },
    }


def extract_pra_candidate_polygons(
    candidate_mask: np.ndarray,
    score_array: np.ndarray,
    slope_deg: np.ndarray,
    elevation_m: np.ndarray,
    *,
    transform: Any,
    pixel_area_m2: float,
    tile_id: str,
    scenario_id: str,
    source_raster_revision: str = "av1r.terrain.v1r",
    crs: str = "EPSG:4326",
    connectivity: Literal[4, 8] = 8,
    min_patch_area_m2: float = 10_000.0,
    max_polygons: int = 500,
    window_col_off: int = 0,
    window_row_off: int = 0,
    dem_tile_width: int | None = None,
    dem_tile_height: int | None = None,
) -> list[dict[str, Any]]:
    """Return persisted exact-polygonized POTENTIAL_RELEASE_AREA_CANDIDATE records."""
    res = extract_pra_candidate_polygons_with_inventory(
        candidate_mask,
        score_array,
        slope_deg,
        elevation_m,
        transform=transform,
        pixel_area_m2=pixel_area_m2,
        tile_id=tile_id,
        scenario_id=scenario_id,
        source_raster_revision=source_raster_revision,
        crs=crs,
        connectivity=connectivity,
        min_patch_area_m2=min_patch_area_m2,
        max_polygons=max_polygons,
        window_col_off=window_col_off,
        window_row_off=window_row_off,
        dem_tile_width=dem_tile_width,
        dem_tile_height=dem_tile_height,
    )
    return list(res["candidates"])


def evaluate_empirical_validation_readiness(
    canonical_events: list[dict[str, Any]],
) -> dict[str, Any]:
    """Fail-closed empirical validation readiness gate per Section 27.

    Never computes ROC-AUC, accuracy, or F1 from settlement centroids or impact coordinates.
    """
    verified_release_polygons = [
        e for e in canonical_events if e.get("geometry_type") == "RELEASE_POLYGON"
    ]
    if not verified_release_polygons:
        return {
            "validation_status": "RELEASE_AREA_EMPIRICAL_VALIDATION_NOT_AVAILABLE",
            "verified_release_polygon_count": 0,
            "total_canonical_events_evaluated": len(canonical_events),
            "roc_auc": None,
            "accuracy": None,
            "f1_score": None,
            "settlement_coordinates_used_as_release_labels": False,
            "reason": (
                "AV-2R historical inventory contains 0 verified RELEASE_POLYGON geometries "
                "(only settlement centroids and province-level records). Quantitative release "
                "classification skill metrics (ROC-AUC/accuracy/F1) are strictly suppressed."
            ),
        }
    return {
        "validation_status": "RELEASE_POLYGONS_PRESENT_PENDING_INDEPENDENT_PROTOCOL",
        "verified_release_polygon_count": len(verified_release_polygons),
        "total_canonical_events_evaluated": len(canonical_events),
        "roc_auc": None,
        "accuracy": None,
        "f1_score": None,
        "settlement_coordinates_used_as_release_labels": False,
        "reason": "Independent spatial-temporal validation protocol required.",
    }


def sample_era5_on_dem_grid_strict(
    era5_values: np.ndarray,
    era5_lats: np.ndarray,
    era5_lons: np.ndarray,
    dem_transform: Any,
    dem_shape: tuple[int, int],
    *,
    era5_valid_domain_mask: np.ndarray | None = None,
) -> dict[str, Any]:
    """Sample coarse ERA5-Land grid onto DEM pixel centers with EXPLICIT out-of-domain masking.

    NEVER clamps out-of-domain coordinates to the nearest edge cell (np.clip is strictly prohibited).
    Any DEM pixel center outside [min_lat - half_dlat, max_lat + half_dlat] or
    [min_lon - half_dlon, max_lon + half_dlon] — or falling on a non-Turkiye / sea cell in
    `era5_valid_domain_mask` — receives NaN and `out_of_domain_mask = True`.
    """
    nrows, ncols = dem_shape
    lats = np.asarray(era5_lats, dtype=np.float64)
    lons = np.asarray(era5_lons, dtype=np.float64)
    vals = np.asarray(era5_values, dtype=np.float64)
    if vals.shape != (len(lats), len(lons)):
        raise ValueError(f"ERA5 values shape {vals.shape} != ({len(lats)}, {len(lons)})")
    if len(lats) < 2 or len(lons) < 2:
        raise ValueError("ERA5 grid must have at least 2 lat and 2 lon points")

    dlat = float(lats[1] - lats[0])  # typically -0.1 (descending)
    dlon = float(lons[1] - lons[0])  # typically +0.1 (ascending)
    half_dlat = abs(dlat) * 0.5
    half_dlon = abs(dlon) * 0.5

    row_lats = float(dem_transform.f) + (np.arange(nrows, dtype=np.float64) + 0.5) * float(dem_transform.e)
    col_lons = float(dem_transform.c) + (np.arange(ncols, dtype=np.float64) + 0.5) * float(dem_transform.a)

    lat_min, lat_max = float(np.min(lats)) - half_dlat, float(np.max(lats)) + half_dlat
    lon_min, lon_max = float(np.min(lons)) - half_dlon, float(np.max(lons)) + half_dlon

    in_lat = (row_lats >= lat_min - 1e-12) & (row_lats <= lat_max + 1e-12)
    in_lon = (col_lons >= lon_min - 1e-12) & (col_lons <= lon_max + 1e-12)

    i_lat_raw = np.round((row_lats - lats[0]) / dlat).astype(np.int64)
    i_lon_raw = np.round((col_lons - lons[0]) / dlon).astype(np.int64)
    in_lat &= (i_lat_raw >= 0) & (i_lat_raw < len(lats))
    in_lon &= (i_lon_raw >= 0) & (i_lon_raw < len(lons))

    i_lat_safe = np.where(in_lat, i_lat_raw, 0)
    i_lon_safe = np.where(in_lon, i_lon_raw, 0)

    out_vals = vals[np.ix_(i_lat_safe, i_lon_safe)].copy()
    in_bounds_2d = np.outer(in_lat, in_lon)
    out_of_bounds_2d = ~in_bounds_2d

    if era5_valid_domain_mask is not None:
        dom = np.asarray(era5_valid_domain_mask, dtype=bool)
        if dom.shape != vals.shape:
            raise ValueError(f"era5_valid_domain_mask shape {dom.shape} != {vals.shape}")
        in_domain_2d = in_bounds_2d & dom[np.ix_(i_lat_safe, i_lon_safe)]
    else:
        in_domain_2d = in_bounds_2d

    out_vals[~in_domain_2d] = np.nan
    return {
        "values": out_vals,
        "in_domain_mask": in_domain_2d,
        "out_of_bounds_mask": out_of_bounds_2d,
        "out_of_bounds_pixel_count": int(out_of_bounds_2d.sum()),
        "out_of_domain_pixel_count": int((~in_domain_2d).sum()),
        "clamping_used": False,
    }


def check_worldcover_dem_grid_parity(
    wc_crs: str,
    wc_transform: Any,
    dem_crs: str,
    dem_transform: Any,
    *,
    tol: float = 1e-6,
) -> dict[str, Any]:
    """Verify whether WorldCover and DEM grids satisfy exact 3x3 native block parity.

    Exact 3x3 block aggregation is ONLY valid if CRS matches, both transforms are unrotated,
    resolution ratio is exactly 3.0 in X and Y, and DEM pixel edges fall on exact WorldCover
    pixel edges (integer offset).
    """
    wc_a, wc_b, wc_c, wc_d, wc_e, wc_f = (float(v) for v in tuple(wc_transform)[:6])
    dm_a, dm_b, dm_c, dm_d, dm_e, dm_f = (float(v) for v in tuple(dem_transform)[:6])

    crs_match = str(wc_crs).strip() == str(dem_crs).strip()
    unrotated = (
        abs(wc_b) <= tol and abs(wc_d) <= tol and abs(dm_b) <= tol and abs(dm_d) <= tol
    )
    ratio_x = abs(dm_a / wc_a) if abs(wc_a) > 0 else float("nan")
    ratio_y = abs(dm_e / wc_e) if abs(wc_e) > 0 else float("nan")
    ratio_is_3 = (
        math.isfinite(ratio_x)
        and math.isfinite(ratio_y)
        and abs(ratio_x - 3.0) <= tol
        and abs(ratio_y - 3.0) <= tol
    )
    off_x = (dm_c - wc_c) / wc_a if abs(wc_a) > 0 else float("nan")
    off_y = (dm_f - wc_f) / wc_e if abs(wc_e) > 0 else float("nan")
    origin_aligned = (
        math.isfinite(off_x)
        and math.isfinite(off_y)
        and abs(off_x - round(off_x)) <= tol
        and abs(off_y - round(off_y)) <= tol
    )
    exact_3x3_parity = bool(crs_match and unrotated and ratio_is_3 and origin_aligned)
    return {
        "exact_3x3_parity": exact_3x3_parity,
        "crs_match": crs_match,
        "unrotated": unrotated,
        "resolution_ratio_x": round(ratio_x, 6) if math.isfinite(ratio_x) else None,
        "resolution_ratio_y": round(ratio_y, 6) if math.isfinite(ratio_y) else None,
        "origin_offset_wc_px_x": round(off_x, 6) if math.isfinite(off_x) else None,
        "origin_offset_wc_px_y": round(off_y, 6) if math.isfinite(off_y) else None,
        "recommended_method": (
            "EXACT_NATIVE_3X3_BLOCK"
            if exact_3x3_parity
            else "CONSERVATIVE_AREA_WEIGHTED_CLASS_AGGREGATION"
        ),
    }


def _build_1d_conservative_overlap_weights(
    src_edges: np.ndarray,
    dst_edges: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute exact 1D interval overlap weights between ascending source and destination edges.

    Returns sparse COO arrays (dst_idx, src_idx, frac_of_dst_cell) where for each destination
    interval i, sum_j frac[i, j] equals the exact fraction of dst interval i covered by src_edges.
    """
    n_dst = len(dst_edges) - 1
    n_src = len(src_edges) - 1
    dst_lo = dst_edges[:-1]
    dst_hi = dst_edges[1:]
    dst_w = dst_hi - dst_lo

    # Find overlapping source index range [j0, j1) for each destination cell
    j0 = np.searchsorted(src_edges, dst_lo, side="right") - 1
    j1 = np.searchsorted(src_edges, dst_hi, side="left")
    j0 = np.clip(j0, 0, n_src)
    j1 = np.clip(j1, 0, n_src)

    counts = np.maximum(0, j1 - j0)
    total = int(counts.sum())
    if total == 0:
        return (
            np.empty(0, dtype=np.int32),
            np.empty(0, dtype=np.int32),
            np.empty(0, dtype=np.float64),
        )

    dst_idx = np.repeat(np.arange(n_dst, dtype=np.int32), counts)
    # Vectorized segment offset calculation
    starts = np.repeat(j0, counts)
    seg_cum = np.cumsum(counts)
    seg_base = np.repeat(seg_cum - counts, counts)
    src_idx = (starts + (np.arange(total, dtype=np.int64) - seg_base)).astype(np.int32)

    ov_lo = np.maximum(dst_lo[dst_idx], src_edges[src_idx])
    ov_hi = np.minimum(dst_hi[dst_idx], src_edges[src_idx + 1])
    ov_len = np.maximum(0.0, ov_hi - ov_lo)
    weights = ov_len / dst_w[dst_idx]
    keep = weights > 1e-12
    return dst_idx[keep], src_idx[keep], weights[keep]


def aggregate_worldcover_conservative(
    wc_array: np.ndarray,
    wc_transform: Any,
    dem_transform: Any,
    dem_shape: tuple[int, int],
    *,
    known_classes: tuple[int, ...] = (10, 20, 30, 40, 50, 60, 70, 80, 90, 95, 100),
) -> dict[str, Any]:
    """Exact separable conservative area-weighted aggregation of categorical WorldCover onto DEM grid.

    Works for ANY unrotated resolution ratio (including Copernicus GLO-30 1/3600 deg vs WorldCover
    1/12000 deg = 10/3 ratio with 0.5-pixel origin shift) without nearest-neighbor resampling.
    Preserves class area fractions exactly to float64 precision.
    """
    h_dem, w_dem = dem_shape
    h_wc, w_wc = wc_array.shape

    # Ascending X (lon) edges
    wc_x = float(wc_transform.c) + np.arange(w_wc + 1, dtype=np.float64) * float(wc_transform.a)
    dm_x = float(dem_transform.c) + np.arange(w_dem + 1, dtype=np.float64) * float(dem_transform.a)

    # North-up rasters have negative e -> negate y so edges are strictly ascending
    wc_y_neg = -(float(wc_transform.f) + np.arange(h_wc + 1, dtype=np.float64) * float(wc_transform.e))
    dm_y_neg = -(float(dem_transform.f) + np.arange(h_dem + 1, dtype=np.float64) * float(dem_transform.e))

    r_dst, r_src, r_w = _build_1d_conservative_overlap_weights(wc_y_neg, dm_y_neg)
    c_dst, c_src, c_w = _build_1d_conservative_overlap_weights(wc_x, dm_x)

    def _agg_binary(mask_2d: np.ndarray) -> np.ndarray:
        """Exact separable matrix product W_r @ mask_2d @ W_c.T using np.add.at."""
        # Step 1: aggregate along rows -> (h_dem, w_wc)
        tmp = np.zeros((h_dem, w_wc), dtype=np.float64)
        if r_dst.size > 0:
            np.add.at(tmp, r_dst, mask_2d[r_src, :] * r_w[:, None])
        # Step 2: aggregate along cols -> (h_dem, w_dem)
        out = np.zeros((h_dem, w_dem), dtype=np.float64)
        if c_dst.size > 0:
            np.add.at(out.T, c_dst, tmp[:, c_src].T * c_w[:, None])
        return out

    lut = np.zeros(256, dtype=np.uint8)
    lut[list(known_classes)] = 1
    valid_wc = lut[wc_array].astype(np.float64)
    valid_frac = np.clip(_agg_binary(valid_wc), 0.0, 1.0)
    unknown_frac = np.clip(1.0 - valid_frac, 0.0, 1.0)

    def _cls_frac(cls_val: int) -> np.ndarray:
        raw_area = _agg_binary((wc_array == cls_val).astype(np.float64))
        out = np.full((h_dem, w_dem), np.nan, dtype=np.float32)
        ok = valid_frac > 1e-6
        out[ok] = np.clip(raw_area[ok] / valid_frac[ok], 0.0, 1.0).astype(np.float32)
        return out

    return {
        "tree_frac": _cls_frac(10),
        "grass_frac": _cls_frac(30),
        "bare_frac": _cls_frac(60),
        "snow_ice_frac": _cls_frac(70),
        "valid_frac": valid_frac.astype(np.float32),
        "unknown_frac": unknown_frac.astype(np.float32),
        "aggregation_method": "CONSERVATIVE_AREA_WEIGHTED_CLASS_AGGREGATION",
    }
