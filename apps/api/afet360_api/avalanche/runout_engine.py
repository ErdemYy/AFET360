"""AVALANCHE-6: Avalanche Runout Modeling, Topographic Routing & Alpha-Beta Research Engine.

Strictly enforces:
- Separation of 7 distinct scientific products:
  1. POTENTIAL_RELEASE_AREA (PRA — input from AV-4R)
  2. POTENTIAL_AVALANCHE_TRACK (DEM-routed steepest-descent centerline)
  3. POTENTIAL_RUNOUT_ENVELOPE (DEM-constrained topographic runout corridor)
  4. RESEARCH_DEPOSITION_SCENARIO (uncalibrated low-slope deceleration/deposition zone)
  5. OBSERVED_AVALANCHE_FOOTPRINT (NOT_AVAILABLE — 0 verified footprints in AV-2R)
  6. VALIDATED_DYNAMIC_SIMULATION (DYNAMIC_SOLVER_NOT_RUN — zero fabricated velocity/depth/pressure)
  7. OFFICIAL_AVALANCHE_HAZARD_ZONE (PROHIBITED — non-official research only)
- Verified peer-reviewed DOIs; foreign empirical calibrations (e.g., Lied & Bakkehøi 1980 Norway)
  are NEVER transferred directly as validated Turkiye parameters (`UNCALIBRATED_RESEARCH_SCENARIO`).
- Simple circular buffers or straight-line projections NEVER represent physical avalanche runout.
- AOI-boundary-touching partial PRA polygons (108/643) are explicitly separated from complete
  interior PRAs (535/643) as `BOUNDARY_CENSORED_SENSITIVITY_ONLY`.
- Tracks hitting missing DEM support or tile/AOI boundaries terminate cleanly with
  `INSUFFICIENT_TERRAIN_SUPPORT` or `BOUNDARY_CENSORED`.
- Spatial aggregations dissolve overlapping envelopes via exact `unary_union` before computing
  geodesic area (ZERO double-counting) and keep assessed (14.48%) vs unassessed (85.52%)
  denominators strictly separate.
"""

from __future__ import annotations

from hashlib import sha256
import json
import math
from typing import Any, Literal, Sequence

import numpy as np
from pyproj import Geod
from pydantic import BaseModel, ConfigDict
from shapely.geometry import LineString, Polygon, mapping, shape as shp_shape  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]

AV6_METHOD_VERSION: str = "av6.runout_modeling.v1"
GEOD = Geod(ellps="WGS84")

RunoutProductType = Literal[
    "POTENTIAL_RELEASE_AREA",
    "POTENTIAL_AVALANCHE_TRACK",
    "POTENTIAL_RUNOUT_ENVELOPE",
    "RESEARCH_DEPOSITION_SCENARIO",
    "OBSERVED_AVALANCHE_FOOTPRINT",
    "VALIDATED_DYNAMIC_SIMULATION",
    "OFFICIAL_AVALANCHE_HAZARD_ZONE",
]

IMMUTABLE_AV6_STATUS: dict[str, Any] = {
    "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "model_status": "MODEL_NOT_TRAINED",
    "readiness_status": "NOT_MODEL_READY",
    "calibration_status": "NOT_CALIBRATED",
    "forecast_active": False,
    "official_avalanche_warning": False,
    "operational_avalanche_forecast": False,
    "official_avalanche_hazard_zone": False,
    "validated_runout_prediction": False,
    "attribution_claim": False,
    "is_calibrated_probability": False,
    "background_downloader_active": False,
    "dynamic_solver_status": "DYNAMIC_SOLVER_NOT_RUN",
    "empirical_validation_status": "NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS",
}


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Av6LiteratureReference(_StrictModel):
    ref_id: str
    authors: str
    year: int
    title: str
    journal_or_publisher: str
    doi: str
    scope_in_av6: str
    foreign_calibration_transferred_to_turkiye: Literal[False] = False


