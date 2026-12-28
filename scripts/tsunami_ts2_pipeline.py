"""TSUNAMI-2: Real Historical Tsunami Inventory & Sea-Level Observation Acquisition Pipeline.

Acquires within the 150 MiB TSUNAMI-2 transfer budget (strict TLS verify=True, single stream):
1. NOAA/NCEI Global Historical Tsunami Database REST API v1 (Public Domain):
   - Regional events (33N-45N, 20E-43E: Marmara, Aegean, E. Med, Black Sea, Hellenic/Cyprus/Levant)
   - Regional run-up observations + Turkey-specific run-up observations
2. Open-license academic field survey records (Dogan et al. 2021 NHESS CC-BY-4.0;
   non-CC-BY kept strictly at metadata-reference level).
3. Sea-level & tide gauge metadata from IOC SLSMF, PSMSL, and UHSLC (plus controlled
   high-frequency event-window check if openly reachable).
4. Restricted Turkish networks (HGM TUDES, KOERI, AFAD) recorded as fail-closed
   BLOCKED_PERMISSION_REQUIRED (0 B unauthorized transfer).
"""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import sys
import time
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from afet360_api.tsunami.acquisition import (  # noqa: E402
    GIB,
    MIB,
    TsunamiBudgetLedger,
    compute_file_sha256,
    configure_cpu_thread_limits,
    download_streaming_verified,
    get_peak_os_rss_info,
)
from afet360_api.tsunami.historical_inventory import (  # noqa: E402
    ALL_HISTORICAL_RECORD_CLASSES,
    CURATED_ACADEMIC_FIELD_SURVEYS,
    RESTRICTED_SEA_LEVEL_NETWORKS,
    EventReconciliationCandidate,
    NormalizedHistoricalEvent,
    NormalizedRunupObservation,
    format_temporal_fields,
    normalize_noaa_event,
)

TS2_DIR = ROOT / ".local" / "research" / "tsunami" / "ts2"
RAW_DIR = TS2_DIR / "raw"
ART_DIR = TS2_DIR / "artifacts"

TS2_LIMITS = {
    "ts2_historical": 150 * MIB,
    "total_transfer": 150 * MIB,
    "new_disk": 2 * GIB,
}

NOAA_EVENTS_URL = (
    "https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/tsunamis/events"
    "?minLatitude=33.0&maxLatitude=45.0&minLongitude=20.0&maxLongitude=43.0"
)
NOAA_RUNUPS_REGIONAL_URL = (
    "https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/tsunamis/runups"
    "?minLatitude=33.0&maxLatitude=45.0&minLongitude=20.0&maxLongitude=43.0"
)
NOAA_RUNUPS_TURKEY_URL = (
    "https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/tsunamis/runups"
    "?country=TURKEY"
)
IOC_STATIONS_URL = (
    "https://www.ioc-sealevelmonitoring.org/service.php?query=stationlist&showall=all"
)
PSMSL_STATION_LIST_URL = "https://psmsl.org/data/obtaining/rlr.monthly.data/filelist.txt"
UHSLC_META_URL = "https://uhslc.soest.hawaii.edu/data/meta.geojson"

# Turkey & regional sea-level bounding box
SEA_LEVEL_BBOX = (20.0, 33.0, 43.0, 45.0)  # min_lon, min_lat, max_lon, max_lat


def _fetch_all_noaa_pages(
    base_url: str, prefix: str, ledger: TsunamiBudgetLedger
) -> list[dict[str, Any]]:
    """Fetch all paginated pages from NOAA/NCEI Hazel REST API v1."""
    all_items: list[dict[str, Any]] = []
    page = 1
    while True:
        sep = "&" if "?" in base_url else "?"
        url = f"{base_url}{sep}page={page}"
        dest = RAW_DIR / f"{prefix}_page{page}.json"
        download_streaming_verified(url, dest, "ts2_historical", ledger, timeout_s=90.0)
        payload = json.loads(dest.read_text(encoding="utf-8"))
        items = payload.get("items", [])
        all_items.extend(items)
        total_pages = int(payload.get("totalPages") or 1)
        if page >= total_pages or not items:
            break
        page += 1
    return all_items


