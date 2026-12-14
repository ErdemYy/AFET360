"""Bounded, resumable, fail-closed FL-1 geographic data acquisition runner."""

from __future__ import annotations

import hashlib
import json
import shutil
import ssl
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

GIB = 1024 * 1024 * 1024

ALLOWED_FL1_HOSTS: frozenset[str] = frozenset(
    {
        "www.geoboundaries.org",
        "github.com",
        "raw.githubusercontent.com",
        "objects.githubusercontent.com",
        "data.hydrosheds.org",
        "copernicus-dem-30m.s3.amazonaws.com",
    }
)


class BudgetExceededError(RuntimeError):
    """Raised fail-closed when transfer, disk, or free-space guard is hit."""


class SecurityPolicyError(RuntimeError):
    """Raised when URL scheme, host allowlist, redirect, or checksum check fails."""


@dataclass(frozen=True)
class AcquisitionBudget:
    max_transfer_bytes: int = 2 * GIB
    max_persistent_bytes: int = 2 * GIB
    max_temp_bytes: int = 2 * GIB
    min_free_disk_bytes: int = 15 * GIB
    timeout_seconds: int = 30
    max_retries: int = 2


@dataclass
class AcquisitionLedger:
    run_id: str
    started_at: str
    updated_at: str
    total_transfer_bytes: int = 0
    total_persistent_bytes: int = 0
    peak_temp_bytes: int = 0
    completed_assets: dict[str, dict[str, Any]] = field(default_factory=dict)
    failed_assets: dict[str, str] = field(default_factory=dict)


def validate_https_url(
    url: str, allowed_hosts: frozenset[str] = ALLOWED_FL1_HOSTS
) -> str:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https":
        raise SecurityPolicyError(
            f"Only HTTPS URLs are permitted (got scheme={parsed.scheme!r})"
        )
    host = (parsed.hostname or "").lower()
    if host not in allowed_hosts:
        raise SecurityPolicyError(f"Host {host!r} is not in FL-1 allowlist")
    return url


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def check_free_disk(target_dir: Path, min_free_bytes: int) -> int:
    target_dir.mkdir(parents=True, exist_ok=True)
    usage = shutil.disk_usage(target_dir)
    if usage.free < min_free_bytes:
        raise BudgetExceededError(
            f"Free disk {usage.free} B is below minimum threshold {min_free_bytes} B"
        )
    return usage.free


class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, allowed_hosts: frozenset[str]) -> None:
        super().__init__()
        self._allowed_hosts = allowed_hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        validate_https_url(newurl, self._allowed_hosts)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def load_ledger(checkpoint_path: Path, run_id: str) -> AcquisitionLedger:
    if checkpoint_path.is_file():
        raw = json.loads(checkpoint_path.read_text(encoding="utf-8"))
        return AcquisitionLedger(**raw)
    now = datetime.now(timezone.utc).isoformat()
    return AcquisitionLedger(run_id=run_id, started_at=now, updated_at=now)


def save_ledger_atomic(checkpoint_path: Path, ledger: AcquisitionLedger) -> None:
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    ledger.updated_at = datetime.now(timezone.utc).isoformat()
    tmp = checkpoint_path.with_suffix(".json.tmp")
    tmp.write_text(
        json.dumps(asdict(ledger), indent=2, ensure_ascii=False), encoding="utf-8"
    )
    tmp.replace(checkpoint_path)


def download_asset_bounded(
    *,
    asset_id: str,
    url: str,
    dest_path: Path,
    temp_dir: Path,
    ledger: AcquisitionLedger,
    checkpoint_path: Path,
    budget: AcquisitionBudget = AcquisitionBudget(),
    allowed_hosts: frozenset[str] = ALLOWED_FL1_HOSTS,
    expected_sha256: str | None = None,
) -> dict[str, Any]:
    """Download a single asset with strict HTTPS, redirect, transfer/disk caps, and atomic promotion."""
    validate_https_url(url, allowed_hosts)
    check_free_disk(dest_path.parent, budget.min_free_disk_bytes)

    # Idempotent resume: if already verified on disk and in ledger, skip network
    if dest_path.is_file() and asset_id in ledger.completed_assets:
        existing_sha = sha256_file(dest_path)
        if existing_sha == ledger.completed_assets[asset_id].get("sha256"):
            return ledger.completed_assets[asset_id]

    temp_dir.mkdir(parents=True, exist_ok=True)
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    part_path = temp_dir / f"{dest_path.name}.part"

    ctx = ssl.create_default_context()
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ctx),
        _SafeRedirectHandler(allowed_hosts),
    )

    last_err: Exception | None = None
    for attempt in range(budget.max_retries + 1):
        try:
            if part_path.exists():
                part_path.unlink()
            req = urllib.request.Request(
                url, headers={"User-Agent": "AFET360-FL1-Acquisition/1.0"}
            )
            received = 0
            h = hashlib.sha256()
            with opener.open(req, timeout=budget.timeout_seconds) as resp:
                validate_https_url(resp.geturl(), allowed_hosts)
                with part_path.open("wb") as out_f:
                    while True:
                        chunk = resp.read(262_144)
                        if not chunk:
                            break
                        received += len(chunk)
                        ledger.total_transfer_bytes += len(chunk)
                        ledger.peak_temp_bytes = max(ledger.peak_temp_bytes, received)
                        if ledger.total_transfer_bytes > budget.max_transfer_bytes:
                            raise BudgetExceededError(
                                f"Transfer budget exceeded: {ledger.total_transfer_bytes} > {budget.max_transfer_bytes}"
                            )
                        if received > budget.max_temp_bytes:
                            raise BudgetExceededError(
                                f"Temp disk budget exceeded: {received} > {budget.max_temp_bytes}"
                            )
                        out_f.write(chunk)
                        h.update(chunk)

            digest = h.hexdigest()
            if expected_sha256 and digest != expected_sha256:
                raise SecurityPolicyError(
                    f"Checksum mismatch for {asset_id}: got {digest}, expected {expected_sha256}"
                )
            if ledger.total_persistent_bytes + received > budget.max_persistent_bytes:
                raise BudgetExceededError(
                    f"Persistent storage budget exceeded: {ledger.total_persistent_bytes + received}"
                )

            part_path.replace(dest_path)
            ledger.total_persistent_bytes += received
            record = {
                "asset_id": asset_id,
                "url": url,
                "filename": dest_path.name,
                "size_bytes": received,
                "sha256": digest,
                "attempts": attempt + 1,
                "acquired_at": datetime.now(timezone.utc).isoformat(),
            }
            ledger.completed_assets[asset_id] = record
            ledger.failed_assets.pop(asset_id, None)
            save_ledger_atomic(checkpoint_path, ledger)
            return record
        except (BudgetExceededError, SecurityPolicyError):
            if part_path.exists():
                part_path.unlink()
            ledger.failed_assets[asset_id] = "BUDGET_OR_SECURITY_STOP"
            save_ledger_atomic(checkpoint_path, ledger)
            raise
        except Exception as exc:
            last_err = exc
            if part_path.exists():
                part_path.unlink()
            if attempt >= budget.max_retries:
                ledger.failed_assets[asset_id] = (
                    f"{type(exc).__name__}: {str(exc)[:160]}"
                )
                save_ledger_atomic(checkpoint_path, ledger)
                raise
    raise RuntimeError(f"Download failed for {asset_id}: {last_err}")