AV6_LITERATURE_REGISTRY: tuple[Av6LiteratureReference, ...] = (
    Av6LiteratureReference(
        ref_id="lied_bakkehoi_1980_jg",
        authors="Lied, K., & Bakkehøi, S.",
        year=1980,
        title="Empirical calculations of snow-avalanche run-out distance based on topographic parameters",
        journal_or_publisher="Journal of Glaciology, 26(94), 165–177",
        doi="10.3189/S0022143000010704",
        scope_in_av6="Foundational α–β topographic runout definition (β-point at 10° slope, α = 0.96β - 1.4° for Norwegian paths; strictly kept as uncalibrated foreign reference in Turkiye).",
    ),
    Av6LiteratureReference(
        ref_id="bakkehoi_1983_ag",
        authors="Bakkehøi, S., Domaas, U., & Lied, K.",
        year=1983,
        title="Calculation of snow avalanche runout distance",
        journal_or_publisher="Annals of Glaciology, 4, 24–29",
        doi="10.3189/S0260305500005188",
        scope_in_av6="Refinement of β-point extraction along longitudinal avalanche path profiles and statistical uncertainty of empirical runout regressions.",
    ),
    Av6LiteratureReference(
        ref_id="mcclung_1989_jg",
        authors="McClung, D. M., Mears, A. I., & Schaerer, P.",
        year=1989,
        title="Extreme avalanche run-out: data from four mountain ranges",
        journal_or_publisher="Annals of Glaciology, 13, 180–184",
        doi="10.3189/S0260305500007850",
        scope_in_av6="Regional variability of extreme runout angles across distinct mountain climates, demonstrating why foreign regional coefficients cannot be directly applied to Turkiye.",
    ),
    Av6LiteratureReference(
        ref_id="corominas_1996_cgj",
        authors="Corominas, J.",
        year=1996,
        title="The angle of reach as a mobility index for small and large landslides",
        journal_or_publisher="Canadian Geotechnical Journal, 33(2), 260–271",
        doi="10.1139/t96-005",
        scope_in_av6="Geometric travel angle (Fahrböschung, α = arctan(H/L)) formulation as an explainable, uncalibrated geometric reach sensitivity envelope.",
    ),
    Av6LiteratureReference(
        ref_id="tarboton_1997_wrr",
        authors="Tarboton, D. G.",
        year=1997,
        title="A new method for the determination of flow directions and upslope areas in grid digital elevation models",
        journal_or_publisher="Water Resources Research, 33(2), 309–319",
        doi="10.1029/96WR03137",
        scope_in_av6="DEM-based topographic flow direction routing (D8 / D∞) preserving true terrain drainage and avoiding artificial circular buffers.",
    ),
    Av6LiteratureReference(
        ref_id="bartelt_1999_jg",
        authors="Bartelt, P., Salm, B., & Gruber, U.",
        year=1999,
        title="Calculating dense-snow avalanche runout using a Voellmy-fluid model with active/passive longitudinal straining",
        journal_or_publisher="Journal of Glaciology, 45(150), 242–254",
        doi="10.3189/S002214300000174X",
        scope_in_av6="Voellmy–Salm two-parameter dynamic friction family (dry Coulomb μ, turbulent drag ξ); explicitly distinguished from geometric reach models.",
    ),
    Av6LiteratureReference(
        ref_id="tonnel_2023_gmd",
        authors="Tonnel, M., Wirbel, A., Oesterle, F., & Fischer, J.-T.",
        year=2023,
        title="AvaFrame v1.5: an open-source operational avalanche simulation framework",
        journal_or_publisher="Geoscientific Model Development, 16, 6629–6645",
        doi="10.5194/gmd-16-6629-2023",
        scope_in_av6="Open-source AvaFrame (`com1DFA`) dynamic dense-flow avalanche model architecture, input requirements, and feasibility criteria.",
    ),
    Av6LiteratureReference(
        ref_id="buhler_2018_nhess",
        authors="Bühler, Y., von Rickenbach, D., Stoffel, A., Margreth, S., Stoffel, L., & Christen, M.",
        year=2018,
        title="Automated snow avalanche release area delineation – validation of existing algorithms and proposition of a new object-based approach",
        journal_or_publisher="Natural Hazards and Earth System Sciences, 18, 3235–3251",
        doi="10.5194/nhess-18-3235-2018",
        scope_in_av6="Linkage between automated 30 m PRA polygons and downstream runout modeling.",
    ),
)


class RunoutMethodSpec(_StrictModel):
    method_id: str
    method_family: Literal[
        "TOPOGRAPHIC_DEM_ROUTING",
        "GEOMETRIC_TRAVEL_ANGLE_SCENARIO",
        "ALPHA_BETA_LITERATURE_REFERENCE",
        "VOELLMY_SALM_DYNAMIC_FEASIBILITY",
    ]
    product_type: RunoutProductType
    method_version: str = AV6_METHOD_VERSION
    calibration_status: Literal["UNCALIBRATED_RESEARCH_SCENARIO", "FOREIGN_REFERENCE_NOT_CALIBRATED", "DYNAMIC_SOLVER_NOT_RUN"]
    is_physics_based_dynamic_model: bool
    scientific_rationale: str


