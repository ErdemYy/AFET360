"""DROUGHT-1: National Hydrological Geography, CORINE Categorical QA, ERA5-Land Monthly
Unit & Physics QA, Native 0.1 deg Grid & Area-Conserving Crosswalks, Monthly Completeness,
Window-Specific SPI/SPEI Readiness, and GHCN Station-Grid Comparison.
"""

from __future__ import annotations

import calendar
import csv
import hashlib
import math
from pathlib import Path
from typing import Any, Literal, Mapping, Sequence

from pydantic import BaseModel, ConfigDict
from pyproj import Geod
from shapely.geometry import MultiPolygon, Polygon, box  # type: ignore[import-untyped]
from shapely.geometry.base import BaseGeometry  # type: ignore[import-untyped]
from shapely.ops import unary_union  # type: ignore[import-untyped]
from shapely.prepared import prep  # type: ignore[import-untyped]
from shapely.validation import make_valid  # type: ignore[import-untyped]

from .contracts import SPI_CANDIDATE_WINDOWS_MONTHS

_WGS84_GEOD = Geod(ellps="WGS84")

# Official 25 Turkish Hydrographic River Basins (SYGM / Tarim ve Orman Bakanligi)
# NOTE: Official polygon geometries are NOT publicly redistributable via open API;
# ZERO synthetic/fake basin polygons are fabricated from these names!
TURKIYE_OFFICIAL_25_BASINS: tuple[tuple[str, str], ...] = (
    ("TR_HB_01", "Meric-Ergene Havzasi"),
    ("TR_HB_02", "Marmara Havzasi"),
    ("TR_HB_03", "Susurluk Havzasi"),
    ("TR_HB_04", "Kuzey Ege Havzasi"),
    ("TR_HB_05", "Gediz Havzasi"),
    ("TR_HB_06", "Kucuk Menderes Havzasi"),
    ("TR_HB_07", "Buyuk Menderes Havzasi"),
    ("TR_HB_08", "Bati Akdeniz Havzasi"),
    ("TR_HB_09", "Antalya Havzasi"),
    ("TR_HB_10", "Burdur Havzasi"),
    ("TR_HB_11", "Akarcay Havzasi"),
    ("TR_HB_12", "Sakarya Havzasi"),
    ("TR_HB_13", "Bati Karadeniz Havzasi"),
    ("TR_HB_14", "Yesilirmak Havzasi"),
    ("TR_HB_15", "Kizilirmak Havzasi"),
    ("TR_HB_16", "Konya Kapali Havzasi"),
    ("TR_HB_17", "Dogu Akdeniz Havzasi"),
    ("TR_HB_18", "Seyhan Havzasi"),
    ("TR_HB_19", "Asi Havzasi"),
    ("TR_HB_20", "Ceyhan Havzasi"),
    ("TR_HB_21", "Firat-Dicle Havzasi"),
    ("TR_HB_22", "Dogu Karadeniz Havzasi"),
    ("TR_HB_23", "Coruh Havzasi"),
    ("TR_HB_24", "Aras Havzasi"),
    ("TR_HB_25", "Van Golu Havzasi"),
)

CORINE_2018_PRIORITY_CLASSES: tuple[dict[str, object], ...] = (
    {
        "clc_code": 211,
        "name": "Non-irrigated arable land",
        "group": "RAINFED_ARABLE",
        "reference_year": 2018,
    },
    {
        "clc_code": 212,
        "name": "Permanently irrigated land",
        "group": "IRRIGATED_ARABLE",
        "reference_year": 2018,
    },
    {
        "clc_code": 213,
        "name": "Rice fields",
        "group": "RICE_IRRIGATED",
        "reference_year": 2018,
    },
    {
        "clc_code": 221,
        "name": "Vineyards",
        "group": "OTHER_AGRICULTURE",
        "reference_year": 2018,
    },
    {
        "clc_code": 222,
        "name": "Fruit trees and berry plantations",
        "group": "OTHER_AGRICULTURE",
        "reference_year": 2018,
    },
    {
        "clc_code": 223,
        "name": "Olive groves",
        "group": "OTHER_AGRICULTURE",
        "reference_year": 2018,
    },
    {
        "clc_code": 231,
        "name": "Pastures",
        "group": "PASTURE_GRASSLAND",
        "reference_year": 2018,
    },
    {
        "clc_code": 242,
        "name": "Complex cultivation patterns",
        "group": "OTHER_AGRICULTURE",
        "reference_year": 2018,
    },
    {
        "clc_code": 243,
        "name": "Agriculture with significant natural vegetation",
        "group": "OTHER_AGRICULTURE",
        "reference_year": 2018,
    },
    {
        "clc_code": 311,
        "name": "Broad-leaved forest",
        "group": "FOREST",
        "reference_year": 2018,
    },
    {
        "clc_code": 312,
        "name": "Coniferous forest",
        "group": "FOREST",
        "reference_year": 2018,
    },
    {
        "clc_code": 313,
        "name": "Mixed forest",
        "group": "FOREST",
        "reference_year": 2018,
    },
    {
        "clc_code": 321,
        "name": "Natural grasslands",
        "group": "PASTURE_GRASSLAND",
        "reference_year": 2018,
    },
    {
        "clc_code": 411,
        "name": "Inland marshes",
        "group": "WETLAND",
        "reference_year": 2018,
    },
    {"clc_code": 412, "name": "Peat bogs", "group": "WETLAND", "reference_year": 2018},
    {
        "clc_code": 421,
        "name": "Salt marshes",
        "group": "WETLAND",
        "reference_year": 2018,
    },
)

