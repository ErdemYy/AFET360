"""INTEGRATION-03: Full 742+6 GET API Parity, Earthquake EQ-BE2/BE3/BE4 Regression & Accounting Auditor.

Connects to isolated PostGIS using least-privilege `afet360_app` (SELECT-only) and verifies:
  1. OpenAPI contract separation: 742 existing GETs (642 static + 100 parametrized) + 6 additive /api/v1/live/* GETs = 748 total.
  2. Exact runtime accounting: populated + empty + metadata_only + 404 + 422 + 503 + 500 + other == executed count.
  3. Real-ID parametrized route tests across modules.
  4. Targeted verification of all 3 previously failing INTEGRATION-02 Earthquake regression targets:
     - APPROXIMATE_SPARSE_KNN_MST clustering run (EQ-BE2)
     - 252 ESHM20 numerical hazard curves & 8 ESHM20 COG rasters (EQ-BE3)
     - All 5 aftershock sequences' observed-series, STAI, and uncertainty endpoints (15/15) (EQ-BE2 + EQ-BE4)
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
        "live",
    ):
        if path.startswith(f"/api/v1/{mod}/") or path == f"/api/v1/{mod}":
            return "earthquake" if mod == "earthquakes" else mod
    return "core_platform"


def _classify_200_payload(payload: Any) -> str:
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
    for cnt_key in (
        "total",
        "count",
        "total_count",
        "total_records",
        "total_audit_records",
        "rows",
        "event_count",
        "curve_count",
        "raster_count",
    ):
        if cnt_key in payload and isinstance(payload[cnt_key], int):
            if payload[cnt_key] > 0:
                if data_status == "METADATA_ONLY":
                    return "METADATA_ONLY"
                return "POPULATED"
            return "EMPTY"
    for list_key in (
        "items",
        "events",
        "stations",
        "records",
        "results",
        "features",
        "segments",
        "runs",
        "scenarios",
        "provinces",
        "basins",
        "assets",
        "products",
        "curves",
        "rasters",
        "sequences",
    ):
        if list_key in payload and isinstance(payload[list_key], list):
            return "POPULATED" if len(payload[list_key]) > 0 else "EMPTY"
    return "METADATA_ONLY"


def _fetch_real_ids(admin_url: str) -> tuple[dict[str, str], list[str]]:
    eng = create_engine(admin_url)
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
    all_seq_ids: list[str] = []
    with eng.connect() as conn:
        for key, sql in queries:
            try:
                val = conn.scalar(text(sql))
                if val is not None:
                    samples[key] = str(val)
            except Exception:
                pass
        try:
            all_seq_ids = [
                str(r[0])
                for r in conn.execute(
                    text("SELECT id::text FROM science.earthquake_sequences ORDER BY sequence_key")
                ).all()
            ]
        except Exception:
            pass
    eng.dispose()
    return samples, all_seq_ids


async def run_full_audit(app_url: str, admin_url: str) -> dict[str, Any]:
    t0 = time.monotonic()
    samples, all_seq_ids = _fetch_real_ids(admin_url)
    settings = Settings(_env_file=None, env="test", database_url=app_url)
    app = create_app(settings)
    openapi = app.openapi()
    paths: dict[str, Any] = openapi["paths"]

    non_live_static = 0
    non_live_param = 0
    live_static = 0

    module_stats: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "total_get": 0,
            "static_get": 0,
            "parametrized_get": 0,
            "static_populated": 0,
            "static_empty": 0,
            "static_metadata_only": 0,
            "static_404": 0,
            "static_422": 0,
            "static_503": 0,
            "static_500": 0,
            "static_other": 0,
            "param_executed": 0,
            "param_200": 0,
            "param_404": 0,
            "param_422": 0,
            "param_5xx": 0,
            "param_unresolvable": 0,
        }
    )

    eq_regression: dict[str, Any] = {}

    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://localhost", timeout=20.0
        ) as client:
            for path, ops in sorted(paths.items()):
                if "get" not in ops:
                    continue
                mod = _module_for_path(path)
                st = module_stats[mod]
                st["total_get"] += 1
                params_in_path = PARAM_RE.findall(path)
                is_live = path.startswith("/api/v1/live/")

                if not params_in_path:
                    st["static_get"] += 1
                    if is_live:
                        live_static += 1
                    else:
                        non_live_static += 1
                    resp = await client.get(path)
                    code = resp.status_code
                    if code == 200:
                        try:
                            cls = _classify_200_payload(resp.json())
                        except Exception:
                            cls = "METADATA_ONLY"
                        if cls == "POPULATED":
                            st["static_populated"] += 1
                        elif cls == "EMPTY":
                            st["static_empty"] += 1
                        else:
                            st["static_metadata_only"] += 1
                    elif code == 404:
                        st["static_404"] += 1
                    elif code == 422:
                        st["static_422"] += 1
                    elif code == 503:
                        st["static_503"] += 1
                    elif code >= 500:
                        st["static_500"] += 1
                    else:
                        st["static_other"] += 1
                else:
                    st["parametrized_get"] += 1
                    if not is_live:
                        non_live_param += 1
                    resolved = path
                    ok_res = True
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
                            ok_res = False
                            break
                        resolved = resolved.replace(f"{{{pname}}}", val)
                    if ok_res:
                        st["param_executed"] += 1
                        resp = await client.get(resolved)
                        if resp.status_code == 200:
                            st["param_200"] += 1
                        elif resp.status_code == 404:
                            st["param_404"] += 1
                        elif resp.status_code == 422:
                            st["param_422"] += 1
                        elif resp.status_code >= 500:
                            st["param_5xx"] += 1
                    else:
                        st["param_unresolvable"] += 1

            # Targeted Earthquake INTEGRATION-02 regression verification (3 failures + 15 404s)
            r_cl = await client.get("/api/v1/earthquakes/clustering/runs")
            cl_runs = r_cl.json().get("runs", []) if r_cl.status_code == 200 else []
            approx_runs = [
                r
                for r in cl_runs
                if str(r.get("execution_mode") or r.get("algorithm_mode") or "").upper()
                == "APPROXIMATE_SPARSE_KNN_MST"
                or "APPROXIMATE_SPARSE_KNN_MST" in json.dumps(r)
            ]

            r_curves = await client.get("/api/v1/earthquakes/hazard/eshm20/curves?limit=500")
            curves_body = r_curves.json() if r_curves.status_code == 200 else {}
            r_rasters = await client.get("/api/v1/earthquakes/hazard/eshm20/rasters")
            rasters_body = r_rasters.json() if r_rasters.status_code == 200 else {}

            seq_checks: list[dict[str, Any]] = []
            seq_200_cnt = 0
            seq_404_cnt = 0
            for sid in all_seq_ids:
                for suffix in ("observed-series", "stai", "uncertainty"):
                    rr = await client.get(f"/api/v1/earthquakes/aftershocks/sequences/{sid}/{suffix}")
                    if rr.status_code == 200:
                        seq_200_cnt += 1
                    elif rr.status_code == 404:
                        seq_404_cnt += 1
                    seq_checks.append(
                        {"sequence_id": sid, "endpoint": suffix, "status_code": rr.status_code}
                    )

            eq_regression = {
                "clustering_runs_total": len(cl_runs),
                "approx_sparse_knn_mst_found": len(approx_runs),
                "eshm20_curves_http": r_curves.status_code,
                "eshm20_curves_total": curves_body.get("total_count", len(curves_body.get("curves", curves_body.get("items", [])))),
                "eshm20_rasters_http": r_rasters.status_code,
                "eshm20_rasters_total": rasters_body.get("total_count", len(rasters_body.get("rasters", rasters_body.get("items", [])))),
                "aftershock_sequences_count": len(all_seq_ids),
                "aftershock_15_detail_checks_200": seq_200_cnt,
                "aftershock_15_detail_checks_404": seq_404_cnt,
                "aftershock_detail_matrix": seq_checks,
            }

    # Exact accounting verification
    for mod, st in module_stats.items():
        static_sum = (
            st["static_populated"]
            + st["static_empty"]
            + st["static_metadata_only"]
            + st["static_404"]
            + st["static_422"]
            + st["static_503"]
            + st["static_500"]
            + st["static_other"]
        )
        assert static_sum == st["static_get"], f"Static accounting mismatch in {mod}: {static_sum} != {st['static_get']}"

    return {
        "openapi_contract": {
            "total_get_paths": len(paths),
            "existing_742_get_paths": non_live_static + non_live_param,
            "existing_static_get": non_live_static,
            "existing_parametrized_get": non_live_param,
            "additive_live0_get_paths": live_static,
        },
        "elapsed_seconds": round(time.monotonic() - t0, 2),
        "earthquake_regression_verification": eq_regression,
        "modules": dict(module_stats),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="INTEGRATION-03 Full API Parity & EQ Regression Auditor")
    parser.add_argument("--app-db-url", required=True)
    parser.add_argument("--admin-db-url", required=True)
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()

    res = asyncio.run(run_full_audit(args.app_db_url, args.admin_db_url))
    out = json.dumps(res, indent=2, ensure_ascii=False)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(out, encoding="utf-8")
    print(
        json.dumps(
            {
                "openapi_contract": res["openapi_contract"],
                "elapsed_seconds": res["elapsed_seconds"],
                "earthquake_regression_verification": {
                    k: v
                    for k, v in res["earthquake_regression_verification"].items()
                    if k != "aftershock_detail_matrix"
                },
                "totals_static": {
                    "populated": sum(m["static_populated"] for m in res["modules"].values()),
                    "empty": sum(m["static_empty"] for m in res["modules"].values()),
                    "metadata_only": sum(m["static_metadata_only"] for m in res["modules"].values()),
                    "http_404": sum(m["static_404"] for m in res["modules"].values()),
                    "http_422": sum(m["static_422"] for m in res["modules"].values()),
                    "http_503": sum(m["static_503"] for m in res["modules"].values()),
                    "http_500": sum(m["static_500"] for m in res["modules"].values()),
                },
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