AV6_METHOD_REGISTRY: tuple[RunoutMethodSpec, ...] = (
    RunoutMethodSpec(
        method_id="av6_dem_d8_steepest_descent_track_v1",
        method_family="TOPOGRAPHIC_DEM_ROUTING",
        product_type="POTENTIAL_AVALANCHE_TRACK",
        calibration_status="UNCALIBRATED_RESEARCH_SCENARIO",
        is_physics_based_dynamic_model=False,
        scientific_rationale="30m Copernicus DEM steepest-descent D8 topographic flow routing with true WGS84 metric distances, elevation drop, local slope, and explicit tile/AOI boundary censoring.",
    ),
    RunoutMethodSpec(
        method_id="av6_geometric_travel_angle_envelope_v1",
        method_family="GEOMETRIC_TRAVEL_ANGLE_SCENARIO",
        product_type="POTENTIAL_RUNOUT_ENVELOPE",
        calibration_status="UNCALIBRATED_RESEARCH_SCENARIO",
        is_physics_based_dynamic_model=False,
        scientific_rationale="DEM-constrained downhill travel-angle (α = arctan(H/L)) corridor across 4 fixed sensitivity angles (28°, 24°, 20°, 18°); NOT event probability or calibrated hazard class.",
    ),
    RunoutMethodSpec(
        method_id="av6_alpha_beta_reference_v1",
        method_family="ALPHA_BETA_LITERATURE_REFERENCE",
        product_type="POTENTIAL_RUNOUT_ENVELOPE",
        calibration_status="FOREIGN_REFERENCE_NOT_CALIBRATED",
        is_physics_based_dynamic_model=False,
        scientific_rationale="Lied & Bakkehøi (1980) β-point (10° slope) extraction along longitudinal DEM profile with Norwegian α=0.96β-1.4° logged strictly as uncalibrated foreign reference.",
    ),
    RunoutMethodSpec(
        method_id="av6_avaframe_com1dfa_feasibility_v1",
        method_family="VOELLMY_SALM_DYNAMIC_FEASIBILITY",
        product_type="VALIDATED_DYNAMIC_SIMULATION",
        calibration_status="DYNAMIC_SOLVER_NOT_RUN",
        is_physics_based_dynamic_model=True,
        scientific_rationale="Feasibility audit of AvaFrame v2.2.1 (`com1DFA` Voellmy–Salm solver); blocked by numpy<2.0 conflict, Windows Cython build, >30 MiB dependency footprint, and GPL-3.0 review.",
    ),
)


class RunoutScenarioSpec(_StrictModel):
    scenario_id: str
    scenario_code: str
    alpha_angle_deg: float
    deposition_slope_threshold_deg: float
    calibration_status: Literal["UNCALIBRATED_RESEARCH_SCENARIO"] = "UNCALIBRATED_RESEARCH_SCENARIO"
    is_event_probability: Literal[False] = False
    is_calibrated_hazard_class: Literal[False] = False
    rationale: str


AV6_SCENARIO_REGISTRY: tuple[RunoutScenarioSpec, ...] = (
    RunoutScenarioSpec(
        scenario_id="GEOMETRIC_TRAVEL_ANGLE_CONSERVATIVE_28DEG",
        scenario_code="S1_ALPHA28",
        alpha_angle_deg=28.0,
        deposition_slope_threshold_deg=15.0,
        rationale="Conservative short-reach geometric sensitivity bound (α = 28°, H/L ≈ 0.532) representing high-friction / confined terrain arrest; uncalibrated research scenario.",
    ),
    RunoutScenarioSpec(
        scenario_id="GEOMETRIC_TRAVEL_ANGLE_MODERATE_24DEG",
        scenario_code="S2_ALPHA24",
        alpha_angle_deg=24.0,
        deposition_slope_threshold_deg=15.0,
        rationale="Moderate alpine travel-angle sensitivity bound (α = 24°, H/L ≈ 0.445) aligned with typical medium-sized dense-flow runout ranges in alpine literature; uncalibrated for Turkiye.",
    ),
    RunoutScenarioSpec(
        scenario_id="GEOMETRIC_TRAVEL_ANGLE_EXTENDED_20DEG",
        scenario_code="S3_ALPHA20",
        alpha_angle_deg=20.0,
        deposition_slope_threshold_deg=15.0,
        rationale="Extended long-reach geometric sensitivity bound (α = 20°, H/L ≈ 0.364) capturing low-friction / large-volume valley-floor reach; uncalibrated research scenario.",
    ),
    RunoutScenarioSpec(
        scenario_id="GEOMETRIC_TRAVEL_ANGLE_EXTREME_18DEG",
        scenario_code="S4_ALPHA18",
        alpha_angle_deg=18.0,
        deposition_slope_threshold_deg=15.0,
        rationale="Extreme-reach upper sensitivity bound (α = 18°, H/L ≈ 0.325) per McClung et al. (1989) extreme alpine envelopes; NOT an official hazard boundary or probability.",
    ),
)