ERA5_LAND_MONTHLY_GROUPS: dict[str, tuple[str, ...]] = {
    "GROUP_A_METEOROLOGICAL": ("total_precipitation", "2m_temperature"),
    "GROUP_B_ATMOSPHERIC_DEMAND": (
        "2m_dewpoint_temperature",
        "surface_pressure",
        "10m_u_component_of_wind",
        "10m_v_component_of_wind",
        "surface_solar_radiation_downwards",
        "surface_net_solar_radiation",
        "surface_net_thermal_radiation",
        "total_evaporation",
        "potential_evaporation",
    ),
    "GROUP_C_SOIL_MOISTURE": (
        "volumetric_soil_water_layer_1",
        "volumetric_soil_water_layer_2",
        "volumetric_soil_water_layer_3",
        "volumetric_soil_water_layer_4",
    ),
    "GROUP_D_HYDROLOGICAL": (
        "surface_runoff",
        "sub_surface_runoff",
        "snow_depth_water_equivalent",
    ),
}


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# ---------------------------------------------------------------------------
# 1. Geodesic Area & Geometry QA (Never EPSG:4326 degree^2!)
# ---------------------------------------------------------------------------


def geodesic_area_km2(geom: BaseGeometry) -> float:
    """Compute WGS84 ellipsoidal geodesic area in km2 (handles Polygon & MultiPolygon)."""
    if geom.is_empty:
        return 0.0
    area_m2, _ = _WGS84_GEOD.geometry_area_perimeter(geom)
    return round(abs(float(area_m2)) / 1_000_000.0, 4)


def geometry_wkb_sha256(geom: BaseGeometry) -> str:
    return hashlib.sha256(geom.wkb).hexdigest()


class GeometryQaRecord(_StrictModel):
    entity_id: str
    was_valid_original: bool
    was_repaired: bool
    original_sha256: str
    repaired_sha256: str
    geometry_type: str
    full_area_km2: float
    turkiye_intersected_area_km2: float
    turkiye_coverage_fraction: float
    is_transboundary: bool


def validate_and_normalize_polygon(
    geom: BaseGeometry, entity_id: str
) -> tuple[MultiPolygon, bool, bool, str, str]:
    """Validate, reject empty, repair self-intersections with separate hashes, normalize to MultiPolygon."""
    if geom is None or geom.is_empty:
        raise ValueError(f"Empty geometry rejected for entity '{entity_id}'.")
    orig_hash = geometry_wkb_sha256(geom)
    was_valid = bool(geom.is_valid)
    was_repaired = False
    fixed = geom
    if not was_valid:
        fixed = make_valid(geom)
        was_repaired = True
    polys: list[Polygon] = []
    if isinstance(fixed, Polygon):
        polys = [fixed]
    elif isinstance(fixed, MultiPolygon):
        polys = list(fixed.geoms)
    elif hasattr(fixed, "geoms"):
        for g in fixed.geoms:
            if isinstance(g, Polygon) and not g.is_empty:
                polys.append(g)
            elif isinstance(g, MultiPolygon):
                polys.extend(p for p in g.geoms if not p.is_empty)
    if not polys:
        raise ValueError(
            f"Non-polygonal geometry after repair for entity '{entity_id}'."
        )
    mp = MultiPolygon(polys)
    rep_hash = geometry_wkb_sha256(mp)
    return mp, was_valid, was_repaired, orig_hash, rep_hash


# ---------------------------------------------------------------------------
# 2. ERA5-Land Monthly Unit & Physics Conversion QA (Section 12)
# ---------------------------------------------------------------------------


