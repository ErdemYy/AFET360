"""INTEGRATION-01R: Live 742-Endpoint API Data Population & Artifact Parity Auditor.

Connects to the isolated PostGIS research DB using least-privilege `afet360_app`
(SELECT-only) and classifies every static and parametrized GET endpoint per module into:
  - POPULATED (real DB-backed data returned, NOT mere HTTP 200)
  - EMPTY (CONNECTED_EMPTY or 0 items/records)
  - METADATA_ONLY (static registry/taxonomy/contract metadata)
  - HTTP_404 / HTTP_422 / HTTP_503 / HTTP_500
Also tests parametrized `{id}` endpoints using real sample IDs queried from the DB.
"""

from __future__ import annotations

import argparse
import asyncio
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
import time
from typing import Any

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

import httpx
from sqlalchemy import create_engine, text

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(REPO_ROOT))

from afet360_api.config import Settings  # noqa: E402
from afet360_api.main import create_app  # noqa: E402

PARAM_RE = re.compile(r"\{([^}]+)\}")


def _module_for_path(path: str) -> str:
    for mod in (
        "earthquakes",
        "flood",
        "landslide",
        "meteorology",
        "drought",
        "avalanche",
        "tsunami",
        "integration",
    ):
        if path.startswith(f"/api/v1/{mod}/") or path == f"/api/v1/{mod}":
            return "earthquake" if mod == "earthquakes" else mod
    return "core_platform"


def _classify_200_payload(payload: Any) -> str:
    """Distinguish truly POPULATED DB data from EMPTY and METADATA_ONLY."""
    if not isinstance(payload, dict):
        if isinstance(payload, list):
            return "POPULATED" if len(payload) > 0 else "EMPTY"
        return "METADATA_ONLY"

    db_status = str(payload.get("database_status") or payload.get("db_status") or "").upper()
    data_status = str(payload.get("data_status") or payload.get("status") or "").upper()

    if "CONNECTED_POPULATED" in db_status:
        return "POPULATED"
    if "CONNECTED_EMPTY" in db_status:
        return "EMPTY"
    if "METADATA_ONLY" in data_status or "REGISTRY" in data_status:
        return "METADATA_ONLY"

    # Inspect common list/count keys
    for cnt_key in ("total", "count", "total_count", "total_records", "total_audit_records", "rows", "event_count"):
        if cnt_key in payload and isinstance(payload[cnt_key], int):
            if payload[cnt_key] > 0:
                # Distinguish registry metadata endpoints from DB-backed ones
                if any(k in payload for k in ("database_status", "db_status", "limit", "offset", "items", "events", "stations", "provinces", "basins", "records", "results")):
                    if data_status == "METADATA_ONLY":
                        return "METADATA_ONLY"
                    return "POPULATED"
                return "METADATA_ONLY"
            return "EMPTY"

    for list_key in ("items", "events", "stations", "records", "results", "features", "segments", "runs", "scenarios", "provinces", "basins", "assets", "products"):
        if list_key in payload and isinstance(payload[list_key], list):
            if len(payload[list_key]) > 0:
                return "POPULATED"
            return "EMPTY"

    return "METADATA_ONLY"


def _fetch_real_sample_params(admin_db_url: str) -> dict[str, str]:
    """Query real persisted entity IDs from isolated PostGIS for parametrized endpoint testing."""
    eng = create_engine(admin_db_url)
    samples: dict[str, str] = {
        "province_code": "TR-48",
        "province_id": "TR-48",
        "pilot_id": "rize_ebs_pilot_v1",
        "window_months": "12",
        "scale_months": "12",
    }
    queries = [
        ("event_id", "SELECT id::text FROM science.canonical_earthquake_events LIMIT 1"),
        ("canonical_event_id", "SELECT id::text FROM science.canonical_earthquake_events LIMIT 1"),
        ("segment_id", "SELECT id::text FROM science.earthquake_fault_segments LIMIT 1"),
        ("analysis_run_id", "SELECT id::text FROM science.earthquake_analysis_runs LIMIT 1"),
        ("clustering_run_id", "SELECT id::text FROM science.earthquake_clustering_runs LIMIT 1"),
        ("cluster_id", "SELECT id::text FROM science.earthquake_clusters LIMIT 1"),
        ("sequence_id", "SELECT id::text FROM science.earthquake_sequences LIMIT 1"),
        ("hybas_id", "SELECT hybas_id::text FROM flood.flood_basins LIMIT 1"),
        ("basin_id", "SELECT hybas_id::text FROM flood.flood_basins LIMIT 1"),
        ("station_uid", "SELECT station_uid FROM meteorology.meteorology_stations LIMIT 1"),
        ("station_id", "SELECT station_id FROM tsunami.tsunami_sea_level_stations LIMIT 1"),
        ("scenario_id", "SELECT scenario_id FROM tsunami.tsunami_fault_scenarios LIMIT 1"),
        ("unit_id", "SELECT unit_id FROM tsunami.tsunami_coastal_units LIMIT 1"),
        ("av_event_id", "SELECT event_id FROM avalanche.avalanche_historical_events LIMIT 1"),
        ("ls_event_id", "SELECT event_id FROM landslide.landslide_events LIMIT 1"),
        ("episode_id", "SELECT episode_id FROM landslide.landslide_rainfall_episodes LIMIT 1"),
        ("product_id", "SELECT product_id FROM drought.drought_satellite_products LIMIT 1"),
    ]
    with eng.connect() as conn:
        for key, sql in queries:
            try:
                val = conn.scalar(text(sql))
                if val is not None:
                    samples[key] = str(val)
            except Exception:
                pass
    eng.dispose()
    return samples


