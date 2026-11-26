"""Phase 4A historical meteorology acquisition (ERA5 reanalysis vs historical forecast)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
import gzip
import json
import math
from pathlib import Path
import time
from typing import Any
from urllib.parse import urlparse

import httpx

from .catalog import (
    ALLOWED_WILDFIRE_HOSTS,
    METEOROLOGY_VARIABLES,
    PHASE_4A_BUDGET,
    ResourceBudget,
    kmh_to_ms,
    wind_components_from_speed_dir,
)
from .grid import GridCell, MuglaSpatialContext
from .manifests import (
    AcquisitionManifest,
    CheckpointLedger,
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    redact_url_and_params,
    write_atomic_bytes,
    write_atomic_json,
)

ERA5_STEP_DEG = 0.25
OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
OPEN_METEO_HIST_FORECAST_URL = "https://historical-forecast-api.open-meteo.com/v1/forecast"
OPEN_METEO_PREV_RUNS_URL = "https://previous-runs-api.open-meteo.com/v1/forecast"
OPEN_METEO_LICENSE = "https://creativecommons.org/licenses/by/4.0/"
OPEN_METEO_ERA5_ATTRIBUTION = (
    "Weather reanalysis data by Open-Meteo.com (ECMWF ERA5 / Copernicus C3S), CC BY 4.0."
)
OPEN_METEO_FORECAST_ATTRIBUTION = (
    "Archived NWP forecast series by Open-Meteo.com, CC BY 4.0."
)


@dataclass(frozen=True)
class NativeGridPoint:
    point_id: str
    lat: float
    lon: float


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(min(1.0, math.sqrt(a)))


def snap_to_era5_grid(lat: float, lon: float) -> tuple[float, float]:
    """Snap a WGS84 coordinate to the nearest 0.25° ERA5 native grid center."""
    return (
        round(round(lat / ERA5_STEP_DEG) * ERA5_STEP_DEG, 4),
        round(round(lon / ERA5_STEP_DEG) * ERA5_STEP_DEG, 4),
    )


def build_native_era5_mapping(
    ctx: MuglaSpatialContext,
) -> tuple[list[NativeGridPoint], dict[str, Any]]:
    """Map all 229 primary and 813 sensitivity cells to unique native 0.25° ERA5 pixels.

    Explicitly records shared native pixels so cells mapped to the same 0.25° pixel are
    never misrepresented as independent meteorological measurements.
    """
    unique_coords: set[tuple[float, float]] = set()
    for cell in list(ctx.primary_cells.values()) + list(ctx.sensitivity_cells.values()):
        unique_coords.add(snap_to_era5_grid(cell.centroid_lat, cell.centroid_lon))

    sorted_coords = sorted(unique_coords)
    points = [
        NativeGridPoint(
            point_id=f"era5_{lat:.2f}N_{lon:.2f}E",
            lat=lat,
            lon=lon,
        )
        for lat, lon in sorted_coords
    ]
    coord_to_id = {(p.lat, p.lon): p.point_id for p in points}

    def _map_cells(cells: dict[tuple[int, int], GridCell]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        pixel_counts: dict[str, int] = {}
        for cell in cells.values():
            slat, slon = snap_to_era5_grid(cell.centroid_lat, cell.centroid_lon)
            pid = coord_to_id[(slat, slon)]
            pixel_counts[pid] = pixel_counts.get(pid, 0) + 1
            rows.append(
                {
                    "cell_key": cell.cell_key,
                    "requested_lat": cell.centroid_lat,
                    "requested_lon": cell.centroid_lon,
                    "native_point_id": pid,
                    "native_lat": slat,
                    "native_lon": slon,
                    "distance_km": round(
                        haversine_km(cell.centroid_lat, cell.centroid_lon, slat, slon), 3
                    ),
                }
            )
        for r in rows:
            r["shared_cells_on_same_native_pixel"] = pixel_counts[r["native_point_id"]]
        return rows

    primary_map = _map_cells(ctx.primary_cells)
    sensitivity_map = _map_cells(ctx.sensitivity_cells)
    mapping = {
        "sampling_method": "nearest_native_0p25_deg",
        "sampling_version": "era5-native-mapping.v1",
        "scientific_rationale": (
            "ERA5 native atmospheric grid is 0.25 deg (~28 km), coarser than both 10 km "
            "primary and 5 km sensitivity research grids. Querying unique native pixels "
            "avoids redundant API calls and preserves true effective spatial support."
        ),
        "unique_native_points_count": len(points),
        "primary_cells_mapped": len(primary_map),
        "sensitivity_cells_mapped": len(sensitivity_map),
        "max_primary_cells_per_native_pixel": max(
            r["shared_cells_on_same_native_pixel"] for r in primary_map
        ),
        "max_sensitivity_cells_per_native_pixel": max(
            r["shared_cells_on_same_native_pixel"] for r in sensitivity_map
        ),
        "native_points": [{"point_id": p.point_id, "lat": p.lat, "lon": p.lon} for p in points],
        "primary_grid_mapping": primary_map,
        "sensitivity_grid_mapping": sensitivity_map,
    }
    return points, mapping


def _safe_get_json(
    url: str, params: dict[str, Any], *, budget: ResourceBudget
) -> tuple[Any, int, datetime]:
    host = urlparse(url).hostname or ""
    if host not in ALLOWED_WILDFIRE_HOSTS:
        raise ValueError(f"Host not allowlisted: {host}")
    last_err: Exception | None = None
    for attempt in range(1, budget.max_retries + 1):
        try:
            with httpx.Client(
                timeout=httpx.Timeout(
                    connect=budget.connect_timeout_s,
                    read=budget.read_timeout_s,
                    write=10.0,
                    pool=10.0,
                ),
                follow_redirects=False,
                verify=True,
            ) as client:
                resp = client.get(url, params=params)
                if resp.status_code == 429:
                    if attempt < budget.max_retries:
                        time.sleep(5.0)
                    raise RuntimeError("HTTP 429 rate limited")
                if resp.status_code != 200:
                    raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:160]}")
                return resp.json(), len(resp.content), datetime.now(UTC)
        except Exception as exc:
            last_err = exc
            if attempt < budget.max_retries and "429" not in str(exc):
                time.sleep(min(2.0 * attempt, 8.0))
    raise RuntimeError(f"Failed Open-Meteo request after retries: {last_err}")


def acquire_era5_multiyear_reanalysis(
    *,
    ctx: MuglaSpatialContext,
    raw_dir: Path,
    processed_dir: Path,
    manifest_dir: Path,
    years: tuple[int, ...] = (2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025),
    batch_size: int = 10,
    budget: ResourceBudget = PHASE_4A_BUDGET,
) -> dict[str, Any]:
    """Acquire 2018-2025 hourly ERA5 reanalysis for all unique Muğla native 0.25° pixels.

    Strictly labeled DataOrigin=REANALYSIS, as_of_eligible=False.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    points, mapping = build_native_era5_mapping(ctx)
    write_atomic_json(processed_dir / "era5_native_grid_mapping.json", mapping)

    ledger = CheckpointLedger(raw_dir / "era5_checkpoint.json")
    yearly_summaries: dict[str, Any] = {}
    total_hourly_rows = 0
    total_missing_values = 0
    total_expected_values = 0
    total_gz_bytes = 0
    quota_exhausted = False
    completed_years: list[int] = []
    partial_years: list[int] = []
    pending_years: list[int] = []

    for year in years:
        start_str = f"{year}-01-01"
        end_str = f"{year}-12-31"
        year_records: list[dict[str, Any]] = []
        year_missing = 0
        year_expected = 0
        year_batches = [
            points[i : i + batch_size] for i in range(0, len(points), batch_size)
        ]
        batches_completed = 0

        for b_idx, batch in enumerate(year_batches):
            chunk_key = f"era5:{year}:batch{b_idx}"
            raw_file = raw_dir / f"era5_{year}_batch{b_idx}.json.gz"
            if ledger.is_done(chunk_key) and raw_file.is_file():
                payload = json.loads(gzip.decompress(raw_file.read_bytes()).decode("utf-8"))
                batches_completed += 1
            else:
                if quota_exhausted:
                    continue
                params = {
                    "latitude": ",".join(str(p.lat) for p in batch),
                    "longitude": ",".join(str(p.lon) for p in batch),
                    "start_date": start_str,
                    "end_date": end_str,
                    "hourly": ",".join(METEOROLOGY_VARIABLES),
                    "models": "era5",
                    "timezone": "UTC",
                }
                try:
                    payload, nbytes, retrieved_at = _safe_get_json(
                        OPEN_METEO_ARCHIVE_URL, params, budget=budget
                    )
                except RuntimeError as exc:
                    if "429" in str(exc):
                        quota_exhausted = True
                        ledger.mark_failed(chunk_key, "HTTP 429 hourly/minute quota reached")
                        continue
                    raise
                write_atomic_bytes(
                    raw_file,
                    gzip.compress(
                        json.dumps(payload, separators=(",", ":")).encode("utf-8"),
                        compresslevel=6,
                    ),
                )
                ledger.mark_done(
                    chunk_key,
                    {
                        "file": str(raw_file).replace("\\", "/"),
                        "raw_bytes": nbytes,
                        "retrieved_at": retrieved_at.isoformat(),
                    },
                )
                batches_completed += 1
                time.sleep(2.0)

            items = payload if isinstance(payload, list) else [payload]
            for pt, item in zip(batch, items, strict=True):
                hourly = item.get("hourly", {})
                times: list[str] = hourly.get("time", [])
                ret_lat = item.get("latitude")
                ret_lon = item.get("longitude")
                elev = item.get("elevation")
                for idx, t_str in enumerate(times):
                    row: dict[str, Any] = {
                        "point_id": pt.point_id,
                        "requested_lat": pt.lat,
                        "requested_lon": pt.lon,
                        "returned_lat": ret_lat,
                        "returned_lon": ret_lon,
                        "elevation_m": elev,
                        "valid_time_utc": f"{t_str}:00+00:00",
                        "origin": "REANALYSIS",
                        "model": "era5",
                        "as_of_eligible": False,
                    }
                    for var in METEOROLOGY_VARIABLES:
                        vals = hourly.get(var, [])
                        val = vals[idx] if idx < len(vals) else None
                        year_expected += 1
                        if val is None:
                            year_missing += 1
                        row[var] = val
                    # Normalize wind speed to m/s and derive u10/v10 components explicitly
                    ws_kmh = row.get("wind_speed_10m")
                    wd_deg = row.get("wind_direction_10m")
                    if ws_kmh is not None:
                        ws_ms = kmh_to_ms(float(ws_kmh))
                        row["wind_speed_10m_ms"] = ws_ms
                        if wd_deg is not None:
                            u10, v10 = wind_components_from_speed_dir(ws_ms, float(wd_deg))
                            row["u10_ms"] = u10
                            row["v10_ms"] = v10
                    year_records.append(row)

        if batches_completed == 0:
            pending_years.append(year)
            yearly_summaries[str(year)] = {
                "status": "PENDING_QUOTA_WINDOW",
                "batches_completed": 0,
                "batches_total": len(year_batches),
                "hourly_point_rows": 0,
            }
            continue

        year_full = batches_completed == len(year_batches)
        if year_full:
            completed_years.append(year)
        else:
            partial_years.append(year)

        out_gz = processed_dir / f"era5_mugla_hourly_{year}.jsonl.gz"
        jsonl_bytes = "".join(
            json.dumps(r, separators=(",", ":")) + "\n" for r in year_records
        ).encode("utf-8")
        write_atomic_bytes(out_gz, gzip.compress(jsonl_bytes, compresslevel=6))
        digest = file_sha256(out_gz)
        gz_sz = out_gz.stat().st_size
        total_gz_bytes += gz_sz
        total_hourly_rows += len(year_records)
        total_missing_values += year_missing
        total_expected_values += year_expected

        rev_id = deterministic_revision_id(
            "open_meteo_era5_reanalysis", "era5", str(year), digest
        )
        prov_id = deterministic_provenance_id(rev_id, "era5-native-grid-normalization.v1")
        clean_url, clean_params = redact_url_and_params(
            OPEN_METEO_ARCHIVE_URL,
            {
                "models": "era5",
                "start_date": start_str,
                "end_date": end_str,
                "native_points_total": len(points),
                "batches_completed": batches_completed,
                "batches_total": len(year_batches),
                "variables": list(METEOROLOGY_VARIABLES),
            },
        )
        manifest = AcquisitionManifest(
            dataset_id=f"open_meteo_era5_{year}",
            provider="open_meteo",
            product="archive-api:era5",
            product_version="ERA5 0.25 deg",
            data_origin="REANALYSIS",
            source_url_redacted=clean_url,
            query_params_redacted=clean_params,
            requested_temporal_coverage={"start": start_str, "end": end_str},
            returned_temporal_coverage={
                "start": year_records[0]["valid_time_utc"] if year_records else None,
                "end": year_records[-1]["valid_time_utc"] if year_records else None,
            },
            retrieved_at=datetime.now(UTC),
            publication_evidence="UNKNOWN",
            as_of_eligible=False,
            coverage_status="SUFFICIENT" if (year_full and year_missing == 0) else "INSUFFICIENT",
            record_count=len(year_records),
            accepted_count=len(year_records),
            rejected_count=0,
            duplicate_count=0,
            missing_count=year_missing,
            file_size_bytes=gz_sz,
            sha256=digest,
            license_ref=OPEN_METEO_LICENSE,
            attribution=OPEN_METEO_ERA5_ATTRIBUTION,
            source_revision_id=rev_id,
            provenance_record_id=prov_id,
            acquisition_status="COMPLETED" if (year_full and year_missing == 0) else "PARTIAL",
            local_artifact_ref=str(out_gz).replace("\\", "/"),
            notes=(
                "ERA5 reanalysis is retrospective atmospheric reconstruction, NOT an operational forecast.",
                "precipitation is previous-hour interval accumulation (mm).",
                "FWI is NOT computed in Phase 4A.",
            ),
        )
        manifest.save(manifest_dir / f"era5_{year}_manifest.json")
        yearly_summaries[str(year)] = {
            "status": "COMPLETED" if year_full else "PARTIAL",
            "batches_completed": batches_completed,
            "batches_total": len(year_batches),
            "hourly_point_rows": len(year_records),
            "expected_variable_values": year_expected,
            "missing_variable_values": year_missing,
            "completeness_pct": round(
                100.0 * (year_expected - year_missing) / max(1, year_expected), 4
            ),
            "processed_gz_bytes": gz_sz,
            "sha256": digest,
        }

    summary = {
        "data_class": "REANALYSIS",
        "as_of_eligible": False,
        "years_requested": list(years),
        "years_covered": completed_years,
        "years_partial": partial_years,
        "years_pending_quota": pending_years,
        "quota_exhausted_during_run": quota_exhausted,
        "unique_native_points": len(points),
        "variables": list(METEOROLOGY_VARIABLES),
        "total_hourly_point_rows": total_hourly_rows,
        "total_expected_variable_values": total_expected_values,
        "total_missing_variable_values": total_missing_values,
        "overall_completeness_pct": round(
            100.0 * (total_expected_values - total_missing_values) / max(1, total_expected_values),
            4,
        ),
        "total_processed_gz_bytes": total_gz_bytes,
        "by_year": yearly_summaries,
    }
    write_atomic_json(processed_dir / "era5_multiyear_summary.json", summary)
    return summary