def days_in_calendar_month(year: int, month: int) -> int:
    if not (1 <= month <= 12):
        raise ValueError(f"Invalid month: {month}")
    return calendar.monthrange(year, month)[1]


def convert_era5_land_monthly_value(
    *,
    variable_key: str,
    raw_value: float | None,
    year: int,
    month: int,
) -> tuple[float | None, str, str]:
    """Convert ERA5-Land monthly_averaged_reanalysis values with strict physics & unit QA.

    Returns (converted_value, canonical_unit, qc_flag).
    - Never applies hourly deaccumulation to monthly averages.
    - Accumulated monthly-mean daily fluxes (tp, e, pev, sro, ssro) multiply by days_in_month(year, month).
    - Instantaneous state variables (t2m, d2m, sp, swvl1..4, sd) are NEVER multiplied by days_in_month.
    - NaN/Inf strictly rejected.
    """
    if raw_value is None:
        return None, "UNKNOWN", "MISSING"
    if not math.isfinite(raw_value):
        raise ValueError(
            f"Non-finite raw ERA5-Land value ({raw_value}) for {variable_key}."
        )

    n_days = days_in_calendar_month(year, month)

    if variable_key in ("tp", "total_precipitation"):
        # ERA5-Land monthly mean of daily precipitation accumulation (m/day) -> mm/month
        val_mm = raw_value * n_days * 1000.0
        if val_mm < -1e-4:
            return val_mm, "mm", "QC_FLAG_NEGATIVE_PRECIPITATION"
        return max(0.0, val_mm), "mm", "VALID"

    if variable_key in ("t2m", "2m_temperature", "d2m", "2m_dewpoint_temperature"):
        # Instantaneous monthly mean Kelvin -> degC (NOT multiplied by days!)
        val_c = raw_value - 273.15
        if val_c < -70.0 or val_c > 65.0:
            return val_c, "degC", "QC_FLAG_OUT_OF_RANGE"
        return val_c, "degC", "VALID"

    if variable_key in ("sp", "surface_pressure"):
        val_hpa = raw_value / 100.0
        qc = "VALID" if 500.0 <= val_hpa <= 1085.0 else "QC_FLAG_OUT_OF_RANGE"
        return val_hpa, "hPa", qc

    if variable_key in (
        "ssrd",
        "ssr",
        "str",
        "surface_solar_radiation_downwards",
        "surface_net_solar_radiation",
        "surface_net_thermal_radiation",
    ):
        # Monthly mean daily accumulated radiation (J/m2/day) -> MJ/m2/day
        return raw_value / 1_000_000.0, "MJ/m2/day", "VALID"

    if variable_key in ("e", "total_evaporation", "pev", "potential_evaporation"):
        # ECMWF convention: negative = upward evaporation from surface to atmosphere!
        # Multiply by -days_in_month * 1000 -> positive upward mm/month.
        # NOTE: ERA5-Land pev is NOT FAO-56 reference ET0!
        upward_mm = -raw_value * n_days * 1000.0
        qc = "VALID" if upward_mm >= 0.0 else "QC_FLAG_NET_CONDENSATION"
        return upward_mm, "mm", qc

    if variable_key in (
        "swvl1",
        "swvl2",
        "swvl3",
        "swvl4",
        "volumetric_soil_water_layer_1",
        "volumetric_soil_water_layer_2",
        "volumetric_soil_water_layer_3",
        "volumetric_soil_water_layer_4",
    ):
        qc = "VALID" if 0.0 <= raw_value <= 0.85 else "QC_FLAG_INVALID_SOIL_MOISTURE"
        return raw_value, "m3/m3", qc

    if variable_key in ("sro", "ssro", "surface_runoff", "sub_surface_runoff"):
        val_mm = raw_value * n_days * 1000.0
        qc = "VALID" if val_mm >= -1e-4 else "QC_FLAG_NEGATIVE_RUNOFF"
        return max(0.0, val_mm) if qc == "VALID" else val_mm, "mm", qc

    if variable_key in ("sd", "snow_depth_water_equivalent"):
        # ERA5-Land 'sd' is instantaneous monthly mean SWE in m of water equivalent -> mm SWE
        val_mm = raw_value * 1000.0
        qc = "VALID" if val_mm >= -1e-4 else "QC_FLAG_NEGATIVE_SWE"
        return max(0.0, val_mm) if qc == "VALID" else val_mm, "mm", qc

    if variable_key in (
        "u10",
        "v10",
        "10m_u_component_of_wind",
        "10m_v_component_of_wind",
    ):
        # NOTE: hypot(u_bar, v_bar) != monthly mean scalar wind speed!
        return raw_value, "m/s", "VALID_VECTOR_COMPONENT_NOT_SCALAR_SPEED"

    raise ValueError(f"Unsupported ERA5-Land monthly variable key: '{variable_key}'.")


