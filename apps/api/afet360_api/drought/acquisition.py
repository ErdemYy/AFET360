"""DROUGHT-1: Resumable, Budget-Capped, Fail-Closed Data Acquisition Engine.

Hard constraints:
- Total DROUGHT-1 external transfer cap: 500 MiB (524,288,000 B).
- Smoke gate cap: 50 MiB (52,428,800 B).
- Separate from MET-3 ERA5 transfer ledger (1.25 GiB).
- Single concurrent CDS request across MET-3 & DROUGHT-1.
- TLS verification ALWAYS enabled (verify=True).
- Atomic .part -> final rename, SHA-256 verification, magic-byte validation,
  safe ZIP extraction (anti-ZipSlip & decompression cap), quarantine for failed assets,
  atomic manifest state persistence, and duplicate-request prevention.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
from typing import Literal
import zipfile

from pydantic import BaseModel, ConfigDict, Field

DROUGHT1_MAX_TOTAL_BYTES = 500 * 1024 * 1024  # 524,288,000 B
DROUGHT1_SMOKE_GATE_BYTES = 50 * 1024 * 1024  # 52,428,800 B
DROUGHT1_MAX_DECOMPRESSED_ZIP_BYTES = 512 * 1024 * 1024  # 512 MiB anti-zip-bomb cap
DROUGHT1_MAX_ZIP_FILE_COUNT = 512  # anti-inode-exhaustion cap
DROUGHT1_MIN_FREE_DISK_BYTES = 512 * 1024 * 1024  # 512 MiB minimum free disk guard

CATEGORY_TARGET_BUDGETS: dict[str, int] = {
    "basins_geography": 35 * 1024 * 1024,
    "corine_land_cover": 85 * 1024 * 1024,
    "era5_land_monthly": 350 * 1024 * 1024,
    "metadata_retry_reserve": 30 * 1024 * 1024,
}

AssetState = Literal[
    "NOT_REQUESTED",
    "QUEUED",
    "DOWNLOADING",
    "DOWNLOADED_UNVERIFIED",
    "VERIFIED_COMPLETE",
    "FAILED_QC",
    "BLOCKED",
    "PAUSED_BUDGET",
    "PENDING_PROVIDER_QUEUE",
    "BLOCKED_LICENSE",
    "AUTH_REQUIRED",
    "PARTIAL",
]

BudgetCategory = Literal[
    "basins_geography",
    "corine_land_cover",
    "era5_land_monthly",
    "metadata_retry_reserve",
]

MAGIC_SIGNATURES: dict[str, tuple[bytes, ...]] = {
    "ZIP": (b"PK\x03\x04", b"PK\x05\x06"),
    "NETCDF4_HDF5": (b"\x89HDF\r\n\x1a\n",),
    "NETCDF3": (b"CDF\x01", b"CDF\x02"),
    "GEOTIFF": (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+"),
    "JSON": (b"{", b"["),
}


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class TransferLedgerEvent(_StrictModel):
    timestamp_utc: str
    asset_id: str
    category: BudgetCategory
    bytes_transferred: int
    is_retry_or_failed: bool = False
    sha256: str | None = None
    provider_request_id: str | None = None
    note: str = ""


class Drought1AssetRecord(_StrictModel):
    asset_id: str
    source_id: str
    category: BudgetCategory
    dataset_version: str
    source_revision: str
    native_crs: str
    native_resolution: str
    time_range: str
    expected_format: Literal["ZIP", "NETCDF4_HDF5", "NETCDF3", "GEOTIFF", "JSON"]
    state: AssetState = "NOT_REQUESTED"
    provider_request_id: str | None = None
    local_rel_path: str | None = None
    actual_bytes: int = 0
    retry_failed_bytes: int = 0
    sha256: str | None = None
    qc_passed: bool = False
    qc_note: str = ""
    updated_at_utc: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class Drought1TransferLedger(_StrictModel):
    schema_version: str = "drought1.transfer_ledger.v1"
    separate_from_met3_era5_ledger: bool = True
    tls_verify_enforced: bool = True
    max_concurrent_cds_requests: int = 1
    max_total_bytes: int = DROUGHT1_MAX_TOTAL_BYTES
    smoke_gate_bytes: int = DROUGHT1_SMOKE_GATE_BYTES
    smoke_gate_passed: bool = False
    total_bytes: int = 0
    retry_failed_bytes: int = 0
    bytes_by_category: dict[str, int] = Field(
        default_factory=lambda: {k: 0 for k in CATEGORY_TARGET_BUDGETS}
    )
    events: tuple[TransferLedgerEvent, ...] = ()

    @property
    def remaining_bytes(self) -> int:
        return max(0, self.max_total_bytes - self.total_bytes)

    def assert_can_transfer(
        self, expected_bytes: int, *, is_smoke: bool = False
    ) -> None:
        if expected_bytes < 0:
            raise ValueError("expected_bytes must be non-negative.")
        projected = self.total_bytes + expected_bytes
        if (not self.smoke_gate_passed) and projected > self.smoke_gate_bytes:
            raise ValueError(
                f"DROUGHT-1 50 MiB smoke gate exceeded ({projected} B > {self.smoke_gate_bytes} B)."
            )
        if projected > self.max_total_bytes:
            raise ValueError(
                f"DROUGHT-1 500 MiB hard transfer cap exceeded ({projected} B > {self.max_total_bytes} B)."
            )

    def record_bytes(
        self,
        *,
        asset_id: str,
        category: BudgetCategory,
        num_bytes: int,
        is_retry_or_failed: bool = False,
        sha256: str | None = None,
        provider_request_id: str | None = None,
        note: str = "",
    ) -> Drought1TransferLedger:
        if num_bytes < 0:
            raise ValueError("num_bytes must be non-negative.")
        new_total = self.total_bytes + num_bytes
        if not self.smoke_gate_passed and new_total > self.smoke_gate_bytes:
            raise ValueError(
                f"DROUGHT-1 50 MiB smoke gate exceeded ({new_total} B > {self.smoke_gate_bytes} B)."
            )
        if new_total > self.max_total_bytes:
            raise ValueError(
                f"DROUGHT-1 500 MiB hard transfer cap exceeded ({new_total} B > {self.max_total_bytes} B)."
            )
        cat_map = dict(self.bytes_by_category)
        cat_map[category] = cat_map.get(category, 0) + num_bytes
        ev = TransferLedgerEvent(
            timestamp_utc=datetime.now(timezone.utc).isoformat(),
            asset_id=asset_id,
            category=category,
            bytes_transferred=num_bytes,
            is_retry_or_failed=is_retry_or_failed,
            sha256=sha256,
            provider_request_id=provider_request_id,
            note=note,
        )
        return self.model_copy(
            update={
                "total_bytes": new_total,
                "retry_failed_bytes": self.retry_failed_bytes
                + (num_bytes if is_retry_or_failed else 0),
                "bytes_by_category": cat_map,
                "events": (*self.events, ev),
            }
        )


def streaming_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            buf = f.read(chunk_size)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def verify_magic_signature(
    path: Path,
    expected_format: Literal["ZIP", "NETCDF4_HDF5", "NETCDF3", "GEOTIFF", "JSON"],
) -> bool:
    if not path.exists() or path.stat().st_size == 0:
        return False
    with path.open("rb") as f:
        head = f.read(16)
    if expected_format == "JSON":
        head = head.lstrip()
    return any(head.startswith(sig) for sig in MAGIC_SIGNATURES[expected_format])


def atomic_write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".part")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    tmp.replace(path)


def quarantine_file(src: Path, quarantine_dir: Path, reason: str) -> Path:
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    dest = quarantine_dir / f"{src.name}.quarantine"
    if src.exists():
        shutil.move(str(src), str(dest))
    meta = dest.with_suffix(dest.suffix + ".reason.txt")
    meta.write_text(
        f"quarantined_at_utc={datetime.now(timezone.utc).isoformat()}\nreason={reason}\n",
        encoding="utf-8",
    )
    return dest


def safe_extract_zip(
    zip_path: Path,
    dest_dir: Path,
    *,
    max_total_uncompressed_bytes: int = DROUGHT1_MAX_DECOMPRESSED_ZIP_BYTES,
    max_file_count: int = DROUGHT1_MAX_ZIP_FILE_COUNT,
) -> list[Path]:
    """Safely extract a ZIP archive, rejecting ZipSlip, symlinks, file count overflow, and zip bombs."""
    if not verify_magic_signature(zip_path, "ZIP"):
        raise ValueError(f"Invalid ZIP magic signature: {zip_path.name}")
    dest_root = dest_dir.resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    total_uncompressed = 0
    file_count = 0
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            file_count += 1
            if file_count > max_file_count:
                raise ValueError(
                    f"ZIP file count cap exceeded ({file_count} > {max_file_count})."
                )
            # Reject Unix symlinks (mode 0120000)
            unix_mode = (info.external_attr >> 16) & 0o170000
            if unix_mode == 0o120000:
                raise ValueError(
                    f"Unsafe symlink entry in ZIP archive: {info.filename}"
                )
            member_path = Path(info.filename)
            if member_path.is_absolute() or ".." in member_path.parts:
                raise ValueError(
                    f"Unsafe path traversal (ZipSlip) in ZIP: {info.filename}"
                )
            target = (dest_root / member_path).resolve()
            if dest_root not in target.parents and target != dest_root:
                raise ValueError(
                    f"Resolved path escapes target directory: {info.filename}"
                )
            total_uncompressed += info.file_size
            if total_uncompressed > max_total_uncompressed_bytes:
                raise ValueError(
                    f"ZIP decompression cap exceeded ({total_uncompressed} B > {max_total_uncompressed_bytes} B)."
                )
        for info in zf.infolist():
            if info.is_dir():
                continue
            target = (dest_root / info.filename).resolve()
            target.parent.mkdir(parents=True, exist_ok=True)
            tmp_target = target.with_suffix(target.suffix + ".part")
            with zf.open(info, "r") as src_stream, tmp_target.open("wb") as dst_stream:
                shutil.copyfileobj(src_stream, dst_stream, length=1024 * 1024)
            tmp_target.replace(target)
            extracted.append(target)
    return extracted


def check_disk_space_available(
    target_dir: Path,
    required_bytes: int,
    *,
    min_free_buffer_bytes: int = DROUGHT1_MIN_FREE_DISK_BYTES,
) -> tuple[bool, int]:
    """Verify sufficient free disk space before starting an acquisition request."""
    target_dir.mkdir(parents=True, exist_ok=True)
    free_bytes = shutil.disk_usage(target_dir).free
    return free_bytes >= (required_bytes + min_free_buffer_bytes), free_bytes


def acquire_single_request_lock(lock_path: Path, asset_id: str) -> None:
    """Create an exclusive lockfile to prevent concurrent active provider requests."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    if lock_path.exists():
        existing = lock_path.read_text(encoding="utf-8", errors="replace").strip()
        raise RuntimeError(
            f"Active CDS/provider request lock exists ({existing}); single concurrent request enforced."
        )
    lock_path.write_text(
        f"asset_id={asset_id}\nacquired_at_utc={datetime.now(timezone.utc).isoformat()}\n",
        encoding="utf-8",
    )


def release_single_request_lock(lock_path: Path) -> None:
    """Release exclusive request lockfile if present."""
    if lock_path.exists():
        lock_path.unlink()


def check_duplicate_request(
    assets: dict[str, Drought1AssetRecord], asset_id: str
) -> tuple[bool, str]:
    """Prevent duplicate external requests for completed or active in-flight assets."""
    rec = assets.get(asset_id)
    if rec is None:
        return True, "NEW_ASSET"
    if rec.state == "VERIFIED_COMPLETE":
        return False, "SKIP_ALREADY_VERIFIED_COMPLETE"
    if rec.state in ("QUEUED", "DOWNLOADING", "PENDING_PROVIDER_QUEUE"):
        return False, f"SKIP_INFLIGHT_DUPLICATE:{rec.state}"
    return True, f"RETRY_FROM_{rec.state}"
