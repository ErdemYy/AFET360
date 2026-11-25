"""Controlled local CLI for bounded Copernicus DEM acquisition, raster processing, and grid terrain summaries."""

from __future__ import annotations

import argparse
import json
import time
import tracemalloc
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from shapely import wkb  # type: ignore[import-untyped]
from sqlalchemy import Connection, text

from afet360_api.terrain.catalog import (
    COPERNICUS_GLO30_SPEC,
    PROCESSING_ALGORITHM_VERSION,
    build_acquisition_plan,
)
from afet360_api.terrain.download import (
    download_tile_streaming,
    fetch_tile_list,
)
from afet360_api.terrain.persistence import persist_terrain_catalog
from afet360_api.terrain.processing import (
    build_mosaic,
    derive_mugla_terrain_rasters,
    validate_cog,
    validate_raster_file,
)
from afet360_api.terrain.zonal import (
    CellTerrainSummary,
    summarize_grid_cells,
    verify_parent_child_consistency,
)
from scripts.science_db import database_engine

ROOT = Path(__file__).resolve().parents[1]
LOCAL_ROOT = ROOT / ".local"
TERRAIN_ROOT = LOCAL_ROOT / "terrain"
RAW_DIR = TERRAIN_ROOT / "raw"
PROCESSED_DIR = TERRAIN_ROOT / "processed" / "mugla-v1"
MANIFEST_DIR = TERRAIN_ROOT / "manifests"
TEMP_DIR = TERRAIN_ROOT / "temporary"
QA_DIR = TERRAIN_ROOT / "qa"


def _load_aoi_and_grids(conn: Connection) -> dict[str, Any]:
    aoi_row = conn.execute(
        text("""
            SELECT r.id AS region_id, r.version, ST_AsBinary(r.geometry) AS geom_wkb,
                   ST_XMin(r.geometry) AS west, ST_YMin(r.geometry) AS south,
                   ST_XMax(r.geometry) AS east, ST_YMax(r.geometry) AS north
            FROM science.spatial_regions r
            JOIN science.aoi_manifests m ON m.region_id = r.id
            ORDER BY m.created_at DESC
            LIMIT 1
        """)
    ).mappings().one()
    grids = conn.execute(
        text("""
            SELECT gd.id AS grid_id, gd.cell_size_m, gd.projected_srid, gd.version
            FROM science.grid_definitions gd
            JOIN science.grid_manifests gm ON gm.grid_id = gd.id
            WHERE gd.region_id = :rid
            ORDER BY gd.cell_size_m DESC
        """),
        {"rid": aoi_row["region_id"]},
    ).mappings().all()
    return {
        "region_id": UUID(str(aoi_row["region_id"])),
        "aoi_version": str(aoi_row["version"]),
        "aoi_geom": wkb.loads(bytes(aoi_row["geom_wkb"])),
        "bounds_wgs84": (
            float(aoi_row["west"]),
            float(aoi_row["south"]),
            float(aoi_row["east"]),
            float(aoi_row["north"]),
        ),
        "grids": [dict(g) for g in grids],
    }


def _load_grid_cells(
    conn: Connection, grid_id: UUID
) -> tuple[list[tuple[UUID, Any]], dict[UUID, UUID | None]]:
    rows = conn.execute(
        text("""
            SELECT c.id AS cell_id, m.parent_cell_id, ST_AsBinary(m.clipped) AS clipped_wkb
            FROM science.spatial_cells c
            JOIN science.grid_cell_metrics m ON m.cell_id = c.id
            WHERE c.grid_id = :gid
            ORDER BY c."row", c."column"
        """),
        {"gid": grid_id},
    ).mappings().all()
    cells = [(UUID(str(r["cell_id"])), wkb.loads(bytes(r["clipped_wkb"]))) for r in rows]
    parents = {
        UUID(str(r["cell_id"])): (UUID(str(r["parent_cell_id"])) if r["parent_cell_id"] else None)
        for r in rows
    }
    return cells, parents


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


