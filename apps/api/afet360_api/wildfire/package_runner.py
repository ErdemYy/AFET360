"""Controlled 31-package scientific acquisition runner for AFET360 Phase 4A.

Coordinates existing Phase 4A acquisition modules under strict per-package and
project-wide network transfer caps, atomic checkpointing, graceful Ctrl+C /
stop-file shutdown, and honest live progress telemetry.

Never creates a parallel data architecture, never auto-advances to the next
package, never generates negative training labels, and never logs credentials.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
import json
import math
import os
from pathlib import Path
import signal
import time
from typing import Any, Literal

from .coverage_streaming import (
    VIIRS_COVERAGE_PAIRS,
    StreamingGranuleLedger,
    _query_cmr_all_entries,
    compute_coverage_metrics,
    pair_fire_and_geo_entries,
    safe_cleanup_temp_file,
)
from .earthdata_coverage import (
    VIIRS_14IMG_FIRE_MASK_CLASSES,
    download_earthdata_granule,
)
from .grid import MuglaSpatialContext
from .manifests import (
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    get_process_rss_bytes,
    write_atomic_bytes,
    write_atomic_json,
)

GIB = 1024**3
MIB = 1024**2

# Hard project-wide transfer ceilings (never target consumption!)
PROJECT_TRANSFER_CAPS_GIB: dict[str, float] = {
    "cds_era5_land": 1.0,
    "gfs_g1": 20.0,
    "ndvi_vnp13a1": 15.0,
    "viirs_per_package": 50.0,
    "viirs_total": 1500.0,
    "project_total": 1540.0,
}

PackageStatus = Literal[
    "PENDING",
    "IN_PROGRESS",
    "PARTIAL",
    "BLOCKED_QUOTA",
    "BUDGET_CAPPED",
    "STOPPED_BY_USER",
    "COMPLETED",
]

PackageSourceType = Literal[
    "meteorology_archive",
    "gfs_g1",
    "ndvi_vnp13a1",
    "viirs_seasonal",
    "viirs_offseason_control",
]


@dataclass(frozen=True)
class PackageSpec:
    package_id: str
    package_number: int
    title: str
    source_type: PackageSourceType
    scope_description: str
    estimated_transfer_gib: float
    hard_cap_gib: float
    target_items: int
    viirs_slice_index: int | None = None
    viirs_slice_total: int | None = None


def build_package_plan() -> list[PackageSpec]:
    """Build the canonical 31-package Phase 4A controlled acquisition plan.

    - pkg-01: Meteorolojik arşiv (Open-Meteo ERA5 kalan 12 batch + CDS ERA5-Land 96 ay, ~0.50 GiB)
    - pkg-02: Historical NOAA GFS G1 (2021-2025 May-Oct + Feb 15-28 = 990 days, ~13.29 GiB, cap 20 GiB)
    - pkg-03: NASA VNP13A1 NDVI/EVI (2021-2025 h20v05 = 240 granules, ~13.81 GiB, cap 15 GiB)
    - pkg-04..pkg-29 (26 packages): VIIRS 2021-2025 May-Oct (7,613 pairs, 1,298.62 GiB, <= 50 GiB each)
    - pkg-30..pkg-31 (2 packages): VIIRS 2021-2025 Feb 15-28 control (580 pairs, 99.07 GiB, <= 50 GiB each)
    """
    plan: list[PackageSpec] = [
        PackageSpec(
            package_id="pkg-01",
            package_number=1,
            title="Meteorolojik Arşiv (Open-Meteo ERA5 + CDS ERA5-Land)",
            source_type="meteorology_archive",
            scope_description="Open-Meteo ERA5 2018-2025 (kalan 12 batch) + CDS ERA5-Land 2018-2025 (96 ay, 2020-02 korunur)",
            estimated_transfer_gib=0.50,
            hard_cap_gib=PROJECT_TRANSFER_CAPS_GIB["cds_era5_land"],
            target_items=108,  # 12 remaining Open-Meteo batches + 96 CDS months
        ),
        PackageSpec(
            package_id="pkg-02",
            package_number=2,
            title="Historical NOAA GFS 0.25° Deterministik (Seçenek G1)",
            source_type="gfs_g1",
            scope_description="2021-2025 Mayıs-Ekim (920 gün) + Şubat 15-28 kontrol (70 gün) = 990 gün (GEFS hariç)",
            estimated_transfer_gib=13.29,
            hard_cap_gib=PROJECT_TRANSFER_CAPS_GIB["gfs_g1"],
            target_items=990,
        ),
        PackageSpec(
            package_id="pkg-03",
            package_number=3,
            title="NASA VNP13A1 v002 NDVI/EVI (2021-2025, h20v05)",
            source_type="ndvi_vnp13a1",
            scope_description="2021-2025 VNP13A1 240 granül (mevcut 20 korunur, kalan 220 streaming işlenir)",
            estimated_transfer_gib=13.81,
            hard_cap_gib=PROJECT_TRANSFER_CAPS_GIB["ndvi_vnp13a1"],
            target_items=240,
        ),
    ]

    # Packages 04..29: 26 packages for 7,613 seasonal VIIRS pairs (~1,298.62 GiB, <= 50 GiB each)
    seasonal_pkg_count = 26
    base_pairs = 7613 // seasonal_pkg_count
    rem_pairs = 7613 % seasonal_pkg_count
    mean_pair_gib = 1298.62 / 7613.0
    for idx in range(seasonal_pkg_count):
        p_num = 4 + idx
        n_pairs = base_pairs + (1 if idx < rem_pairs else 0)
        est_gib = round(min(50.0, n_pairs * mean_pair_gib), 2)
        plan.append(
            PackageSpec(
                package_id=f"pkg-{p_num:02d}",
                package_number=p_num,
                title=f"VIIRS Coverage Sezonluk Dilim {idx + 1:02d}/{seasonal_pkg_count:02d} (2021-2025 May-Eki)",
                source_type="viirs_seasonal",
                scope_description=f"2021-2025 Mayıs-Ekim kronolojik dilim {idx + 1}/{seasonal_pkg_count} (~{n_pairs} çift, <=50 GiB gerçek transfer)",
                estimated_transfer_gib=est_gib,
                hard_cap_gib=PROJECT_TRANSFER_CAPS_GIB["viirs_per_package"],
                target_items=n_pairs,
                viirs_slice_index=idx,
                viirs_slice_total=seasonal_pkg_count,
            )
        )

    # Packages 30..31: 2 packages for 580 off-season Feb 15-28 control pairs (~99.07 GiB, <= 50 GiB each)
    control_pkg_count = 2
    ctrl_base = 580 // control_pkg_count
    ctrl_rem = 580 % control_pkg_count
    ctrl_pair_gib = 99.07 / 580.0
    for idx in range(control_pkg_count):
        p_num = 30 + idx
        n_pairs = ctrl_base + (1 if idx < ctrl_rem else 0)
        est_gib = round(min(50.0, n_pairs * ctrl_pair_gib), 2)
        plan.append(
            PackageSpec(
                package_id=f"pkg-{p_num:02d}",
                package_number=p_num,
                title=f"VIIRS Sezon Dışı Kontrol Dilim {idx + 1:02d}/{control_pkg_count:02d} (2021-2025 Şub 15-28)",
                source_type="viirs_offseason_control",
                scope_description=f"2021-2025 Şubat 15-28 kontrol dilimi {idx + 1}/{control_pkg_count} (~{n_pairs} çift, <=50 GiB gerçek transfer)",
                estimated_transfer_gib=est_gib,
                hard_cap_gib=PROJECT_TRANSFER_CAPS_GIB["viirs_per_package"],
                target_items=n_pairs,
                viirs_slice_index=idx,
                viirs_slice_total=control_pkg_count,
            )
        )

    return plan


def can_accept_transfer(
    *,
    package_bytes_used: int,
    next_item_est_bytes: int,
    package_cap_bytes: int,
    source_total_bytes_used: int,
    source_cap_bytes: int,
    project_total_bytes_used: int,
    project_cap_bytes: int = int(PROJECT_TRANSFER_CAPS_GIB["project_total"] * GIB),
) -> tuple[bool, str]:
    """Pre-flight hard transfer budget guard (includes retries in *_bytes_used)."""
    if package_bytes_used + next_item_est_bytes > package_cap_bytes:
        return (
            False,
            f"Package hard cap ({package_cap_bytes / GIB:.2f} GiB) would be exceeded",
        )
    if source_total_bytes_used + next_item_est_bytes > source_cap_bytes:
        return (
            False,
            f"Source hard cap ({source_cap_bytes / GIB:.2f} GiB) would be exceeded",
        )
    if project_total_bytes_used + next_item_est_bytes > project_cap_bytes:
        return (
            False,
            f"Project hard cap ({project_cap_bytes / GIB:.2f} GiB) would be exceeded",
        )
    return True, "OK"


def build_gfs_g1_target_dates() -> list[tuple[date, date]]:
    """Return chronological (start_date, end_date) blocks for NOAA GFS Option G1 (990 days)."""
    blocks: list[tuple[date, date]] = []
    for yr in range(2021, 2026):
        blocks.append(
            (date(yr, 2, 15), date(yr, 2, 28))
        )  # 14 control days/yr = 70 days
        blocks.append(
            (date(yr, 5, 1), date(yr, 10, 31))
        )  # 184 fire-season days/yr = 920 days
    return blocks


def _dir_size_bytes(path: Path) -> int:
    if not path.exists():
        return 0
    return sum(p.stat().st_size for p in path.rglob("*") if p.is_file())


class GracefulStopController:
    """Handles SIGINT/SIGTERM and STOP_REQUESTED sentinel file for zero-data-loss shutdown."""

    def __init__(self, stop_file: Path) -> None:
        self.stop_file = stop_file
        self.requested = False
        self._prev_sigint: Any = None
        self._prev_sigterm: Any = None

    def clear(self) -> None:
        self.requested = False
        if self.stop_file.is_file():
            self.stop_file.unlink()

    def request_stop(self, reason: str = "User requested stop") -> None:
        self.stop_file.parent.mkdir(parents=True, exist_ok=True)
        self.stop_file.write_text(
            json.dumps(
                {"requested_at_utc": datetime.now(UTC).isoformat(), "reason": reason}
            ),
            encoding="utf-8",
        )
        self.requested = True

    def should_stop(self) -> bool:
        return self.requested or self.stop_file.is_file()

    def _handle_signal(self, signum: int, _frame: Any) -> None:
        self.requested = True

    def __enter__(self) -> GracefulStopController:
        self._prev_sigint = signal.getsignal(signal.SIGINT)
        signal.signal(signal.SIGINT, self._handle_signal)
        if hasattr(signal, "SIGTERM"):
            self._prev_sigterm = signal.getsignal(signal.SIGTERM)
            signal.signal(signal.SIGTERM, self._handle_signal)
        return self

    def __exit__(self, *_exc: Any) -> None:
        if self._prev_sigint is not None:
            signal.signal(signal.SIGINT, self._prev_sigint)
        if self._prev_sigterm is not None and hasattr(signal, "SIGTERM"):
            signal.signal(signal.SIGTERM, self._prev_sigterm)


class PackageRunnerStore:
    """Atomic state store for package execution history, active PID, and transfer accounting."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir
        self.runner_dir = base_dir / "runner"
        self.logs_dir = self.runner_dir / "logs"
        self.state_path = self.runner_dir / "package_runner_state.json"
        self.stop_file = self.runner_dir / "STOP_REQUESTED"
        self.runner_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)

    def load(self) -> dict[str, Any]:
        if self.state_path.is_file():
            data: dict[str, Any] = json.loads(
                self.state_path.read_text(encoding="utf-8")
            )
            return data
        return {
            "active_package_id": None,
            "active_pid": None,
            "active_log_path": None,
            "packages": {},
            "updated_at_utc": None,
        }

    def save(self, data: dict[str, Any]) -> None:
        data["updated_at_utc"] = datetime.now(UTC).isoformat()
        write_atomic_json(self.state_path, data)


