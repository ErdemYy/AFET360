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
from pydantic import BaseModel, ConfigDict, Field, model_validator
from shapely.geometry import MultiPoint, Polygon, mapping  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]

PRA_METHOD_VERSION: str = "av4.pra_susceptibility.v1"

ProductCategory = Literal[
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


def combine_fuzzy_memberships(
    memberships: dict[str, np.ndarray],
    weights: dict[str, float],
    *,
    rule: FuzzyCombinationRule = "WEIGHTED_LINEAR_SUM",
    gamma: float = 0.80,
) -> dict[str, np.ndarray]:
    """Combine required fuzzy membership layers with STRICT missingness policy.

    ZERO silent weight redistribution: if ANY required layer is NaN at a pixel,
    the combined score is NaN (INSUFFICIENT_DATA_UNASSESSED).
    """
    req_keys = list(weights.keys())
    if not req_keys:
        raise ValueError("weights must be non-empty")
    missing_keys = [k for k in req_keys if k not in memberships]
    if missing_keys:
        raise ValueError(f"Missing required membership layers: {missing_keys}")
    w_sum = sum(weights.values())
    if abs(w_sum - 1.0) > 1e-6:
        raise ValueError(f"weights must sum to 1.0, got {w_sum}")

    ref_shape = np.asarray(memberships[req_keys[0]]).shape
    valid_all = np.ones(ref_shape, dtype=bool)
    arrays: dict[str, np.ndarray] = {}
    for k in req_keys:
        a = np.asarray(memberships[k], dtype=np.float64)
        if a.shape != ref_shape:
            raise ValueError(f"Layer {k} shape {a.shape} != {ref_shape}")
        arrays[k] = a
        valid_all &= np.isfinite(a) & (a >= 0.0) & (a <= 1.0)

    score = np.full(ref_shape, np.nan, dtype=np.float64)
    if not np.any(valid_all):
        return {"score": score, "valid_mask": valid_all}

    if rule == "WEIGHTED_LINEAR_SUM":
        acc = np.zeros(int(valid_all.sum()), dtype=np.float64)
        for k in req_keys:
            acc += weights[k] * arrays[k][valid_all]
        score[valid_all] = np.clip(acc, 0.0, 1.0)
    elif rule == "FUZZY_AND_MIN":
        stack = np.stack([arrays[k][valid_all] for k in req_keys], axis=0)
        score[valid_all] = np.min(stack, axis=0)
    elif rule == "FUZZY_GAMMA":
        if not (0.0 <= gamma <= 1.0):
            raise ValueError("gamma must lie in [0, 1]")
        stack = np.stack([arrays[k][valid_all] for k in req_keys], axis=0)
        prod_and = np.prod(stack, axis=0)
        prod_or = 1.0 - np.prod(1.0 - stack, axis=0)
        score[valid_all] = np.clip((prod_and ** (1.0 - gamma)) * (prod_or**gamma), 0.0, 1.0)
    else:
        raise ValueError(f"Unsupported fuzzy combination rule: {rule}")

    return {"score": score, "valid_mask": valid_all}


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
    connectivity: Literal[4, 8] = 8,
    min_patch_area_m2: float = 10_000.0,
    max_polygons: int = 500,
) -> list[dict[str, Any]]:
    """Extract deterministic connected-component POTENTIAL_RELEASE_AREA_CANDIDATE polygons.

    - Distinguishes planimetric_area_m2 vs surface_area_m2 (planimetric / cos(slope)).
    - Flags touches_tile_boundary for cross-tile connectivity awareness.
    - Computes deterministic candidate_id and geometry_sha256.
    - Never records candidates as historical release polygons or runout zones.
    """
    mask = np.asarray(candidate_mask, dtype=bool)
    sc = np.asarray(score_array, dtype=np.float64)
    sl = np.asarray(slope_deg, dtype=np.float64)
    el = np.asarray(elevation_m, dtype=np.float64)
    h, w = mask.shape
    min_pixels = max(1, int(math.ceil(min_patch_area_m2 / pixel_area_m2)))

    # Pure Python/NumPy deterministic connected-component BFS (zero scipy dependency)
    visited = np.zeros((h, w), dtype=bool)
    nbrs = (
        ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))
        if connectivity == 8
        else ((-1, 0), (0, -1), (0, 1), (1, 0))
    )

    candidates: list[dict[str, Any]] = []
    true_rows, true_cols = np.where(mask)
    for sr, sc_i in zip(true_rows.tolist(), true_cols.tolist(), strict=True):
        if visited[sr, sc_i]:
            continue
        q: deque[tuple[int, int]] = deque([(sr, sc_i)])
        visited[sr, sc_i] = True
        comp_r: list[int] = []
        comp_c: list[int] = []
        while q:
            cr, cc = q.popleft()
            comp_r.append(cr)
            comp_c.append(cc)
            for dr, dc in nbrs:
                nr, nc = cr + dr, cc + dc
                if 0 <= nr < h and 0 <= nc < w and mask[nr, nc] and not visited[nr, nc]:
                    visited[nr, nc] = True
                    q.append((nr, nc))

        px_cnt = len(comp_r)
        if px_cnt < min_pixels:
            continue

        abs_r = np.array(comp_r, dtype=np.int32)
        abs_c = np.array(comp_c, dtype=np.int32)
        planimetric_m2 = px_cnt * pixel_area_m2
        sub_sl = sl[abs_r, abs_c]
        sub_sc = sc[abs_r, abs_c]
        sub_el = el[abs_r, abs_c]
        cos_sl = np.maximum(np.cos(np.deg2rad(np.clip(sub_sl, 0.0, 85.0))), 0.087)
        surface_m2 = float(np.sum(pixel_area_m2 / cos_sl))

        touches_boundary = bool(
            (abs_r == 0).any()
            or (abs_r == h - 1).any()
            or (abs_c == 0).any()
            or (abs_c == w - 1).any()
        )

        if px_cnt <= 400:
            boxes = []
            for r_i, c_i in zip(comp_r, comp_c, strict=True):
                x0, y0 = transform * (c_i, r_i)
                x1, y1 = transform * (c_i + 1, r_i + 1)
                boxes.append(
                    Polygon(
                        [
                            (min(x0, x1), min(y0, y1)),
                            (max(x0, x1), min(y0, y1)),
                            (max(x0, x1), max(y0, y1)),
                            (min(x0, x1), max(y0, y1)),
                        ]
                    )
                )
            geom = unary_union(boxes)
        else:
            xs = transform.c + (abs_c + 0.5) * transform.a
            ys = transform.f + (abs_r + 0.5) * transform.e
            geom = MultiPoint(list(zip(xs.tolist(), ys.tolist(), strict=True))).convex_hull

        if not geom.is_valid:
            geom = geom.buffer(0)
        geom_geojson = mapping(geom)
        geom_sha = sha256(
            repr((round(planimetric_m2, 2), geom.wkt)).encode("utf-8")
        ).hexdigest()

        c_lon = float(geom.centroid.x)
        c_lat = float(geom.centroid.y)
        cid_raw = f"{tile_id}|{scenario_id}|{connectivity}|{round(c_lon, 5)}|{round(c_lat, 5)}|{px_cnt}"
        candidate_id = f"av4pra_{sha256(cid_raw.encode('utf-8')).hexdigest()[:16]}"

        candidates.append(
            {
                "candidate_id": candidate_id,
                "record_type": "POTENTIAL_RELEASE_AREA_CANDIDATE",
                "tile_id": tile_id,
                "scenario_id": scenario_id,
                "method_version": PRA_METHOD_VERSION,
                "source_raster_revision": source_raster_revision,
                "connectivity": connectivity,
                "min_patch_area_m2": min_patch_area_m2,
                "pixel_count": px_cnt,
                "planimetric_area_m2": round(planimetric_m2, 2),
                "surface_area_m2": round(surface_m2, 2),
                "mean_susceptibility_score": round(float(np.nanmean(sub_sc)), 4),
                "max_susceptibility_score": round(float(np.nanmax(sub_sc)), 4),
                "mean_slope_deg": round(float(np.nanmean(sub_sl)), 2),
                "mean_elevation_m": round(float(np.nanmean(sub_el)), 1),
                "max_elevation_m": round(float(np.nanmax(sub_el)), 1),
                "centroid_lon": round(c_lon, 6),
                "centroid_lat": round(c_lat, 6),
                "touches_tile_boundary": touches_boundary,
                "geometry_valid": bool(geom.is_valid),
                "geometry_sha256": geom_sha,
                "geometry_geojson": geom_geojson,
                "is_historical_release_polygon": False,
                "is_calibrated_probability": False,
            }
        )

    # Sort deterministically by descending planimetric area then candidate_id
    candidates.sort(key=lambda x: (-x["planimetric_area_m2"], x["candidate_id"]))
    return candidates[:max_polygons]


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