def validate_pra_starting_zone(
    cand: dict[str, Any],
    *,
    dem_revision: str = "av1r_copernicus_glo30_30m",
    source_resolution_m: float = 30.0,
) -> dict[str, Any]:
    """Verify PRA starting-zone integrity and separate complete interior PRAs from AOI-boundary partial PRAs."""
    geom_dict = cand.get("geometry_geojson")
    if not geom_dict:
        raise ValueError(f"PRA candidate {cand.get('candidate_id')} missing geometry_geojson")
    geom_sha = sha256(json.dumps(geom_dict, sort_keys=True).encode("utf-8")).hexdigest()
    geom = shp_shape(geom_dict)
    is_valid = bool(geom.is_valid and not geom.is_empty)
    geod_area_m2, _ = GEOD.geometry_area_perimeter(geom) if is_valid else (0.0, 0.0)
    geod_area_m2 = abs(float(geod_area_m2))

    touches_aoi = bool(cand.get("touches_pilot_aoi_boundary", False))
    touches_tile = bool(cand.get("touches_dem_tile_boundary", False))
    if not is_valid or geod_area_m2 <= 0.0:
        eligibility = "EXCLUDED_INVALID_GEOMETRY"
    elif touches_aoi or touches_tile:
        eligibility = "BOUNDARY_CENSORED_SENSITIVITY_ONLY"
    else:
        eligibility = "COMPLETE_INTERIOR_PRA_ELIGIBLE"

    return {
        "candidate_id": str(cand["candidate_id"]),
        "tile_id": str(cand.get("tile_id", "")),
        "geometry_sha256": geom_sha,
        "dem_revision": dem_revision,
        "geometry_valid": is_valid,
        "geodesic_area_m2": round(geod_area_m2, 2),
        "mean_slope_deg": cand.get("mean_slope_deg"),
        "mean_elevation_m": cand.get("mean_elevation_m"),
        "touches_pilot_aoi_boundary": touches_aoi,
        "touches_dem_tile_boundary": touches_tile,
        "source_resolution_m": source_resolution_m,
        "starting_zone_eligibility": eligibility,
    }


# 8-neighbor offsets (dr, dc)
_D8_OFFSETS: tuple[tuple[int, int], ...] = (
    (-1, 0),
    (-1, 1),
    (0, 1),
    (1, 1),
    (1, 0),
    (1, -1),
    (0, -1),
    (-1, -1),
)


