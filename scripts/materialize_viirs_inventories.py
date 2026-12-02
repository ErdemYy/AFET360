"""Checkpointed, metadata-only NASA CMR VIIRS inventory materializer for pkg-04..pkg-31.

Queries ONLY public NASA CMR JSON metadata (`cmr.earthdata.nasa.gov/search/granules.json`)
with bounded pagination, polite rate-limiting, and atomic per-window checkpointing.
Downloads 0 B of scientific HDF5/NetCDF data.

Preserves existing `scripts/pilot_plans/pkg-04_inventory.json` (292 pairs) verbatim,
partitions remaining seasonal pairs across `pkg-05..pkg-29` (<= 50 GiB each) and Feb 15-28
control pairs across `pkg-30..pkg-31` (<= 50 GiB each), and writes a full reconciliation
report against the 8,193-pair Phase 4A-R3 baseline.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from typing import Any

import httpx

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.wildfire.cloud_production import (  # noqa: E402
    VIIRS_CONTROL_TOTAL_PAIRS,
    VIIRS_SEASONAL_TOTAL_PAIRS,
    VIIRS_TOTAL_PAIRS,
    ProductionPackageInventory,
)
from afet360_api.wildfire.cloud_real_pilot import RealPilotGranulePair  # noqa: E402
from afet360_api.wildfire.coverage_streaming import (  # noqa: E402
    VIIRS_COVERAGE_PAIRS,
    pair_fire_and_geo_entries,
)
from afet360_api.wildfire.earthdata_coverage import CMR_GRANULES_URL  # noqa: E402
from afet360_api.wildfire.grid import (  # noqa: E402
    MUGLA_REFERENCE_SHA256,
    load_mugla_context,
)
from afet360_api.wildfire.manifests import write_atomic_json  # noqa: E402

BBOX_WGS84 = "27.1,36.2,29.8,37.65"
PACKAGE_CAP_MIB = 50.0 * 1024.0  # 50 GiB strict ceiling per VIIRS package


def _query_cmr_window(
    client: httpx.Client,
    *,
    short_name: str,
    temporal: str,
    stats: dict[str, Any],
) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    page_num = 1
    while True:
        resp: httpx.Response | None = None
        for attempt in range(3):
            try:
                stats["request_count"] += 1
                resp = client.get(
                    CMR_GRANULES_URL,
                    params={
                        "short_name": short_name,
                        "bounding_box": BBOX_WGS84,
                        "temporal": temporal,
                        "page_size": 2000,
                        "page_num": page_num,
                    },
                    headers={"User-Agent": "AFET360-MetadataInventory/1.0"},
                )
                stats["metadata_transfer_bytes"] += len(resp.content)
                if resp.status_code == 200:
                    break
                stats["retries"] += 1
            except httpx.HTTPError:
                stats["retries"] += 1
            time.sleep(0.5 * (attempt + 1))
        if resp is None or resp.status_code != 200:
            raise RuntimeError(
                f"CMR metadata query failed for {short_name} {temporal} page {page_num}"
            )
        batch = resp.json().get("feed", {}).get("entry", [])
        if not batch:
            break
        entries.extend(batch)
        if len(batch) < 2000:
            break
        page_num += 1
        time.sleep(0.15)
    return entries


def _to_pair_model(p: dict[str, Any]) -> RealPilotGranulePair:
    spec = next(s for s in VIIRS_COVERAGE_PAIRS if s["platform"] == p["platform"])
    rev = f"collection_{spec['fire_collection']}_{spec['geo_collection']}"
    pkey = f"{p['platform']}_{str(p['time_start']).replace('-', '').replace(':', '')}"
    return RealPilotGranulePair(
        pair_key=pkey,
        provider="nasa_earthdata",
        platform=p["platform"],
        fire_product=p["fire_product"],
        geo_product=p["geo_product"],
        acquisition_timestamp_utc=p["time_start"],
        time_end_utc=p.get("time_end"),
        day_night_flag=str(p.get("day_night_flag") or "UNKNOWN"),
        aoi_overlap_fraction=min(
            1.0, max(1e-6, round(float(p.get("aoi_overlap_fraction") or 1.0), 6))
        ),
        fire_granule_id=p["fire_id"],
        fire_title=p["fire_title"],
        fire_size_mb=round(float(p["fire_size_mb"]), 3),
        fire_url=p["fire_url"],
        geo_granule_id=p["geo_id"],
        geo_title=p["geo_title"],
        geo_size_mb=round(float(p["geo_size_mb"]), 3),
        geo_url=p["geo_url"],
        source_revision=rev,
    )


def materialize_all_viirs_inventories(
    *,
    aoi_path: Path,
    checkpoint_path: Path,
    output_dir: Path,
    existing_pkg04_path: Path,
) -> dict[str, Any]:
    t0 = time.monotonic()
    ctx = load_mugla_context(aoi_path=aoi_path, verify_hash=True)
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Load or init metadata discovery checkpoint
    if checkpoint_path.is_file():
        ck = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    else:
        ck = {
            "schema_version": "afet360.wildfire.cmr_metadata_checkpoint.v1",
            "windows": {},
            "stats": {
                "request_count": 0,
                "retries": 0,
                "metadata_transfer_bytes": 0,
            },
        }
    stats = ck.setdefault(
        "stats", {"request_count": 0, "retries": 0, "metadata_transfer_bytes": 0}
    )

    # Define 2021-2025 seasonal (May-Oct) + control (Feb 15-28) windows
    windows: list[tuple[str, str, int, str]] = []
    for yr in range(2021, 2026):
        windows.append(
            (
                f"seasonal_{yr}",
                "seasonal",
                yr,
                f"{yr}-05-01T00:00:00Z,{yr}-10-31T23:59:59Z",
            )
        )
        windows.append(
            (
                f"control_{yr}",
                "control",
                yr,
                f"{yr}-02-15T00:00:00Z,{yr}-02-28T23:59:59Z",
            )
        )

    with httpx.Client(timeout=60.0, verify=True) as client:
        for wkey, kind, yr, temporal in windows:
            if wkey in ck["windows"]:
                continue
            win_pairs: list[dict[str, Any]] = []
            unmatched_fire = 0
            unmatched_geo = 0
            dup_fire = 0
            for pair_spec in VIIRS_COVERAGE_PAIRS:
                if yr < int(pair_spec["start_year"]):
                    continue
                f_ent = _query_cmr_window(
                    client,
                    short_name=pair_spec["fire_product"],
                    temporal=temporal,
                    stats=stats,
                )
                g_ent = _query_cmr_window(
                    client,
                    short_name=pair_spec["geo_product"],
                    temporal=temporal,
                    stats=stats,
                )
                paired = pair_fire_and_geo_entries(
                    f_ent, g_ent, ctx=ctx, pair_spec=pair_spec
                )
                win_pairs.extend(paired["pairs"])
                unmatched_fire += int(paired.get("missing_geo_counterpart", 0))
                unmatched_geo += int(paired.get("missing_fire_counterpart", 0))
                dup_fire += int(paired.get("duplicate_fire_timestamps", 0))

            win_pairs.sort(key=lambda p: (str(p["time_start"]), str(p["platform"])))
            ck["windows"][wkey] = {
                "kind": kind,
                "year": yr,
                "temporal": temporal,
                "pair_count": len(win_pairs),
                "unmatched_fire": unmatched_fire,
                "unmatched_geo": unmatched_geo,
                "duplicate_fire_timestamps": dup_fire,
                "pairs": win_pairs,
                "fetched_at_utc": datetime.now(UTC).isoformat(),
            }
            write_atomic_json(checkpoint_path, ck)

    # Preserve existing pkg-04_inventory.json verbatim!
    pkg04_raw = json.loads(existing_pkg04_path.read_text(encoding="utf-8"))
    pkg04_inv = ProductionPackageInventory.model_validate(pkg04_raw)
    pkg04_keys = {p.pair_key for p in pkg04_inv.pairs}
    (output_dir / "pkg-04_inventory.json").write_bytes(existing_pkg04_path.read_bytes())

    # Collect & deduplicate seasonal and control pairs
    seasonal_models: list[RealPilotGranulePair] = []
    control_models: list[RealPilotGranulePair] = []
    seen_all: set[str] = set()
    total_unmatched_fire = 0
    total_unmatched_geo = 0
    total_dup_fire = 0

    for wkey, kind, _yr, _temp in windows:
        wdata = ck["windows"][wkey]
        total_unmatched_fire += int(wdata.get("unmatched_fire", 0))
        total_unmatched_geo += int(wdata.get("unmatched_geo", 0))
        total_dup_fire += int(wdata.get("duplicate_fire_timestamps", 0))
        for raw_p in wdata["pairs"]:
            m = _to_pair_model(raw_p)
            if m.pair_key in seen_all:
                continue
            seen_all.add(m.pair_key)
            if kind == "seasonal":
                seasonal_models.append(m)
            else:
                control_models.append(m)

    seasonal_models.sort(key=lambda m: (m.acquisition_timestamp_utc, m.platform))
    control_models.sort(key=lambda m: (m.acquisition_timestamp_utc, m.platform))

    # Partition remaining seasonal pairs (excluding pkg-04's 292 pairs) into pkg-05..pkg-29 (<= 50 GiB each)
    rem_seasonal = [m for m in seasonal_models if m.pair_key not in pkg04_keys]
    package_summaries: dict[str, Any] = {}
    pkg04_gib = round(
        sum(p.fire_size_mb + p.geo_size_mb for p in pkg04_inv.pairs) / 1024.0, 3
    )
    package_summaries["pkg-04"] = {
        "kind": "seasonal",
        "pair_count": len(pkg04_inv.pairs),
        "estimated_gib": pkg04_gib,
        "within_50gib_cap": pkg04_gib <= 50.0,
        "date_start": pkg04_inv.pairs[0].acquisition_timestamp_utc,
        "date_end": pkg04_inv.pairs[-1].acquisition_timestamp_utc,
        "preserved_existing": True,
    }

    idx_pos = 0
    # Target balanced chunks <= 50 GiB across pkg-05..pkg-29 (25 packages)
    for pnum in range(5, 30):
        pid = f"pkg-{pnum:02d}"
        pkgs_left = 30 - pnum
        pairs_left = len(rem_seasonal) - idx_pos
        target_n = (pairs_left + pkgs_left - 1) // pkgs_left if pkgs_left > 0 else 0
        chunk: list[RealPilotGranulePair] = []
        acc_mb = 0.0
        while idx_pos < len(rem_seasonal) and len(chunk) < target_n:
            cand = rem_seasonal[idx_pos]
            c_mb = cand.fire_size_mb + cand.geo_size_mb
            if acc_mb + c_mb > PACKAGE_CAP_MIB and chunk:
                break
            chunk.append(cand)
            acc_mb += c_mb
            idx_pos += 1
        inv_obj = ProductionPackageInventory(
            package_id=pid,
            shard_id=f"{pid}-s001",
            package_title=f"VIIRS Coverage Sezonluk Dilim {pnum - 3:02d}/26 (2021-2025 May-Eki)",
            domain="viirs_coverage",
            aoi_reference_sha256=MUGLA_REFERENCE_SHA256,
            grid_crs="EPSG:32635",
            pairs=tuple(chunk),
        )
        out_f = output_dir / f"{pid}_inventory.json"
        out_f.write_text(
            json.dumps(inv_obj.model_dump(mode="json"), indent=2, ensure_ascii=False)
            + "\n",
            encoding="utf-8",
        )
        est_gib = round(acc_mb / 1024.0, 3)
        package_summaries[pid] = {
            "kind": "seasonal",
            "pair_count": len(chunk),
            "estimated_gib": est_gib,
            "within_50gib_cap": est_gib <= 50.0,
            "date_start": chunk[0].acquisition_timestamp_utc if chunk else None,
            "date_end": chunk[-1].acquisition_timestamp_utc if chunk else None,
            "sha256": sha256(out_f.read_bytes()).hexdigest(),
        }

    seasonal_overflow = rem_seasonal[idx_pos:]

    # Partition control pairs into pkg-30..pkg-31 (<= 50 GiB each)
    c_pos = 0
    for pnum in (30, 31):
        pid = f"pkg-{pnum:02d}"
        pkgs_left = 32 - pnum
        pairs_left = len(control_models) - c_pos
        target_n = (pairs_left + pkgs_left - 1) // pkgs_left if pkgs_left > 0 else 0
        chunk = []
        acc_mb = 0.0
        while c_pos < len(control_models) and len(chunk) < target_n:
            cand = control_models[c_pos]
            c_mb = cand.fire_size_mb + cand.geo_size_mb
            if acc_mb + c_mb > PACKAGE_CAP_MIB and chunk:
                break
            chunk.append(cand)
            acc_mb += c_mb
            c_pos += 1
        inv_obj = ProductionPackageInventory(
            package_id=pid,
            shard_id=f"{pid}-s001",
            package_title=f"VIIRS Coverage Kış Kontrol Dilim {pnum - 29:02d}/02 (2021-2025 Şub 15-28)",
            domain="viirs_coverage",
            aoi_reference_sha256=MUGLA_REFERENCE_SHA256,
            grid_crs="EPSG:32635",
            pairs=tuple(chunk),
        )
        out_f = output_dir / f"{pid}_inventory.json"
        out_f.write_text(
            json.dumps(inv_obj.model_dump(mode="json"), indent=2, ensure_ascii=False)
            + "\n",
            encoding="utf-8",
        )
        est_gib = round(acc_mb / 1024.0, 3)
        package_summaries[pid] = {
            "kind": "control",
            "pair_count": len(chunk),
            "estimated_gib": est_gib,
            "within_50gib_cap": est_gib <= 50.0,
            "date_start": chunk[0].acquisition_timestamp_utc if chunk else None,
            "date_end": chunk[-1].acquisition_timestamp_utc if chunk else None,
            "sha256": sha256(out_f.read_bytes()).hexdigest(),
        }

    control_overflow = control_models[c_pos:]

    # Cross-package duplicate check
    all_pkg_keys: list[str] = []
    all_revisions: set[str] = set()
    for pnum in range(4, 32):
        pdata = json.loads(
            (output_dir / f"pkg-{pnum:02d}_inventory.json").read_text(encoding="utf-8")
        )
        for p in pdata["pairs"]:
            all_pkg_keys.append(p["pair_key"])
            all_revisions.add(p["source_revision"])

    total_est_gib = round(
        sum(v["estimated_gib"] for v in package_summaries.values()), 3
    )
    report = {
        "schema_version": "afet360.wildfire.viirs_full_inventory_reconciliation.v1",
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "packages_materialized": 28,
        "seasonal_pairs_materialized": len(seasonal_models) - len(seasonal_overflow),
        "control_pairs_materialized": len(control_models) - len(control_overflow),
        "total_unique_pairs_materialized": len(set(all_pkg_keys)),
        "cross_package_duplicates": len(all_pkg_keys) - len(set(all_pkg_keys)),
        "seasonal_overflow_count": len(seasonal_overflow),
        "control_overflow_count": len(control_overflow),
        "reference_baseline_seasonal": VIIRS_SEASONAL_TOTAL_PAIRS,
        "reference_baseline_control": VIIRS_CONTROL_TOTAL_PAIRS,
        "reference_baseline_total": VIIRS_TOTAL_PAIRS,
        "delta_vs_baseline_seasonal": len(seasonal_models) - VIIRS_SEASONAL_TOTAL_PAIRS,
        "delta_vs_baseline_control": len(control_models) - VIIRS_CONTROL_TOTAL_PAIRS,
        "delta_vs_baseline_total": (len(seasonal_models) + len(control_models))
        - VIIRS_TOTAL_PAIRS,
        "unmatched_fire_counterparts": total_unmatched_fire,
        "unmatched_geo_counterparts": total_unmatched_geo,
        "duplicate_fire_timestamps_filtered": total_dup_fire,
        "source_revisions": sorted(all_revisions),
        "estimated_total_viirs_gib": total_est_gib,
        "within_1500gib_viirs_cap": total_est_gib <= 1500.0,
        "scientific_bytes_downloaded": 0,
        "metadata_discovery_benchmark": {
            "request_count": stats["request_count"],
            "retries": stats["retries"],
            "metadata_transfer_bytes": stats["metadata_transfer_bytes"],
            "wall_seconds": round(time.monotonic() - t0, 3),
        },
        "packages": package_summaries,
    }
    write_atomic_json(output_dir / "inventory_reconciliation_report.json", report)
    if seasonal_overflow or control_overflow:
        write_atomic_json(
            output_dir / "inventory_overflow_plan.json",
            {
                "requires_explicit_user_approval": True,
                "seasonal_overflow_pairs": [
                    m.model_dump(mode="json") for m in seasonal_overflow
                ],
                "control_overflow_pairs": [
                    m.model_dump(mode="json") for m in control_overflow
                ],
            },
        )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Materialize all 28 VIIRS package inventories (pkg-04..pkg-31) via NASA CMR metadata."
    )
    parser.add_argument(
        "--aoi-path",
        type=Path,
        default=REPO_ROOT.parent
        / "AFET360"
        / ".local"
        / "phase-2-def"
        / "mugla-reference.geojson",
    )
    parser.add_argument(
        "--checkpoint",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "cmr_metadata_checkpoint.json",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_prep" / "materialized_inventories",
    )
    parser.add_argument(
        "--pkg04-path",
        type=Path,
        default=REPO_ROOT / "scripts" / "pilot_plans" / "pkg-04_inventory.json",
    )
    args = parser.parse_args()
    rep = materialize_all_viirs_inventories(
        aoi_path=args.aoi_path,
        checkpoint_path=args.checkpoint,
        output_dir=args.output_dir,
        existing_pkg04_path=args.pkg04_path,
    )
    summary = {k: v for k, v in rep.items() if k != "packages"}
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