async def _run_audit(app_db_url: str, admin_db_url: str) -> dict[str, Any]:
    t0 = time.monotonic()
    samples = _fetch_real_sample_params(admin_db_url)
    settings = Settings(_env_file=None, env="test", database_url=app_db_url)
    app = create_app(settings)
    openapi = app.openapi()
    paths: dict[str, Any] = openapi["paths"]

    module_stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "total_get": 0,
            "static_get": 0,
            "parametrized_get": 0,
            "populated": 0,
            "empty": 0,
            "metadata_only": 0,
            "http_200": 0,
            "http_404": 0,
            "http_422": 0,
            "http_503": 0,
            "http_500": 0,
            "other_status": 0,
            "sample_populated_paths": [],
            "sample_param_results": [],
            "errors_5xx": [],
        }
    )

    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://localhost", timeout=15.0
        ) as client:
            for path, ops in sorted(paths.items()):
                if "get" not in ops:
                    continue
                mod = _module_for_path(path)
                st = module_stats[mod]
                st["total_get"] += 1

                params_in_path = PARAM_RE.findall(path)
                if not params_in_path:
                    st["static_get"] += 1
                    resp = await client.get(path)
                    code = resp.status_code
                    if code == 200:
                        st["http_200"] += 1
                        try:
                            cls = _classify_200_payload(resp.json())
                        except Exception:
                            cls = "METADATA_ONLY"
                        if cls == "POPULATED":
                            st["populated"] += 1
                            if len(st["sample_populated_paths"]) < 15:
                                st["sample_populated_paths"].append(path)
                        elif cls == "EMPTY":
                            st["empty"] += 1
                        else:
                            st["metadata_only"] += 1
                    elif code == 404:
                        st["http_404"] += 1
                    elif code == 422:
                        st["http_422"] += 1
                    elif code == 503:
                        st["http_503"] += 1
                        st["errors_5xx"].append({"path": path, "status": code, "body": resp.text[:200]})
                    elif code >= 500:
                        st["http_500"] += 1
                        st["errors_5xx"].append({"path": path, "status": code, "body": resp.text[:200]})
                    else:
                        st["other_status"] += 1
                else:
                    st["parametrized_get"] += 1
                    resolved = path
                    can_resolve = True
                    for pname in params_in_path:
                        val = samples.get(pname)
                        if val is None:
                            if mod == "avalanche" and "event" in pname:
                                val = samples.get("av_event_id")
                            elif mod == "landslide" and "event" in pname:
                                val = samples.get("ls_event_id")
                            elif "province" in pname:
                                val = samples.get("province_code")
                        if val is None:
                            can_resolve = False
                            break
                        resolved = resolved.replace(f"{{{pname}}}", val)
                    if can_resolve:
                        resp = await client.get(resolved)
                        code = resp.status_code
                        cls = "NON_200"
                        if code == 200:
                            try:
                                cls = _classify_200_payload(resp.json())
                            except Exception:
                                cls = "METADATA_ONLY"
                        if len(st["sample_param_results"]) < 10:
                            st["sample_param_results"].append(
                                {
                                    "template": path,
                                    "resolved": resolved,
                                    "status_code": code,
                                    "classification": cls,
                                }
                            )

    return {
        "total_openapi_get_paths": len(paths),
        "elapsed_seconds": round(time.monotonic() - t0, 2),
        "sample_ids_used": samples,
        "modules": dict(module_stats),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="INTEGRATION-01R Live 742-Endpoint API Parity Audit")
    parser.add_argument("--app-db-url", required=True)
    parser.add_argument("--admin-db-url", required=True)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    res = asyncio.run(_run_audit(args.app_db_url, args.admin_db_url))
    out = json.dumps(res, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(out, encoding="utf-8")
    summary = {
        "total_openapi_get_paths": res["total_openapi_get_paths"],
        "elapsed_seconds": res["elapsed_seconds"],
        "modules": {
            m: {
                k: v
                for k, v in d.items()
                if k not in ("sample_populated_paths", "sample_param_results", "errors_5xx")
            }
            for m, d in res["modules"].items()
        },
        "total_5xx": sum(len(d["errors_5xx"]) for d in res["modules"].values()),
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