def trace_dem_avalanche_track(
    dem_m: np.ndarray,
    start_row: int,
    start_col: int,
    *,
    transform: Any,
    dx_m: float,
    dy_m: float,
    min_alpha_deg: float = 18.0,
    max_steps: int = 400,
    max_flat_steps: int = 5,
    window_is_aoi_bounded: bool = True,
) -> dict[str, Any]:
    """Trace a DEM-routed steepest-descent (D8) potential avalanche track with real metric distances.

    - NEVER uses a circular buffer or straight-line shortcut.
    - Terminates cleanly with:
      * `INSUFFICIENT_TERRAIN_SUPPORT` if DEM value is NaN/non-finite.
      * `BOUNDARY_CENSORED` if the track reaches the DEM window/tile edge before arrest.
      * `TRAVEL_ANGLE_ARREST` when cumulative travel angle α = atan2(H, L) <= min_alpha_deg.
      * `LOCAL_MINIMUM_OR_FLAT_ARREST` when terrain reaches a local pit or sustained flat floor.
    """
    h, w = dem_m.shape
    if not (0 <= start_row < h and 0 <= start_col < w):
        return {
            "termination_status": "INSUFFICIENT_TERRAIN_SUPPORT",
            "boundary_censored": False,
            "profile": [],
            "track_length_m": 0.0,
            "vertical_drop_m": 0.0,
            "final_travel_angle_deg": None,
            "geometry_geojson": None,
            "geometry_valid": False,
        }

    z0 = float(dem_m[start_row, start_col])
    if not math.isfinite(z0):
        return {
            "termination_status": "INSUFFICIENT_TERRAIN_SUPPORT",
            "boundary_censored": False,
            "profile": [],
            "track_length_m": 0.0,
            "vertical_drop_m": 0.0,
            "final_travel_angle_deg": None,
            "geometry_geojson": None,
            "geometry_valid": False,
        }

    r, c = int(start_row), int(start_col)
    visited: set[tuple[int, int]] = {(r, c)}
    cum_dist_m = 0.0
    flat_streak = 0
    termination = "MAX_STEPS_REACHED"
    boundary_censored = False

    def _rc_to_lonlat(row_i: int, col_i: int) -> tuple[float, float]:
        lon = float(transform.c) + (col_i + 0.5) * float(transform.a)
        lat = float(transform.f) + (row_i + 0.5) * float(transform.e)
        return round(lon, 6), round(lat, 6)

    coords: list[tuple[float, float]] = [_rc_to_lonlat(r, c)]
    profile: list[dict[str, Any]] = [
        {
            "step": 0,
            "row": r,
            "col": c,
            "distance_m": 0.0,
            "elevation_m": round(z0, 2),
            "vertical_drop_m": 0.0,
            "local_slope_deg": None,
            "travel_angle_deg": None,
        }
    ]
    path_pixels: list[tuple[int, int]] = [(r, c)]

    for step in range(1, max_steps + 1):
        # Check if on raster edge -> boundary censored!
        if r == 0 or r == h - 1 or c == 0 or c == w - 1:
            termination = "BOUNDARY_CENSORED"
            boundary_censored = True
            break

        z_cur = float(dem_m[r, c])
        best_slope = -1e9
        best_next: tuple[int, int, float, float] | None = None
        hit_nodata_neighbor = False

        for dr, dc in _D8_OFFSETS:
            nr, nc = r + dr, c + dc
            if (nr, nc) in visited:
                continue
            zn = float(dem_m[nr, nc])
            if not math.isfinite(zn):
                hit_nodata_neighbor = True
                continue
            step_m = math.hypot(dc * dx_m, dr * dy_m)
            dz = z_cur - zn
            slope_tan = dz / step_m
            if slope_tan > best_slope:
                best_slope = slope_tan
                best_next = (nr, nc, zn, step_m)

        if best_next is None:
            termination = "INSUFFICIENT_TERRAIN_SUPPORT" if hit_nodata_neighbor else "LOCAL_MINIMUM_OR_FLAT_ARREST"
            break

        nr, nc, zn, step_m = best_next
        local_slope_deg = math.degrees(math.atan(best_slope))

        if best_slope <= 0.0:
            flat_streak += 1
            if flat_streak >= max_flat_steps or best_slope < -0.05:
                termination = "LOCAL_MINIMUM_OR_FLAT_ARREST"
                break
        else:
            flat_streak = 0

        r, c = nr, nc
        visited.add((r, c))
        cum_dist_m += step_m
        v_drop = z0 - zn
        travel_angle_deg = math.degrees(math.atan2(v_drop, cum_dist_m)) if cum_dist_m > 0 else 90.0

        coords.append(_rc_to_lonlat(r, c))
        path_pixels.append((r, c))
        profile.append(
            {
                "step": step,
                "row": r,
                "col": c,
                "distance_m": round(cum_dist_m, 2),
                "elevation_m": round(zn, 2),
                "vertical_drop_m": round(v_drop, 2),
                "local_slope_deg": round(local_slope_deg, 2),
                "travel_angle_deg": round(travel_angle_deg, 2),
            }
        )

        if cum_dist_m >= 60.0 and travel_angle_deg <= min_alpha_deg:
            termination = "TRAVEL_ANGLE_ARREST"
            break

    if len(coords) >= 2:
        line = LineString(coords)
        geom_valid = bool(line.is_valid and not line.is_empty)
        geom_json: dict[str, Any] | None = mapping(line)
    else:
        geom_valid = False
        geom_json = None

    last = profile[-1]
    return {
        "product_type": "POTENTIAL_AVALANCHE_TRACK",
        "routing_algorithm": "D8_STEEPEST_DESCENT_METRIC_WGS84",
        "termination_status": termination,
        "boundary_censored": boundary_censored,
        "boundary_censoring_source": "PILOT_AOI_OR_DEM_EDGE" if (boundary_censored and window_is_aoi_bounded) else None,
        "start_elevation_m": round(z0, 2),
        "end_elevation_m": last["elevation_m"],
        "track_length_m": last["distance_m"],
        "vertical_drop_m": last["vertical_drop_m"],
        "final_travel_angle_deg": last["travel_angle_deg"],
        "step_count": len(profile) - 1,
        "path_pixels": path_pixels,
        "profile": profile,
        "geometry_geojson": geom_json,
        "geometry_valid": geom_valid,
    }