def _load_json_if_exists(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def compute_runner_status(base_dir: Path) -> dict[str, Any]:
    """Compute honest live progress across all 31 packages from real on-disk checkpoints."""
    store = PackageRunnerStore(base_dir)
    state = store.load()
    plan = build_package_plan()

    # Read real checkpoints from existing modules
    om_sum = _load_json_if_exists(
        base_dir / "processed/meteorology/era5_multiyear_summary.json"
    )
    om_by_year = om_sum.get("by_year", {})
    om_batches_done = sum(
        int(v.get("batches_completed", 0)) for v in om_by_year.values()
    )
    om_batches_total = 40  # 8 years x 5 batches

    cds_cp = _load_json_if_exists(
        base_dir / "raw/cds/era5_land_monthly/cds_era5_land_monthly_checkpoint.json"
    )
    cds_months = cds_cp.get("months", {})
    cds_done_months = sum(
        1 for v in cds_months.values() if v.get("status") == "COMPLETED"
    )
    cds_bytes = sum(
        int(v.get("file_size_bytes", 0))
        for v in cds_months.values()
        if v.get("status") == "COMPLETED"
    )

    gfs_cp = _load_json_if_exists(
        base_dir / "processed/meteorology/gfs_production/gfs_production_checkpoint.json"
    )
    gfs_runs = gfs_cp.get("runs", {})
    gfs_done = sum(1 for v in gfs_runs.values() if v.get("status") == "COMPLETED")
    gfs_bytes = int(gfs_cp.get("total_network_bytes", 0))

    ndvi_cp = _load_json_if_exists(
        base_dir
        / "processed/vegetation/vnp13a1_series/vnp13a1_streaming_checkpoint.json"
    )
    ndvi_granules = ndvi_cp.get("granules", {})
    ndvi_done = sum(1 for v in ndvi_granules.values() if v.get("status") == "COMPLETED")
    ndvi_failed = sum(1 for v in ndvi_granules.values() if v.get("status") == "FAILED")
    ndvi_bytes = int(ndvi_cp.get("total_network_bytes", 0))

    viirs_block_led = _load_json_if_exists(
        base_dir / "processed/coverage/production_blocks/production_blocks_ledger.json"
    )
    viirs_prod_led = _load_json_if_exists(
        base_dir / "processed/coverage/viirs_packages/viirs_packages_ledger.json"
    )
    viirs_entries = {
        **viirs_block_led.get("entries", {}),
        **viirs_prod_led.get("entries", {}),
    }
    viirs_done = sum(
        1 for v in viirs_entries.values() if v.get("state") == "TEMP_CLEANED"
    )
    viirs_failed = sum(
        1 for v in viirs_entries.values() if v.get("state") == "RETRYABLE_ERROR"
    )
    viirs_bytes = sum(int(v.get("network_bytes", 0)) for v in viirs_entries.values())

    temp_bytes = (
        _dir_size_bytes(base_dir / "raw/streaming_temp")
        + _dir_size_bytes(base_dir / "raw/streaming_temp_ndvi")
        + _dir_size_bytes(base_dir / "raw/gfs/gfs_prod_temp")
    )
    permanent_bytes = _dir_size_bytes(base_dir) - temp_bytes
    rss_bytes = get_process_rss_bytes()

    pkg_rows: list[dict[str, Any]] = []
    total_est_gib = sum(p.estimated_transfer_gib for p in plan)
    total_dl_bytes = cds_bytes + gfs_bytes + ndvi_bytes + viirs_bytes

    for spec in plan:
        saved = state.get("packages", {}).get(spec.package_id, {})
        status = saved.get("status", "PENDING")
        done_items = int(saved.get("completed_items", 0))
        failed_items = int(saved.get("failed_items", 0))
        dl_bytes = int(saved.get("actual_network_bytes", 0))

        if spec.package_id == "pkg-01":
            # 12 remaining OM batches from R3 baseline + 96 CDS months -> track full 40 OM + 96 CDS = 136 units
            om_rem_done = max(0, om_batches_done - 28)
            done_items = om_rem_done + cds_done_months
            dl_bytes = max(dl_bytes, cds_bytes)
            if om_batches_done >= om_batches_total and cds_done_months >= 96:
                status = "COMPLETED"
            elif done_items > 0 and status == "PENDING":
                status = "PARTIAL"
        elif spec.package_id == "pkg-02":
            done_items = gfs_done
            dl_bytes = max(dl_bytes, gfs_bytes)
            if gfs_done >= 990:
                status = "COMPLETED"
            elif gfs_done > 0 and status == "PENDING":
                status = "PARTIAL"
        elif spec.package_id == "pkg-03":
            done_items = ndvi_done
            failed_items = ndvi_failed
            dl_bytes = max(dl_bytes, ndvi_bytes)
            if ndvi_done >= 240:
                status = "COMPLETED"
            elif ndvi_done > 0 and status == "PENDING":
                status = "PARTIAL"

        pct = round(min(100.0, 100.0 * done_items / max(1, spec.target_items)), 2)
        pkg_rows.append(
            {
                **asdict(spec),
                "status": status,
                "completed_items": done_items,
                "failed_items": failed_items,
                "progress_pct": pct,
                "downloaded_gib": round(dl_bytes / GIB, 3),
                "remaining_est_gib": round(
                    max(0.0, spec.estimated_transfer_gib - dl_bytes / GIB), 3
                ),
                "measured_throughput_mib_s": saved.get("measured_throughput_mib_s"),
                "retry_count": int(saved.get("retry_count", 0)),
                "last_completed_timestamp": saved.get("last_completed_timestamp"),
                "stop_reason": saved.get("stop_reason"),
            }
        )

    completed_pkg_count = sum(1 for r in pkg_rows if r["status"] == "COMPLETED")
    overall_pct = round(
        min(100.0, 100.0 * (total_dl_bytes / GIB) / max(0.01, total_est_gib)), 3
    )

    return {
        "checked_at_utc": datetime.now(UTC).isoformat(),
        "total_planned_packages": len(plan),
        "completed_packages": completed_pkg_count,
        "active_package_id": state.get("active_package_id"),
        "active_pid": state.get("active_pid"),
        "active_log_path": state.get("active_log_path"),
        "stop_requested": store.stop_file.is_file(),
        "overall_progress_pct_by_transfer": overall_pct,
        "total_downloaded_gib": round(total_dl_bytes / GIB, 3),
        "total_remaining_est_gib": round(
            max(0.0, total_est_gib - total_dl_bytes / GIB), 3
        ),
        "project_hard_cap_gib": PROJECT_TRANSFER_CAPS_GIB["project_total"],
        "os_process_rss_mib": round(rss_bytes / MIB, 2),
        "temp_disk_mib": round(temp_bytes / MIB, 2),
        "permanent_scientific_disk_mib": round(permanent_bytes / MIB, 2),
        "sources": {
            "open_meteo_era5": {
                "batches_completed": om_batches_done,
                "batches_total": om_batches_total,
                "hourly_rows": int(om_sum.get("total_hourly_point_rows", 0)),
                "scalar_values": int(om_sum.get("total_expected_variable_values", 0)),
            },
            "cds_era5_land": {
                "months_completed": cds_done_months,
                "months_total": 96,
                "downloaded_mib": round(cds_bytes / MIB, 2),
            },
            "noaa_gfs_g1": {
                "days_completed": gfs_done,
                "days_target": 990,
                "downloaded_mib": round(gfs_bytes / MIB, 2),
            },
            "ndvi_vnp13a1": {
                "granules_completed": ndvi_done,
                "granules_failed": ndvi_failed,
                "granules_target": 240,
                "downloaded_gib": round(ndvi_bytes / GIB, 3),
            },
            "viirs_coverage": {
                "pairs_completed_total": viirs_done,
                "pairs_failed": viirs_failed,
                "pairs_target_seasonal": 7613,
                "pairs_target_control": 580,
                "downloaded_gib": round(viirs_bytes / GIB, 3),
            },
        },
        "packages": pkg_rows,
    }


def _build_viirs_package_manifest_if_missing(
    *,
    ctx: MuglaSpatialContext,
    cache_path: Path,
    source_type: Literal["viirs_seasonal", "viirs_offseason_control"],
) -> list[dict[str, Any]]:
    """Build or load cached chronological 1-to-1 matched VIIRS AOI pair list for package slicing."""
    if cache_path.is_file():
        return list(json.loads(cache_path.read_text(encoding="utf-8")).get("pairs", []))

    import httpx

    bbox_str = "27.1,36.2,29.8,37.65"
    all_pairs: list[dict[str, Any]] = []
    with httpx.Client(timeout=45.0, verify=True) as client:
        for yr in range(2021, 2026):
            temporal = (
                f"{yr}-05-01T00:00:00Z,{yr}-10-31T23:59:59Z"
                if source_type == "viirs_seasonal"
                else f"{yr}-02-15T00:00:00Z,{yr}-02-28T23:59:59Z"
            )
            for pair_spec in VIIRS_COVERAGE_PAIRS:
                if yr < int(pair_spec["start_year"]):
                    continue
                f_ent = _query_cmr_all_entries(
                    client,
                    short_name=pair_spec["fire_product"],
                    bbox_str=bbox_str,
                    temporal=temporal,
                )
                g_ent = _query_cmr_all_entries(
                    client,
                    short_name=pair_spec["geo_product"],
                    bbox_str=bbox_str,
                    temporal=temporal,
                )
                paired = pair_fire_and_geo_entries(
                    f_ent, g_ent, ctx=ctx, pair_spec=pair_spec
                )
                all_pairs.extend(paired["pairs"])

    all_pairs.sort(key=lambda p: (str(p["time_start"]), str(p["platform"])))
    write_atomic_json(
        cache_path,
        {
            "generated_at_utc": datetime.now(UTC).isoformat(),
            "source_type": source_type,
            "pair_count": len(all_pairs),
            "pairs": all_pairs,
        },
    )
    return all_pairs


def run_single_package(
    *,
    package_id: str,
    base_dir: Path,
    ctx: MuglaSpatialContext,
    earthdata_token: str = "",
    dry_run: bool = False,
    max_wall_seconds: float | None = None,
    max_cds_months: int | None = None,
) -> dict[str, Any]:
    """Execute ONLY the specified package and STOP automatically afterward.

    Never auto-starts the next package. Supports dry-run, Ctrl+C / STOP_REQUESTED
    graceful shutdown, and strict per-package / project-wide transfer caps.
    """
    plan = {p.package_id: p for p in build_package_plan()}
    if package_id not in plan:
        raise ValueError(f"Unknown package_id={package_id!r}. Valid: pkg-01..pkg-31")
    spec = plan[package_id]

    store = PackageRunnerStore(base_dir)
    stop_ctrl = GracefulStopController(store.stop_file)
    stop_ctrl.clear()

    if dry_run:
        status_now = compute_runner_status(base_dir)
        pkg_view = next(
            p for p in status_now["packages"] if p["package_id"] == package_id
        )
        return {
            "dry_run": True,
            "package_id": package_id,
            "package": pkg_view,
            "policy": "Executes ONLY this package and stops automatically; next package requires explicit user command.",
        }

    state = store.load()
    state["active_package_id"] = package_id
    state["active_pid"] = os.getpid()
    pkg_entry = state["packages"].get(package_id, {})
    pkg_entry.update(
        {
            "status": "IN_PROGRESS",
            "started_at_utc": datetime.now(UTC).isoformat(),
            "stop_reason": None,
        }
    )
    state["packages"][package_id] = pkg_entry
    store.save(state)

    raw_root = base_dir / "raw"
    proc_root = base_dir / "processed"
    man_root = base_dir / "manifests"
    t0 = time.perf_counter()
    result_detail: dict[str, Any] = {}

    with stop_ctrl:
        try:
            if spec.source_type == "meteorology_archive":
                from .cds_client import (
                    plan_era5_land_monthly_chunks,
                    run_cds_era5_land_monthly_acquisition,
                )
                from .meteorology_archive import acquire_era5_multiyear_reanalysis

                # 1. Open-Meteo ERA5 remaining checkpoint batches (2023-2025)
                om_res = acquire_era5_multiyear_reanalysis(
                    ctx=ctx,
                    raw_dir=raw_root / "era5",
                    processed_dir=proc_root / "meteorology",
                    manifest_dir=man_root,
                )
                om_quota_hit = bool(om_res.get("quota_exhausted_during_run", False))
                om_all_done = len(om_res.get("years_covered", [])) >= 8

                # 2. CDS ERA5-Land remaining months (start with 2021-07 partial group, then full 2018-2025)
                remaining_wall: float | None = None
                if max_wall_seconds is not None:
                    remaining_wall = max(
                        0.0, max_wall_seconds - (time.perf_counter() - t0)
                    )

                cds_order = [(2021, 7)] + [
                    ym
                    for ym in plan_era5_land_monthly_chunks(2018, 2025)
                    if ym != (2021, 7)
                ]
                cds_res: dict[str, Any] = {}
                if not stop_ctrl.should_stop() and (
                    remaining_wall is None or remaining_wall > 5.0
                ):
                    cds_res = run_cds_era5_land_monthly_acquisition(
                        raw_dir=raw_root / "cds",
                        processed_dir=proc_root / "meteorology",
                        manifest_dir=man_root,
                        months=cds_order,
                        max_months=max_cds_months,
                        max_total_bytes=int(
                            PROJECT_TRANSFER_CAPS_GIB["cds_era5_land"] * GIB
                        ),
                        max_wall_seconds=remaining_wall,
                    )

                cds_done_count = int(cds_res.get("completed_month_count", 0))
                if not cds_res:
                    cds_cp = _load_json_if_exists(
                        raw_root
                        / "cds/era5_land_monthly/cds_era5_land_monthly_checkpoint.json"
                    )
                    cds_done_count = sum(
                        1
                        for v in cds_cp.get("months", {}).values()
                        if v.get("status") == "COMPLETED"
                    )

                final_status: PackageStatus
                stop_reason: str | None = None
                if stop_ctrl.should_stop():
                    final_status = "STOPPED_BY_USER"
                    stop_reason = "Graceful stop requested; checkpoint flushed"
                elif om_all_done and cds_done_count >= 96:
                    final_status = "COMPLETED"
                    stop_reason = "Package 01 completed (Open-Meteo 8/8 years + CDS ERA5-Land 96/96 months)"
                elif om_quota_hit:
                    final_status = "BLOCKED_QUOTA"
                    stop_reason = (
                        cds_res.get("stop_reason")
                        or "Open-Meteo quota limit reached; CDS checkpointed"
                    )
                else:
                    final_status = "PARTIAL"
                    stop_reason = (
                        cds_res.get("stop_reason")
                        or "Bounded wall-clock reached; checkpointed cleanly"
                    )

                pkg_entry.update(
                    {
                        "status": final_status,
                        "actual_network_bytes": int(
                            cds_res.get("total_completed_bytes", 0)
                        ),
                        "stop_reason": stop_reason,
                        "last_completed_timestamp": datetime.now(UTC).isoformat(),
                    }
                )
                result_detail = {
                    "open_meteo": {
                        "years_covered": om_res.get("years_covered", []),
                        "years_partial": om_res.get("years_partial", []),
                        "total_hourly_point_rows": om_res.get(
                            "total_hourly_point_rows", 0
                        ),
                        "total_expected_variable_values": om_res.get(
                            "total_expected_variable_values", 0
                        ),
                        "quota_exhausted_during_run": om_quota_hit,
                    },
                    "cds_era5_land": {
                        "completed_month_count": cds_done_count,
                        "completed_this_run": cds_res.get("completed_this_run", 0),
                        "total_completed_mib": cds_res.get("total_completed_mib", 0.0),
                        "stop_reason": cds_res.get("stop_reason"),
                    },
                }

            elif spec.source_type == "gfs_g1":
                from .gfs_pilot import run_noaa_gfs_production_acquisition

                g1_blocks = build_gfs_g1_target_dates()
                last_gfs: dict[str, Any] = {}
                for sd, ed in g1_blocks:
                    if stop_ctrl.should_stop():
                        break
                    rem_wall = (
                        max(0.0, max_wall_seconds - (time.perf_counter() - t0))
                        if max_wall_seconds is not None
                        else None
                    )
                    if rem_wall is not None and rem_wall <= 1.0:
                        break
                    last_gfs = run_noaa_gfs_production_acquisition(
                        raw_dir=raw_root / "gfs",
                        processed_dir=proc_root / "meteorology",
                        manifest_dir=man_root,
                        start_date=sd,
                        end_date=ed,
                        max_transfer_bytes=int(
                            PROJECT_TRANSFER_CAPS_GIB["gfs_g1"] * GIB
                        ),
                        max_wall_seconds=rem_wall,
                    )
                done_runs = int(last_gfs.get("completed_runs_total", 0))
                pkg_entry.update(
                    {
                        "status": "COMPLETED"
                        if done_runs >= 990
                        else (
                            "STOPPED_BY_USER" if stop_ctrl.should_stop() else "PARTIAL"
                        ),
                        "completed_items": done_runs,
                        "actual_network_bytes": int(
                            last_gfs.get("total_network_bytes", 0)
                        ),
                        "stop_reason": last_gfs.get("stop_reason"),
                        "last_completed_timestamp": datetime.now(UTC).isoformat(),
                    }
                )
                result_detail = {"gfs_g1": last_gfs}

            elif spec.source_type == "ndvi_vnp13a1":
                from .vegetation_aoi import (
                    audit_vnp13a1_tile_coverage_and_inventory,
                    run_vnp13a1_streaming_acquisition,
                )

                inv_path = proc_root / "vegetation/vnp13a1_2021_2025_inventory.json"
                inv_data = (
                    _load_json_if_exists(inv_path)
                    if inv_path.is_file()
                    else audit_vnp13a1_tile_coverage_and_inventory(
                        processed_dir=proc_root / "vegetation",
                        start_year=2021,
                        end_year=2025,
                    )
                )
                h5_existing = (
                    raw_root
                    / "earthdata/VNP13A1/VNP13A1.A2022137.h20v05.002.2023039011910.h5"
                )
                ns = run_vnp13a1_streaming_acquisition(
                    bearer_token=earthdata_token,
                    ctx=ctx,
                    temp_dir=raw_root / "streaming_temp_ndvi",
                    processed_dir=proc_root / "vegetation",
                    manifest_dir=man_root,
                    inventory=inv_data,
                    existing_pilot_h5=h5_existing if h5_existing.is_file() else None,
                    max_transfer_bytes=int(
                        PROJECT_TRANSFER_CAPS_GIB["ndvi_vnp13a1"] * GIB
                    ),
                    max_wall_seconds=max_wall_seconds,
                )
                done_g = int(ns.get("completed_granules_total", 0))
                pkg_entry.update(
                    {
                        "status": "COMPLETED"
                        if done_g >= 240
                        else (
                            "STOPPED_BY_USER" if stop_ctrl.should_stop() else "PARTIAL"
                        ),
                        "completed_items": done_g,
                        "actual_network_bytes": int(
                            round(float(ns.get("total_network_gib", 0.0)) * GIB)
                        ),
                        "stop_reason": ns.get("stop_reason"),
                        "last_completed_timestamp": datetime.now(UTC).isoformat(),
                    }
                )
                result_detail = {"ndvi_vnp13a1": ns}

            else:
                # VIIRS seasonal (pkg-04..pkg-29) or off-season control (pkg-30..pkg-31)
                # Strict <= 50 GiB real transfer cap per package (including retries!)
                import gzip as _gzip
                from urllib.parse import urlparse
                import h5py
                import numpy as np

                pkg_out_dir = proc_root / "coverage/viirs_packages"
                pkg_out_dir.mkdir(parents=True, exist_ok=True)
                temp_dir = raw_root / "streaming_temp"
                temp_dir.mkdir(parents=True, exist_ok=True)
                ledger = StreamingGranuleLedger(
                    pkg_out_dir / "viirs_packages_ledger.json"
                )

                cache_name = (
                    "viirs_2021_2025_seasonal_pairs_cache.json"
                    if spec.source_type == "viirs_seasonal"
                    else "viirs_2021_2025_control_pairs_cache.json"
                )
                all_pairs = _build_viirs_package_manifest_if_missing(
                    ctx=ctx,
                    cache_path=pkg_out_dir / cache_name,
                    source_type=spec.source_type,
                )
                s_idx = int(spec.viirs_slice_index or 0)
                s_tot = int(spec.viirs_slice_total or 1)
                chunk_len = math.ceil(len(all_pairs) / s_tot)
                my_pairs = all_pairs[s_idx * chunk_len : (s_idx + 1) * chunk_len]

                pkg_cap_bytes = int(spec.hard_cap_gib * GIB)
                viirs_cap_bytes = int(PROJECT_TRANSFER_CAPS_GIB["viirs_total"] * GIB)
                proj_cap_bytes = int(PROJECT_TRANSFER_CAPS_GIB["project_total"] * GIB)
                pkg_bytes_used = int(pkg_entry.get("actual_network_bytes", 0))
                status_snap = compute_runner_status(base_dir)
                viirs_used = int(
                    round(
                        status_snap["sources"]["viirs_coverage"]["downloaded_gib"] * GIB
                    )
                )
                proj_used = int(round(status_snap["total_downloaded_gib"] * GIB))

                done_in_pkg = 0
                failed_in_pkg = 0
                dl_sec_total = 0.0
                bytes_this_run = 0
                stop_reason_v: str | None = None

                for p in my_pairs:
                    pkey = f"{spec.source_type}__{p['pair_key']}"
                    out_gz = pkg_out_dir / f"{pkey}.jsonl.gz"
                    if ledger.state(pkey) == "TEMP_CLEANED" and out_gz.is_file():
                        done_in_pkg += 1
                        continue
                    if stop_ctrl.should_stop():
                        stop_reason_v = "Graceful stop requested; checkpoint flushed"
                        break
                    if (
                        max_wall_seconds is not None
                        and (time.perf_counter() - t0) >= max_wall_seconds
                    ):
                        stop_reason_v = f"Reached max_wall_seconds={max_wall_seconds}s"
                        break

                    est_b = int(
                        (float(p["fire_size_mb"]) + float(p["geo_size_mb"])) * MIB
                    )
                    ok_b, reason_b = can_accept_transfer(
                        package_bytes_used=pkg_bytes_used,
                        next_item_est_bytes=est_b,
                        package_cap_bytes=pkg_cap_bytes,
                        source_total_bytes_used=viirs_used,
                        source_cap_bytes=viirs_cap_bytes,
                        project_total_bytes_used=proj_used,
                        project_cap_bytes=proj_cap_bytes,
                    )
                    if not ok_b:
                        stop_reason_v = reason_b
                        break

                    if not p.get("fire_url") or not p.get("geo_url"):
                        ledger.transition(pkey, "BLOCKED", reason="Missing data URL")
                        failed_in_pkg += 1
                        continue

                    f_tmp = temp_dir / Path(urlparse(p["fire_url"]).path).name
                    g_tmp = temp_dir / Path(urlparse(p["geo_url"]).path).name
                    try:
                        ledger.transition(pkey, "DOWNLOADING", package_id=package_id)
                        td0 = time.perf_counter()
                        f_dl = download_earthdata_granule(
                            url=p["fire_url"],
                            dest_path=f_tmp,
                            bearer_token=earthdata_token,
                            max_bytes=300 * MIB,
                        )
                        g_dl = download_earthdata_granule(
                            url=p["geo_url"],
                            dest_path=g_tmp,
                            bearer_token=earthdata_token,
                            max_bytes=300 * MIB,
                        )
                        dl_sec = max(0.01, time.perf_counter() - td0)
                        pair_b = int(f_dl["file_size_bytes"]) + int(
                            g_dl["file_size_bytes"]
                        )
                        pkg_bytes_used += pair_b
                        viirs_used += pair_b
                        proj_used += pair_b
                        bytes_this_run += pair_b
                        dl_sec_total += dl_sec

                        ledger.transition(pkey, "PROCESSING", network_bytes=pair_b)
                        with h5py.File(f_tmp, "r") as ff, h5py.File(g_tmp, "r") as gf:
                            fm = np.asarray(ff["fire mask"][:], dtype=np.uint8)
                            geo = (
                                gf["geolocation_data"]
                                if "geolocation_data" in gf
                                else gf
                            )
                            lat_arr = np.asarray(geo["latitude"][:], dtype=np.float64)
                            lon_arr = np.asarray(geo["longitude"][:], dtype=np.float64)
                            if fm.shape != lat_arr.shape:
                                raise ValueError(
                                    f"Shape mismatch: {fm.shape} != {lat_arr.shape}"
                                )

                        west, south, east, north = ctx.bounds_wgs84
                        in_bbox = (
                            (lon_arr >= west)
                            & (lon_arr <= east)
                            & (lat_arr >= south)
                            & (lat_arr <= north)
                            & np.isfinite(lon_arr)
                            & np.isfinite(lat_arr)
                        )
                        xs, ys = ctx.to_32635.transform(
                            lon_arr[in_bbox], lat_arr[in_bbox]
                        )
                        sub_fm = fm[in_bbox]
                        cell_buckets: dict[str, dict[str, int]] = {}
                        for x, y, cls_code in zip(xs, ys, sub_fm, strict=True):
                            c10 = (
                                math.floor(float(y) / 10_000.0),
                                math.floor(float(x) / 10_000.0),
                            )
                            cell10 = ctx.primary_cells.get(c10)
                            if cell10 is None:
                                continue
                            cname = VIIRS_14IMG_FIRE_MASK_CLASSES.get(
                                int(cls_code), f"unknown_{int(cls_code)}"
                            )
                            b = cell_buckets.setdefault(
                                cell10.cell_key,
                                {n: 0 for n in VIIRS_14IMG_FIRE_MASK_CLASSES.values()},
                            )
                            b[cname] = b.get(cname, 0) + 1

                        rev_id = deterministic_revision_id(
                            f"pkg_{pkey}",
                            p["fire_product"],
                            p["time_start"],
                            f_dl["sha256"],
                        )
                        prov_id = deterministic_provenance_id(
                            rev_id, "viirs-14img-03img-pixel-coverage.v2"
                        )
                        rows = [
                            {
                                "package_id": package_id,
                                "dataset_scope": spec.source_type,
                                "cell_key": ck,
                                "platform": p["platform"],
                                "acquisition_utc": p["time_start"],
                                "metrics": compute_coverage_metrics(cnts),
                                "cross_package_window_status": "INCOMPLETE_UNTIL_WINDOW_COMPLETE",
                                "negative_training_labels_generated": 0,
                                "source_revision_id": str(rev_id),
                                "provenance_record_id": str(prov_id),
                            }
                            for ck, cnts in sorted(cell_buckets.items())
                        ]
                        write_atomic_bytes(
                            out_gz,
                            _gzip.compress(
                                "".join(
                                    json.dumps(r, separators=(",", ":")) + "\n"
                                    for r in rows
                                ).encode("utf-8"),
                                compresslevel=6,
                            ),
                        )
                        out_sha = file_sha256(out_gz)
                        ledger.transition(
                            pkey,
                            "COMMITTED",
                            output_sha256=out_sha,
                            output_bytes=out_gz.stat().st_size,
                        )
                        safe_cleanup_temp_file(f_tmp, temp_dir)
                        safe_cleanup_temp_file(g_tmp, temp_dir)
                        ledger.transition(
                            pkey,
                            "TEMP_CLEANED",
                            network_bytes=pair_b,
                            dl_sec=round(dl_sec, 2),
                            package_id=package_id,
                        )
                        done_in_pkg += 1
                    except Exception as exc:
                        safe_cleanup_temp_file(f_tmp, temp_dir)
                        safe_cleanup_temp_file(g_tmp, temp_dir)
                        ledger.transition(pkey, "RETRYABLE_ERROR", error=str(exc)[:180])
                        failed_in_pkg += 1
                        pkg_entry["retry_count"] = (
                            int(pkg_entry.get("retry_count", 0)) + 1
                        )

                pkg_status: PackageStatus
                if stop_ctrl.should_stop():
                    pkg_status = "STOPPED_BY_USER"
                elif done_in_pkg >= len(my_pairs):
                    pkg_status = "COMPLETED"
                elif stop_reason_v and "cap" in stop_reason_v.lower():
                    pkg_status = "BUDGET_CAPPED"
                else:
                    pkg_status = "PARTIAL"

                tp_mib_s = (
                    round((bytes_this_run / MIB) / dl_sec_total, 2)
                    if dl_sec_total > 0
                    else None
                )
                pkg_entry.update(
                    {
                        "status": pkg_status,
                        "completed_items": done_in_pkg,
                        "failed_items": failed_in_pkg,
                        "actual_network_bytes": pkg_bytes_used,
                        "measured_throughput_mib_s": tp_mib_s,
                        "stop_reason": stop_reason_v,
                        "last_completed_timestamp": datetime.now(UTC).isoformat(),
                    }
                )
                result_detail = {
                    "viirs_package": {
                        "package_id": package_id,
                        "planned_pairs": len(my_pairs),
                        "completed_pairs": done_in_pkg,
                        "failed_pairs": failed_in_pkg,
                        "network_gib": round(pkg_bytes_used / GIB, 3),
                        "throughput_mib_s": tp_mib_s,
                        "stop_reason": stop_reason_v,
                    }
                }
        finally:
            state["active_package_id"] = None
            state["active_pid"] = None
            state["packages"][package_id] = pkg_entry
            store.save(state)

    return {
        "package_id": package_id,
        "status": pkg_entry["status"],
        "stop_reason": pkg_entry.get("stop_reason"),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "auto_started_next_package": False,
        "detail": result_detail,
    }
