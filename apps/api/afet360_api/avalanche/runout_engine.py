"""AVALANCHE-6R: Hardened Avalanche Runout Modeling, Topographic Routing & Alpha-Beta Research Engine.

Scientific contract (v2 / AV-6R):
- Strictly separates 7 distinct scientific products:
  1. POTENTIAL_RELEASE_AREA (PRA — input from AV-4R)
  2. POTENTIAL_AVALANCHE_TRACK (DEM-routed steepest-descent centerline)
  3. POTENTIAL_RUNOUT_ENVELOPE (DEM-constrained topographic runout corridor — NOT physical avalanche width)
  4. RESEARCH_DEPOSITION_SCENARIO (uncalibrated low-slope deceleration/deposition zone)
  5. OBSERVED_AVALANCHE_FOOTPRINT (NOT_AVAILABLE — 0 verified footprints in AV-2R)
  6. VALIDATED_DYNAMIC_SIMULATION (DYNAMIC_SOLVER_NOT_RUN — zero fabricated velocity/depth/pressure)
  7. OFFICIAL_AVALANCHE_HAZARD_ZONE (PROHIBITED — non-official research only)
- Separates 4 distinct distance metrics at every profile step:
  * `local_step_distance_m`
  * `along_track_distance_m`
  * `horizontal_start_to_endpoint_distance_m`
  * `vertical_drop_m`
  Never equates along-track path length with horizontal start-to-endpoint chord distance.
- Attributes the Norwegian empirical regression `alpha = 0.96 * beta - 1.4 deg` accurately to
  Bakkehoi, Domaas & Lied (1983, Ann. Glaciol., 4, 24-29; n=206, R=0.92, SD=2.3 deg), building
  on Lied & Bakkehoi (1980, J. Glaciol., 26(94), 165-177), and tags it strictly as
  `FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE`.
- Enforces strict downhill D8 routing (zero hidden uphill tolerance) and 6 distinct termination
  statuses:
  * `TRAVEL_ANGLE_THRESHOLD_REACHED`
  * `LOCAL_TERRAIN_MINIMUM`
  * `FLAT_TERRAIN_LIMIT`
  * `BOUNDARY_CENSORED`
  * `INSUFFICIENT_TERRAIN_SUPPORT`
  * `MAX_STEPS_REACHED` (explicitly NOT physical arrest)
- Neutral research scenario IDs (`ANGLE_28_RESEARCH`, `ANGLE_24_RESEARCH`, `ANGLE_20_RESEARCH`,
  `ANGLE_18_RESEARCH`) with full backwards-compatible legacy mapping (`S1_ALPHA28`..`S4_ALPHA18`),
  zero hidden corridor angle tolerance (`corridor_angle_tolerance_deg = 0.0`), 8-connected
  corridor expansion supporting `corridor_radius_px in {0, 1, 2}`, and exact raster step
  overshoot measurement.
- Exact orientation-safe WGS84 ellipsoidal geodesic area (`compute_geodesic_area_m2`) handling
  polygon exterior/hole winding and MultiPolygon components independently, rejecting zero-area
  touches.
"""

from __future__ import annotations

from collections import deque
from hashlib import sha256
import json
import math
from typing import Any, Literal, Sequence

import numpy as np
from pyproj import Geod
from pydantic import BaseModel, ConfigDict
from shapely.geometry import LineString, Polygon, mapping, shape as shp_shape  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]

AV6_PRIOR_METHOD_VERSION: str = "av6.runout_modeling.v1"
AV6_METHOD_VERSION: str = "av6r.runout_modeling.v2"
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