def cmd_plan(*, offline: bool = False) -> dict[str, Any]:
    eng = database_engine(owner=False)
    try:
        with eng.connect() as conn:
            ctx = _load_aoi_and_grids(conn)
    finally:
        eng.dispose()

    available: set[str] | None = None
    if not offline:
        available = fetch_tile_list()

    plan = build_acquisition_plan(
        aoi_id=str(ctx["region_id"]),
        aoi_version=ctx["aoi_version"],
        bounds_wgs84=ctx["bounds_wgs84"],
        available_tiles=available,
        spec=COPERNICUS_GLO30_SPEC,
    )
    MANIFEST_DIR.mkdir(parents=True, exist_ok=True)
    (MANIFEST_DIR / "acquisition-plan.json").write_text(
        json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return plan


def cmd_run_all(*, offline: bool = False) -> dict[str, Any]:
    tracemalloc.start()
    timings: dict[str, float] = {}
    t_total = time.perf_counter()

    # 1. Plan
    t0 = time.perf_counter()
    plan_path = MANIFEST_DIR / "acquisition-plan.json"
    if offline and plan_path.is_file():
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    else:
        plan = cmd_plan(offline=offline)
    timings["plan_s"] = round(time.perf_counter() - t0, 3)

    # 2. Acquire
    t0 = time.perf_counter()
    raw_receipts: list[dict[str, Any]] = []
    tile_paths: list[Path] = []
    total_download_bytes = 0
    for tid in plan["tile_ids"]:
        url = plan["tile_urls"][tid]
        if offline:
            p = RAW_DIR / f"{tid}.tif"
            meta = validate_raster_file(p, expected_crs="EPSG:4326", vertical_datum_fallback="EGM2008")
            raw_receipts.append(
                {
                    "tile_id": tid,
                    "object_ref": f"terrain/raw/{tid}.tif",
                    "file_size_bytes": meta.file_size_bytes,
                    "sha256": meta.file_sha256,
                    "content_sha256": meta.content_sha256,
                    "width": meta.width,
                    "height": meta.height,
                    "crs": meta.crs,
                    "reused_existing": True,
                }
            )
            tile_paths.append(p)
            total_download_bytes += meta.file_size_bytes
        else:
            rec = download_tile_streaming(
                tile_id=tid,
                url=url,
                dest_dir=RAW_DIR,
                temp_dir=TEMP_DIR,
            )
            meta = validate_raster_file(
                rec.local_path, expected_crs="EPSG:4326", vertical_datum_fallback="EGM2008"
            )
            raw_receipts.append(
                {
                    "tile_id": tid,
                    "object_ref": f"terrain/raw/{tid}.tif",
                    "file_size_bytes": rec.file_size_bytes,
                    "sha256": rec.sha256,
                    "content_sha256": meta.content_sha256,
                    "width": meta.width,
                    "height": meta.height,
                    "crs": meta.crs,
                    "reused_existing": rec.reused_existing,
                }
            )
            tile_paths.append(rec.local_path)
            total_download_bytes += rec.file_size_bytes
    timings["acquire_and_validate_s"] = round(time.perf_counter() - t0, 3)

    # 3. Load AOI & grids from DB
    eng_read = database_engine(owner=False)
    try:
        with eng_read.connect() as conn:
            ctx = _load_aoi_and_grids(conn)
            cells_by_grid: dict[UUID, list[tuple[UUID, Any]]] = {}
            parents_by_grid: dict[UUID, dict[UUID, UUID | None]] = {}
            for g in ctx["grids"]:
                gid = UUID(str(g["grid_id"]))
                cells, parents = _load_grid_cells(conn, gid)
                cells_by_grid[gid] = cells
                parents_by_grid[gid] = parents
    finally:
        eng_read.dispose()

    # 4. Mosaic
    t0 = time.perf_counter()
    mosaic_path = TEMP_DIR / "mugla_mosaic_4326.tif"
    mosaic_meta = build_mosaic(tile_paths, mosaic_path, vertical_datum="EGM2008")
    timings["mosaic_s"] = round(time.perf_counter() - t0, 3)

    # 5. Reproject + Derivatives + AOI Mask + COG
    t0 = time.perf_counter()
    derived = derive_mugla_terrain_rasters(
        mosaic_path=mosaic_path,
        aoi_wgs84=ctx["aoi_geom"],
        output_dir=PROCESSED_DIR,
        temp_dir=TEMP_DIR,
    )
    timings["derive_and_cog_s"] = round(time.perf_counter() - t0, 3)

    peak_temp_bytes = _dir_size_bytes(TEMP_DIR)

    # 6. Validate COGs
    t0 = time.perf_counter()
    cog_checks: dict[str, dict[str, Any]] = {}
    derived_for_db: dict[str, tuple[str, Any, bool]] = {}
    for role, meta in derived.items():
        ok, issues = validate_cog(meta.path)
        cog_checks[role] = {
            "cog_valid": ok,
            "issues": issues,
            "file_sha256": meta.file_sha256,
            "content_sha256": meta.content_sha256,
            "file_size_bytes": meta.file_size_bytes,
            "width": meta.width,
            "height": meta.height,
            "crs": meta.crs,
            "vertical_datum": meta.vertical_datum,
            "valid_pixel_count": meta.valid_pixel_count,
            "total_pixel_count": meta.total_pixel_count,
            "valid_pixel_fraction": round(meta.valid_pixel_fraction, 6),
            "overviews": list(meta.overviews),
            "compression": meta.compression,
        }
        rel_ref = f"terrain/processed/mugla-v1/{meta.path.name}"
        derived_for_db[role] = (rel_ref, meta, ok)
    timings["cog_validation_s"] = round(time.perf_counter() - t0, 3)

    # 7. Zonal Grid Summaries (10 km and 5 km)
    summaries_by_grid: dict[UUID, list[CellTerrainSummary]] = {}
    grid_stats_report: dict[str, Any] = {}
    for g in ctx["grids"]:
        gid = UUID(str(g["grid_id"]))
        res_m = int(g["cell_size_m"])
        t0 = time.perf_counter()
        sums = summarize_grid_cells(
            cells=cells_by_grid[gid],
            elevation_path=derived["ELEVATION"].path,
            slope_path=derived["SLOPE"].path,
            aspect_path=derived["ASPECT"].path,
        )
        timings[f"zonal_{res_m}m_s"] = round(time.perf_counter() - t0, 3)
        summaries_by_grid[gid] = sums
        no_valid = sum(1 for s in sums if s.quality_status == "NO_VALID_PIXELS")
        partial = sum(1 for s in sums if s.quality_status == "PARTIAL")
        avail = sum(1 for s in sums if s.quality_status == "AVAILABLE")
        elev_means = [s.elev_mean_m for s in sums if s.elev_mean_m is not None]
        slope_means = [s.slope_mean_deg for s in sums if s.slope_mean_deg is not None]
        grid_stats_report[f"{res_m}m"] = {
            "grid_id": str(gid),
            "cell_count": len(sums),
            "available": avail,
            "partial": partial,
            "no_valid_pixels": no_valid,
            "min_cell_elev_mean_m": round(min(elev_means), 3) if elev_means else None,
            "max_cell_elev_mean_m": round(max(elev_means), 3) if elev_means else None,
            "max_cell_slope_mean_deg": round(max(slope_means), 3) if slope_means else None,
        }

    # Parent-child consistency check
    primary_gid = UUID(str(ctx["grids"][0]["grid_id"]))
    sens_gid = UUID(str(ctx["grids"][1]["grid_id"]))
    consistency = verify_parent_child_consistency(
        {s.cell_id: s for s in summaries_by_grid[primary_gid]},
        {s.cell_id: s for s in summaries_by_grid[sens_gid]},
        parents_by_grid[sens_gid],
    )

    # 8. Idempotent DB Persistence (using owner role for controlled scientific write)
    t0 = time.perf_counter()
    eng_owner = database_engine(owner=True)
    try:
        with eng_owner.begin() as conn:
            persist_res = persist_terrain_catalog(
                conn,
                region_id=ctx["region_id"],
                spec=COPERNICUS_GLO30_SPEC,
                raw_tile_receipts=raw_receipts,
                derived_assets=derived_for_db,
                grid_summaries=summaries_by_grid,
                algorithm_version=PROCESSING_ALGORITHM_VERSION,
                acquisition_plan=plan,
                retrieved_at=datetime.now(UTC),
            )
    finally:
        eng_owner.dispose()
    timings["persist_s"] = round(time.perf_counter() - t0, 3)

    # Clean up large temporary intermediates after successful persistence
    for tmp_f in TEMP_DIR.glob("*.tif"):
        tmp_f.unlink(missing_ok=True)

    _cur_mem, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    timings["total_s"] = round(time.perf_counter() - t_total, 3)

    report = {
        "completed_at_utc": datetime.now(UTC).isoformat(),
        "offline_mode": offline,
        "provider": COPERNICUS_GLO30_SPEC.provider,
        "product_id": COPERNICUS_GLO30_SPEC.product_id,
        "product_version": COPERNICUS_GLO30_SPEC.product_version,
        "tile_count": len(raw_receipts),
        "raw_download_bytes": total_download_bytes,
        "raw_tiles": raw_receipts,
        "mosaic": {
            "width": mosaic_meta.width,
            "height": mosaic_meta.height,
            "crs": mosaic_meta.crs,
            "file_size_bytes": mosaic_meta.file_size_bytes,
        },
        "derived_cogs": cog_checks,
        "grid_summaries": grid_stats_report,
        "parent_child_consistency": consistency,
        "persistence": persist_res,
        "disk_usage": {
            "raw_bytes": _dir_size_bytes(RAW_DIR),
            "processed_bytes": _dir_size_bytes(PROCESSED_DIR),
            "peak_temp_bytes": peak_temp_bytes,
            "total_terrain_bytes": _dir_size_bytes(TERRAIN_ROOT),
        },
        "python_tracemalloc_peak_bytes": peak_mem,
        "timings": timings,
    }
    QA_DIR.mkdir(parents=True, exist_ok=True)
    (QA_DIR / "mugla-benchmark.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=("plan", "run-all", "status"),
    )
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()

    if args.action == "plan":
        print(json.dumps(cmd_plan(offline=args.offline), indent=2, ensure_ascii=False))
    elif args.action == "run-all":
        print(json.dumps(cmd_run_all(offline=args.offline), indent=2, ensure_ascii=False))
    elif args.action == "status":
        eng = database_engine(owner=False)
        try:
            with eng.connect() as conn:
                ds = conn.execute(text("SELECT count(*) FROM science.raster_datasets")).scalar_one()
                assets = conn.execute(text("SELECT count(*) FROM science.raster_assets")).scalar_one()
                sums = conn.execute(text("SELECT count(*) FROM science.grid_terrain_summaries")).scalar_one()
        finally:
            eng.dispose()
        print(json.dumps({"datasets": ds, "assets": assets, "grid_summaries": sums}))


if __name__ == "__main__":
    main()