def acquire_historical_forecast_pilot(
    *,
    processed_dir: Path,
    manifest_dir: Path,
    budget: ResourceBudget = PHASE_4A_BUDGET,
) -> dict[str, Any]:
    """Acquire bounded pilot evidence for Historical Forecast (2021-2025) & Previous Runs (24/48/72h).

    Strictly records publication_evidence=UNKNOWN and as_of_eligible=False.
    """
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    sample_lat, sample_lon = 37.216, 28.365  # mugla-central

    # 1. Historical Forecast stitched archive check across 2021-2025 peak fire season (July 1-7)
    hf_results: dict[str, Any] = {}
    hf_total_rows = 0
    for yr in (2021, 2022, 2023, 2024, 2025):
        params = {
            "latitude": sample_lat,
            "longitude": sample_lon,
            "start_date": f"{yr}-07-01",
            "end_date": f"{yr}-07-07",
            "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation",
            "timezone": "UTC",
        }
        try:
            payload, _, _ = _safe_get_json(OPEN_METEO_HIST_FORECAST_URL, params, budget=budget)
        except RuntimeError as exc:
            hf_results[str(yr)] = {"status": "RATE_LIMITED", "error": str(exc)[:120], "as_of_eligible": False}
            continue
        h = payload.get("hourly", {})
        n_times = len(h.get("time", []))
        non_null = {
            v: sum(1 for x in h.get(v, []) if x is not None)
            for v in ("temperature_2m", "relative_humidity_2m", "wind_speed_10m", "precipitation")
        }
        hf_total_rows += n_times
        hf_results[str(yr)] = {
            "hours_expected": 168,
            "hours_returned": n_times,
            "returned_lat": payload.get("latitude"),
            "returned_lon": payload.get("longitude"),
            "non_null_counts": non_null,
            "as_of_eligible": False,
        }
        time.sleep(0.3)

    # 2. Previous Runs API 24/48/72h lead-time check for 2024 & 2025 fire seasons (July 1-7)
    pr_results: dict[str, Any] = {}
    pr_total_rows = 0
    pr_vars = [
        "temperature_2m",
        "temperature_2m_previous_day1",
        "temperature_2m_previous_day2",
        "temperature_2m_previous_day3",
        "relative_humidity_2m_previous_day1",
        "relative_humidity_2m_previous_day2",
        "relative_humidity_2m_previous_day3",
        "wind_speed_10m_previous_day1",
        "wind_speed_10m_previous_day2",
        "wind_speed_10m_previous_day3",
        "precipitation_previous_day1",
        "precipitation_previous_day2",
        "precipitation_previous_day3",
    ]
    for yr in (2024, 2025):
        params = {
            "latitude": sample_lat,
            "longitude": sample_lon,
            "start_date": f"{yr}-07-01",
            "end_date": f"{yr}-07-07",
            "hourly": ",".join(pr_vars),
            "timezone": "UTC",
        }
        try:
            payload, _, _ = _safe_get_json(OPEN_METEO_PREV_RUNS_URL, params, budget=budget)
        except RuntimeError as exc:
            pr_results[str(yr)] = {"status": "RATE_LIMITED", "error": str(exc)[:120], "as_of_eligible": False}
            continue
        h = payload.get("hourly", {})
        n_times = len(h.get("time", []))
        non_null = {v: sum(1 for x in h.get(v, []) if x is not None) for v in pr_vars}
        pr_total_rows += n_times
        pr_results[str(yr)] = {
            "hours_expected": 168,
            "hours_returned": n_times,
            "returned_lat": payload.get("latitude"),
            "returned_lon": payload.get("longitude"),
            "non_null_counts": non_null,
            "as_of_eligible": False,
            "publication_evidence": "UNKNOWN",
        }
        time.sleep(0.3)

    pilot_payload = {
        "data_class": "HISTORICAL_FORECAST",
        "sample_location": {"id": "mugla-central", "lat": sample_lat, "lon": sample_lon},
        "historical_forecast_stitched_2021_2025": hf_results,
        "previous_runs_24_48_72h_2024_2025": pr_results,
        "icon_grid_transition_tracking": {
            "scheduled_date": "2026-11-30",
            "status": "UPCOMING_NOT_YET_OCCURRED",
            "note": "DWD ICON models transition to native triangular/icosahedral grids on 2026-11-30; model/grid versions must not be silently mixed.",
        },
        "as_of_eligible_count": 0,
        "scientific_limitation": (
            "Historical Forecast stitches near-lead hours of consecutive runs and lacks independent "
            "publication timestamps. Previous Runs provides 24/48/72h offsets from 2024+, but "
            "without verified provider publication timestamps all records remain as_of_eligible=False."
        ),
    }
    out_path = processed_dir / "historical_forecast_pilot.json"
    write_atomic_json(out_path, pilot_payload)
    digest = file_sha256(out_path)
    rev_id = deterministic_revision_id(
        "open_meteo_historical_forecast_pilot", "historical-forecast+previous-runs", "2021_2025", digest
    )
    prov_id = deterministic_provenance_id(rev_id, "historical-forecast-feasibility-pilot.v1")
    manifest = AcquisitionManifest(
        dataset_id="open_meteo_historical_forecast_pilot",
        provider="open_meteo",
        product="historical-forecast-api + previous-runs-api",
        product_version="best-match archived runs",
        data_origin="FORECAST",
        source_url_redacted=OPEN_METEO_HIST_FORECAST_URL,
        query_params_redacted={"sample_point": "mugla-central", "years_hf": "2021-2025", "years_pr": "2024-2025"},
        requested_temporal_coverage={"start": "2021-07-01", "end": "2025-07-07"},
        returned_temporal_coverage={"start": "2021-07-01T00:00Z", "end": "2025-07-07T23:00Z"},
        retrieved_at=datetime.now(UTC),
        publication_evidence="UNKNOWN",
        as_of_eligible=False,
        coverage_status="METADATA_ONLY",
        record_count=hf_total_rows + pr_total_rows,
        accepted_count=hf_total_rows + pr_total_rows,
        rejected_count=0,
        duplicate_count=0,
        missing_count=0,
        file_size_bytes=out_path.stat().st_size,
        sha256=digest,
        license_ref=OPEN_METEO_LICENSE,
        attribution=OPEN_METEO_FORECAST_ATTRIBUTION,
        source_revision_id=rev_id,
        provenance_record_id=prov_id,
        acquisition_status="COMPLETED",
        local_artifact_ref=str(out_path).replace("\\", "/"),
        notes=(
            "Bounded feasibility pilot only; separate from ERA5 reanalysis.",
            "All records remain as_of_eligible=False due to absent verified publication timestamps.",
        ),
    )
    manifest.save(manifest_dir / "historical_forecast_pilot_manifest.json")
    return pilot_payload