TerminationStatus = Literal[
    "TRAVEL_ANGLE_THRESHOLD_REACHED",
    "LOCAL_TERRAIN_MINIMUM",
    "FLAT_TERRAIN_LIMIT",
    "BOUNDARY_CENSORED",
    "INSUFFICIENT_TERRAIN_SUPPORT",
    "MAX_STEPS_REACHED",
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
        scope_in_av6="Foundational α–β topographic runout framework (β-point at 10° terrain slope, initial 111-path Norwegian topographic regression α = 0.97β - 1.4° and multi-parameter curvature forms; strictly foreign reference).",
    ),
    Av6LiteratureReference(
        ref_id="bakkehoi_1983_ag",
        authors="Bakkehøi, S., Domaas, U., & Lied, K.",
        year=1983,
        title="Calculation of snow avalanche runout distance",
        journal_or_publisher="Annals of Glaciology, 4, 24–29",
        doi="10.3189/S0260305500005188",
        scope_in_av6="Canonical 206-path Norwegian one-parameter α–β regression: α = 0.96β - 1.4° (R = 0.92, SD = 2.3°); logged strictly as FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE.",
    ),
    Av6LiteratureReference(
        ref_id="mcclung_1989_jg",
        authors="McClung, D. M., Mears, A. I., & Schaerer, P.",
        year=1989,
        title="Extreme avalanche run-out: data from four mountain ranges",
        journal_or_publisher="Annals of Glaciology, 13, 180–184",
        doi="10.3189/S0260305500007850",
        scope_in_av6="Regional variability of extreme runout angles across four distinct mountain climates, demonstrating why foreign regional coefficients cannot be directly applied to Turkiye.",
    ),
    Av6LiteratureReference(
        ref_id="corominas_1996_cgj",
        authors="Corominas, J.",
        year=1996,
        title="The angle of reach as a mobility index for small and large landslides",
        journal_or_publisher="Canadian Geotechnical Journal, 33(2), 260–271",
        doi="10.1139/t96-005",
        scope_in_av6="Geometric travel angle (Fahrböschung, α = arctan(H/L_horiz)) formulation as an explainable, uncalibrated geometric reach sensitivity envelope.",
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
    calibration_status: Literal[
        "UNCALIBRATED_RESEARCH_SCENARIO",
        "FOREIGN_REFERENCE_NOT_CALIBRATED",
        "DYNAMIC_SOLVER_NOT_RUN",
    ]
    is_physics_based_dynamic_model: bool
    scientific_rationale: str


AV6_METHOD_REGISTRY: tuple[RunoutMethodSpec, ...] = (
    RunoutMethodSpec(
        method_id="av6r_dem_d8_strict_downhill_track_v2",
        method_family="TOPOGRAPHIC_DEM_ROUTING",
        product_type="POTENTIAL_AVALANCHE_TRACK",
        calibration_status="UNCALIBRATED_RESEARCH_SCENARIO",
        is_physics_based_dynamic_model=False,
        scientific_rationale=(
            "30m Copernicus DEM strict-downhill D8 routing (zero uphill tolerance) separating "
            "along-track distance, horizontal start-to-endpoint chord distance, vertical drop, "
            "and local step distance, with 6 explicit termination statuses and missing-neighbor uncertainty."
        ),
    ),
    RunoutMethodSpec(
        method_id="av6r_geometric_travel_angle_corridor_v2",
        method_family="GEOMETRIC_TRAVEL_ANGLE_SCENARIO",
        product_type="POTENTIAL_RUNOUT_ENVELOPE",
        calibration_status="UNCALIBRATED_RESEARCH_SCENARIO",
        is_physics_based_dynamic_model=False,
        scientific_rationale=(
            "DEM-constrained downhill geometric corridor across 4 neutral uncalibrated reach angles "
            "(28°, 24°, 20°, 18°) with zero hidden angle tolerance (0.0°), 8-connected expansion "
            "(radius 0/1/2 px sensitivity), and explicit raster step overshoot measurement; "
            "NOT physical avalanche width, hazard class, or event probability."
        ),
    ),
    RunoutMethodSpec(
        method_id="av6r_alpha_beta_reference_v2",
        method_family="ALPHA_BETA_LITERATURE_REFERENCE",
        product_type="POTENTIAL_RUNOUT_ENVELOPE",
        calibration_status="FOREIGN_REFERENCE_NOT_CALIBRATED",
        is_physics_based_dynamic_model=False,
        scientific_rationale=(
            "β-point (first local slope <= 10°) extraction reporting both longitudinal along-track "
            "and horizontal chord β-angles, plus Bakkehøi, Domaas & Lied (1983, n=206) Norwegian "
            "regression α = 0.96β - 1.4° (SD = 2.3°) strictly tagged FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE."
        ),
    ),
    RunoutMethodSpec(
        method_id="av6_avaframe_com1dfa_feasibility_v1",
        method_family="VOELLMY_SALM_DYNAMIC_FEASIBILITY",
        product_type="VALIDATED_DYNAMIC_SIMULATION",
        calibration_status="DYNAMIC_SOLVER_NOT_RUN",
        is_physics_based_dynamic_model=True,
        scientific_rationale=(
            "Feasibility audit of AvaFrame v2.2.1 (`com1DFA` Voellmy–Salm solver); blocked by "
            "numpy<2.0 conflict, Windows Cython build, >30 MiB dependency footprint, and GPL-3.0 review."
        ),
    ),
)


class RunoutScenarioSpec(_StrictModel):
    scenario_id: str
    scenario_code: str
    legacy_scenario_id: str
    legacy_scenario_code: str
    alpha_angle_deg: float
    deposition_slope_threshold_deg: float
    corridor_angle_tolerance_deg: float = 0.0
    calibration_status: Literal["UNCALIBRATED_RESEARCH_SCENARIO"] = "UNCALIBRATED_RESEARCH_SCENARIO"
    is_event_probability: Literal[False] = False
    is_calibrated_hazard_class: Literal[False] = False
    is_physical_avalanche_width: Literal[False] = False
    rationale: str


AV6_SCENARIO_REGISTRY: tuple[RunoutScenarioSpec, ...] = (
    RunoutScenarioSpec(
        scenario_id="ANGLE_28_RESEARCH",
        scenario_code="ANGLE_28_RESEARCH",
        legacy_scenario_id="GEOMETRIC_TRAVEL_ANGLE_CONSERVATIVE_28DEG",
        legacy_scenario_code="S1_ALPHA28",
        alpha_angle_deg=28.0,
        deposition_slope_threshold_deg=15.0,
        rationale="Neutral uncalibrated geometric reach sensitivity angle (α = 28°, tan α ≈ 0.532); NOT a calibrated hazard class or occurrence probability.",
    ),
    RunoutScenarioSpec(
        scenario_id="ANGLE_24_RESEARCH",
        scenario_code="ANGLE_24_RESEARCH",
        legacy_scenario_id="GEOMETRIC_TRAVEL_ANGLE_MODERATE_24DEG",
        legacy_scenario_code="S2_ALPHA24",
        alpha_angle_deg=24.0,
        deposition_slope_threshold_deg=15.0,
        rationale="Neutral uncalibrated geometric reach sensitivity angle (α = 24°, tan α ≈ 0.445); NOT a calibrated hazard class or occurrence probability.",
    ),
    RunoutScenarioSpec(
        scenario_id="ANGLE_20_RESEARCH",
        scenario_code="ANGLE_20_RESEARCH",
        legacy_scenario_id="GEOMETRIC_TRAVEL_ANGLE_EXTENDED_20DEG",
        legacy_scenario_code="S3_ALPHA20",
        alpha_angle_deg=20.0,
        deposition_slope_threshold_deg=15.0,
        rationale="Neutral uncalibrated geometric reach sensitivity angle (α = 20°, tan α ≈ 0.364); NOT a calibrated hazard class or occurrence probability.",
    ),
    RunoutScenarioSpec(
        scenario_id="ANGLE_18_RESEARCH",
        scenario_code="ANGLE_18_RESEARCH",
        legacy_scenario_id="GEOMETRIC_TRAVEL_ANGLE_EXTREME_18DEG",
        legacy_scenario_code="S4_ALPHA18",
        alpha_angle_deg=18.0,
        deposition_slope_threshold_deg=15.0,
        rationale="Neutral uncalibrated geometric reach sensitivity angle (α = 18°, tan α ≈ 0.325); NOT a calibrated hazard class or occurrence probability.",
    ),
)

LEGACY_SCENARIO_ID_MAP: dict[str, str] = {
    s.legacy_scenario_id: s.scenario_id for s in AV6_SCENARIO_REGISTRY
} | {
    s.legacy_scenario_code: s.scenario_id for s in AV6_SCENARIO_REGISTRY
} | {
    s.scenario_id: s.scenario_id for s in AV6_SCENARIO_REGISTRY
}


def resolve_scenario_id(scenario_id_or_legacy: str) -> str:
    """Map either neutral AV-6R scenario IDs or legacy AV-6 IDs/codes to canonical neutral ID."""
    return LEGACY_SCENARIO_ID_MAP.get(scenario_id_or_legacy, scenario_id_or_legacy)


def compute_geodesic_area_m2(geom: Any) -> float:
    """Orientation-safe WGS84 ellipsoidal geodesic area in m².

    - Handles Polygon exterior rings and interior holes explicitly so inverted hole winding
      can NEVER add area instead of subtracting it.
    - Sums MultiPolygon / GeometryCollection Polygon components independently so opposite
      winding orders between parts can NEVER cancel out.
    - Returns 0.0 for empty, Point, LineString, or zero-area boundary-touch geometries.
    """
    if geom is None or geom.is_empty:
        return 0.0
    gtype = geom.geom_type
    if gtype == "Polygon":
        ext_coords = geom.exterior.coords
        if len(ext_coords) < 4:
            return 0.0
        ext_x, ext_y = geom.exterior.coords.xy
        ext_area = abs(float(GEOD.polygon_area_perimeter(ext_x, ext_y)[0]))
        hole_area = 0.0
        for interior in geom.interiors:
            if len(interior.coords) >= 4:
                hx, hy = interior.coords.xy
                hole_area += abs(float(GEOD.polygon_area_perimeter(hx, hy)[0]))
        return max(0.0, ext_area - hole_area)
    if gtype in ("MultiPolygon", "GeometryCollection"):
        return sum(compute_geodesic_area_m2(part) for part in geom.geoms)
    return 0.0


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
    geod_area_m2 = compute_geodesic_area_m2(geom) if is_valid else 0.0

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
    pilot_bbox: tuple[float, float, float, float] | None = None,
    window_edges_are_dem_archive_edge: dict[str, bool] | None = None,
) -> dict[str, Any]:
    """Trace a strict-downhill DEM-routed (D8) potential avalanche track with full distance separation.

    - Strictly downhill/flat routing: ZERO uphill tolerance (any `best_slope < 0.0` terminates
      immediately with `LOCAL_TERRAIN_MINIMUM`).
    - Separates `local_step_distance_m`, `along_track_distance_m`,
      `horizontal_start_to_endpoint_distance_m`, and `vertical_drop_m`.
    - Computes BOTH `travel_angle_horizontal_deg = atan2(H, L_horiz_chord)` (primary Fahrböschung
      reach angle consistent with geometric corridor check) and
      `travel_angle_along_track_deg = atan2(H, L_along_track)`.
    - Distinguishes 6 explicit termination statuses:
      * `TRAVEL_ANGLE_THRESHOLD_REACHED`
      * `LOCAL_TERRAIN_MINIMUM`
      * `FLAT_TERRAIN_LIMIT`
      * `BOUNDARY_CENSORED`
      * `INSUFFICIENT_TERRAIN_SUPPORT`
      * `MAX_STEPS_REACHED` (explicitly NOT physical arrest)
    - Records missing-DEM-neighbor uncertainty and distinguishes pilot AOI boundary crossings
      from compute-window edge vs DEM-tile-archive edge censoring.
    """
    h, w = dem_m.shape
    if not (0 <= start_row < h and 0 <= start_col < w):
        return {
            "product_type": "POTENTIAL_AVALANCHE_TRACK",
            "routing_algorithm": "D8_STRICT_DOWNHILL_METRIC_WGS84",
            "uphill_tolerance_allowed": False,
            "termination_status": "INSUFFICIENT_TERRAIN_SUPPORT",
            "is_physical_arrest": False,
            "boundary_censored": False,
            "crossed_pilot_aoi_boundary": False,
            "hit_compute_window_boundary": False,
            "hit_dem_tile_boundary": False,
            "boundary_censoring_source": "NONE",
            "missing_neighbor_uncertainty": False,
            "missing_neighbor_steps_count": 0,
            "profile": [],
            "along_track_distance_m": 0.0,
            "horizontal_start_to_endpoint_distance_m": 0.0,
            "track_length_m": 0.0,
            "vertical_drop_m": 0.0,
            "sinuosity_ratio": None,
            "final_travel_angle_deg": None,
            "final_travel_angle_along_track_deg": None,
            "geometry_geojson": None,
            "geometry_valid": False,
        }

    z0 = float(dem_m[start_row, start_col])
    if not math.isfinite(z0):
        return {
            "product_type": "POTENTIAL_AVALANCHE_TRACK",
            "routing_algorithm": "D8_STRICT_DOWNHILL_METRIC_WGS84",
            "uphill_tolerance_allowed": False,
            "termination_status": "INSUFFICIENT_TERRAIN_SUPPORT",
            "is_physical_arrest": False,
            "boundary_censored": False,
            "crossed_pilot_aoi_boundary": False,
            "hit_compute_window_boundary": False,
            "hit_dem_tile_boundary": False,
            "boundary_censoring_source": "NONE",
            "missing_neighbor_uncertainty": True,
            "missing_neighbor_steps_count": 1,
            "profile": [],
            "along_track_distance_m": 0.0,
            "horizontal_start_to_endpoint_distance_m": 0.0,
            "track_length_m": 0.0,
            "vertical_drop_m": 0.0,
            "sinuosity_ratio": None,
            "final_travel_angle_deg": None,
            "final_travel_angle_along_track_deg": None,
            "geometry_geojson": None,
            "geometry_valid": False,
        }

    r0, c0 = int(start_row), int(start_col)
    r, c = r0, c0
    visited: set[tuple[int, int]] = {(r, c)}
    along_track_m = 0.0
    flat_streak = 0
    termination: TerminationStatus = "MAX_STEPS_REACHED"
    boundary_censored = False
    crossed_pilot_aoi = False
    hit_compute_window = False
    hit_dem_archive = False
    censoring_source = "NONE"
    missing_neighbor_steps = 0

    edge_flags = window_edges_are_dem_archive_edge or {
        "top": False,
        "bottom": False,
        "left": False,
        "right": False,
    }

    def _rc_to_lonlat(row_i: int, col_i: int) -> tuple[float, float]:
        lon = float(transform.c) + (col_i + 0.5) * float(transform.a)
        lat = float(transform.f) + (row_i + 0.5) * float(transform.e)
        return round(lon, 6), round(lat, 6)

    def _outside_pilot(lon_v: float, lat_v: float) -> bool:
        if pilot_bbox is None:
            return False
        return not (pilot_bbox[0] <= lon_v <= pilot_bbox[2] and pilot_bbox[1] <= lat_v <= pilot_bbox[3])

    start_lonlat = _rc_to_lonlat(r, c)
    if _outside_pilot(start_lonlat[0], start_lonlat[1]):
        crossed_pilot_aoi = True

    coords: list[tuple[float, float]] = [start_lonlat]
    profile: list[dict[str, Any]] = [
        {
            "step": 0,
            "row": r,
            "col": c,
            "local_step_distance_m": 0.0,
            "along_track_distance_m": 0.0,
            "horizontal_start_to_endpoint_distance_m": 0.0,
            "distance_m": 0.0,
            "elevation_m": round(z0, 2),
            "vertical_drop_m": 0.0,
            "local_slope_deg": None,
            "travel_angle_horizontal_deg": None,
            "travel_angle_along_track_deg": None,
            "travel_angle_deg": None,
            "missing_neighbor_count": 0,
        }
    ]
    path_pixels: list[tuple[int, int]] = [(r, c)]

    for step in range(1, max_steps + 1):
        # Check if on raster compute window / DEM archive edge
        on_top = r == 0
        on_bottom = r == h - 1
        on_left = c == 0
        on_right = c == w - 1
        if on_top or on_bottom or on_left or on_right:
            termination = "BOUNDARY_CENSORED"
            boundary_censored = True
            hit_dem_archive = bool(
                (on_top and edge_flags.get("top", False))
                or (on_bottom and edge_flags.get("bottom", False))
                or (on_left and edge_flags.get("left", False))
                or (on_right and edge_flags.get("right", False))
            )
            hit_compute_window = not hit_dem_archive
            censoring_source = "DEM_TILE_ARCHIVE_EDGE" if hit_dem_archive else "COMPUTE_WINDOW_EDGE"
            break

        z_cur = float(dem_m[r, c])
        best_slope = -1e9
        best_next: tuple[int, int, float, float] | None = None
        nodata_neighbors = 0

        for dr, dc in _D8_OFFSETS:
            nr, nc = r + dr, c + dc
            if (nr, nc) in visited:
                continue
            zn = float(dem_m[nr, nc])
            if not math.isfinite(zn):
                nodata_neighbors += 1
                continue
            step_m = math.hypot(dc * dx_m, dr * dy_m)
            dz = z_cur - zn
            slope_tan = dz / step_m
            if slope_tan > best_slope:
                best_slope = slope_tan
                best_next = (nr, nc, zn, step_m)

        if nodata_neighbors > 0:
            missing_neighbor_steps += 1

        if best_next is None:
            termination = "INSUFFICIENT_TERRAIN_SUPPORT" if nodata_neighbors > 0 else "LOCAL_TERRAIN_MINIMUM"
            break

        nr, nc, zn, step_m = best_next
        local_slope_deg = math.degrees(math.atan(best_slope))

        # Strict downhill/flat routing: ZERO uphill tolerance!
        if best_slope < 0.0:
            termination = "LOCAL_TERRAIN_MINIMUM"
            break
        if best_slope == 0.0:
            flat_streak += 1
            if flat_streak >= max_flat_steps:
                termination = "FLAT_TERRAIN_LIMIT"
                break
        else:
            flat_streak = 0

        r, c = nr, nc
        visited.add((r, c))
        along_track_m += step_m
        horiz_chord_m = math.hypot((c - c0) * dx_m, (r - r0) * dy_m)
        v_drop = z0 - zn

        ta_horiz = math.degrees(math.atan2(v_drop, horiz_chord_m)) if horiz_chord_m > 0.0 else 90.0
        ta_along = math.degrees(math.atan2(v_drop, along_track_m)) if along_track_m > 0.0 else 90.0

        lonlat = _rc_to_lonlat(r, c)
        if _outside_pilot(lonlat[0], lonlat[1]):
            crossed_pilot_aoi = True
        coords.append(lonlat)
        path_pixels.append((r, c))
        profile.append(
            {
                "step": step,
                "row": r,
                "col": c,
                "local_step_distance_m": round(step_m, 2),
                "along_track_distance_m": round(along_track_m, 2),
                "horizontal_start_to_endpoint_distance_m": round(horiz_chord_m, 2),
                "distance_m": round(along_track_m, 2),
                "elevation_m": round(zn, 2),
                "vertical_drop_m": round(v_drop, 2),
                "local_slope_deg": round(local_slope_deg, 2),
                "travel_angle_horizontal_deg": round(ta_horiz, 2),
                "travel_angle_along_track_deg": round(ta_along, 2),
                "travel_angle_deg": round(ta_horiz, 2),
                "missing_neighbor_count": nodata_neighbors,
            }
        )

        # Primary geometric reach stopping condition uses horizontal chord distance (consistent with corridor)
        if horiz_chord_m >= 60.0 and ta_horiz <= min_alpha_deg:
            termination = "TRAVEL_ANGLE_THRESHOLD_REACHED"
            break

    if len(coords) >= 2:
        line = LineString(coords)
        geom_valid = bool(line.is_valid and not line.is_empty)
        geom_json: dict[str, Any] | None = mapping(line)
    else:
        geom_valid = False
        geom_json = None

    last = profile[-1]
    horiz_final = float(last["horizontal_start_to_endpoint_distance_m"])
    along_final = float(last["along_track_distance_m"])
    sinuosity = round(along_final / horiz_final, 4) if horiz_final > 0.0 else None

    return {
        "product_type": "POTENTIAL_AVALANCHE_TRACK",
        "routing_algorithm": "D8_STRICT_DOWNHILL_METRIC_WGS84",
        "uphill_tolerance_allowed": False,
        "termination_status": termination,
        "is_physical_arrest": termination in ("TRAVEL_ANGLE_THRESHOLD_REACHED", "LOCAL_TERRAIN_MINIMUM", "FLAT_TERRAIN_LIMIT"),
        "boundary_censored": boundary_censored,
        "crossed_pilot_aoi_boundary": crossed_pilot_aoi,
        "hit_compute_window_boundary": hit_compute_window,
        "hit_dem_tile_boundary": hit_dem_archive,
        "boundary_censoring_source": censoring_source,
        "missing_neighbor_uncertainty": missing_neighbor_steps > 0,
        "missing_neighbor_steps_count": missing_neighbor_steps,
        "start_elevation_m": round(z0, 2),
        "end_elevation_m": last["elevation_m"],
        "along_track_distance_m": along_final,
        "horizontal_start_to_endpoint_distance_m": horiz_final,
        "track_length_m": along_final,
        "vertical_drop_m": last["vertical_drop_m"],
        "sinuosity_ratio": sinuosity,
        "final_travel_angle_deg": last["travel_angle_horizontal_deg"],
        "final_travel_angle_along_track_deg": last["travel_angle_along_track_deg"],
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

    Separates:
    - Longitudinal profile horizontal distance (`beta_along_track_distance_m` -> `beta_angle_along_track_deg`)
      as used in Lied & Bakkehøi (1980) / Bakkehøi, Domaas & Lied (1983) longitudinal path profiles.
    - Straight-line horizontal start-to-endpoint chord distance
      (`beta_horizontal_distance_m` -> `beta_angle_horizontal_deg`).

    Norwegian empirical regression:
    - Source: Bakkehøi, Domaas & Lied (1983, Ann. Glaciol., 4, 24–29; n = 206 Norwegian paths,
      R = 0.92, SD = 2.3°), refining Lied & Bakkehøi (1980, J. Glaciol., 26(94), 165–177; n = 111).
    - Formula: α_ref = 0.96 * β - 1.4°
    - Strictly tagged `FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE` and NEVER used as a
      calibrated Turkiye prediction.
    """
    base_meta = {
        "norway_regression_formula": "alpha = 0.96 * beta - 1.4 deg",
        "norway_regression_source": "Bakkehøi, Domaas & Lied (1983), Ann. Glaciol. 4:24-29 (n=206, R=0.92, SD=2.3 deg; building on Lied & Bakkehøi 1980)",
        "calibration_status": "FOREIGN_REFERENCE_NOT_CALIBRATED_FOR_TURKIYE",
    }
    if len(profile) < 2:
        return {
            **base_meta,
            "beta_point_found": False,
            "beta_step": None,
            "beta_along_track_distance_m": None,
            "beta_horizontal_distance_m": None,
            "beta_distance_m": None,
            "beta_vertical_drop_m": None,
            "beta_elevation_m": None,
            "beta_angle_along_track_deg": None,
            "beta_angle_horizontal_deg": None,
            "beta_angle_deg": None,
            "beta_sinuosity_ratio": None,
            "norway_reference_alpha_deg": None,
            "norway_reference_alpha_horizontal_deg": None,
            "reason": "PROFILE_TOO_SHORT",
        }

    for pt in profile[1:]:
        lsl = pt.get("local_slope_deg")
        along_m = float(pt.get("along_track_distance_m", pt.get("distance_m", 0.0)))
        horiz_m = float(pt.get("horizontal_start_to_endpoint_distance_m", along_m))
        drop_m = float(pt.get("vertical_drop_m", 0.0))
        if lsl is not None and float(lsl) <= beta_slope_threshold_deg and along_m > 0.0 and horiz_m > 0.0 and drop_m > 0.0:
            beta_along = math.degrees(math.atan2(drop_m, along_m))
            beta_horiz = math.degrees(math.atan2(drop_m, horiz_m))
            alpha_ref_along = 0.96 * beta_along - 1.4
            alpha_ref_horiz = 0.96 * beta_horiz - 1.4
            return {
                **base_meta,
                "beta_point_found": True,
                "beta_step": pt["step"],
                "beta_along_track_distance_m": round(along_m, 2),
                "beta_horizontal_distance_m": round(horiz_m, 2),
                "beta_distance_m": round(horiz_m, 2),
                "beta_vertical_drop_m": round(drop_m, 2),
                "beta_elevation_m": pt["elevation_m"],
                "beta_angle_along_track_deg": round(beta_along, 2),
                "beta_angle_horizontal_deg": round(beta_horiz, 2),
                "beta_angle_deg": round(beta_horiz, 2),
                "beta_sinuosity_ratio": round(along_m / horiz_m, 4),
                "norway_reference_alpha_deg": round(alpha_ref_along, 2),
                "norway_reference_alpha_horizontal_deg": round(alpha_ref_horiz, 2),
                "reason": "BETA_10DEG_SLOPE_IDENTIFIED",
            }

    return {
        **base_meta,
        "beta_point_found": False,
        "beta_step": None,
        "beta_along_track_distance_m": None,
        "beta_horizontal_distance_m": None,
        "beta_distance_m": None,
        "beta_vertical_drop_m": None,
        "beta_elevation_m": None,
        "beta_angle_along_track_deg": None,
        "beta_angle_horizontal_deg": None,
        "beta_angle_deg": None,
        "beta_sinuosity_ratio": None,
        "norway_reference_alpha_deg": None,
        "norway_reference_alpha_horizontal_deg": None,
        "reason": "TRACK_DID_NOT_REACH_10DEG_SLOPE_BEFORE_TERMINATION",
    }


def _count_8_connected_components(cells: set[tuple[int, int]]) -> int:
    if not cells:
        return 0
    unvisited = set(cells)
    comps = 0
    while unvisited:
        comps += 1
        seed = next(iter(unvisited))
        q: deque[tuple[int, int]] = deque([seed])
        unvisited.remove(seed)
        while q:
            cr, cc = q.popleft()
            for dr, dc in _D8_OFFSETS:
                nb = (cr + dr, cc + dc)
                if nb in unvisited:
                    unvisited.remove(nb)
                    q.append(nb)
    return comps


def extract_scenario_runout_from_track(
    track: dict[str, Any],
    scenario: RunoutScenarioSpec,
    *,
    dem_m: np.ndarray,
    transform: Any,
    dx_m: float,
    dy_m: float,
    corridor_radius_px: int = 1,
) -> dict[str, Any]:
    """Construct a DEM-constrained geometric research corridor for a given travel-angle scenario.

    - Uses `horizontal_start_to_endpoint_distance_m` and `travel_angle_horizontal_deg` consistently
      between track stopping and corridor pixel eligibility.
    - ZERO hidden angle tolerance (`corridor_angle_tolerance_deg = 0.0`, strictly `ang >= alpha`).
    - Supports `corridor_radius_px` in {0, 1, 2} via 8-connected downhill BFS expansion from the
      routed centerline (guarantees 1 connected component, 0 disconnected cells).
    - Explicitly measures raster step threshold overshoot (`threshold_overshoot_deg`,
      `threshold_overshoot_m`).
    - Explicitly distinguishes `MAX_STEPS_REACHED_NON_PHYSICAL_TRUNCATION`,
      `BOUNDARY_CENSORED`, `INSUFFICIENT_TERRAIN_SUPPORT`, and `COMPUTED_UNCALIBRATED_SCENARIO`.
    """
    if corridor_radius_px < 0 or corridor_radius_px > 2:
        raise ValueError("corridor_radius_px must be in {0, 1, 2}")

    profile = track.get("profile", [])
    if len(profile) < 2:
        return {
            "scenario_id": scenario.scenario_id,
            "scenario_code": scenario.scenario_code,
            "legacy_scenario_id": scenario.legacy_scenario_id,
            "legacy_scenario_code": scenario.legacy_scenario_code,
            "alpha_angle_deg": scenario.alpha_angle_deg,
            "product_type": "POTENTIAL_RUNOUT_ENVELOPE",
            "calibration_status": scenario.calibration_status,
            "status": "INSUFFICIENT_TERRAIN_SUPPORT",
            "boundary_censored": bool(track.get("boundary_censored", False)),
            "is_physical_avalanche_width": False,
            "corridor_radius_px": corridor_radius_px,
            "corridor_angle_tolerance_deg": 0.0,
            "along_track_runout_length_m": 0.0,
            "horizontal_runout_length_m": 0.0,
            "runout_length_m": 0.0,
            "vertical_drop_m": 0.0,
            "achieved_travel_angle_deg": None,
            "threshold_overshoot_deg": None,
            "threshold_overshoot_m": None,
            "envelope_pixel_count": 0,
            "connected_components_count": 0,
            "disconnected_cell_count": 0,
            "envelope_area_m2": 0.0,
            "deposition_scenario_length_m": 0.0,
            "geometry_geojson": None,
            "geometry_valid": False,
        }

    # Find stopping step along routed DEM profile using horizontal travel angle
    stop_idx = len(profile) - 1
    reached_alpha = False
    for idx in range(1, len(profile)):
        ta = profile[idx].get("travel_angle_horizontal_deg", profile[idx].get("travel_angle_deg"))
        horiz_m = float(
            profile[idx].get("horizontal_start_to_endpoint_distance_m", profile[idx].get("distance_m", 0.0))
        )
        if ta is not None and horiz_m >= 60.0 and float(ta) <= scenario.alpha_angle_deg:
            stop_idx = idx
            reached_alpha = True
            break

    sub_prof = profile[: stop_idx + 1]
    last = sub_prof[-1]
    z0 = float(profile[0]["elevation_m"])
    r0, c0 = int(profile[0]["row"]), int(profile[0]["col"])
    h, w = dem_m.shape

    # Measure raster step overshoot at threshold crossing
    overshoot_deg: float | None = None
    overshoot_m: float | None = None
    last_ta = last.get("travel_angle_horizontal_deg", last.get("travel_angle_deg"))
    if reached_alpha and last_ta is not None:
        overshoot_deg = round(max(0.0, scenario.alpha_angle_deg - float(last_ta)), 4)
        prev = sub_prof[-2]
        prev_ta = prev.get("travel_angle_horizontal_deg", prev.get("travel_angle_deg"))
        step_m = float(last.get("local_step_distance_m", 0.0))
        if prev_ta is not None and float(prev_ta) > scenario.alpha_angle_deg and float(prev_ta) > float(last_ta):
            frac_past = (scenario.alpha_angle_deg - float(last_ta)) / (float(prev_ta) - float(last_ta))
            overshoot_m = round(max(0.0, min(step_m, frac_past * step_m)), 2)
        else:
            overshoot_m = 0.0

    # Build 8-connected DEM-constrained geometric corridor with ZERO hidden angle tolerance
    centerline_cells: set[tuple[int, int]] = {(int(pt["row"]), int(pt["col"])) for pt in sub_prof}
    corridor_cells: set[tuple[int, int]] = set(centerline_cells)

    if corridor_radius_px > 0:
        frontier: set[tuple[int, int]] = set(centerline_cells)
        for _ring in range(corridor_radius_px):
            next_frontier: set[tuple[int, int]] = set()
            for pr, pc in frontier:
                for dr, dc in _D8_OFFSETS:
                    nr, nc = pr + dr, pc + dc
                    if (nr, nc) in corridor_cells or not (0 <= nr < h and 0 <= nc < w):
                        continue
                    zn = float(dem_m[nr, nc])
                    if not math.isfinite(zn) or zn > z0:
                        continue
                    d_from_start = math.hypot((nc - c0) * dx_m, (nr - r0) * dy_m)
                    if d_from_start <= 0.0:
                        corridor_cells.add((nr, nc))
                        next_frontier.add((nr, nc))
                    else:
                        ang = math.degrees(math.atan2(z0 - zn, d_from_start))
                        # Strict exact threshold: ZERO hidden tolerance!
                        if ang >= scenario.alpha_angle_deg:
                            corridor_cells.add((nr, nc))
                            next_frontier.add((nr, nc))
            frontier = next_frontier

    comp_count = _count_8_connected_components(corridor_cells)
    disconnected_count = 0 if comp_count <= 1 else (comp_count - 1)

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
        px_polys.append(Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)]))

    env_geom = unary_union(px_polys)
    if not env_geom.is_valid:
        env_geom = env_geom.buffer(0)
    env_area_m2 = compute_geodesic_area_m2(env_geom)

    # Uncalibrated deposition zone length: contiguous tail along-track steps with local slope < threshold
    dep_dist_m = 0.0
    for idx in range(len(sub_prof) - 1, 0, -1):
        lsl = sub_prof[idx].get("local_slope_deg")
        if lsl is not None and float(lsl) < scenario.deposition_slope_threshold_deg:
            dep_dist_m += float(
                sub_prof[idx].get(
                    "local_step_distance_m",
                    float(sub_prof[idx]["distance_m"]) - float(sub_prof[idx - 1]["distance_m"]),
                )
            )
        else:
            break

    trk_term = str(track.get("termination_status", ""))
    is_censored = bool(track.get("boundary_censored", False)) and not reached_alpha
    if is_censored:
        status = "BOUNDARY_CENSORED"
    elif trk_term == "MAX_STEPS_REACHED" and not reached_alpha:
        status = "MAX_STEPS_REACHED_NON_PHYSICAL_TRUNCATION"
    elif trk_term == "INSUFFICIENT_TERRAIN_SUPPORT" and not reached_alpha:
        status = "INSUFFICIENT_TERRAIN_SUPPORT"
    else:
        status = "COMPUTED_UNCALIBRATED_SCENARIO"

    along_len = float(last.get("along_track_distance_m", last.get("distance_m", 0.0)))
    horiz_len = float(last.get("horizontal_start_to_endpoint_distance_m", along_len))

    return {
        "scenario_id": scenario.scenario_id,
        "scenario_code": scenario.scenario_code,
        "legacy_scenario_id": scenario.legacy_scenario_id,
        "legacy_scenario_code": scenario.legacy_scenario_code,
        "alpha_angle_deg": scenario.alpha_angle_deg,
        "product_type": "POTENTIAL_RUNOUT_ENVELOPE",
        "calibration_status": scenario.calibration_status,
        "status": status,
        "boundary_censored": is_censored,
        "is_physical_avalanche_width": False,
        "corridor_radius_px": corridor_radius_px,
        "corridor_angle_tolerance_deg": 0.0,
        "along_track_runout_length_m": round(along_len, 2),
        "horizontal_runout_length_m": round(horiz_len, 2),
        "runout_length_m": round(along_len, 2),
        "vertical_drop_m": last["vertical_drop_m"],
        "achieved_travel_angle_deg": last_ta,
        "threshold_overshoot_deg": overshoot_deg,
        "threshold_overshoot_m": overshoot_m,
        "envelope_pixel_count": len(corridor_cells),
        "connected_components_count": comp_count,
        "disconnected_cell_count": disconnected_count,
        "envelope_area_m2": round(env_area_m2, 2),
        "deposition_scenario_length_m": round(dep_dist_m, 2),
        "geometry_geojson": mapping(env_geom),
        "geometry_valid": bool(env_geom.is_valid and not env_geom.is_empty),
    }


def aggregate_envelopes_no_double_counting(
    envelope_geometries: Sequence[dict[str, Any]],
    *,
    return_dissolved_geometry: bool = False,
) -> dict[str, Any]:
    """Compute dissolved union area vs raw sum area using orientation-safe WGS84 geodesic area."""
    valid_geoms = []
    raw_sum_m2 = 0.0
    zero_area_rejected = 0
    for gdict in envelope_geometries:
        if not gdict:
            continue
        g = shp_shape(gdict)
        if not g.is_valid:
            g = g.buffer(0)
        if g.is_empty:
            continue
        a_m2 = compute_geodesic_area_m2(g)
        if a_m2 <= 0.0:
            zero_area_rejected += 1
            continue
        raw_sum_m2 += a_m2
        valid_geoms.append(g)

    if not valid_geoms:
        res: dict[str, Any] = {
            "envelope_count": 0,
            "zero_area_geometries_rejected": zero_area_rejected,
            "raw_sum_area_km2": 0.0,
            "dissolved_union_area_km2": 0.0,
            "overlap_removed_area_km2": 0.0,
            "double_counting_prevented": True,
        }
        if return_dissolved_geometry:
            res["dissolved_geometry"] = None
        return res

    dissolved = unary_union(valid_geoms)
    if not dissolved.is_valid:
        dissolved = dissolved.buffer(0)
    union_m2 = compute_geodesic_area_m2(dissolved)
    overlap_m2 = max(0.0, raw_sum_m2 - union_m2)
    res = {
        "envelope_count": len(valid_geoms),
        "zero_area_geometries_rejected": zero_area_rejected,
        "raw_sum_area_km2": round(raw_sum_m2 / 1e6, 4),
        "dissolved_union_area_km2": round(union_m2 / 1e6, 4),
        "overlap_removed_area_km2": round(overlap_m2 / 1e6, 4),
        "double_counting_prevented": True,
    }
    if return_dissolved_geometry:
        res["dissolved_geometry"] = dissolved
    return res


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
        1
        for ev in canonical_events
        if str(ev.get("geometry_type", "")).upper()
        in {"OBSERVED_AVALANCHE_FOOTPRINT", "RUNOUT_POLYGON", "DEBRIS_POLYGON"}
    )
    return {
        "validation_status": (
            "NOT_VALIDATED_NO_OBSERVED_FOOTPRINTS"
            if footprint_events == 0
            else "PARTIAL_FOOTPRINT_REVIEW_REQUIRED"
        ),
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