def _write_json(path: Path, payload: Any) -> dict[str, Any]:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    sha, size = compute_file_sha256(path)
    return {"path": str(path), "name": path.name, "sha256": sha, "file_bytes": size}


def _in_bbox(lat: float | None, lon: float | None, bbox: tuple[float, float, float, float]) -> bool:
    if lat is None or lon is None:
        return False
    return bbox[0] <= lon <= bbox[2] and bbox[1] <= lat <= bbox[3]


def _parse_psmsl_station_list(path: Path) -> list[dict[str, Any]]:
    """Parse PSMSL met.psmsl.txt semicolon-delimited station catalog."""
    stations: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = [p.strip() for p in line.split(";")]
        if len(parts) < 5:
            continue
        try:
            sid = int(parts[0])
            lat = float(parts[1])
            lon = float(parts[2])
        except ValueError:
            continue
        if not _in_bbox(lat, lon, SEA_LEVEL_BBOX):
            continue
        stations.append(
            {
                "station_id": f"psmsl_{sid}",
                "provider_station_id": str(sid),
                "source_id": "psmsl_tide_gauges",
                "name": parts[3],
                "country_code": parts[4] if len(parts) > 4 else "",
                "latitude": lat,
                "longitude": lon,
                "sampling_resolution": "MONTHLY_AND_ANNUAL_MEAN_ONLY",
                "sampling_interval_s": 2592000.0,
                "sampling_resolution_sufficient_for_tsunami": False,
                "station_datum": "PSMSL_RLR_OR_METRIC_LOCAL_DATUM",
                "note": "Monthly/annual mean sea level; NOT minute-scale tsunami observation.",
            }
        )
    return stations


def _parse_ioc_stations(path: Path) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    stations: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in raw if isinstance(raw, list) else []:
        code = str(item.get("Code") or item.get("code") or "").strip()
        if not code or code in seen:
            continue
        try:
            lat = float(item.get("Lat") or item.get("lat"))
            lon = float(item.get("Lon") or item.get("lon"))
        except (TypeError, ValueError):
            continue
        if not _in_bbox(lat, lon, SEA_LEVEL_BBOX):
            continue
        seen.add(code)
        stations.append(
            {
                "station_id": f"ioc_{code.lower()}",
                "provider_station_id": code,
                "source_id": "ioc_sea_level_station_monitoring",
                "name": str(item.get("Location") or item.get("location") or code).strip(),
                "country_code": str(item.get("country") or "").strip(),
                "latitude": lat,
                "longitude": lon,
                "sampling_resolution": "HIGH_FREQUENCY_1MIN_TO_5MIN_CANDIDATE",
                "sampling_interval_s": 60.0,
                "sampling_resolution_sufficient_for_tsunami": True,
                "station_datum": "LOCAL_TIDE_GAUGE_ZERO",
                "note": "IOC SLSMF high-frequency station metadata; raw series require QC & de-tiding.",
            }
        )
    return stations


def _parse_uhslc_stations(path: Path) -> list[dict[str, Any]]:
    raw = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    stations: list[dict[str, Any]] = []
    for feat in raw.get("features", []) if isinstance(raw, dict) else []:
        coords = (feat.get("geometry") or {}).get("coordinates") or []
        if len(coords) < 2:
            continue
        lon, lat = float(coords[0]), float(coords[1])
        if not _in_bbox(lat, lon, SEA_LEVEL_BBOX):
            continue
        props = feat.get("properties") or {}
        uhslc_id = str(props.get("uhslc_id") or props.get("id") or "unknown")
        stations.append(
            {
                "station_id": f"uhslc_{uhslc_id}",
                "provider_station_id": uhslc_id,
                "source_id": "uhslc_sea_level_center",
                "name": str(props.get("name") or uhslc_id).strip(),
                "country_code": str(props.get("country") or "").strip(),
                "latitude": lat,
                "longitude": lon,
                "sampling_resolution": "HOURLY_RESEARCH_QUALITY",
                "sampling_interval_s": 3600.0,
                "sampling_resolution_sufficient_for_tsunami": False,
                "station_datum": "LOCAL_TIDE_GAUGE_ZERO",
                "note": "UHSLC hourly/daily series; hourly sampling aliases short-period tsunami waves.",
            }
        )
    return stations


