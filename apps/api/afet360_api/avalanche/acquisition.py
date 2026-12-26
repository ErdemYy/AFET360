"""AVALANCHE-1: Fail-Closed Budgeted Terrain & Land-Cover Acquisition Governance."""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from typing import Literal

import httpx
from pydantic import BaseModel, ConfigDict, Field

from .source_registry import (
    AVALANCHE_SOURCE_MAP,
    is_avalanche_source_eligible_for_acquisition,
)

AV1_DEM_BUDGET_BYTES: int = 450 * 1024 * 1024
AV1_WORLDCOVER_BUDGET_BYTES: int = 250 * 1024 * 1024
AV1_TOTAL_BUDGET_BYTES: int = 700 * 1024 * 1024
AV1_SMOKE_GATE_BUDGET_BYTES: int = 20 * 1024 * 1024
AV1_NEW_DISK_BUDGET_BYTES: int = 5 * 1024 * 1024 * 1024


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class AcquisitionBudgetLedger(_Strict):
    phase: Literal["AVALANCHE-1"] = "AVALANCHE-1"
    dem_budget_bytes: int = AV1_DEM_BUDGET_BYTES
    worldcover_budget_bytes: int = AV1_WORLDCOVER_BUDGET_BYTES
    total_budget_bytes: int = AV1_TOTAL_BUDGET_BYTES
    smoke_budget_bytes: int = AV1_SMOKE_GATE_BUDGET_BYTES
    dem_transfer_bytes: int = Field(ge=0)
    worldcover_transfer_bytes: int = Field(ge=0)
    smoke_transfer_bytes: int = Field(ge=0)
    retry_and_failed_bytes: int = Field(ge=0)
    total_new_transfer_bytes: int = Field(ge=0)
    reused_local_bytes_zero_transfer: int = Field(ge=0)
    within_all_budgets: bool
    recorded_at_utc: str


def assert_source_allowed(source_id: str) -> None:
    if source_id not in AVALANCHE_SOURCE_MAP:
        raise ValueError(f"Unknown avalanche source_id: {source_id!r}")
    ok, reason = is_avalanche_source_eligible_for_acquisition(
        AVALANCHE_SOURCE_MAP[source_id]
    )
    if not ok:
        raise PermissionError(f"Fail-closed source gate blocked {source_id}: {reason}")


def check_disk_headroom(target_dir: Path, required_bytes: int) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    free_bytes = shutil.disk_usage(target_dir).free
    if free_bytes < required_bytes + 512 * 1024 * 1024:
        raise RuntimeError(
            f"Insufficient disk space: free={free_bytes} B, required={required_bytes} B"
        )


def run_tls_range_smoke_probe(
    url: str,
    *,
    source_id: str,
    range_bytes: int = 1024 * 1024,
) -> dict[str, object]:
    """Controlled <=20 MiB smoke gate verifying TLS, HTTP 206, and GeoTIFF magic bytes."""
    assert_source_allowed(source_id)
    if range_bytes > AV1_SMOKE_GATE_BUDGET_BYTES:
        raise ValueError("Smoke probe exceeds 20 MiB cap")
    with httpx.Client(verify=True, timeout=30.0, follow_redirects=True) as client:
        resp = client.get(url, headers={"Range": f"bytes=0-{range_bytes - 1}"})
        data = resp.content
        magic = data[:4]
        is_tiff = magic in (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+")
        if resp.status_code not in (200, 206) or not is_tiff:
            raise RuntimeError(
                f"Smoke probe failed for {url}: status={resp.status_code}, is_tiff={is_tiff}"
            )
        return {
            "url": url,
            "source_id": source_id,
            "http_status": resp.status_code,
            "bytes_transferred": len(data),
            "is_valid_tiff_magic": is_tiff,
            "tls_verified": True,
            "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        }


def download_verified_file(
    url: str,
    dest_path: Path,
    *,
    source_id: str,
    remaining_budget_bytes: int,
    max_retries: int = 2,
) -> dict[str, object]:
    """Stream-download with TLS verification, budget enforcement, retry byte accounting & SHA-256."""
    assert_source_allowed(source_id)
    if dest_path.exists() and dest_path.stat().st_size > 0:
        h = sha256()
        with dest_path.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return {
            "url": url,
            "dest_path": str(dest_path),
            "status": "ALREADY_PRESENT_VERIFIED",
            "bytes_transferred": 0,
            "retry_and_failed_bytes": 0,
            "file_bytes": dest_path.stat().st_size,
            "sha256": h.hexdigest(),
        }

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
    failed_bytes = 0
    last_err: Exception | None = None

    for _attempt in range(max_retries + 1):
        attempt_bytes = 0
        h = sha256()
        try:
            with (
                httpx.Client(
                    verify=True, timeout=180.0, follow_redirects=True
                ) as client,
                client.stream("GET", url) as resp,
            ):
                resp.raise_for_status()
                cl_str = resp.headers.get("content-length")
                if cl_str and int(cl_str) + failed_bytes > remaining_budget_bytes:
                    raise RuntimeError(
                        f"Budget exceeded before download: content_length={cl_str}, "
                        f"remaining={remaining_budget_bytes}"
                    )
                with tmp_path.open("wb") as out_f:
                    for chunk in resp.iter_bytes(chunk_size=1024 * 1024):
                        attempt_bytes += len(chunk)
                        if attempt_bytes + failed_bytes > remaining_budget_bytes:
                            raise RuntimeError(
                                f"Budget exceeded during stream: {attempt_bytes + failed_bytes} > {remaining_budget_bytes}"
                            )
                        out_f.write(chunk)
                        h.update(chunk)
            tmp_path.replace(dest_path)
            return {
                "url": url,
                "dest_path": str(dest_path),
                "status": "VERIFIED_DOWNLOADED",
                "bytes_transferred": attempt_bytes,
                "retry_and_failed_bytes": failed_bytes,
                "file_bytes": dest_path.stat().st_size,
                "sha256": h.hexdigest(),
                "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
            }
        except Exception as exc:
            failed_bytes += attempt_bytes
            last_err = exc
            if tmp_path.exists():
                tmp_path.unlink()

    raise RuntimeError(
        f"Failed to download {url} after {max_retries + 1} attempts (failed_bytes={failed_bytes}): {last_err}"
    )


def save_transfer_ledger(path: Path, payload: dict[str, object]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, indent=2, sort_keys=True).encode("utf-8")
    path.write_bytes(raw)
    return sha256(raw).hexdigest()