def compute_beta_point_and_alpha_beta_reference(
    profile: Sequence[dict[str, Any]],
    *,
    beta_slope_threshold_deg: float = 10.0,
) -> dict[str, Any]:
    """Identify the β-point (first point where local slope <= 10°) and compute uncalibrated α–β reference.

    Per Lied & Bakkehøi (1980, J. Glaciol.):
    - β is the average slope angle from starting point to the β-point (10° terrain slope).
    - α_ref = 0.96 * β - 1.4° (Norwegian empirical regression) is strictly tagged as
      `FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE` and NEVER used as a validated Turkiye prediction.
    """
    if len(profile) < 2:
        return {
            "beta_point_found": False,
            "beta_distance_m": None,
            "beta_vertical_drop_m": None,
            "beta_angle_deg": None,
            "norway_reference_alpha_deg": None,
            "calibration_status": "FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE",
            "reason": "PROFILE_TOO_SHORT",
        }

    for pt in profile[1:]:
        lsl = pt.get("local_slope_deg")
        dist_m = float(pt.get("distance_m", 0.0))
        drop_m = float(pt.get("vertical_drop_m", 0.0))
        if lsl is not None and float(lsl) <= beta_slope_threshold_deg and dist_m > 0.0 and drop_m > 0.0:
            beta_deg = math.degrees(math.atan2(drop_m, dist_m))
            alpha_ref = 0.96 * beta_deg - 1.4
            return {
                "beta_point_found": True,
                "beta_step": pt["step"],
                "beta_distance_m": round(dist_m, 2),
                "beta_vertical_drop_m": round(drop_m, 2),
                "beta_elevation_m": pt["elevation_m"],
                "beta_angle_deg": round(beta_deg, 2),
                "norway_reference_alpha_deg": round(alpha_ref, 2),
                "calibration_status": "FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE",
                "reason": "BETA_10DEG_SLOPE_IDENTIFIED",
            }

    return {
        "beta_point_found": False,
        "beta_distance_m": None,
        "beta_vertical_drop_m": None,
        "beta_angle_deg": None,
        "norway_reference_alpha_deg": None,
        "calibration_status": "FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE",
        "reason": "TRACK_DID_NOT_REACH_10DEG_SLOPE_BEFORE_TERMINATION",
    }