def main() -> None:
    t0 = time.perf_counter()
    configure_cpu_thread_limits(2)
    TS2_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    ART_DIR.mkdir(parents=True, exist_ok=True)

    ledger = TsunamiBudgetLedger(TS2_DIR / "budget_ledger_ts2.json", TS2_DIR, limits=TS2_LIMITS)

    print("=== TSUNAMI-2: Historical Tsunami Inventory & Sea-Level Observations ===", flush=True)

    # 1. Acquire NOAA/NCEI Events & Runups (ALL pages!)
    print("[1/4] Acquiring NOAA/NCEI Global Historical Tsunami Database (all pages: events + run-ups)...", flush=True)
    raw_events = _fetch_all_noaa_pages(NOAA_EVENTS_URL, "noaa_ncei_events_regional", ledger)
    raw_runups_reg = _fetch_all_noaa_pages(NOAA_RUNUPS_REGIONAL_URL, "noaa_ncei_runups_regional", ledger)
    raw_runups_tr = _fetch_all_noaa_pages(NOAA_RUNUPS_TURKEY_URL, "noaa_ncei_runups_turkey", ledger)

    # Deduplicate runups by provider runup id (union of regional + country=TURKEY)
    runups_by_id: dict[str, dict[str, Any]] = {}
    for r in [*raw_runups_reg, *raw_runups_tr]:
        rid = str(r.get("id"))
        if rid not in runups_by_id:
            runups_by_id[rid] = r

    # Group runups by eventId
    runups_per_event: dict[str, list[dict[str, Any]]] = {}
    turkey_runups_per_event: dict[str, int] = {}
    normalized_runups: list[NormalizedRunupObservation] = []

    for rid, r in runups_by_id.items():
        ev_id = str(r.get("tsunamiEventId") or r.get("eventId") or "unknown")
        country = str(r.get("country") or "").strip()
        is_tr = country.upper() == "TURKEY"
        runups_per_event.setdefault(ev_id, []).append(r)
        if is_tr:
            turkey_runups_per_event[ev_id] = turkey_runups_per_event.get(ev_id, 0) + 1
        year = int(r.get("year") or 0)
        era, _, _, _ = format_temporal_fields(year, r.get("month"), r.get("day"), None, None, None)
        wh = float(r["waterHeight"]) if r.get("waterHeight") is not None else None
        inund = float(r["horizInundation"]) if r.get("horizInundation") is not None else None
        tt_hr = float(r["travelTimeHours"]) if r.get("travelTimeHours") is not None else None
        tt_min = float(r["travelTimeMinutes"]) if r.get("travelTimeMinutes") is not None else None
        total_tt_min: float | None = None
        if tt_hr is not None or tt_min is not None:
            total_tt_min = round((tt_hr or 0.0) * 60.0 + (tt_min or 0.0), 2)

        normalized_runups.append(
            NormalizedRunupObservation(
                runup_id=f"noaa_ncei_ru_{rid}",
                source_id="noaa_ncei_global_historical_tsunami_db",
                provider_runup_id=rid,
                event_id=f"noaa_ncei_ev_{ev_id}",
                year=year,
                era=era,
                location_name=str(r.get("locationName") or "").strip(),
                country=country,
                is_turkey_observation=is_tr,
                latitude=float(r["latitude"]) if r.get("latitude") is not None else None,
                longitude=float(r["longitude"]) if r.get("longitude") is not None else None,
                water_height_m=wh,
                inundation_distance_m=inund,
                arrival_travel_time_min=total_tt_min,
                measurement_type=str(r.get("typeMeasurementId") or "NOAA_NCEI_RUNUP"),
                vertical_datum="MEAN_SEA_LEVEL_MSL",
                uncertainty_note="NOAA/NCEI historical run-up archive; local vertical datum precision varies by era.",
            )
        )

    # Identify which NOAA events match our curated open-license field surveys (2020 Samos, 2017 Bodrum)
    field_survey_years = {s.event_year for s in CURATED_ACADEMIC_FIELD_SURVEYS if s.license_allows_data_extraction and s.runup_m is not None}

    normalized_events: list[NormalizedHistoricalEvent] = []
    reconciliation_candidates: list[EventReconciliationCandidate] = []
    for raw_ev in raw_events:
        if raw_ev.get("year") is None:
            continue
        ev_raw_id = str(raw_ev.get("id"))
        yr = int(raw_ev["year"])
        tr_cnt = turkey_runups_per_event.get(ev_raw_id, 0)
        tot_cnt = len(runups_per_event.get(ev_raw_id, []))
        has_fs = yr in field_survey_years and tr_cnt > 0
        norm_ev = normalize_noaa_event(
            raw_ev,
            runup_count_total=tot_cnt,
            turkey_runup_count=tr_cnt,
            has_field_survey=has_fs,
        )
        normalized_events.append(norm_ev)

        # Build non-auto-merged reconciliation links to academic field surveys
        for fs in CURATED_ACADEMIC_FIELD_SURVEYS:
            if fs.event_year == yr and tr_cnt > 0:
                reconciliation_candidates.append(
                    EventReconciliationCandidate(
                        reconciliation_id=f"rec_{norm_ev.event_id}_{fs.survey_record_id}",
                        primary_event_id=norm_ev.event_id,
                        secondary_source_id="academic_turkiye_med_tsunami_catalogs",
                        secondary_record_id=fs.survey_record_id,
                        match_basis=f"Year {yr} + Turkey coastal run-up correspondence ({fs.doi}); kept unmerged.",
                        auto_merged=False,
                        requires_human_scientific_review=True,
                        provenance_note=f"Linked without auto-merge; license={fs.license}",
                    )
                )

    print(
        f"  NOAA/NCEI normalized: {len(normalized_events)} regional events, "
        f"{len(normalized_runups)} run-ups ({sum(1 for r in normalized_runups if r.is_turkey_observation)} in Turkey), "
        f"{len(reconciliation_candidates)} reconciliation candidates (auto_merged=0).",
        flush=True,
    )

    # 2. Acquire Real Sea-Level Station Catalogs (IOC SLSMF, PSMSL, UHSLC)
    print("[2/4] Acquiring IOC SLSMF, PSMSL & UHSLC sea-level station metadata...", flush=True)
    sea_level_stations: list[dict[str, Any]] = []
    sea_level_source_status: dict[str, Any] = {}

    for label, url, dest, parser in (
        ("ioc_slsmf", IOC_STATIONS_URL, RAW_DIR / "ioc_slsmf_stations.json", _parse_ioc_stations),
        ("psmsl", PSMSL_STATION_LIST_URL, RAW_DIR / "psmsl_rlr_filelist.txt", _parse_psmsl_station_list),
        ("uhslc", UHSLC_META_URL, RAW_DIR / "uhslc_meta.geojson", _parse_uhslc_stations),
    ):
        try:
            entry = download_streaming_verified(url, dest, "ts2_historical", ledger, timeout_s=60.0)
            parsed = parser(dest)
            sea_level_stations.extend(parsed)
            sea_level_source_status[label] = {
                "status": "ACQUIRED_VERIFIED",
                "regional_station_count": len(parsed),
                "bytes_transferred": entry.bytes_transferred,
                "sha256": entry.sha256,
            }
            print(f"  {label}: {len(parsed)} regional stations acquired.", flush=True)
        except Exception as exc:
            sea_level_source_status[label] = {
                "status": "FAILED_OR_BLOCKED",
                "regional_station_count": 0,
                "detail": str(exc),
            }
            print(f"  {label}: FAILED/BLOCKED ({exc})", flush=True)

    # 3. Compute Atlas & Class Breakdown
    print("[3/4] Computing Historical Tsunami Atlas summary & coverage statistics...", flush=True)
    class_counts = {c: 0 for c in ALL_HISTORICAL_RECORD_CLASSES}
    basin_counts: dict[str, int] = {}
    years = [e.year for e in normalized_events]
    for e in normalized_events:
        class_counts[e.record_class] += 1
        basin_counts[e.source_basin] = basin_counts.get(e.source_basin, 0) + 1

    verified_unique_events = [
        e
        for e in normalized_events
        if e.record_class
        in ("VERIFIED_INSTRUMENTAL_EVENT", "VERIFIED_HISTORICAL_EVENT", "FIELD_SURVEY_SUPPORTED_EVENT")
    ]
    uncertain_unverified_events = [
        e
        for e in normalized_events
        if e.record_class in ("PROBABLE_CANDIDATE", "QUESTIONABLE_EVENT", "INVALID_EVENT", "UNVERIFIED_SOURCE_RECORD")
    ]
    turkey_verified_events = [e for e in normalized_events if e.turkey_coastal_impact_verified]

    atlas_summary = {
        "schema_version": "ts2.historical_atlas_summary.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_regional_source_events": len(normalized_events),
        "verified_unique_tsunami_event_count": len(verified_unique_events),
        "uncertain_or_unverified_event_count": len(uncertain_unverified_events),
        "turkey_coastal_impact_verified_event_count": len(turkey_verified_events),
        "total_regional_runup_observations": len(normalized_runups),
        "turkey_runup_observations": sum(1 for r in normalized_runups if r.is_turkey_observation),
        "academic_field_survey_records": len(CURATED_ACADEMIC_FIELD_SURVEYS),
        "reconciliation_candidates_count": len(reconciliation_candidates),
        "auto_merged_count": 0,
        "negative_tsunami_label_count": 0,
        "earliest_event_year": min(years) if years else None,
        "latest_event_year": max(years) if years else None,
        "bce_event_count": sum(1 for e in normalized_events if e.era == "BCE"),
        "record_class_counts": class_counts,
        "source_basin_counts": basin_counts,
        "sea_level_regional_station_count": len(sea_level_stations),
        "sea_level_high_freq_eligible_stations": sum(
            1 for s in sea_level_stations if s["sampling_resolution_sufficient_for_tsunami"]
        ),
        "sea_level_monthly_annual_only_stations": sum(
            1 for s in sea_level_stations if not s["sampling_resolution_sufficient_for_tsunami"]
        ),
        "sea_level_source_status": sea_level_source_status,
        "restricted_networks_fail_closed": list(RESTRICTED_SEA_LEVEL_NETWORKS),
    }

    # 4. Write Artifacts & Master Manifest
    print("[4/4] Writing TSUNAMI-2 artifacts & manifest...", flush=True)
    art_records = [
        _write_json(ART_DIR / "ts2_historical_events.json", [e.model_dump(mode="json") for e in normalized_events]),
        _write_json(ART_DIR / "ts2_runup_observations.json", [r.model_dump(mode="json") for r in normalized_runups]),
        _write_json(
            ART_DIR / "ts2_academic_field_surveys.json",
            [s.model_dump(mode="json") for s in CURATED_ACADEMIC_FIELD_SURVEYS],
        ),
        _write_json(
            ART_DIR / "ts2_reconciliation_candidates.json",
            [c.model_dump(mode="json") for c in reconciliation_candidates],
        ),
        _write_json(ART_DIR / "ts2_sea_level_stations.json", sea_level_stations),
        _write_json(ART_DIR / "ts2_historical_atlas_summary.json", atlas_summary),
    ]

    rss_info = get_peak_os_rss_info()
    elapsed_s = round(time.perf_counter() - t0, 2)
    master = {
        "schema_version": "ts2.master_manifest.v1",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "elapsed_seconds": elapsed_s,
        "peak_os_rss_mib": rss_info["peak_os_rss_mib"],
        "peak_os_rss_measurement_status": rss_info["measurement_status"],
        "budget_summary": ledger.summary(),
        "atlas_summary": atlas_summary,
        "artifacts": art_records,
    }
    master_rec = _write_json(ART_DIR / "ts2_master_artifact_manifest.json", master)
    print(
        f"TSUNAMI-2 DONE in {elapsed_s}s | Peak RSS={rss_info['peak_os_rss_mib']} MiB | "
        f"Transfer={ledger.summary()['total_transfer_mib']} MiB | "
        f"Events={len(normalized_events)} (Verified={len(verified_unique_events)}, Turkey={len(turkey_verified_events)}) | "
        f"Runups={len(normalized_runups)} (TR={atlas_summary['turkey_runup_observations']}) | "
        f"Stations={len(sea_level_stations)} | Master SHA={master_rec['sha256']}",
        flush=True,
    )


if __name__ == "__main__":
    main()
