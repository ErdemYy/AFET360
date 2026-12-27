"""AVALANCHE-2: National Historical Avalanche Inventory, Reconciliation,
Read-Only AV-1R Terrain Matching & Label Readiness Pipeline.

Strictly enforces:
- Every event record is derived ONLY from verified full-text CC-BY-3.0 acquired sources
  (Aydin et al. 2014, NHESS, DOI: 10.5194/nhess-14-1145-2014).
- ZERO fabricated dates, coordinates, impacts, or target-count padding.
- 3-level separation: SOURCE_RECORD -> RECONCILIATION_CANDIDATE -> CANONICAL_AVALANCHE_EVENT.
- Ambiguous duplicates NEVER auto-merged; sequential pairs & distinct dates preserved.
- Read-only reuse of AV-1R Copernicus DEM GLO-30 & WorldCover 2021 rasters.
- SETTLEMENT_CENTROID / POINT_IMPACT NEVER treated as release zones (release_slope = NULL).
- Events outside the 19 AV-1R DEM tiles remain in inventory as OUTSIDE_AVAILABLE_TERRAIN_COVERAGE.
- Unreported impacts remain NULL (NEVER 0); single-event vs aggregate statistics separated.
- negative_label_count = 0; model training NOT started.
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np
import rasterio

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.avalanche.contracts import (  # noqa: E402
    DocumentedAvalancheImpactContract,
    resolve_turkiye_local_day_interval_utc,
)
from afet360_api.avalanche.historical_inventory import (  # noqa: E402
    ALL_TRAINING_TARGETS,
    AV2_INVENTORY_CONTRACT_VERSION,
    EventTerrainMatchContract,
    ReconciliationCandidateContract,
    SourceIndependenceSummaryContract,
    SourceRecordContract,
    build_canonical_event_from_fields,
    deterministic_av2_id,
    evaluate_all_training_targets,
    validate_corroborated_multi_source,
)
from afet360_api.avalanche.terrain_engine import (  # noqa: E402
    ESA_WORLDCOVER_CLASSES,
    TERRAIN_METHOD_VERSION,
    configure_cpu_thread_limits,
    get_peak_os_rss_mib,
)

AV1R_BASE_DIR = Path(
    r"C:\Users\Erdem\Documents\AFET360-Avalanche-AV1\.local\research\avalanche\av1"
)
AV2_DIR = REPO_ROOT / ".local" / "research" / "avalanche" / "av2"


def _sample_raster_at_lonlat(path: Path, lon: float, lat: float) -> float | None:
    if not path.exists():
        return None
    with rasterio.open(path) as src:
        b = src.bounds
        if not (b.left <= lon <= b.right and b.bottom <= lat <= b.top):
            return None
        row, col = src.index(lon, lat)
        if not (0 <= row < src.height and 0 <= col < src.width):
            return None
        val = float(src.read(1, window=rasterio.windows.Window(col, row, 1, 1))[0, 0])
        if not np.isfinite(val):
            return None
        return val


def match_event_to_av1r_terrain(
    event_id: str,
    geometry_type: str,
    lat: float | None,
    lon: float | None,
) -> EventTerrainMatchContract:
    """Read-only terrain & land-cover matching against AV-1R artifacts."""
    match_id = deterministic_av2_id("av2tm", event_id)
    if lat is None or lon is None:
        return EventTerrainMatchContract(
            match_id=match_id,
            event_id=event_id,
            coverage_status="NO_VERIFIED_COORDINATES_NOT_MATCHED",
            dem_tile_id=None,
            release_terrain_eligible=False,
            spatial_support_note=(
                "No verified coordinates in acquired CC-BY source; coordinates are NEVER "
                "fabricated from province or pass names."
            ),
        )

    tile_lat = int(np.floor(lat))
    tile_lon = int(np.floor(lon))
    tid = f"N{tile_lat:02d}E{tile_lon:03d}"

    # Search read-only AV-1R raw DEM and persisted v1r derivative rasters
    dem_candidates = [
        AV1R_BASE_DIR / "raw" / "copernicus_dem_glo30" / f"Copernicus_DSM_COG_10_N{tile_lat:02d}_00_E{tile_lon:03d}_00_DEM.tif",
        Path(r"C:\Users\Erdem\Documents\AFET360\.local\landslide\terrain\raw") / f"Copernicus_DSM_COG_10_N{tile_lat:02d}_00_E{tile_lon:03d}_00_DEM.tif",
        Path(r"C:\Users\Erdem\Documents\AFET360\.local\terrain\raw") / f"Copernicus_DSM_COG_10_N{tile_lat:02d}_00_E{tile_lon:03d}_00_DEM.tif",
    ]
    dem_path = next((p for p in dem_candidates if p.exists()), None)
    if dem_path is None:
        return EventTerrainMatchContract(
            match_id=match_id,
            event_id=event_id,
            coverage_status="OUTSIDE_AVAILABLE_TERRAIN_COVERAGE",
            dem_tile_id=tid,
            release_terrain_eligible=False,
            spatial_support_note=(
                f"Coordinates ({lat:.4f}N, {lon:.4f}E) fall in tile {tid}, which is outside "
                "the 19 locally acquired AV-1R DEM tiles; event retained in inventory."
            ),
        )

    elev = _sample_raster_at_lonlat(dem_path, lon, lat)
    proc_dir = AV1R_BASE_DIR / "processed" / "v1r"
    local_slope = _sample_raster_at_lonlat(proc_dir / f"{tid}_slope_deg.tif", lon, lat)
    local_tri = _sample_raster_at_lonlat(proc_dir / f"{tid}_tri_m.tif", lon, lat)
    local_aspect = _sample_raster_at_lonlat(proc_dir / f"{tid}_aspect_deg.tif", lon, lat)
    local_prof = _sample_raster_at_lonlat(
        proc_dir / f"{tid}_profile_curvature_m_inv.tif", lon, lat
    )
    local_plan = _sample_raster_at_lonlat(
        proc_dir / f"{tid}_plan_curvature_m_inv.tif", lon, lat
    )

    # Sample native 10m ESA WorldCover 2021 if tile covers (lon, lat)
    wc_code: int | None = None
    wc_name: str | None = None
    wc_dir = AV1R_BASE_DIR / "raw" / "esa_worldcover_2021"
    if wc_dir.exists():
        for wcp in sorted(wc_dir.glob("ESA_WorldCover_10m_2021_v200_*_Map.tif")):
            val = _sample_raster_at_lonlat(wcp, lon, lat)
            if val is not None and int(val) in ESA_WORLDCOVER_CLASSES:
                wc_code = int(val)
                wc_name = ESA_WORLDCOVER_CLASSES[wc_code]
                break

    is_release = geometry_type in {"POINT_RELEASE", "RELEASE_POLYGON"}
    if is_release:
        return EventTerrainMatchContract(
            match_id=match_id,
            event_id=event_id,
            coverage_status="MATCHED_RELEASE_TERRAIN_VERIFIED",
            dem_tile_id=tid,
            release_terrain_eligible=True,
            site_elevation_m=round(elev, 2) if elev is not None else None,
            release_slope_deg=round(local_slope, 3) if local_slope is not None else None,
            release_aspect_deg=round(local_aspect, 2) if local_aspect is not None else None,
            release_tri_m=round(local_tri, 3) if local_tri is not None else None,
            release_profile_curvature_m_inv=round(local_prof, 6)
            if local_prof is not None
            else None,
            release_plan_curvature_m_inv=round(local_plan, 6)
            if local_plan is not None
            else None,
            site_local_slope_deg=round(local_slope, 3) if local_slope is not None else None,
            site_local_tri_m=round(local_tri, 3) if local_tri is not None else None,
            land_cover_class_code=wc_code,
            land_cover_class_name=wc_name,
            spatial_support_note=f"Matched to verified AV-1R tile {tid} with release-zone geometry.",
        )

    # POINT_IMPACT / SETTLEMENT_CENTROID -> NEVER emit release_slope_deg!
    return EventTerrainMatchContract(
        match_id=match_id,
        event_id=event_id,
        coverage_status="MATCHED_SITE_CONTEXT_ONLY_NOT_RELEASE",
        dem_tile_id=tid,
        release_terrain_eligible=False,
        site_elevation_m=round(elev, 2) if elev is not None else None,
        release_slope_deg=None,
        release_aspect_deg=None,
        release_tri_m=None,
        release_profile_curvature_m_inv=None,
        release_plan_curvature_m_inv=None,
        site_local_slope_deg=round(local_slope, 3) if local_slope is not None else None,
        site_local_tri_m=round(local_tri, 3) if local_tri is not None else None,
        land_cover_class_code=wc_code,
        land_cover_class_name=wc_name,
        spatial_support_note=(
            f"Matched to AV-1R tile {tid} for village/impact site context only; "
            f"geometry_type={geometry_type} is NOT a verified release zone, so release_slope_deg=NULL."
        ),
    )


def main() -> None:
    configure_cpu_thread_limits(2)
    t0 = time.monotonic()
    ledger_path = AV2_DIR / "av2_acquisition_ledger.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))

    nhess_src = next(
        s for s in ledger["sources"] if s["source_key"] == "aydin_2014_nhess"
    )
    assert nhess_src["acquisition_status"] == "FULL_TEXT_PDF_ACQUIRED_VERIFIED_CC_BY"
    nhess_sha = nhess_src["source_sha256"]
    nhess_doi = "https://doi.org/10.5194/nhess-14-1145-2014"
    nhess_rev = "nhess_14_1145_2014_cc_by_3_0"

    # =========================================================================
    # LEVEL 1: SOURCE_RECORD (13 real records extracted verbatim from CC-BY PDF)
    # =========================================================================
    def _sr(
        key_tag: str,
        citation_chain: str,
        prov_code: str,
        prov_name: str,
        district: str | None,
        locality: str | None,
        rep_date: str,
        prec: str,
        time_local: str | None,
        tz_known: bool,
        series: str,
        gtype: str,
        lat: float | None,
        lon: float | None,
        coord_note: str,
        obs_m: dict[str, Any],
        mod_m: dict[str, Any],
        imp_scope: str,
        imp_raw: dict[str, Any],
        ev_status: str,
    ) -> SourceRecordContract:
        return SourceRecordContract(
            source_record_id=deterministic_av2_id("av2sr", nhess_rev, key_tag),
            source_id="academic_turkiye_avalanche_inventories",
            source_key="aydin_2014_nhess",
            source_revision=nhess_rev,
            doi_or_url=nhess_doi,
            source_sha256=nhess_sha,
            citation_chain=citation_chain,
            province_code=prov_code,
            province_name=prov_name,
            district_name=district,
            locality_name=locality,
            reported_date_text=rep_date,
            event_time_precision=prec,  # type: ignore[arg-type]
            reported_time_local_text=time_local,
            reported_timezone_known=tz_known,
            event_series_class=series,  # type: ignore[arg-type]
            geometry_type=gtype,  # type: ignore[arg-type]
            latitude_deg=lat,
            longitude_deg=lon,
            coordinate_source_note=coord_note,
            observed_measurements_json=obs_m,
            model_derived_estimates_json=mod_m,
            documented_impact_scope=imp_scope,  # type: ignore[arg-type]
            documented_impacts_raw_json=imp_raw,
            evidence_status=ev_status,  # type: ignore[arg-type]
            full_text_verified=True,
            is_synthetic=False,
        )

    # Exact coordinates reported in Aydin et al. (2014) Section 4:
    # Uzengili village: 40°29'30"N, 40°23'00"E = 40.491667, 40.383333 (1950 m a.s.l.)
    # Yaylaonu village: 40°35'15"N, 40°18'00"E = 40.587500, 40.300000 (1700-1900 m a.s.l.)
    uz_lat, uz_lon = 40.491667, 40.383333
    ya_lat, ya_lon = 40.587500, 40.300000

    sr_uz_1993_gurer = _sr(
        "uzengili_1993_gurer_naaim_1993",
        "Gurer & Naaim (1993) as cited in Aydin et al. (2014) NHESS Sec 4.1",
        "TR-69",
        "Bayburt",
        "Merkez",
        "Üzengili village (Soğanlı Mountains)",
        "1993-01-18",
        "EXACT_MINUTE",
        "07:30 LT (EET UTC+2 -> 05:30 UTC)",
        True,
        "SEQUENTIAL_AVALANCHE_PAIR",
        "SETTLEMENT_CENTROID",
        uz_lat,
        uz_lon,
        "Village coordinates 40°29'30\"N 40°23'00\"E reported in Aydin et al. (2014) Sec 4; settlement impact zone, NOT release point.",
        {
            "observed_new_snow_cm": 70.0,
            "observed_old_snow_cm_range": [10.0, 20.0],
            "observed_deposition_height_m_range": [8.0, 10.0],
            "observed_elevation_village_m": 1950.0,
            "stopped_distance_before_valley_bottom_m": 500.0,
        },
        {"model_derived_release_depth_cm": 160.0, "model_derived_volume_gt_m3": 60000.0},
        "SINGLE_EVENT_DOCUMENTED",
        {
            "fatalities_count": 59,
            "injuries_count": 21,
            "buried_houses_count": 85,
            "destroyed_buildings_count": 72,
            "damaged_mosque": True,
        },
        "VERIFIED_PEER_REVIEWED",
    )
    sr_uz_1993_gdda = _sr(
        "uzengili_1993_gdda_aydin_2014",
        "GDDA archive sketch & villager interviews in Aydin et al. (2014) NHESS Sec 4.1 & 7.1",
        "TR-69",
        "Bayburt",
        "Merkez",
        "Üzengili village (Soğanlı Mountains)",
        "1993-01-18",
        "EXACT_MINUTE",
        "07:30 LT (EET UTC+2 -> 05:30 UTC)",
        True,
        "SEQUENTIAL_AVALANCHE_PAIR",
        "SETTLEMENT_CENTROID",
        uz_lat,
        uz_lon,
        "Village coordinates 40°29'30\"N 40°23'00\"E reported in Aydin et al. (2014) Sec 4; GDDA damaged-house sketch.",
        {
            "observed_deposition_height_eyewitness_m_range": [7.0, 8.0],
            "observed_elevation_village_m": 1950.0,
        },
        {"model_derived_release_depth_cm": 160.0, "ramms_mosque_pressure_kpa": [10.0, 20.0]},
        "SINGLE_EVENT_DOCUMENTED",
        {
            "fatalities_count": 59,
            "injuries_count": 21,
            "buried_houses_count": 85,
            "destroyed_buildings_count": 72,
            "damaged_mosque": True,
        },
        "VERIFIED_PEER_REVIEWED",
    )
    sr_uz_1993_first = _sr(
        "uzengili_1993_first_channel_fill",
        "Aydin et al. (2014) NHESS Sec 4.1 & 7.1 (first sequential avalanche filling channel)",
        "TR-69",
        "Bayburt",
        "Merkez",
        "Üzengili channel (Soğanlı Mountains)",
        "1993-01-18",
        "EXACT_HOUR",
        "a few minutes before 07:30 LT (no exact minute documented)",
        True,
        "SEQUENTIAL_AVALANCHE_PAIR",
        "SETTLEMENT_CENTROID",
        uz_lat,
        uz_lon,
        "Same valley corridor as Üzengili village; filled channel enabling second slide.",
        {"observed_elevation_village_m": 1950.0},
        {"ramms_scenario_s3_first_release_zone": "zone_1"},
        "UNREPORTED_NULL",
        {},
        "VERIFIED_PEER_REVIEWED",
    )
    sr_uz_1890 = _sr(
        "uzengili_circa_1890_oral",
        "Villager oral recollection reported in Aydin et al. (2014) NHESS Sec 4.1",
        "TR-69",
        "Bayburt",
        "Merkez",
        "Üzengili village",
        "around 1890",
        "YEAR_ONLY",
        None,
        False,
        "SINGLE_AVALANCHE",
        "SETTLEMENT_CENTROID",
        uz_lat,
        uz_lon,
        "Village coordinates 40°29'30\"N 40°23'00\"E; approximate oral report.",
        {},
        {},
        "SINGLE_EVENT_DOCUMENTED",
        {"destroyed_buildings_count": 10},
        "UNVERIFIED_REPORT",
    )
    sr_ya_1981 = _sr(
        "yaylaonu_1981_aydin_2014",
        "Field interviews by authors in Aydin et al. (2014) NHESS Sec 4.2 & 7.1",
        "TR-61",
        "Trabzon",
        "Çaykara",
        "Yaylaönü village (Soğanlı Mountains)",
        "1981 (day/month unrecorded; 09:00 LT)",
        "YEAR_ONLY",
        "09:00 LT (date day/month unrecorded)",
        False,
        "SINGLE_AVALANCHE",
        "SETTLEMENT_CENTROID",
        ya_lat,
        ya_lon,
        "Village coordinates 40°35'15\"N 40°18'00\"E reported in Aydin et al. (2014) Sec 4; impact/village zone.",
        {
            "observed_snowfall_24h_cm_range": [90.0, 100.0],
            "observed_runout_length_m": 2000.0,
            "observed_deposition_height_m_range": [6.0, 7.0],
            "observed_elevation_village_m_range": [1700.0, 1900.0],
        },
        {"model_derived_release_depth_cm": 160.0, "model_derived_volume_gt_m3": 60000.0},
        "SINGLE_EVENT_DOCUMENTED",
        {
            "destroyed_buildings_count": 3,
            "damaged_buildings_count": 4,
            "affected_infrastructure": ["village_school_roof_doors_windows"],
        },
        "VERIFIED_PEER_REVIEWED",
    )
    sr_ya_1850s = _sr(
        "yaylaonu_1850s_aydin_2014",
        "Aydin et al. (2014) NHESS Sec 4.2 (first recorded avalanche in Yaylaönü)",
        "TR-61",
        "Trabzon",
        "Çaykara",
        "Yaylaönü village",
        "1850s (exact year unknown)",
        "UNKNOWN",
        None,
        False,
        "SINGLE_AVALANCHE",
        "SETTLEMENT_CENTROID",
        ya_lat,
        ya_lon,
        "Village coordinates 40°35'15\"N 40°18'00\"E; historical settlement impact.",
        {},
        {},
        "SINGLE_EVENT_DOCUMENTED",
        {"fatalities_count": 3, "destroyed_buildings_count": 3},
        "VERIFIED_PEER_REVIEWED",
    )
    sr_ya_1974 = _sr(
        "yaylaonu_1974_aydin_2014",
        "Aydin et al. (2014) NHESS Sec 4.2 (second recorded avalanche in Yaylaönü)",
        "TR-61",
        "Trabzon",
        "Çaykara",
        "Yaylaönü village",
        "1974",
        "YEAR_ONLY",
        None,
        False,
        "SINGLE_AVALANCHE",
        "SETTLEMENT_CENTROID",
        ya_lat,
        ya_lon,
        "Village coordinates 40°35'15\"N 40°18'00\"E.",
        {},
        {},
        "UNREPORTED_NULL",
        {},
        "VERIFIED_PEER_REVIEWED",
    )
    sr_ya_1993 = _sr(
        "yaylaonu_1993_aydin_2014",
        "Aydin et al. (2014) NHESS Sec 4.2 (fourth recorded avalanche in Yaylaönü)",
        "TR-61",
        "Trabzon",
        "Çaykara",
        "Yaylaönü village",
        "1993",
        "YEAR_ONLY",
        None,
        False,
        "SINGLE_AVALANCHE",
        "SETTLEMENT_CENTROID",
        ya_lat,
        ya_lon,
        "Village coordinates 40°35'15\"N 40°18'00\"E.",
        {},
        {},
        "UNREPORTED_NULL",
        {},
        "VERIFIED_PEER_REVIEWED",
    )
    sr_zigana_2009 = _sr(
        "zigana_pass_2009_01_25",
        "Aydin et al. (2014) NHESS Sec 3 p.1147",
        "TR-61",
        "Trabzon",
        None,
        "Zigana Pass",
        "2009-01-25",
        "EXACT_DAY",
        None,
        False,
        "SINGLE_AVALANCHE",
        "ADMIN_PROVINCE_ONLY",
        None,
        None,
        "No exact coordinates reported in Aydin et al. (2014); province-level only (no fabricated coords).",
        {},
        {},
        "SINGLE_EVENT_DOCUMENTED",
        {"buried_count": 17, "fatalities_count": 10},
        "VERIFIED_PEER_REVIEWED",
    )
    sr_demirkazik_2006 = _sr(
        "demirkazik_aladaglar_2006_02_11",
        "Aydin et al. (2014) NHESS Sec 3 p.1147",
        "TR-51",
        "Niğde",
        "Çamardı",
        "Demirkazık Summit (Aladağlar Mountains, Central Taurus)",
        "2006-02-11",
        "EXACT_DAY",
        None,
        False,
        "SINGLE_AVALANCHE",
        "ADMIN_PROVINCE_ONLY",
        None,
        None,
        "No exact coordinates reported in Aydin et al. (2014); province-level only (no fabricated coords).",
        {},
        {},
        "SINGLE_EVENT_DOCUMENTED",
        {"buried_count": 14, "fatalities_count": 4},
        "VERIFIED_PEER_REVIEWED",
    )
    sr_kastamonu_1992_12_25 = _sr(
        "kastamonu_1992_12_25_gurer_1995",
        "Gurer et al. (1995) as cited in Aydin et al. (2014) NHESS Sec 3 p.1147-1148",
        "TR-37",
        "Kastamonu",
        None,
        "Kastamonu province (event 1 of Dec 1992 pair)",
        "1992-12-25",
        "EXACT_DAY",
        None,
        False,
        "MULTI_AVALANCHE_CYCLE",
        "ADMIN_PROVINCE_ONLY",
        None,
        None,
        "No exact coordinates in Aydin et al. (2014).",
        {},
        {},
        "MULTI_EVENT_AGGREGATE",
        {
            "combined_two_event_note": "Combined Dec 25 & Dec 30 1992 total: 13 fatalities, 2 injured, 17 houses damaged; per-event split unreported."
        },
        "VERIFIED_PEER_REVIEWED",
    )
    sr_kastamonu_1992_12_30 = _sr(
        "kastamonu_1992_12_30_gurer_1995",
        "Gurer et al. (1995) as cited in Aydin et al. (2014) NHESS Sec 3 p.1147-1148",
        "TR-37",
        "Kastamonu",
        None,
        "Kastamonu province (event 2 of Dec 1992 pair)",
        "1992-12-30",
        "EXACT_DAY",
        None,
        False,
        "MULTI_AVALANCHE_CYCLE",
        "ADMIN_PROVINCE_ONLY",
        None,
        None,
        "No exact coordinates in Aydin et al. (2014).",
        {},
        {},
        "MULTI_EVENT_AGGREGATE",
        {
            "combined_two_event_note": "Combined Dec 25 & Dec 30 1992 total: 13 fatalities, 2 injured, 17 houses damaged; per-event split unreported."
        },
        "VERIFIED_PEER_REVIEWED",
    )
    sr_kastamonu_kayaarkasi = _sr(
        "kastamonu_kayaarkasi_kose_2010",
        "Kose et al. (2010) as cited in Aydin et al. (2014) NHESS Sec 3 p.1148",
        "TR-37",
        "Kastamonu",
        None,
        "Kayaarkası avalanche track (starting zone ~900 m a.s.l.)",
        "December 1992 (exact date linkage to 25 vs 30 Dec unspecified)",
        "MONTH_ONLY",
        None,
        False,
        "UNKNOWN",
        "ADMIN_PROVINCE_ONLY",
        None,
        None,
        "No exact coordinates in Aydin et al. (2014); starting zone altitude ~900 m a.s.l.",
        {"observed_starting_zone_elevation_m": 900.0},
        {},
        "UNREPORTED_NULL",
        {},
        "VERIFIED_PEER_REVIEWED",
    )

    source_records: list[SourceRecordContract] = [
        sr_uz_1993_gurer,
        sr_uz_1993_gdda,
        sr_uz_1993_first,
        sr_uz_1890,
        sr_ya_1981,
        sr_ya_1850s,
        sr_ya_1974,
        sr_ya_1993,
        sr_zigana_2009,
        sr_demirkazik_2006,
        sr_kastamonu_1992_12_25,
        sr_kastamonu_1992_12_30,
        sr_kastamonu_kayaarkasi,
    ]

    # =========================================================================
    # LEVEL 3: CANONICAL_AVALANCHE_EVENT (11 canonical events — AV-2R hardened)
    # =========================================================================
    def _ce_id(slug: str) -> str:
        return deterministic_av2_id("av2ev", slug)

    zigana_start, zigana_end, zigana_tz = resolve_turkiye_local_day_interval_utc("2009-01-25")
    demirkazik_start, demirkazik_end, demirkazik_tz = resolve_turkiye_local_day_interval_utc("2006-02-11")
    kast25_start, kast25_end, kast25_tz = resolve_turkiye_local_day_interval_utc("1992-12-25")
    kast30_start, kast30_end, kast30_tz = resolve_turkiye_local_day_interval_utc("1992-12-30")

    canonical_specs: list[dict[str, Any]] = [
        {
            "event_id": _ce_id("tr69_uzengili_1993_01_18_main"),
            "source_records": [sr_uz_1993_gurer, sr_uz_1993_gdda],
            "event_series_class": "SEQUENTIAL_AVALANCHE_PAIR",
            "district": "Merkez",
            "locality": "Üzengili village (2nd destructive slide of sequential pair)",
            "event_time_utc": datetime(1993, 1, 18, 5, 30, tzinfo=timezone.utc),
            "event_date_local": "1993-01-18",
            "event_time_precision": "EXACT_MINUTE",
            "time_interval_start": datetime(1993, 1, 18, 5, 30, 0, tzinfo=timezone.utc),
            "time_interval_end": datetime(1993, 1, 18, 5, 30, 59, tzinfo=timezone.utc),
            "timezone_evidence": "IANA Europe/Istanbul: 1993-01-18 winter EET (UTC+02:00); 07:30 LT -> 05:30 UTC",
            "relative_event_order": 2,
            "source_reported_time_text": "18 January 1993, 07:30 LT (Aydin et al. 2014 Sec 4.1)",
            "event_year": 1993,
            "event_month": 1,
            "event_season_label": None,
            "geometry_type": "SETTLEMENT_CENTROID",
            "lat": uz_lat,
            "lon": uz_lon,
            "unc_m": 500.0,
            "unc_band": "M_50_TO_500",
            "coord_basis": "Village coordinates 40°29'30\"N 40°23'00\"E from Aydin et al. (2014) NHESS Sec 4 (impact/settlement centroid, NOT release zone).",
            "av_type": "DRY_SLAB",
            "trigger": "NATURAL",
            "impacts": DocumentedAvalancheImpactContract(
                fatalities_count=59,
                injuries_count=21,
                damaged_buildings_count=85,
                affected_infrastructure=("residential_houses_85_buried_72_destroyed", "village_mosque"),
                impact_verified=True,
                impact_notes="Cited from Gurer & Naaim (1993) and GDDA sketch inside single acquired PDF Aydin et al. (2014) NHESS (NOT independent multi-document corroboration).",
            ),
            "impact_scope": "SINGLE_EVENT_DOCUMENTED",
            "destroyed_buildings": 72,
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "province_code": "TR-69",
            "province_name": "Bayburt",
            "observed_measurements": sr_uz_1993_gurer.observed_measurements_json,
            "model_derived_estimates": sr_uz_1993_gurer.model_derived_estimates_json,
        },
        {
            "event_id": _ce_id("tr69_uzengili_1993_01_18_first_channel_fill"),
            "source_records": [sr_uz_1993_first],
            "event_series_class": "SEQUENTIAL_AVALANCHE_PAIR",
            "district": "Merkez",
            "locality": "Üzengili channel (1st sequential slide filling track)",
            "event_time_utc": None,
            "event_date_local": "1993-01-18",
            "event_time_precision": "EXACT_HOUR",
            "time_interval_start": datetime(1993, 1, 18, 5, 0, 0, tzinfo=timezone.utc),
            "time_interval_end": datetime(1993, 1, 18, 5, 30, 0, tzinfo=timezone.utc),
            "timezone_evidence": "IANA Europe/Istanbul: 1993-01-18 winter EET (UTC+02:00); a few minutes before 07:30 LT -> [05:00 UTC, 05:30 UTC] interval (exact minute undocumented)",
            "relative_event_order": 1,
            "source_reported_time_text": "a few minutes before the second avalanche at 07:30 LT (Aydin et al. 2014 Sec 4.1 & 7.1)",
            "event_year": 1993,
            "event_month": 1,
            "event_season_label": None,
            "geometry_type": "SETTLEMENT_CENTROID",
            "lat": uz_lat,
            "lon": uz_lon,
            "unc_m": 1000.0,
            "unc_band": "M_500_TO_5000",
            "coord_basis": "Valley corridor adjacent to Üzengili village (Aydin et al. 2014 Sec 4.1 & 7.1).",
            "av_type": "UNKNOWN",
            "trigger": "NATURAL",
            "impacts": DocumentedAvalancheImpactContract(
                impact_verified=False,
                impact_notes="Filled valley channel a few minutes before 2nd destructive slide; separate casualties unreported (NULL).",
            ),
            "impact_scope": "UNREPORTED_NULL",
            "destroyed_buildings": None,
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "province_code": "TR-69",
            "province_name": "Bayburt",
            "observed_measurements": sr_uz_1993_first.observed_measurements_json,
            "model_derived_estimates": sr_uz_1993_first.model_derived_estimates_json,
        },
        {
            "event_id": _ce_id("tr69_uzengili_circa_1890"),
            "source_records": [sr_uz_1890],
            "event_series_class": "SINGLE_AVALANCHE",
            "district": "Merkez",
            "locality": "Üzengili village",
            "event_time_utc": None,
            "event_time_precision": "YEAR_ONLY",
            "event_year": 1890,
            "event_month": None,
            "event_season_label": None,
            "geometry_type": "SETTLEMENT_CENTROID",
            "lat": uz_lat,
            "lon": uz_lon,
            "unc_m": 1000.0,
            "unc_band": "M_500_TO_5000",
            "coord_basis": "Village coordinates from Aydin et al. (2014) Sec 4; oral history (~1890).",
            "av_type": "UNKNOWN",
            "trigger": "UNKNOWN",
            "impacts": DocumentedAvalancheImpactContract(
                damaged_buildings_count=10,
                impact_verified=False,
                impact_notes="Oral report: 10 houses disappeared around 1890; casualties unreported (NULL).",
            ),
            "impact_scope": "SINGLE_EVENT_DOCUMENTED",
            "destroyed_buildings": 10,
            "evidence_status": "UNVERIFIED_REPORT",
            "province_code": "TR-69",
            "province_name": "Bayburt",
            "observed_measurements": {},
            "model_derived_estimates": {},
        },
        {
            "event_id": _ce_id("tr61_yaylaonu_1981"),
            "source_records": [sr_ya_1981],
            "event_series_class": "SINGLE_AVALANCHE",
            "district": "Çaykara",
            "locality": "Yaylaönü village (Soğanlı Mountains)",
            "event_time_utc": None,
            "event_time_precision": "YEAR_ONLY",
            "event_year": 1981,
            "event_month": None,
            "event_season_label": None,
            "geometry_type": "SETTLEMENT_CENTROID",
            "lat": ya_lat,
            "lon": ya_lon,
            "unc_m": 500.0,
            "unc_band": "M_50_TO_500",
            "coord_basis": "Village coordinates 40°35'15\"N 40°18'00\"E from Aydin et al. (2014) Sec 4 (impact/settlement centroid).",
            "av_type": "UNKNOWN",
            "trigger": "NATURAL",
            "impacts": DocumentedAvalancheImpactContract(
                damaged_buildings_count=4,
                affected_infrastructure=("residential_houses_3_destroyed", "village_school_building"),
                impact_verified=True,
                impact_notes="Field interviews in Aydin et al. (2014): 3 houses destroyed, school roof/doors/windows damaged; fatalities unreported (NULL).",
            ),
            "impact_scope": "SINGLE_EVENT_DOCUMENTED",
            "destroyed_buildings": 3,
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "province_code": "TR-61",
            "province_name": "Trabzon",
            "observed_measurements": sr_ya_1981.observed_measurements_json,
            "model_derived_estimates": sr_ya_1981.model_derived_estimates_json,
        },
        {
            "event_id": _ce_id("tr61_yaylaonu_1850s"),
            "source_records": [sr_ya_1850s],
            "event_series_class": "SINGLE_AVALANCHE",
            "district": "Çaykara",
            "locality": "Yaylaönü village",
            "event_time_utc": None,
            "event_time_precision": "UNKNOWN",
            "event_year": None,
            "event_month": None,
            "event_season_label": None,
            "geometry_type": "SETTLEMENT_CENTROID",
            "lat": ya_lat,
            "lon": ya_lon,
            "unc_m": 1000.0,
            "unc_band": "M_500_TO_5000",
            "coord_basis": "Village coordinates from Aydin et al. (2014) Sec 4; decade 1850s (exact year unknown).",
            "av_type": "UNKNOWN",
            "trigger": "UNKNOWN",
            "impacts": DocumentedAvalancheImpactContract(
                fatalities_count=3,
                damaged_buildings_count=3,
                impact_verified=True,
                impact_notes="Aydin et al. (2014) Sec 4.2: 1850s event killed 3 people and destroyed 3 houses.",
            ),
            "impact_scope": "SINGLE_EVENT_DOCUMENTED",
            "destroyed_buildings": 3,
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "province_code": "TR-61",
            "province_name": "Trabzon",
            "observed_measurements": {},
            "model_derived_estimates": {},
        },
        {
            "event_id": _ce_id("tr61_yaylaonu_1974"),
            "source_records": [sr_ya_1974],
            "event_series_class": "SINGLE_AVALANCHE",
            "district": "Çaykara",
            "locality": "Yaylaönü village",
            "event_time_utc": None,
            "event_time_precision": "YEAR_ONLY",
            "event_year": 1974,
            "event_month": None,
            "event_season_label": None,
            "geometry_type": "SETTLEMENT_CENTROID",
            "lat": ya_lat,
            "lon": ya_lon,
            "unc_m": 1000.0,
            "unc_band": "M_500_TO_5000",
            "coord_basis": "Village coordinates from Aydin et al. (2014) Sec 4.",
            "av_type": "UNKNOWN",
            "trigger": "UNKNOWN",
            "impacts": DocumentedAvalancheImpactContract(
                impact_verified=False,
                impact_notes="Recorded in Aydin et al. (2014) Sec 4.2; impacts unreported (NULL).",
            ),
            "impact_scope": "UNREPORTED_NULL",
            "destroyed_buildings": None,
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "province_code": "TR-61",
            "province_name": "Trabzon",
            "observed_measurements": {},
            "model_derived_estimates": {},
        },
        {
            "event_id": _ce_id("tr61_yaylaonu_1993"),
            "source_records": [sr_ya_1993],
            "event_series_class": "SINGLE_AVALANCHE",
            "district": "Çaykara",
            "locality": "Yaylaönü village",
            "event_time_utc": None,
            "event_time_precision": "YEAR_ONLY",
            "event_year": 1993,
            "event_month": None,
            "event_season_label": None,
            "geometry_type": "SETTLEMENT_CENTROID",
            "lat": ya_lat,
            "lon": ya_lon,
            "unc_m": 1000.0,
            "unc_band": "M_500_TO_5000",
            "coord_basis": "Village coordinates from Aydin et al. (2014) Sec 4.",
            "av_type": "UNKNOWN",
            "trigger": "UNKNOWN",
            "impacts": DocumentedAvalancheImpactContract(
                impact_verified=False,
                impact_notes="Recorded in Aydin et al. (2014) Sec 4.2; impacts unreported (NULL).",
            ),
            "impact_scope": "UNREPORTED_NULL",
            "destroyed_buildings": None,
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "province_code": "TR-61",
            "province_name": "Trabzon",
            "observed_measurements": {},
            "model_derived_estimates": {},
        },
        {
            "event_id": _ce_id("tr61_zigana_pass_2009_01_25"),
            "source_records": [sr_zigana_2009],
            "event_series_class": "SINGLE_AVALANCHE",
            "district": None,
            "locality": "Zigana Pass",
            "event_time_utc": None,
            "event_date_local": "2009-01-25",
            "event_time_precision": "EXACT_DAY",
            "time_interval_start": zigana_start,
            "time_interval_end": zigana_end,
            "timezone_evidence": zigana_tz,
            "relative_event_order": None,
            "source_reported_time_text": "25 January 2009 (date only; no hour reported in Aydin et al. 2014 Sec 3)",
            "event_year": 2009,
            "event_month": 1,
            "event_season_label": None,
            "geometry_type": "ADMIN_PROVINCE_ONLY",
            "lat": None,
            "lon": None,
            "unc_m": None,
            "unc_band": "PROVINCE_ONLY",
            "coord_basis": "Province & pass name only in Aydin et al. (2014) Sec 3; no fabricated coordinates.",
            "av_type": "UNKNOWN",
            "trigger": "HUMAN_RECREATIONAL",
            "impacts": DocumentedAvalancheImpactContract(
                fatalities_count=10,
                buried_count=17,
                impact_verified=True,
                impact_notes="Aydin et al. (2014) Sec 3: 17 mountaineers buried, 10 fatalities on 25 Jan 2009 (EXACT_DAY stored as UTC day interval; event_time_utc=NULL).",
            ),
            "impact_scope": "SINGLE_EVENT_DOCUMENTED",
            "destroyed_buildings": None,
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "province_code": "TR-61",
            "province_name": "Trabzon",
            "observed_measurements": {},
            "model_derived_estimates": {},
        },
        {
            "event_id": _ce_id("tr51_demirkazik_aladaglar_2006_02_11"),
            "source_records": [sr_demirkazik_2006],
            "event_series_class": "SINGLE_AVALANCHE",
            "district": "Çamardı",
            "locality": "Demirkazık Summit (Aladağlar Mountains)",
            "event_time_utc": None,
            "event_date_local": "2006-02-11",
            "event_time_precision": "EXACT_DAY",
            "time_interval_start": demirkazik_start,
            "time_interval_end": demirkazik_end,
            "timezone_evidence": demirkazik_tz,
            "relative_event_order": None,
            "source_reported_time_text": "11 February 2006 (date only; no hour reported in Aydin et al. 2014 Sec 3)",
            "event_year": 2006,
            "event_month": 2,
            "event_season_label": None,
            "geometry_type": "ADMIN_PROVINCE_ONLY",
            "lat": None,
            "lon": None,
            "unc_m": None,
            "unc_band": "PROVINCE_ONLY",
            "coord_basis": "Mountain/province name only in Aydin et al. (2014) Sec 3; no fabricated coordinates.",
            "av_type": "UNKNOWN",
            "trigger": "HUMAN_RECREATIONAL",
            "impacts": DocumentedAvalancheImpactContract(
                fatalities_count=4,
                buried_count=14,
                impact_verified=True,
                impact_notes="Aydin et al. (2014) Sec 3: 14 mountaineers buried, 4 fatalities on 11 Feb 2006 (EXACT_DAY stored as UTC day interval; event_time_utc=NULL).",
            ),
            "impact_scope": "SINGLE_EVENT_DOCUMENTED",
            "destroyed_buildings": None,
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "province_code": "TR-51",
            "province_name": "Niğde",
            "observed_measurements": {},
            "model_derived_estimates": {},
        },
        {
            "event_id": _ce_id("tr37_kastamonu_1992_12_25"),
            "source_records": [sr_kastamonu_1992_12_25],
            "event_series_class": "MULTI_AVALANCHE_CYCLE",
            "district": None,
            "locality": "Kastamonu province (25 Dec 1992 event)",
            "event_time_utc": None,
            "event_date_local": "1992-12-25",
            "event_time_precision": "EXACT_DAY",
            "time_interval_start": kast25_start,
            "time_interval_end": kast25_end,
            "timezone_evidence": kast25_tz,
            "relative_event_order": 1,
            "source_reported_time_text": "25 December 1992 (date only; Gurer et al. 1995 in Aydin et al. 2014 Sec 3)",
            "event_year": 1992,
            "event_month": 12,
            "event_season_label": None,
            "geometry_type": "ADMIN_PROVINCE_ONLY",
            "lat": None,
            "lon": None,
            "unc_m": None,
            "unc_band": "PROVINCE_ONLY",
            "coord_basis": "Province-only citation in Aydin et al. (2014) Sec 3; no fabricated coordinates.",
            "av_type": "UNKNOWN",
            "trigger": "NATURAL",
            "impacts": DocumentedAvalancheImpactContract(
                impact_verified=False,
                impact_notes="Individual split not reported; combined 25+30 Dec 1992 aggregate (13 fatalities, 2 injured, 17 houses) stored separately to avoid double counting.",
            ),
            "impact_scope": "UNREPORTED_NULL",
            "destroyed_buildings": None,
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "province_code": "TR-37",
            "province_name": "Kastamonu",
            "observed_measurements": {},
            "model_derived_estimates": {},
        },
        {
            "event_id": _ce_id("tr37_kastamonu_1992_12_30"),
            "source_records": [sr_kastamonu_1992_12_30],
            "event_series_class": "MULTI_AVALANCHE_CYCLE",
            "district": None,
            "locality": "Kastamonu province (30 Dec 1992 event)",
            "event_time_utc": None,
            "event_date_local": "1992-12-30",
            "event_time_precision": "EXACT_DAY",
            "time_interval_start": kast30_start,
            "time_interval_end": kast30_end,
            "timezone_evidence": kast30_tz,
            "relative_event_order": 2,
            "source_reported_time_text": "30 December 1992 (date only; Gurer et al. 1995 in Aydin et al. 2014 Sec 3)",
            "event_year": 1992,
            "event_month": 12,
            "event_season_label": None,
            "geometry_type": "ADMIN_PROVINCE_ONLY",
            "lat": None,
            "lon": None,
            "unc_m": None,
            "unc_band": "PROVINCE_ONLY",
            "coord_basis": "Province-only citation in Aydin et al. (2014) Sec 3; no fabricated coordinates.",
            "av_type": "UNKNOWN",
            "trigger": "NATURAL",
            "impacts": DocumentedAvalancheImpactContract(
                impact_verified=False,
                impact_notes="Individual split not reported; combined 25+30 Dec 1992 aggregate stored separately to avoid double counting.",
            ),
            "impact_scope": "UNREPORTED_NULL",
            "destroyed_buildings": None,
            "evidence_status": "VERIFIED_PEER_REVIEWED",
            "province_code": "TR-37",
            "province_name": "Kastamonu",
            "observed_measurements": {},
            "model_derived_estimates": {},
        },
    ]

    # =========================================================================
    # LEVEL 2: RECONCILIATION_CANDIDATE (4 explicit audit decisions)
    # =========================================================================
    reconciliation_candidates: list[ReconciliationCandidateContract] = [
        ReconciliationCandidateContract(
            reconciliation_id=deterministic_av2_id("av2rec", "uzengili_1993_merge"),
            source_record_id_a=sr_uz_1993_gurer.source_record_id,
            source_record_id_b=sr_uz_1993_gdda.source_record_id,
            decision="MERGED_SAME_EVENT",
            auto_merged=False,
            canonical_event_id_resulting=canonical_specs[0]["event_id"],
            reconciliation_evidence=(
                "Both Gurer & Naaim (1993) and GDDA archive sketch / Aydin et al. (2014) document "
                "the exact same 18 Jan 1993 07:30 LT destructive avalanche in Üzengili (59 fatalities, "
                "21 injured, 85 houses buried). Merged into 1 canonical event with 2 linked evidence rows."
            ),
            reviewer_required=False,
        ),
        ReconciliationCandidateContract(
            reconciliation_id=deterministic_av2_id("av2rec", "uzengili_1993_seq_pair"),
            source_record_id_a=sr_uz_1993_first.source_record_id,
            source_record_id_b=sr_uz_1993_gurer.source_record_id,
            decision="KEPT_SEPARATE_SEQUENTIAL_PAIR",
            auto_merged=False,
            canonical_event_id_resulting=None,
            reconciliation_evidence=(
                "Aydin et al. (2014) Sec 4.1 & 7.1 explicitly document two consecutive avalanches "
                "a few minutes apart: the first filled the track and the second flowed over the "
                "filled channel into Üzengili village. Kept separate as SEQUENTIAL_AVALANCHE_PAIR."
            ),
            reviewer_required=False,
        ),
        ReconciliationCandidateContract(
            reconciliation_id=deterministic_av2_id("av2rec", "kastamonu_1992_distinct"),
            source_record_id_a=sr_kastamonu_1992_12_25.source_record_id,
            source_record_id_b=sr_kastamonu_1992_12_30.source_record_id,
            decision="KEPT_SEPARATE_DISTINCT_DATES",
            auto_merged=False,
            canonical_event_id_resulting=None,
            reconciliation_evidence=(
                "Gurer et al. (1995) as cited in Aydin et al. (2014) explicitly state two distinct "
                "dates (25 Dec 1992 and 30 Dec 1992) in Kastamonu. Kept separate; combined impacts "
                "isolated in a MULTI_EVENT_AGGREGATE record to prevent double counting."
            ),
            reviewer_required=False,
        ),
        ReconciliationCandidateContract(
            reconciliation_id=deterministic_av2_id("av2rec", "kastamonu_kayaarkasi_ambig"),
            source_record_id_a=sr_kastamonu_kayaarkasi.source_record_id,
            source_record_id_b=sr_kastamonu_1992_12_25.source_record_id,
            decision="AMBIGUOUS_MANUAL_REVIEW_REQUIRED",
            auto_merged=False,
            canonical_event_id_resulting=None,
            reconciliation_evidence=(
                "Aydin et al. (2014) p.1148 notes Kayaarkası (~900 m starting zone, Kose et al. 2010) "
                "was one of the two Dec 1992 Kastamonu avalanches, without specifying whether it was "
                "the 25 Dec or 30 Dec event. Strictly NOT auto-merged; queued for manual review."
            ),
            reviewer_required=True,
        ),
    ]

    # Validate canonical events, build evidence/revisions/uncertainty/terrain matches/impacts/label readiness
    canonical_events_out: list[dict[str, Any]] = []
    evidence_links_out: list[dict[str, Any]] = []
    uncertainty_records_out: list[dict[str, Any]] = []
    event_revisions_out: list[dict[str, Any]] = []
    terrain_matches_out: list[dict[str, Any]] = []
    impacts_out: list[dict[str, Any]] = []
    target_eligibility_acc: dict[str, dict[str, Any]] = {
        t: {
            "target_problem": t,
            "total_canonical_events": 0,
            "eligible_positive_candidate_count": 0,
            "excluded_event_count": 0,
            "negative_label_count": 0,
            "absence_of_record_is_negative": False,
            "model_training_started": False,
            "exclusion_reasons_counts": {},
        }
        for t in ALL_TRAINING_TARGETS
    }

    for spec in canonical_specs:
        primary_sr: SourceRecordContract = spec["source_records"][0]
        validate_corroborated_multi_source(
            spec["evidence_status"],
            [s.source_sha256 for s in spec["source_records"]],
        )
        contract = build_canonical_event_from_fields(
            event_id=spec["event_id"],
            source_record_id=primary_sr.source_record_id,
            source_revision=nhess_rev,
            source_license_cleared_for_training=True,  # CC-BY-3.0 verified
            event_time_utc=spec["event_time_utc"],
            event_date_local=spec.get("event_date_local"),
            event_time_precision=spec["event_time_precision"],
            time_interval_start=spec.get("time_interval_start"),
            time_interval_end=spec.get("time_interval_end"),
            timezone_evidence=spec.get("timezone_evidence"),
            relative_event_order=spec.get("relative_event_order"),
            source_reported_time_text=spec.get(
                "source_reported_time_text", primary_sr.reported_date_text
            ),
            event_year=spec["event_year"],
            event_month=spec["event_month"],
            event_season_label=spec["event_season_label"],
            geometry_type=spec["geometry_type"],
            latitude_deg=spec["lat"],
            longitude_deg=spec["lon"],
            uncertainty_radius_m=spec["unc_m"],
            uncertainty_band=spec["unc_band"],
            coordinate_basis=spec["coord_basis"],
            avalanche_type=spec["av_type"],
            trigger_type=spec["trigger"],
            impacts=spec["impacts"],
            evidence_status=spec["evidence_status"],
            province_code=spec["province_code"],
        )

        target_eval = evaluate_all_training_targets(contract)
        for t, res in target_eval.items():
            acc = target_eligibility_acc[t]
            acc["total_canonical_events"] += 1
            if res["eligible"]:
                acc["eligible_positive_candidate_count"] += 1
            else:
                acc["excluded_event_count"] += 1
                for r in res["rejection_reasons"]:
                    acc["exclusion_reasons_counts"][r] = (
                        acc["exclusion_reasons_counts"].get(r, 0) + 1
                    )

        tm = match_event_to_av1r_terrain(
            spec["event_id"], spec["geometry_type"], spec["lat"], spec["lon"]
        )
        terrain_matches_out.append(tm.model_dump(mode="json"))

        seen_doc_shas: set[str] = set()
        for idx, sr in enumerate(spec["source_records"]):
            if idx == 0:
                ev_role = "PRIMARY_SUPPORT"
            elif sr.source_sha256 in seen_doc_shas:
                ev_role = "SECONDARY_CITATION_SAME_DOCUMENT"
            else:
                ev_role = "INDEPENDENT_CORROBORATING_DOCUMENT"
            seen_doc_shas.add(sr.source_sha256)
            evidence_links_out.append(
                {
                    "evidence_id": deterministic_av2_id(
                        "av2evi", spec["event_id"], sr.source_record_id
                    ),
                    "event_id": spec["event_id"],
                    "source_record_id": sr.source_record_id,
                    "evidence_role": ev_role,
                    "license_status": "OPEN_VERIFIED_CC_BY_3_0",
                    "source_sha256": sr.source_sha256,
                    "extraction_notes": sr.citation_chain,
                    "is_synthetic": False,
                }
            )

        uncertainty_records_out.append(
            {
                "uncertainty_id": deterministic_av2_id("av2unc", spec["event_id"]),
                "event_id": spec["event_id"],
                "event_time_precision": spec["event_time_precision"],
                "event_time_local_note": (
                    spec.get("source_reported_time_text")
                    or primary_sr.reported_date_text
                )[:128],
                "timezone_verified": bool(spec.get("timezone_evidence")),
                "event_interval_start_utc": (
                    contract.time_interval_start.isoformat()
                    if contract.time_interval_start is not None
                    else None
                ),
                "event_interval_end_utc": (
                    contract.time_interval_end.isoformat()
                    if contract.time_interval_end is not None
                    else None
                ),
                "geometry_type": spec["geometry_type"],
                "location_uncertainty_m": spec["unc_m"],
                "location_uncertainty_band": spec["unc_band"],
                "geocoding_provenance": spec["coord_basis"],
                "coordinates_fabricated": False,
            }
        )

        event_revisions_out.append(
            {
                "revision_id": deterministic_av2_id("av2rev", spec["event_id"], "v2r"),
                "event_id": spec["event_id"],
                "revision_number": 2,
                "event_series_class": spec["event_series_class"],
                "district_name": spec["district"],
                "locality_name": spec["locality"],
                "observed_measurements_json": spec["observed_measurements"],
                "model_derived_estimates_json": spec["model_derived_estimates"],
                "revision_summary": (
                    "AV-2R hardened temporal interval/precision, source independence, "
                    "and impact/measurement separation."
                ),
            }
        )

        impacts_out.append(
            {
                "impact_id": deterministic_av2_id("av2imp", spec["event_id"]),
                "event_id": spec["event_id"],
                "impact_scope": spec["impact_scope"],
                "fatalities_count": spec["impacts"].fatalities_count,
                "injuries_count": spec["impacts"].injuries_count,
                "buried_count": spec["impacts"].buried_count,
                "rescued_count": spec["impacts"].rescued_count,
                "damaged_buildings_count": spec["impacts"].damaged_buildings_count,
                "destroyed_buildings_count": spec["destroyed_buildings"],
                "road_closure_hours": spec["impacts"].road_closure_hours,
                "affected_infrastructure": list(spec["impacts"].affected_infrastructure),
                "economic_loss_documented_currency": None,
                "economic_loss_documented_amount": None,
                "impact_verified": spec["impacts"].impact_verified,
                "impact_notes": spec["impacts"].impact_notes or "",
                "is_synthetic": False,
            }
        )

        ev_dump = contract.model_dump(mode="json")
        ev_dump["province_name"] = spec["province_name"]
        ev_dump["district_name"] = spec["district"]
        ev_dump["locality_name"] = spec["locality"]
        ev_dump["event_series_class"] = spec["event_series_class"]
        ev_dump["source_record_ids"] = [s.source_record_id for s in spec["source_records"]]
        ev_dump["observed_measurements"] = spec["observed_measurements"]
        ev_dump["model_derived_estimates"] = spec["model_derived_estimates"]
        ev_dump["training_eligibility_by_target"] = target_eval
        canonical_events_out.append(ev_dump)

    # Separate MULTI_EVENT_AGGREGATE impact for Kastamonu Dec 25 & Dec 30 1992 (no double counting!)
    impacts_out.append(
        {
            "impact_id": deterministic_av2_id("av2imp", "kastamonu_1992_dec_combined"),
            "event_id": None,
            "impact_scope": "MULTI_EVENT_AGGREGATE",
            "fatalities_count": 13,
            "injuries_count": 2,
            "buried_count": None,
            "rescued_count": None,
            "damaged_buildings_count": 17,
            "destroyed_buildings_count": None,
            "road_closure_hours": None,
            "affected_infrastructure": ["kastamonu_houses_17_damaged"],
            "economic_loss_documented_currency": None,
            "economic_loss_documented_amount": None,
            "impact_verified": True,
            "impact_notes": "Combined two-event impact for Kastamonu 25 Dec & 30 Dec 1992 (Gurer et al. 1995 in Aydin et al. 2014 p.1148). Stored as MULTI_EVENT_AGGREGATE to prevent double counting.",
            "is_synthetic": False,
        }
    )

    # Separate NATIONAL_ARCHIVE_AGGREGATE (GDDA 1951-2006 cited in Aydin et al. 2014 p.1147)
    aggregate_statistics = [
        {
            "aggregate_id": "av2_agg_gdda_turkiye_1951_2006",
            "source_id": "academic_turkiye_avalanche_inventories",
            "scope_label": "Turkiye GDDA Historical Avalanche Archive Summary (cited in Aydin et al. 2014 NHESS p.1147)",
            "period_start_year": 1951,
            "period_end_year": 2006,
            "recorded_event_count": 676,
            "total_fatalities": 1325,
            "total_injuries": 365,
            "breakdown_json": {
                "fatalities_in_houses": 1147,
                "fatalities_soldiers": 120,
                "fatalities_hunters": 27,
                "fatalities_skiers_climbers": 18,
                "fatalities_highway_cars": 12,
                "fatalities_worker": 1,
                "average_annual_fatalities": 24,
                "bayburt_rize_trabzon_share_approx": "approx one-third of recorded avalanches",
            },
            "completeness_warning": (
                "Aggregate literature summary only; raw GDDA/AFAD TABB event rows are NOT acquired "
                "(BLOCKED_PERMISSION_REQUIRED). Authors explicitly note field interviews indicate "
                "real occurrences and casualties are significantly higher than archive totals. "
                "NEVER summed with individual canonical events."
            ),
        }
    ]

    # National historical analysis distributions
    def _count_by(items: list[dict[str, Any]], key: str) -> dict[str, int]:
        out: dict[str, int] = {}
        for x in items:
            v = str(x.get(key) or "NULL")
            out[v] = out.get(v, 0) + 1
        return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))

    years = [e["event_year"] for e in canonical_events_out if e["event_year"] is not None]
    dem_matched_cnt = sum(
        1
        for m in terrain_matches_out
        if m["coverage_status"]
        in ("MATCHED_RELEASE_TERRAIN_VERIFIED", "MATCHED_SITE_CONTEXT_ONLY_NOT_RELEASE")
    )
    release_matched_cnt = sum(
        1 for m in terrain_matches_out if m["release_terrain_eligible"]
    )
    outside_dem_cnt = len(terrain_matches_out) - dem_matched_cnt

    elapsed_s = round(time.monotonic() - t0, 2)
    peak_rss_mib = get_peak_os_rss_mib()
    disk_bytes = sum(f.stat().st_size for f in AV2_DIR.rglob("*") if f.is_file())

    distinct_acquired_docs = {sr.source_sha256 for sr in source_records}
    # Distinct upstream sources cited inside Aydin et al. (2014):
    # Gurer & Naaim (1993), GDDA archive sketch, Gurer et al. (1995), Kose et al. (2010)
    cited_upstream_sources = [
        "Gurer & Naaim (1993)",
        "GDDA archive sketch / national summary",
        "Gurer et al. (1995)",
        "Kose et al. (2010)",
    ]
    verified_independent_cnt = sum(
        1
        for e in canonical_events_out
        if e["evidence_status"] == "CORROBORATED_MULTI_SOURCE"
    )
    verified_single_doc_cnt = sum(
        1
        for e in canonical_events_out
        if e["evidence_status"] in ("VERIFIED_PEER_REVIEWED", "VERIFIED_PRIMARY_OFFICIAL")
    )
    unverified_cnt = sum(
        1 for e in canonical_events_out if e["evidence_status"] == "UNVERIFIED_REPORT"
    )
    unresolved_cand_cnt = sum(
        1
        for r in reconciliation_candidates
        if r.decision == "AMBIGUOUS_MANUAL_REVIEW_REQUIRED"
    )
    source_independence = SourceIndependenceSummaryContract(
        independently_acquired_document_count=len(distinct_acquired_docs),
        cited_upstream_source_count=len(cited_upstream_sources),
        source_record_count=len(source_records),
        evidence_link_count=len(evidence_links_out),
        canonical_event_count=len(canonical_events_out),
        verified_independent_event_count=verified_independent_cnt,
        verified_single_document_event_count=verified_single_doc_cnt,
        unverified_event_count=unverified_cnt,
        unresolved_candidate_count=unresolved_cand_cnt,
    )

    summary = {
        "phase": "AVALANCHE-2R",
        "contract_version": AV2_INVENTORY_CONTRACT_VERSION,
        "terrain_method_version": TERRAIN_METHOD_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": peak_rss_mib,
        "new_local_disk_bytes": disk_bytes,
        "new_local_disk_mib": round(disk_bytes / (1024 * 1024), 2),
        "acquisition_totals": ledger["totals"],
        "smoke_gate": ledger["smoke_gate"],
        "source_independence": source_independence.model_dump(mode="json"),
        "cited_upstream_sources": cited_upstream_sources,
        "counts": {
            "sources_reviewed": len(ledger["sources"]),
            "sources_full_text_acquired_cc_by": sum(
                1 for s in ledger["sources"] if s.get("full_text_acquired")
            ),
            "independently_acquired_document_count": len(distinct_acquired_docs),
            "cited_upstream_source_count": len(cited_upstream_sources),
            "sources_bibliographic_only": sum(
                1
                for s in ledger["sources"]
                if s["acquisition_status"] == "BIBLIOGRAPHIC_METADATA_VERIFIED"
            ),
            "sources_blocked": sum(
                1
                for s in ledger["sources"]
                if "BLOCKED" in s["acquisition_status"]
            ),
            "source_records": len(source_records),
            "reconciliation_candidates": len(reconciliation_candidates),
            "canonical_events": len(canonical_events_out),
            "verified_independent_event_count": verified_independent_cnt,
            "verified_single_document_event_count": verified_single_doc_cnt,
            "unverified_event_count": unverified_cnt,
            "unresolved_candidate_count": unresolved_cand_cnt,
            "evidence_links": len(evidence_links_out),
            "uncertainty_records": len(uncertainty_records_out),
            "event_revisions": len(event_revisions_out),
            "dem_matched_site_context_only": dem_matched_cnt,
            "dem_matched_release_verified": release_matched_cnt,
            "outside_or_unlocated_terrain": outside_dem_cnt,
            "negative_label_count": 0,
        },
        "historical_span": {
            "earliest_known_year": min(years) if years else None,
            "latest_known_year": max(years) if years else None,
            "earliest_decade_text": "1850s (Yaylaönü)",
        },
        "distributions": {
            "by_province": _count_by(canonical_events_out, "province_name"),
            "by_temporal_precision": _count_by(
                canonical_events_out, "event_time_precision"
            ),
            "by_geometry_type": _count_by(canonical_events_out, "geometry_type"),
            "by_evidence_status": _count_by(canonical_events_out, "evidence_status"),
            "by_avalanche_type": _count_by(canonical_events_out, "avalanche_type"),
            "by_event_series_class": _count_by(
                canonical_events_out, "event_series_class"
            ),
            "by_terrain_match_status": _count_by(
                terrain_matches_out, "coverage_status"
            ),
            "by_reconciliation_decision": _count_by(
                [r.model_dump(mode="json") for r in reconciliation_candidates],
                "decision",
            ),
        },
        "scientific_guards": {
            "inventory_is_complete_national_frequency": False,
            "reporting_density_change_is_climate_trend": False,
            "absence_of_record_is_negative_sample": False,
            "unreported_impact_equals_zero": False,
            "model_training_started": False,
            "official_avalanche_warning": False,
        },
        "source_records": [s.model_dump(mode="json") for s in source_records],
        "reconciliation_candidates": [
            r.model_dump(mode="json") for r in reconciliation_candidates
        ],
        "canonical_events": canonical_events_out,
        "evidence_links": evidence_links_out,
        "uncertainty_records": uncertainty_records_out,
        "event_revisions": event_revisions_out,
        "terrain_matches": terrain_matches_out,
        "documented_impacts": impacts_out,
        "aggregate_statistics": aggregate_statistics,
        "label_readiness_by_target": list(target_eligibility_acc.values()),
    }

    out_path = AV2_DIR / "av2_inventory_summary.json"
    out_bytes = json.dumps(summary, indent=2, ensure_ascii=False).encode("utf-8")
    out_path.write_bytes(out_bytes)
    out_sha = sha256(out_bytes).hexdigest()

    print(
        json.dumps(
            {
                "summary_path": str(out_path),
                "summary_sha256": out_sha,
                "elapsed_seconds": elapsed_s,
                "peak_os_rss_mib": peak_rss_mib,
                "new_local_disk_mib": summary["new_local_disk_mib"],
                "counts": summary["counts"],
                "distributions": summary["distributions"],
                "label_readiness_by_target": summary["label_readiness_by_target"],
                "terrain_matches_sample": [
                    {
                        "event_id": m["event_id"],
                        "status": m["coverage_status"],
                        "tile": m["dem_tile_id"],
                        "elev_m": m["site_elevation_m"],
                        "site_slope": m["site_local_slope_deg"],
                        "release_slope": m["release_slope_deg"],
                        "wc": m["land_cover_class_name"],
                    }
                    for m in terrain_matches_out[:5]
                ],
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