def extract_scenario_runout_from_track(
    track: dict[str, Any],
    scenario: RunoutScenarioSpec,
    *,
    dem_m: np.ndarray,
    transform: Any,
    dx_m: float,
    dy_m: float,
) -> dict[str, Any]:
    """Construct a DEM-constrained topographic runout corridor for a given travel-angle scenario.

    - Clips the routed track at the first step where travel_angle_deg <= scenario.alpha_angle_deg.
    - Expands laterally ONLY into adjacent downhill DEM pixels (z <= z_start and travel_angle >= alpha)
      within a 1-pixel topographic corridor along the routed track (NEVER a blind circular buffer!).
    - Separates the uncalibrated low-slope deposition segment (local_slope < 15°).
    """
    profile = track.get("profile", [])
    if len(profile) < 2:
        return {
            "scenario_id": scenario.scenario_id,
            "product_type": "POTENTIAL_RUNOUT_ENVELOPE",
            "status": "INSUFFICIENT_TERRAIN_SUPPORT",
            "boundary_censored": bool(track.get("boundary_censored", False)),
            "runout_length_m": 0.0,
            "vertical_drop_m": 0.0,
            "achieved_travel_angle_deg": None,
            "envelope_area_m2": 0.0,
            "deposition_length_m": 0.0,
            "geometry_geojson": None,
            "geometry_valid": False,
        }

    # Find stopping step along routed DEM profile for this scenario's alpha angle
    stop_idx = len(profile) - 1
    reached_alpha = False
    for idx in range(1, len(profile)):
        ta = profile[idx].get("travel_angle_deg")
        dist_m = float(profile[idx]["distance_m"])
        if ta is not None and dist_m >= 60.0 and float(ta) <= scenario.alpha_angle_deg:
            stop_idx = idx
            reached_alpha = True
            break

    sub_prof = profile[: stop_idx + 1]
    last = sub_prof[-1]
    z0 = float(profile[0]["elevation_m"])
    r0, c0 = int(profile[0]["row"]), int(profile[0]["col"])
    h, w = dem_m.shape

    # Build DEM-constrained topographic pixel corridor (only downhill pixels satisfying travel angle >= alpha!)
    corridor_cells: set[tuple[int, int]] = set()
    for pt in sub_prof:
        pr, pc = int(pt["row"]), int(pt["col"])
        corridor_cells.add((pr, pc))
        for dr, dc in _D8_OFFSETS:
            nr, nc = pr + dr, pc + dc
            if 0 <= nr < h and 0 <= nc < w:
                zn = float(dem_m[nr, nc])
                if not math.isfinite(zn) or zn > z0:
                    continue
                d_from_start = math.hypot((nc - c0) * dx_m, (nr - r0) * dy_m)
                if d_from_start <= 0.0:
                    corridor_cells.add((nr, nc))
                else:
                    ang = math.degrees(math.atan2(z0 - zn, d_from_start))
                    if ang >= scenario.alpha_angle_deg - 2.0:
                        corridor_cells.add((nr, nc))

    # Convert topographic pixel corridor to exact valid WGS84 polygon union
    a_x = float(transform.a)
    e_y = float(transform.e)
    c_x = float(transform.c)
    f_y = float(transform.f)
    px_polys: list[Polygon] = []
    for pr, pc in sorted(corridor_cells):
        x0 = c_x + pc * a_x
        x1 = x0 + a_x
        y0 = f_y + pr * e_y
        y1 = y0 + e_y
        px_polys.append(
            Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
        )
    env_geom = unary_union(px_polys)
    if not env_geom.is_valid:
        env_geom = env_geom.buffer(0)
    env_area_m2, _ = GEOD.geometry_area_perimeter(env_geom)
    env_area_m2 = abs(float(env_area_m2))

    # Uncalibrated deposition zone length: contiguous tail steps with local slope < threshold
    dep_dist_m = 0.0
    for idx in range(len(sub_prof) - 1, 0, -1):
        lsl = sub_prof[idx].get("local_slope_deg")
        if lsl is not None and float(lsl) < scenario.deposition_slope_threshold_deg:
            dep_dist_m += float(sub_prof[idx]["distance_m"]) - float(sub_prof[idx - 1]["distance_m"])
        else:
            break

    is_censored = bool(track.get("boundary_censored", False)) and not reached_alpha
    status = "BOUNDARY_CENSORED" if is_censored else "COMPUTED_UNCALIBRATED_SCENARIO"
    return {
        "scenario_id": scenario.scenario_id,
        "scenario_code": scenario.scenario_code,
        "alpha_angle_deg": scenario.alpha_angle_deg,
        "product_type": "POTENTIAL_RUNOUT_ENVELOPE",
        "calibration_status": scenario.calibration_status,
        "status": status,
        "boundary_censored": is_censored,
        "runout_length_m": last["distance_m"],
        "vertical_drop_m": last["vertical_drop_m"],
        "achieved_travel_angle_deg": last["travel_angle_deg"],
        "envelope_pixel_count": len(corridor_cells),
        "envelope_area_m2": round(env_area_m2, 2),
        "deposition_scenario_length_m": round(dep_dist_m, 2),
        "geometry_geojson": mapping(env_geom),
        "geometry_valid": bool(env_geom.is_valid and not env_geom.is_empty),
    }


