"""TSUNAMI-1: Budget-Enforced, Resumable, Streaming Data Acquisition Manager.

Enforces all TSUNAMI-1 transfer, disk, RAM, concurrency, and TLS invariants:
- Smoke & access checks: <= 20 MiB
- GEBCO regional bathymetry: <= 80 MiB
- EMODnet bathymetry tiles: <= 350 MiB
- Copernicus DEM GLO-30 coastal tiles: <= 550 MiB
- Total transfer ceiling: <= 1,000 MiB (including retries & failed transfers)
- New disk usage ceiling: <= 3 GiB
- Peak OS RSS ceiling: <= 2 GiB (CPU-only, <= 2 threads)
- Single concurrent download; streaming SHA-256; partial file cleanup; strict TLS verify=True.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import ssl
from typing import Any, Literal
import urllib.error
import urllib.request

from pydantic import BaseModel, ConfigDict, Field

MIB: int = 1024 * 1024
GIB: int = 1024 * 1024 * 1024

BudgetCategory = Literal[
    "smoke",
    "gebco",
    "emodnet",
    "copernicus_dem",
    "coastline",
    "ts1r_dem_completion",
    "ts2_historical",
    "ts3_source_mechanisms",
    "datum_coastal_research",
    "ts6_exposure",
    "ts7_sea_level_pilot",
    "solver_benchmark",
]

TS1_BUDGET_LIMITS_BYTES: dict[str, int] = {
    "smoke": 20 * MIB,
    "coastline": 20 * MIB,  # counted inside smoke/total budget ceiling
    "gebco": 80 * MIB,
    "emodnet": 350 * MIB,
    "copernicus_dem": 550 * MIB,
    "total_transfer": 1000 * MIB,
    "new_disk": 3 * GIB,
}

TS1_PEAK_RSS_LIMIT_MIB: float = 2048.0
TS1_MAX_THREADS: int = 2
TS1_MAX_CONCURRENT_DOWNLOADS: int = 1


def configure_cpu_thread_limits(max_threads: int = TS1_MAX_THREADS) -> None:
    """Enforce CPU-only execution with <= 2 processing threads."""
    limit = str(min(max_threads, TS1_MAX_THREADS))
    for var in (
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
        "GDAL_NUM_THREADS",
    ):
        os.environ[var] = limit


def get_peak_os_rss_info() -> dict[str, Any]:
    """Measure process Peak OS RSS in MiB (Windows 64-bit & POSIX safe).

    Never fabricates 0.0 MiB: returns ``peak_os_rss_mib=None`` and
    ``measurement_status="NOT_MEASURED"`` if OS measurement fails.
    """
    try:
        import psutil  # type: ignore[import-untyped]

        mem = psutil.Process(os.getpid()).memory_info()
        peak = getattr(mem, "peak_wset", mem.rss)
        if peak and float(peak) > 0.0:
            return {
                "peak_os_rss_mib": round(float(peak) / float(MIB), 2),
                "measurement_status": "MEASURED_OS_RSS",
                "method": "psutil.Process.memory_info",
            }
    except Exception:
        pass

    # Windows native GetProcessMemoryInfo (explicit 64-bit HANDLE argtypes/restype)
    try:
        import ctypes
        from ctypes import wintypes

        class _PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        windll = getattr(ctypes, "windll", None)
        if windll is not None:
            k32 = windll.kernel32
            psapi = windll.psapi
            k32.GetCurrentProcess.argtypes = []
            k32.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [
                wintypes.HANDLE,
                ctypes.POINTER(_PROCESS_MEMORY_COUNTERS),
                wintypes.DWORD,
            ]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            counters = _PROCESS_MEMORY_COUNTERS()
            counters.cb = ctypes.sizeof(counters)
            hproc = k32.GetCurrentProcess()
            if psapi.GetProcessMemoryInfo(hproc, ctypes.byref(counters), counters.cb):
                if counters.PeakWorkingSetSize > 0:
                    return {
                        "peak_os_rss_mib": round(
                            float(counters.PeakWorkingSetSize) / float(MIB), 2
                        ),
                        "measurement_status": "MEASURED_OS_RSS",
                        "method": "windows.psapi.GetProcessMemoryInfo",
                    }
    except Exception:
        pass

    # POSIX resource.getrusage fallback
    try:
        import resource
        import sys

        getrusage = getattr(resource, "getrusage", None)
        rusage_self = getattr(resource, "RUSAGE_SELF", None)
        if getrusage is not None and rusage_self is not None:
            ru = getrusage(rusage_self)
            # macOS returns bytes, Linux returns KiB
            divisor = float(MIB) if sys.platform == "darwin" else 1024.0
            if ru.ru_maxrss > 0:
                return {
                    "peak_os_rss_mib": round(float(ru.ru_maxrss) / divisor, 2),
                    "measurement_status": "MEASURED_OS_RSS",
                    "method": "posix.resource.getrusage",
                }
    except Exception:
        pass

    return {
        "peak_os_rss_mib": None,
        "measurement_status": "NOT_MEASURED",
        "method": "UNAVAILABLE",
    }


def get_peak_os_rss_mib() -> float | None:
    """Measure process Peak OS RSS in MiB, or None (NOT_MEASURED) if unavailable."""
    val = get_peak_os_rss_info()["peak_os_rss_mib"]
    return float(val) if val is not None else None


def compute_file_sha256(path: Path, chunk_size: int = 1024 * 1024) -> tuple[str, int]:
    """Streaming SHA-256 computation without loading large files into RAM."""
    hasher = hashlib.sha256()
    total = 0
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            hasher.update(chunk)
            total += len(chunk)
    return hasher.hexdigest(), total


class TransferLedgerEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    timestamp_utc: str
    category: BudgetCategory
    url: str
    destination: str | None = None
    http_status: int | None = None
    bytes_transferred: int = Field(ge=0)
    sha256: str | None = None
    status: Literal[
        "VERIFIED_COMPLETE",
        "SMOKE_OK",
        "REUSED_LOCAL_ZERO_BYTES",
        "FAILED_RETRYABLE",
        "FAILED_BLOCKED",
        "STOPPED_BUDGET_LIMIT",
    ]
    attempt: int = Field(default=1, ge=1)
    note: str = ""


class BudgetExceededError(RuntimeError):
    """Raised when a transfer or disk operation would exceed TSUNAMI-1 budget limits."""


class TsunamiBudgetLedger:
    """Persistent, resumable budget ledger tracking all bytes (including retries/failures)."""

    def __init__(
        self,
        ledger_path: Path,
        base_disk_dir: Path,
        *,
        limits: dict[str, int] | None = None,
    ) -> None:
        self.ledger_path = ledger_path
        self.base_disk_dir = base_disk_dir
        self.limits = dict(limits or TS1_BUDGET_LIMITS_BYTES)
        self.entries: list[TransferLedgerEntry] = []
        self._load()

    def _load(self) -> None:
        if self.ledger_path.exists():
            raw = json.loads(self.ledger_path.read_text(encoding="utf-8"))
            self.entries = [
                TransferLedgerEntry.model_validate(item)
                for item in raw.get("entries", [])
            ]

    def save(self) -> None:
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "schema_version": "ts1.budget_ledger.v1",
            "updated_at_utc": datetime.now(timezone.utc).isoformat(),
            "limits_bytes": self.limits,
            "summary": self.summary(),
            "entries": [e.model_dump(mode="json") for e in self.entries],
        }
        tmp = self.ledger_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(self.ledger_path)

    def category_bytes(self, category: BudgetCategory) -> int:
        return sum(e.bytes_transferred for e in self.entries if e.category == category)

    def total_transfer_bytes(self) -> int:
        return sum(e.bytes_transferred for e in self.entries)

    def current_disk_bytes(self) -> int:
        if not self.base_disk_dir.exists():
            return 0
        total = 0
        for p in self.base_disk_dir.rglob("*"):
            if p.is_file():
                total += p.stat().st_size
        return total

    def check_budget_before_transfer(
        self, category: BudgetCategory, expected_bytes: int = 0
    ) -> None:
        cat_used = self.category_bytes(category)
        cat_limit = self.limits[category]
        if cat_used + expected_bytes > cat_limit:
            raise BudgetExceededError(
                f"Category {category!r} budget would be exceeded: "
                f"{cat_used + expected_bytes} > {cat_limit} bytes"
            )
        tot_used = self.total_transfer_bytes()
        tot_limit = self.limits["total_transfer"]
        if tot_used + expected_bytes > tot_limit:
            raise BudgetExceededError(
                f"Total TSUNAMI-1 transfer budget would be exceeded: "
                f"{tot_used + expected_bytes} > {tot_limit} bytes"
            )
        disk_used = self.current_disk_bytes()
        disk_limit = self.limits["new_disk"]
        if disk_used + expected_bytes > disk_limit:
            raise BudgetExceededError(
                f"TSUNAMI-1 disk budget would be exceeded: "
                f"{disk_used + expected_bytes} > {disk_limit} bytes"
            )

    def record(self, entry: TransferLedgerEntry) -> None:
        self.entries.append(entry)
        self.save()

    def summary(self) -> dict[str, Any]:
        cats = sorted(
            {
                *(
                    k
                    for k in self.limits
                    if k not in ("total_transfer", "new_disk")
                ),
                *(e.category for e in self.entries),
            }
        )
        by_cat = {cat: self.category_bytes(cat) for cat in cats}  # type: ignore[arg-type]
        total = self.total_transfer_bytes()
        disk = self.current_disk_bytes()
        return {
            "bytes_by_category": by_cat,
            "total_transfer_bytes": total,
            "total_transfer_mib": round(total / float(MIB), 4),
            "total_transfer_limit_mib": round(
                self.limits["total_transfer"] / float(MIB), 2
            ),
            "disk_bytes": disk,
            "disk_mib": round(disk / float(MIB), 4),
            "disk_limit_gib": round(self.limits["new_disk"] / float(GIB), 2),
            "entry_count": len(self.entries),
            "failed_or_retry_bytes": sum(
                e.bytes_transferred
                for e in self.entries
                if e.status
                in ("FAILED_RETRYABLE", "FAILED_BLOCKED", "STOPPED_BUDGET_LIMIT")
            ),
        }


def download_streaming_verified(
    url: str,
    destination: Path,
    category: BudgetCategory,
    ledger: TsunamiBudgetLedger,
    *,
    timeout_s: float = 60.0,
    max_single_file_bytes: int | None = None,
    attempt: int = 1,
    headers: dict[str, str] | None = None,
) -> TransferLedgerEntry:
    """Single-stream HTTPS download with strict TLS verify=True, streaming SHA-256,
    live budget enforcement, and automatic partial-file cleanup on any error.
    """
    if destination.exists() and destination.stat().st_size > 0:
        sha, size = compute_file_sha256(destination)
        entry = TransferLedgerEntry(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            category=category,
            url=url,
            destination=str(destination),
            http_status=200,
            bytes_transferred=0,
            sha256=sha,
            status="REUSED_LOCAL_ZERO_BYTES",
            attempt=attempt,
            note=f"Already cached locally ({size} B); skipped re-download",
        )
        ledger.record(entry)
        return entry

    ledger.check_budget_before_transfer(category, 0)
    destination.parent.mkdir(parents=True, exist_ok=True)
    part_path = destination.with_suffix(destination.suffix + ".part")
    if part_path.exists():
        part_path.unlink()

    ssl_ctx = ssl.create_default_context()
    req_headers = {
        "User-Agent": "AFET360-Tsunami-Research/1.0 (academic-noncommercial)"
    }
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)

    bytes_read = 0
    http_status: int | None = None
    hasher = hashlib.sha256()

    try:
        with urllib.request.urlopen(req, timeout=timeout_s, context=ssl_ctx) as resp:
            http_status = int(getattr(resp, "status", 200))
            content_length = resp.headers.get("Content-Length")
            if content_length and content_length.isdigit():
                expected = int(content_length)
                if (
                    max_single_file_bytes is not None
                    and expected > max_single_file_bytes
                ):
                    raise BudgetExceededError(
                        f"Remote Content-Length {expected} exceeds max_single_file_bytes {max_single_file_bytes}"
                    )
                ledger.check_budget_before_transfer(category, expected)

            with part_path.open("wb") as out:
                while True:
                    chunk = resp.read(256 * 1024)
                    if not chunk:
                        break
                    bytes_read += len(chunk)
                    if (
                        max_single_file_bytes is not None
                        and bytes_read > max_single_file_bytes
                    ):
                        raise BudgetExceededError(
                            f"Streaming size {bytes_read} exceeded max_single_file_bytes {max_single_file_bytes}"
                        )
                    ledger.check_budget_before_transfer(category, bytes_read)
                    out.write(chunk)
                    hasher.update(chunk)

        part_path.replace(destination)
        entry = TransferLedgerEntry(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            category=category,
            url=url,
            destination=str(destination),
            http_status=http_status,
            bytes_transferred=bytes_read,
            sha256=hasher.hexdigest(),
            status="VERIFIED_COMPLETE",
            attempt=attempt,
            note="Streaming download verified with strict TLS and SHA-256",
        )
        ledger.record(entry)
        return entry
    except BudgetExceededError as exc:
        if part_path.exists():
            part_path.unlink()
        entry = TransferLedgerEntry(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            category=category,
            url=url,
            destination=str(destination),
            http_status=http_status,
            bytes_transferred=bytes_read,
            sha256=None,
            status="STOPPED_BUDGET_LIMIT",
            attempt=attempt,
            note=str(exc),
        )
        ledger.record(entry)
        raise
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        ssl.SSLError,
        OSError,
    ) as exc:
        if part_path.exists():
            part_path.unlink()
        code = exc.code if isinstance(exc, urllib.error.HTTPError) else http_status
        entry = TransferLedgerEntry(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            category=category,
            url=url,
            destination=str(destination),
            http_status=int(code) if code is not None else None,
            bytes_transferred=bytes_read,
            sha256=None,
            status="FAILED_BLOCKED",
            attempt=attempt,
            note=f"{type(exc).__name__}: {exc}",
        )
        ledger.record(entry)
        raise