# ---------------------------------------------------------------------------
# 3. GHCN-Daily Monthly Aggregation & Completeness Auditor (Section 7)
# ---------------------------------------------------------------------------


class GhcnMonthlyAuditRow(_StrictModel):
    station_id: str
    year: int
    month: int
    expected_days: int
    valid_days: int
    qc_rejected_days: int
    missing_days: int
    true_zero_precip_days: int
    is_strict_complete_month: bool
    strict_monthly_total_mm: float | None
    partial_observed_total_mm: float | None
    source_revision: str = "met3_ghcn_daily_59_readonly"
    homogenization_status: Literal["NOT_APPLIED"] = "NOT_APPLIED"


def audit_ghcn_station_monthly_prcp(
    csv_path: Path,
    station_id: str,
    *,
    start_year: int = 1991,
    end_year: int = 2025,
) -> list[GhcnMonthlyAuditRow]:
    """Read-only monthly PRCP completeness audit on a GHCN-Daily station CSV.

    Missing daily precipitation is NEVER zero-filled; true zero precipitation is tracked separately.
    """
    by_ym: dict[tuple[int, int], dict[str, Any]] = {}
    with csv_path.open("r", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for row in reader:
            d_str = row.get("DATE", "")
            if len(d_str) < 10:
                continue
            try:
                yr = int(d_str[0:4])
                mo = int(d_str[5:7])
            except ValueError:
                continue
            if yr < start_year or yr > end_year:
                continue
            bucket = by_ym.setdefault(
                (yr, mo),
                {"valid": 0, "qc_rej": 0, "zeros": 0, "sum_mm": 0.0},
            )
            raw_prcp = (row.get("PRCP") or "").strip()
            attrs = (row.get("PRCP_ATTRIBUTES") or "").strip()
            if not raw_prcp:
                continue
            # GHCN wide CSV attributes: MFLAG,QFLAG,SFLAG,OBSTIME
            attr_parts = attrs.split(",") if attrs else []
            qflag = attr_parts[1].strip() if len(attr_parts) >= 2 else ""
            if qflag:
                bucket["qc_rej"] += 1
                continue
            try:
                val_tenths_mm = float(raw_prcp)
            except ValueError:
                bucket["qc_rej"] += 1
                continue
            if not math.isfinite(val_tenths_mm) or val_tenths_mm < 0.0:
                bucket["qc_rej"] += 1
                continue
            val_mm = val_tenths_mm / 10.0
            bucket["valid"] += 1
            bucket["sum_mm"] += val_mm
            if val_mm == 0.0:
                bucket["zeros"] += 1

    out: list[GhcnMonthlyAuditRow] = []
    for yr in range(start_year, end_year + 1):
        for mo in range(1, 13):
            exp = days_in_calendar_month(yr, mo)
            b = by_ym.get(
                (yr, mo), {"valid": 0, "qc_rej": 0, "zeros": 0, "sum_mm": 0.0}
            )
            valid = int(b["valid"])
            qc_rej = int(b["qc_rej"])
            missing = max(0, exp - valid - qc_rej)
            strict_ok = valid == exp and qc_rej == 0
            out.append(
                GhcnMonthlyAuditRow(
                    station_id=station_id,
                    year=yr,
                    month=mo,
                    expected_days=exp,
                    valid_days=valid,
                    qc_rejected_days=qc_rej,
                    missing_days=missing,
                    true_zero_precip_days=int(b["zeros"]),
                    is_strict_complete_month=strict_ok,
                    strict_monthly_total_mm=round(float(b["sum_mm"]), 3)
                    if strict_ok
                    else None,
                    partial_observed_total_mm=round(float(b["sum_mm"]), 3)
                    if valid > 0
                    else None,
                )
            )
    return out


# ---------------------------------------------------------------------------
# 4. Native 0.1 deg Grid & Area-Conserving Crosswalk (Section 13)
# ---------------------------------------------------------------------------


def compute_grid_fingerprint(lats: Sequence[float], lons: Sequence[float]) -> str:
    """Order-independent SHA-256 fingerprint of sorted rounded (lat, lon) grid coordinates."""
    sorted_lats = sorted(round(float(x), 4) for x in lats)
    sorted_lons = sorted(round(float(x), 4) for x in lons)
    payload = f"lats={sorted_lats}|lons={sorted_lons}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def canonical_era5_land_cell_id(lat: float, lon: float) -> str:
    """BBOX-order-independent canonical spatial ID from centroid coordinates."""
    ilat = int(round(float(lat) * 100))
    ilon = int(round(float(lon) * 100))
    return f"era5l_lat{ilat:+05d}_lon{ilon:+05d}"


def build_era5_land_native_grid_cells(
    lats: Sequence[float],
    lons: Sequence[float],
    land_mask: Sequence[Sequence[bool]],
    turkiye_union_geom: BaseGeometry,
    half_step: float = 0.05,
) -> tuple[list[dict[str, Any]], dict[str, Polygon]]:
    """Build deterministic 0.1 deg native ERA5-Land cells intersecting Turkiye with grid fingerprint."""
    grid_fp = compute_grid_fingerprint(lats, lons)
    prep_union = prep(turkiye_union_geom)
    cells: list[dict[str, Any]] = []
    cell_geoms: dict[str, Polygon] = {}
    for r, lat in enumerate(lats):
        for c, lon in enumerate(lons):
            poly = box(
                lon - half_step, lat - half_step, lon + half_step, lat + half_step
            )
            if not prep_union.intersects(poly):
                continue
            inter = poly.intersection(turkiye_union_geom)
            cell_area = geodesic_area_km2(poly)
            inter_area = geodesic_area_km2(inter)
            if inter_area <= 0.0:
                continue
            cid = f"era5l_r{r:03d}_c{c:03d}"
            canon_id = canonical_era5_land_cell_id(lat, lon)
            is_land = bool(land_mask[r][c])
            cells.append(
                {
                    "cell_id": cid,
                    "canonical_cell_id": canon_id,
                    "grid_fingerprint": grid_fp,
                    "grid_id": "era5_land_native_0p10_v1",
                    "row_idx": r,
                    "col_idx": c,
                    "centroid_lat": round(float(lat), 4),
                    "centroid_lon": round(float(lon), 4),
                    "cell_area_km2": cell_area,
                    "turkiye_overlap_area_km2": inter_area,
                    "turkiye_overlap_fraction": round(
                        min(1.0, inter_area / cell_area), 6
                    ),
                    "land_valid": is_land,
                }
            )
            cell_geoms[cid] = poly
    return cells, cell_geoms


def summarize_grid_coverage_areas(
    cells: Sequence[Mapping[str, Any]],
    turkiye_total_area_km2: float,
    *,
    variable_valid_cell_ids: set[str] | None = None,
    period_valid_cell_ids: set[str] | None = None,
    missing_land_cell_ids: set[str] | None = None,
) -> dict[str, Any]:
    """Explicitly separate geometric coverage from static-land, variable-valid, and period-valid areas."""
    geom_area = sum(float(c["turkiye_overlap_area_km2"]) for c in cells)
    static_land_area = sum(
        float(c["turkiye_overlap_area_km2"]) for c in cells if bool(c["land_valid"])
    )
    masked_coastal_area = sum(
        float(c["turkiye_overlap_area_km2"]) for c in cells if not bool(c["land_valid"])
    )
    var_ids = (
        variable_valid_cell_ids
        if variable_valid_cell_ids is not None
        else {str(c["cell_id"]) for c in cells if bool(c["land_valid"])}
    )
    per_ids = period_valid_cell_ids if period_valid_cell_ids is not None else var_ids
    miss_ids = missing_land_cell_ids or set()

    var_area = sum(
        float(c["turkiye_overlap_area_km2"])
        for c in cells
        if str(c["cell_id"]) in var_ids
    )
    period_area = sum(
        float(c["turkiye_overlap_area_km2"])
        for c in cells
        if str(c["cell_id"]) in per_ids
    )
    missing_land_area = sum(
        float(c["turkiye_overlap_area_km2"])
        for c in cells
        if str(c["cell_id"]) in miss_ids
    )
    uncovered = max(0.0, round(turkiye_total_area_km2 - geom_area, 4))
    return {
        "turkiye_total_area_km2": round(turkiye_total_area_km2, 4),
        "geometric_coverage_area_km2": round(geom_area, 4),
        "static_valid_land_coverage_area_km2": round(static_land_area, 4),
        "variable_valid_coverage_area_km2": round(var_area, 4),
        "period_specific_coverage_area_km2": round(period_area, 4),
        "missing_invalid_land_area_km2": round(missing_land_area, 4),
        "masked_coastal_area_km2": round(masked_coastal_area, 4),
        "uncovered_area_km2": uncovered,
        "geometric_coverage_fraction": round(geom_area / turkiye_total_area_km2, 6)
        if turkiye_total_area_km2 > 0
        else 0.0,
        "valid_land_coverage_fraction": round(
            static_land_area / turkiye_total_area_km2, 6
        )
        if turkiye_total_area_km2 > 0
        else 0.0,
    }


def compute_area_conserving_crosswalk(
    source_geoms: Mapping[str, BaseGeometry],
    target_geoms: Mapping[str, BaseGeometry],
    *,
    source_group_name: str,
    target_group_name: str,
    target_level_tag: str = "SINGLE_LEVEL",
    numerical_tolerance_km2: float = 1.0,
    strict_reject_overlap_excess: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Compute conservative area-weighted crosswalk within a SINGLE non-nested target level.

    Computes pre-clamp sum_overlap_area, union_overlap_area, duplicate_overlap_excess,
    gap_area, and conservation_residual to detect & quarantine nested/overlapping sources.
    """
    links: list[dict[str, Any]] = []
    target_total_area = 0.0
    sum_overlap_area = 0.0
    union_overlap_area = 0.0
    for tid, tgeom in target_geoms.items():
        t_area = geodesic_area_km2(tgeom)
        target_total_area += t_area
        if t_area <= 0.0:
            continue
        target_inter_geoms: list[BaseGeometry] = []
        for sid, sgeom in source_geoms.items():
            if not tgeom.intersects(sgeom):
                continue
            inter_geom = tgeom.intersection(sgeom)
            inter_area = geodesic_area_km2(inter_geom)
            if inter_area <= 0.0:
                continue
            s_area = geodesic_area_km2(sgeom)
            sum_overlap_area += inter_area
            target_inter_geoms.append(inter_geom)
            links.append(
                {
                    "source_id": sid,
                    "target_id": tid,
                    "target_level_tag": target_level_tag,
                    "overlap_area_km2": inter_area,
                    "target_weight": round(inter_area / t_area, 6),
                    "source_overlap_fraction": round(min(1.0, inter_area / s_area), 6)
                    if s_area > 0.0
                    else 0.0,
                }
            )
        if target_inter_geoms:
            union_overlap_area += geodesic_area_km2(unary_union(target_inter_geoms))

    duplicate_overlap_excess = max(0.0, round(sum_overlap_area - union_overlap_area, 4))
    gap_area = max(0.0, round(target_total_area - union_overlap_area, 4))
    conservation_residual = round(sum_overlap_area - target_total_area, 4)
    overlap_qc_status = (
        "QUARANTINED_OVERLAP_EXCESS"
        if duplicate_overlap_excess > numerical_tolerance_km2
        else "VALID_CONSERVED"
    )
    if strict_reject_overlap_excess and overlap_qc_status != "VALID_CONSERVED":
        raise ValueError(
            f"Crosswalk overlap excess ({duplicate_overlap_excess} km2) exceeds tolerance "
            f"({numerical_tolerance_km2} km2) — possible nested or overlapping source polygons."
        )
    summary = {
        "source_group": source_group_name,
        "target_group": target_group_name,
        "target_level_tag": target_level_tag,
        "target_entity_count": len(target_geoms),
        "link_count": len(links),
        "target_total_area_km2": round(target_total_area, 4),
        "sum_overlap_area_km2": round(sum_overlap_area, 4),
        "union_overlap_area_km2": round(union_overlap_area, 4),
        "target_covered_area_km2": round(union_overlap_area, 4),
        "duplicate_overlap_excess_km2": duplicate_overlap_excess,
        "gap_area_km2": gap_area,
        "uncovered_area_km2": gap_area,
        "conservation_residual_km2": conservation_residual,
        "numerical_tolerance_km2": numerical_tolerance_km2,
        "qc_status": overlap_qc_status,
        "coverage_fraction": round(union_overlap_area / target_total_area, 6)
        if target_total_area > 0.0
        else 0.0,
    }
    return links, summary


# ---------------------------------------------------------------------------
# 5. Window-Specific SPI/SPEI Readiness & Candidate Baseline Status (Section 14)
# ---------------------------------------------------------------------------


CandidateBaselineStatus = Literal[
    "INSUFFICIENT",
    "PARTIAL",
    "CANDIDATE_QC_ELIGIBLE",
    "METHOD_REVIEW_REQUIRED",
]


def evaluate_monthly_window_readiness(
    available_ym: set[tuple[int, int]],
    *,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
    warmup_start_year: int = 1989,
    warmup_end_year: int = 1990,
    eval_start_year: int = 2021,
    eval_end_year: int = 2025,
) -> dict[str, Any]:
    """Compute warm-up/reference/evaluation completeness & window-specific rolling readiness.

    NEVER promotes status to FROZEN; 360 reference months alone is NOT proof of SPI-24 adequacy!
    """
    warmup_exp = (warmup_end_year - warmup_start_year + 1) * 12
    ref_exp = (reference_end_year - reference_start_year + 1) * 12
    eval_exp = (eval_end_year - eval_start_year + 1) * 12

    warmup_got = sum(
        1
        for y in range(warmup_start_year, warmup_end_year + 1)
        for m in range(1, 13)
        if (y, m) in available_ym
    )
    ref_got = sum(
        1
        for y in range(reference_start_year, reference_end_year + 1)
        for m in range(1, 13)
        if (y, m) in available_ym
    )
    eval_got = sum(
        1
        for y in range(eval_start_year, eval_end_year + 1)
        for m in range(1, 13)
        if (y, m) in available_ym
    )

    window_readiness: dict[str, dict[str, Any]] = {}
    for w in SPI_CANDIDATE_WINDOWS_MONTHS:
        per_cal_month: dict[int, int] = {m: 0 for m in range(1, 13)}
        for y in range(reference_start_year, reference_end_year + 1):
            for m in range(1, 13):
                # Check all w months ending at (y, m) are present
                ok = True
                for back in range(w):
                    tot = y * 12 + (m - 1) - back
                    by, bm0 = divmod(tot, 12)
                    if (by, bm0 + 1) not in available_ym:
                        ok = False
                        break
                if ok:
                    per_cal_month[m] += 1
        min_cal = min(per_cal_month.values())
        req_years = reference_end_year - reference_start_year + 1
        if min_cal >= req_years:
            status: CandidateBaselineStatus = "CANDIDATE_QC_ELIGIBLE"
        elif min_cal >= int(req_years * 0.8):
            status = "PARTIAL"
        else:
            status = "INSUFFICIENT"
        window_readiness[f"{w}m"] = {
            "window_months": w,
            "min_complete_rolling_years_across_12_months": min_cal,
            "required_years": req_years,
            "per_calendar_month_complete_windows": per_cal_month,
            "candidate_status": status,
            "baseline_frozen": False,
        }

    return {
        "warmup_1989_1990": {
            "expected_months": warmup_exp,
            "acquired_months": warmup_got,
        },
        "reference_1991_2020": {"expected_months": ref_exp, "acquired_months": ref_got},
        "evaluation_2021_2025": {
            "expected_months": eval_exp,
            "acquired_months": eval_got,
        },
        "window_readiness": window_readiness,
        "baseline_frozen": False,
    }


def evaluate_per_cell_monthly_readiness(
    cell_series: Mapping[str, Mapping[tuple[int, int], float | None]],
    *,
    duplicate_months_by_cell: Mapping[str, int] | None = None,
    reference_start_year: int = 1991,
    reference_end_year: int = 2020,
    warmup_start_year: int = 1989,
    warmup_end_year: int = 1990,
    eval_start_year: int = 2021,
    eval_end_year: int = 2025,
) -> dict[str, Any]:
    """Per-cell, time-varying missingness & QC readiness check across 444 expected months.

    Never returns a blanket PASS when any cell has missing months, negative precip,
    all-zero, or constant series.
    """
    expected_ym = [
        (y, m)
        for y in range(warmup_start_year, eval_end_year + 1)
        for m in range(1, 13)
    ]
    total_exp = len(expected_ym)
    dup_map = duplicate_months_by_cell or {}

    eligible_cells: list[str] = []
    excluded_cells: dict[str, list[str]] = {}
    per_cell_stats: dict[str, dict[str, Any]] = {}
    readiness_cache: dict[frozenset[tuple[int, int]], dict[str, Any]] = {}

    for cid, series in sorted(cell_series.items()):
        reasons: list[str] = []
        dup_cnt = int(dup_map.get(cid, 0))
        if dup_cnt > 0:
            reasons.append(f"DUPLICATE_MONTHS:{dup_cnt}")

        valid_ym: set[tuple[int, int]] = set()
        neg_cnt = 0
        miss_cnt = 0
        ref_vals: list[float] = []
        for ym in expected_ym:
            val = series.get(ym)
            if val is None or not math.isfinite(val):
                miss_cnt += 1
            elif val < 0.0:
                neg_cnt += 1
            else:
                valid_ym.add(ym)
                if reference_start_year <= ym[0] <= reference_end_year:
                    ref_vals.append(val)

        if miss_cnt > 0:
            reasons.append(f"MISSING_MONTHS:{miss_cnt}")
        if neg_cnt > 0:
            reasons.append(f"NEGATIVE_PRECIP:{neg_cnt}")

        all_zero = len(ref_vals) > 0 and all(v == 0.0 for v in ref_vals)
        constant_series = (
            len(ref_vals) > 1 and max(ref_vals) == min(ref_vals) and not all_zero
        )
        if all_zero:
            reasons.append("ALL_ZERO_REFERENCE_SERIES")
        if constant_series:
            reasons.append("CONSTANT_REFERENCE_SERIES")

        valid_key = frozenset(valid_ym)
        if valid_key not in readiness_cache:
            readiness_cache[valid_key] = evaluate_monthly_window_readiness(
                valid_ym,
                reference_start_year=reference_start_year,
                reference_end_year=reference_end_year,
                warmup_start_year=warmup_start_year,
                warmup_end_year=warmup_end_year,
                eval_start_year=eval_start_year,
                eval_end_year=eval_end_year,
            )
        rd = readiness_cache[valid_key]
        for wk, winfo in rd["window_readiness"].items():
            if winfo["candidate_status"] != "CANDIDATE_QC_ELIGIBLE":
                reasons.append(f"WINDOW_{wk}_{winfo['candidate_status']}")

        per_cell_stats[cid] = {
            "expected_months": total_exp,
            "valid_months": len(valid_ym),
            "missing_months": miss_cnt,
            "duplicate_months": dup_cnt,
            "negative_precip_months": neg_cnt,
            "all_zero_series": all_zero,
            "constant_series": constant_series,
            "warmup_months": rd["warmup_1989_1990"]["acquired_months"],
            "reference_months": rd["reference_1991_2020"]["acquired_months"],
            "evaluation_months": rd["evaluation_2021_2025"]["acquired_months"],
            "eligible": len(reasons) == 0,
            "exclusion_reasons": reasons,
        }
        if reasons:
            excluded_cells[cid] = reasons
        else:
            eligible_cells.append(cid)

    return {
        "candidate_cells_count": len(cell_series),
        "eligible_cells_count": len(eligible_cells),
        "excluded_cells_count": len(excluded_cells),
        "all_cells_eligible": len(excluded_cells) == 0 and len(eligible_cells) > 0,
        "excluded_cells": excluded_cells,
        "per_cell_stats": per_cell_stats,
    }


# ---------------------------------------------------------------------------
# 6. Strict Station-Grid Comparison Metrics (Section 15)
# ---------------------------------------------------------------------------


def compute_station_grid_comparison(
    station_values: Sequence[float],
    grid_values: Sequence[float],
    *,
    min_samples: int = 12,
) -> dict[str, Any]:
    """Compare strict-complete station monthly totals vs native grid cell values."""
    if len(station_values) != len(grid_values):
        raise ValueError("station_values and grid_values must share length.")
    n = len(station_values)
    if n < min_samples:
        return {
            "status": "INSUFFICIENT_DATA",
            "sample_count": n,
            "bias": None,
            "mae": None,
            "rmse": None,
            "pearson_r": None,
            "note": f"Fewer than {min_samples} strict-complete paired months; metrics withheld (NULL).",
        }
    for s, g in zip(station_values, grid_values, strict=True):
        if not (math.isfinite(s) and math.isfinite(g)):
            raise ValueError("Non-finite value in station-grid comparison.")
    diffs = [g - s for s, g in zip(station_values, grid_values, strict=True)]
    bias = sum(diffs) / n
    mae = sum(abs(d) for d in diffs) / n
    rmse = math.sqrt(sum(d * d for d in diffs) / n)
    s_mean = sum(station_values) / n
    g_mean = sum(grid_values) / n
    s_var = sum((x - s_mean) ** 2 for x in station_values)
    g_var = sum((y - g_mean) ** 2 for y in grid_values)
    r = (
        max(
            -1.0,
            min(
                1.0,
                sum(
                    (x - s_mean) * (y - g_mean)
                    for x, y in zip(station_values, grid_values, strict=True)
                )
                / math.sqrt(s_var * g_var),
            ),
        )
        if (s_var > 0.0 and g_var > 0.0)
        else None
    )
    return {
        "status": "COMPUTED_EXPLORATORY_REANALYSIS_VS_STATION",
        "sample_count": n,
        "bias": round(bias, 4),
        "mae": round(mae, 4),
        "rmse": round(rmse, 4),
        "pearson_r": round(r, 4) if r is not None else None,
        "note": "Reanalysis-vs-station diagnostic only; NOT an independent operational forecast verification.",
    }