def aggregate_envelopes_no_double_counting(
    envelope_geometries: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """Compute dissolved union area vs raw sum area to prevent spatial double-counting of overlapping runouts."""
    valid_geoms = []
    raw_sum_m2 = 0.0
    for gdict in envelope_geometries:
        if not gdict:
            continue
        g = shp_shape(gdict)
        if not g.is_valid:
            g = g.buffer(0)
        if g.is_empty:
            continue
        a_m2, _ = GEOD.geometry_area_perimeter(g)
        raw_sum_m2 += abs(float(a_m2))
        valid_geoms.append(g)

    if not valid_geoms:
        return {
            "envelope_count": 0,
            "raw_sum_area_km2": 0.0,
            "dissolved_union_area_km2": 0.0,
            "overlap_removed_area_km2": 0.0,
            "double_counting_prevented": True,
        }

    dissolved = unary_union(valid_geoms)
    if not dissolved.is_valid:
        dissolved = dissolved.buffer(0)
    union_m2, _ = GEOD.geometry_area_perimeter(dissolved)
    union_m2 = abs(float(union_m2))
    overlap_m2 = max(0.0, raw_sum_m2 - union_m2)
    return {
        "envelope_count": len(valid_geoms),
        "raw_sum_area_km2": round(raw_sum_m2 / 1e6, 4),
        "dissolved_union_area_km2": round(union_m2 / 1e6, 4),
        "overlap_removed_area_km2": round(overlap_m2 / 1e6, 4),
        "double_counting_prevented": True,
    }


def build_dynamic_solver_feasibility_assessment() -> dict[str, Any]:
    """Honest, evidence-based feasibility audit of AvaFrame / com1DFA (Voellmy–Salm)."""
    return {
        "solver_name": "AvaFrame (com1DFA — Voellmy–Salm dense-flow avalanche model)",
        "solver_status": "DYNAMIC_SOLVER_NOT_RUN",
        "pypi_version_audited": "2.2.1",
        "license": "GNU GPL v3.0 (copyleft — requires explicit license compatibility review)",
        "requires_python": "<3.14,>=3.9",
        "production_dependencies_modified": False,
        "blocking_technical_constraints": [
            "PyPI avaframe==2.2.1 pins `numpy<2.0`, conflicting with AFET360 locked Python 3.12 / NumPy 2.x environment.",
            "Requires `cython>=3.0.10` C-extension compilation for `com1DFA` on Windows.",
            "Transitive dependency tree (`geopandas`, `fiona`, `scikit-learn`, `matplotlib`, `seaborn`, `contextily`, `salib`, `pandas`) exceeds the <= 30 MiB AV-6 software budget.",
            "GNU GPL v3.0 license requires separate legal/project license review before production integration.",
        ],
        "required_physical_inputs_for_future_run": {
            "dem_format": "ESRI ASCII Grid (.asc) in projected metric CRS (e.g., UTM 36N–38N, 5–10 m preferred; 30 m coarse screening only)",
            "release_geometry": "Validated release polygon shapefile (.shp) with release fracture depth d0 (m)",
            "friction_parameters": "Voellmy–Salm dry Coulomb friction μ (0.155–0.30) and turbulent drag ξ (1000–2000 m/s²)",
            "snowpack_parameters": "Release snow density ρ (kg/m³), entrainment depth/density if enabled",
        },
        "fabricated_dynamic_outputs": {
            "velocity_ms": None,
            "flow_depth_m": None,
            "impact_pressure_kpa": None,
            "dynamic_runout_distance_m": None,
        },
        "scientific_integrity_note": "No dynamic solver was executed; zero synthetic velocity, flow depth, pressure, or stopping distance values were fabricated.",
    }


def evaluate_runout_validation_readiness(
    canonical_events: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """Strict empirical validation readiness gate against AV-2R canonical historical avalanche events."""
    total_events = len(canonical_events)
    footprint_events = sum(
        1 for ev in canonical_events if str(ev.get("geometry_type", "")).upper() in {"OBSERVED_AVALANCHE_FOOTPRINT", "RUNOUT_POLYGON", "DEBRIS_POLYGON"}
    )
    return {
        "validation_status": "NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS" if footprint_events == 0 else "PARTIAL_FOOTPRINT_REVIEW_REQUIRED",
        "canonical_historical_event_count": total_events,
        "observed_avalanche_footprint_count": footprint_events,
        "iou_computed": False,
        "success_rate_pct_computed": False,
        "model_calibrated": False,
        "historical_hindcast_claimed": False,
        "sar_optical_debris_feasibility": {
            "status": "METADATA_ONLY_NO_VALIDATED_DEBRIS_INVENTORY",
            "sentinel1_sar_readiness": "WET_SNOW_AND_DEBRIS_BACKSCATTER_PIPELINE_NOT_VALIDATED",
            "sentinel2_optical_readiness": "CLOUD_AND_SHADOW_LIMITED_NO_GROUND_TRUTH_FOOTPRINTS",
            "new_satellite_transfer_bytes": 0,
        },
        "scientific_rationale": (
            f"All {total_events} AV-2R canonical events are settlement centroids or coarse locations without "
            "mapped release/runout/debris polygons; computing IoU, accuracy %, or calibrating runout parameters "
            "without observed footprints is scientifically invalid and strictly prohibited."
        ),
    }
