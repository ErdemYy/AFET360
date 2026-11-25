"""Bounded, TLS-verified streaming binary downloader for allowlisted DEM tiles."""

from __future__ import annotations

import hashlib
import shutil
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import httpx

from .catalog import (
    ALLOWED_DEM_HOSTS,
    COPERNICUS_GLO30_TILE_LIST_URL,
    MAX_SINGLE_TILE_BYTES,
    MIN_FREE_DISK_BYTES,
)

TIFF_MAGICS = (b"II*\x00", b"MM\x00*", b"II+\x00", b"MM\x00+")
ALLOWED_CONTENT_TYPES = (
    "image/tiff",
    "application/octet-stream",
    "binary/octet-stream",
    "image/geotiff",
)


class TerrainDownloadError(RuntimeError):
    """Raised when a bounded DEM download violates security, budget, or format rules."""


@dataclass(frozen=True)
class DownloadReceipt:
    tile_id: str
    url: str
    local_path: Path
    file_size_bytes: int
    sha256: str
    content_type: str
    reused_existing: bool
    duration_seconds: float


def validate_dem_url(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme != "https":
        raise TerrainDownloadError(f"Only HTTPS endpoints are permitted: {parsed.scheme}")
    if parsed.hostname not in ALLOWED_DEM_HOSTS:
        raise TerrainDownloadError(f"Host is not on DEM allowlist: {parsed.hostname}")
    if parsed.username or parsed.password:
        raise TerrainDownloadError("Embedded URL credentials are forbidden.")
    return url


def ensure_disk_space(target_dir: Path, required_bytes: int = MIN_FREE_DISK_BYTES) -> int:
    target_dir.mkdir(parents=True, exist_ok=True)
    free_bytes = shutil.disk_usage(target_dir).free
    if free_bytes < required_bytes:
        raise TerrainDownloadError(
            f"Insufficient free disk space: {free_bytes} B < required {required_bytes} B"
        )
    return free_bytes


def fetch_tile_list(
    *,
    timeout_s: float = 20.0,
    max_bytes: int = 4 * 1024 * 1024,
) -> set[str]:
    url = validate_dem_url(COPERNICUS_GLO30_TILE_LIST_URL)
    with httpx.Client(
        timeout=httpx.Timeout(connect=10.0, read=timeout_s, write=10.0, pool=10.0),
        follow_redirects=False,
        verify=True,
    ) as client:
        with client.stream("GET", url) as resp:
            if resp.status_code != 200:
                raise TerrainDownloadError(f"tileList.txt returned HTTP {resp.status_code}")
            chunks: list[bytes] = []
            total = 0
            for chunk in resp.iter_bytes(chunk_size=65536):
                total += len(chunk)
                if total > max_bytes:
                    raise TerrainDownloadError("tileList.txt exceeded byte budget")
                chunks.append(chunk)
    text = b"".join(chunks).decode("utf-8", errors="strict")
    return {line.strip().rstrip("/") for line in text.splitlines() if line.strip()}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def download_tile_streaming(
    *,
    tile_id: str,
    url: str,
    dest_dir: Path,
    temp_dir: Path,
    max_bytes: int = MAX_SINGLE_TILE_BYTES,
    max_attempts: int = 3,
) -> DownloadReceipt:
    validate_dem_url(url)
    ensure_disk_space(dest_dir)
    dest_dir.mkdir(parents=True, exist_ok=True)
    temp_dir.mkdir(parents=True, exist_ok=True)

    final_path = dest_dir / f"{tile_id}.tif"
    if final_path.is_file() and final_path.stat().st_size > 0:
        header = final_path.read_bytes()[:4]
        if header in TIFF_MAGICS:
            t0 = time.perf_counter()
            digest = _sha256_file(final_path)
            return DownloadReceipt(
                tile_id=tile_id,
                url=url,
                local_path=final_path,
                file_size_bytes=final_path.stat().st_size,
                sha256=digest,
                content_type="image/tiff",
                reused_existing=True,
                duration_seconds=time.perf_counter() - t0,
            )

    last_error: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        tmp_path = temp_dir / f"{tile_id}.part.{attempt}"
        t0 = time.perf_counter()
        try:
            with httpx.Client(
                timeout=httpx.Timeout(connect=10.0, read=60.0, write=10.0, pool=10.0),
                follow_redirects=False,
                verify=True,
            ) as client:
                with client.stream("GET", url) as resp:
                    if resp.status_code != 200:
                        raise TerrainDownloadError(
                            f"DEM tile {tile_id} returned HTTP {resp.status_code}"
                        )
                    ctype = (resp.headers.get("content-type") or "").split(";")[0].strip().lower()
                    if ctype and ctype not in ALLOWED_CONTENT_TYPES:
                        raise TerrainDownloadError(
                            f"Unexpected Content-Type for {tile_id}: {ctype}"
                        )
                    expected_len_hdr = resp.headers.get("content-length")
                    expected_len = int(expected_len_hdr) if expected_len_hdr else None
                    if expected_len is not None and expected_len > max_bytes:
                        raise TerrainDownloadError(
                            f"Content-Length {expected_len} exceeds tile budget {max_bytes}"
                        )

                    hasher = hashlib.sha256()
                    total = 0
                    magic = b""
                    with tmp_path.open("wb") as fh:
                        for chunk in resp.iter_bytes(chunk_size=262144):
                            if not chunk:
                                continue
                            if len(magic) < 4:
                                magic += chunk[: 4 - len(magic)]
                                if len(magic) == 4 and magic not in TIFF_MAGICS:
                                    raise TerrainDownloadError(
                                        f"Payload for {tile_id} is not a valid TIFF file"
                                    )
                            total += len(chunk)
                            if total > max_bytes:
                                raise TerrainDownloadError(
                                    f"Tile {tile_id} exceeded max download budget {max_bytes}"
                                )
                            hasher.update(chunk)
                            fh.write(chunk)

                    if expected_len is not None and total != expected_len:
                        raise TerrainDownloadError(
                            f"Truncated download for {tile_id}: {total} != {expected_len}"
                        )
                    if total < 16 or magic not in TIFF_MAGICS:
                        raise TerrainDownloadError(f"Invalid TIFF header/size for {tile_id}")

            tmp_path.replace(final_path)
            return DownloadReceipt(
                tile_id=tile_id,
                url=url,
                local_path=final_path,
                file_size_bytes=total,
                sha256=hasher.hexdigest(),
                content_type=ctype or "image/tiff",
                reused_existing=False,
                duration_seconds=time.perf_counter() - t0,
            )
        except Exception as exc:
            last_error = exc
            tmp_path.unlink(missing_ok=True)
            if attempt < max_attempts:
                time.sleep(min(2.0 * attempt, 5.0))

    raise TerrainDownloadError(
        f"Failed to download {tile_id} after {max_attempts} attempts: {last_error}"
    )
