"""LIVE-0 Isolated Real Live Source Pilot Runner (<= 10 MiB/pilot, <= 30 MiB total).

Executes bounded, opt-in live pilots strictly inside `.local/live0/pilot_test/`
(never touches persistent databases or Wildfire Kaggle/Drive pipelines):
  1. USGS ComCat GeoJSON (Türkiye bounding box, M>=2.5, last 7 days) — Pass 1 + Pass 2 duplicate protection
  2. Open-Meteo Hourly Forecast (Ankara & Muğla reference coordinates) — Pass 1 + Pass 2 duplicate protection
  3. IOC UNESCO SLSMF Tide Gauge Stations (Türkiye/Eastern Med/Aegean/Black Sea) — Pass 1 + Pass 2 (optional; fail-closed if unreachable)
  4. Fail-closed verification against restricted sources (`eq_afad_catalog`, `wf_nasa_firms_viirs_nrt`)
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import sys
import time
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(REPO_ROOT))

from afet360_api.live.ingestion import (  # noqa: E402
    MAX_PILOT_TRANSFER_BYTES,
    MAX_TOTAL_LIVE0_TRANSFER_BYTES,
    LiveCheckpointStore,
    LiveHttpClient,
    LiveHttpConfig,
    SourcePermissionError,
    parse_ioc_slsmf_stations_json,
    parse_open_meteo_forecast_json,
    parse_usgs_comcat_geojson,
    run_live_source_pilot,
)
from afet360_api.live.source_registry import get_live_source  # noqa: E402


def run_all_live0_pilots(state_dir: Path) -> dict[str, Any]:
    t0 = time.monotonic()
    store = LiveCheckpointStore(state_dir)
    report: dict[str, Any] = {
        "started_at_utc": datetime.now(UTC).isoformat(),
        "state_dir": str(state_dir),
        "max_per_pilot_bytes": MAX_PILOT_TRANSFER_BYTES,
        "max_total_bytes": MAX_TOTAL_LIVE0_TRANSFER_BYTES,
        "pilots": {},
        "fail_closed_checks": {},
    }
    total_bytes = 0

    # 1. Fail-closed checks on restricted sources
    dummy_client = LiveHttpClient(LiveHttpConfig())
    for blocked_id in ("eq_afad_catalog", "wf_nasa_firms_viirs_nrt", "met_mgm_official"):
        spec = get_live_source(blocked_id)
        assert spec is not None
        try:
            run_live_source_pilot(
                spec,
                client=dummy_client,
                store=store,
                run_id="live0-blocked-chk",
                params={},
                parser_fn=parse_usgs_comcat_geojson,
                dataset_revision="live0-chk",
            )
            report["fail_closed_checks"][blocked_id] = "UNEXPECTED_ALLOW"
        except SourcePermissionError as exc:
            report["fail_closed_checks"][blocked_id] = f"BLOCKED_FAIL_CLOSED: {exc}"

    # 2. Pilot 1: USGS ComCat GeoJSON (Türkiye bbox, M>=2.5, last 7 days)
    usgs = get_live_source("eq_usgs_comcat")
    assert usgs is not None
    start_iso = (datetime.now(UTC) - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%S")
    usgs_params = {
        "format": "geojson",
        "starttime": start_iso,
        "minlatitude": 35.0,
        "maxlatitude": 43.0,
        "minlongitude": 25.0,
        "maxlongitude": 46.0,
        "minmagnitude": 2.5,
        "limit": 200,
    }
    usgs_client = LiveHttpClient(LiveHttpConfig(max_transfer_bytes=MAX_PILOT_TRANSFER_BYTES))
    try:
        m1, _a1, _q1 = run_live_source_pilot(
            usgs,
            client=usgs_client,
            store=store,
            run_id="live0-usgs-pass1",
            params=usgs_params,
            parser_fn=parse_usgs_comcat_geojson,
            dataset_revision="live0-usgs-v1",
        )
        m2, _a2, _q2 = run_live_source_pilot(
            usgs,
            client=usgs_client,
            store=store,
            run_id="live0-usgs-pass2",
            params=usgs_params,
            parser_fn=parse_usgs_comcat_geojson,
            dataset_revision="live0-usgs-v1",
        )
        total_bytes += usgs_client.total_transfer_bytes
        report["pilots"]["eq_usgs_comcat"] = {
            "status": "PASS",
            "pass1": m1.to_dict(),
            "pass2_duplicate_check": m2.to_dict(),
            "pilot_total_transfer_bytes": usgs_client.total_transfer_bytes,
        }
    except Exception as exc:
        report["pilots"]["eq_usgs_comcat"] = {"status": "FAIL_CLOSED_ERROR", "error": str(exc)}

    # 3. Pilot 2: Open-Meteo Hourly Forecast (Ankara & Muğla)
    om = get_live_source("met_open_meteo_forecast")
    assert om is not None
    om_params = {
        "latitude": 37.2153,
        "longitude": 28.3636,
        "hourly": "temperature_2m,precipitation",
        "forecast_days": 2,
        "timezone": "UTC",
    }
    om_client = LiveHttpClient(LiveHttpConfig(max_transfer_bytes=MAX_PILOT_TRANSFER_BYTES))
    try:
        m1, _a1, _q1 = run_live_source_pilot(
            om,
            client=om_client,
            store=store,
            run_id="live0-openmeteo-pass1",
            params=om_params,
            parser_fn=parse_open_meteo_forecast_json,
            dataset_revision="live0-openmeteo-v1",
        )
        m2, _a2, _q2 = run_live_source_pilot(
            om,
            client=om_client,
            store=store,
            run_id="live0-openmeteo-pass2",
            params=om_params,
            parser_fn=parse_open_meteo_forecast_json,
            dataset_revision="live0-openmeteo-v1",
        )
        total_bytes += om_client.total_transfer_bytes
        report["pilots"]["met_open_meteo_forecast"] = {
            "status": "PASS",
            "pass1": m1.to_dict(),
            "pass2_duplicate_check": m2.to_dict(),
            "pilot_total_transfer_bytes": om_client.total_transfer_bytes,
        }
    except Exception as exc:
        report["pilots"]["met_open_meteo_forecast"] = {"status": "FAIL_CLOSED_ERROR", "error": str(exc)}

    # 4. Pilot 3 (Optional): IOC UNESCO SLSMF Coastal Tide-Gauge Stations
    ioc = get_live_source("ts_ioc_slsmf_stations")
    assert ioc is not None
    ioc_client = LiveHttpClient(LiveHttpConfig(max_transfer_bytes=MAX_PILOT_TRANSFER_BYTES))
    try:
        m1, _a1, _q1 = run_live_source_pilot(
            ioc,
            client=ioc_client,
            store=store,
            run_id="live0-ioc-pass1",
            params={"query": "stationlist"},
            parser_fn=parse_ioc_slsmf_stations_json,
            dataset_revision="live0-ioc-v1",
        )
        m2, _a2, _q2 = run_live_source_pilot(
            ioc,
            client=ioc_client,
            store=store,
            run_id="live0-ioc-pass2",
            params={"query": "stationlist"},
            parser_fn=parse_ioc_slsmf_stations_json,
            dataset_revision="live0-ioc-v1",
        )
        total_bytes += ioc_client.total_transfer_bytes
        report["pilots"]["ts_ioc_slsmf_stations"] = {
            "status": "PASS",
            "pass1": m1.to_dict(),
            "pass2_duplicate_check": m2.to_dict(),
            "pilot_total_transfer_bytes": ioc_client.total_transfer_bytes,
        }
    except Exception as exc:
        report["pilots"]["ts_ioc_slsmf_stations"] = {"status": "FAIL_CLOSED_ERROR", "error": str(exc)}

    report["total_transfer_bytes"] = total_bytes
    report["within_30mib_budget"] = total_bytes <= MAX_TOTAL_LIVE0_TRANSFER_BYTES
    report["elapsed_seconds"] = round(time.monotonic() - t0, 2)
    report["finished_at_utc"] = datetime.now(UTC).isoformat()
    return report


def main() -> None:
    out_dir = REPO_ROOT / ".local" / "live0" / "pilot_test"
    res = run_all_live0_pilots(out_dir)
    (out_dir / "live0_pilot_report.json").write_text(
        json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    compact = {
        "total_transfer_bytes": res["total_transfer_bytes"],
        "within_30mib_budget": res["within_30mib_budget"],
        "elapsed_seconds": res["elapsed_seconds"],
        "fail_closed_checks": res["fail_closed_checks"],
        "pilots": {
            k: {
                "status": v.get("status"),
                "transfer_bytes": v.get("pilot_total_transfer_bytes"),
                "p1_read": v.get("pass1", {}).get("records_read"),
                "p1_accepted": v.get("pass1", {}).get("records_accepted"),
                "p2_accepted": v.get("pass2_duplicate_check", {}).get("records_accepted"),
                "p2_dup_skipped": v.get("pass2_duplicate_check", {}).get("records_duplicate_skipped"),
                "p2_not_modified": v.get("pass2_duplicate_check", {}).get("not_modified"),
                "error": v.get("error"),
            }
            for k, v in res["pilots"].items()
        },
    }
    print(json.dumps(compact, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
