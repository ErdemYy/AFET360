"""Safe ZIP extraction and fixed SHA-256 verification for Kaggle source bundles."""

from __future__ import annotations

from hashlib import sha256
from pathlib import Path
from typing import Any, Final
import zipfile

DEFAULT_MAX_ARCHIVE_BYTES: Final = 25 * 1024 * 1024  # 25 MiB
DEFAULT_MAX_UNCOMPRESSED_BYTES: Final = 100 * 1024 * 1024  # 100 MiB
DEFAULT_MAX_MEMBERS: Final = 200
DEFAULT_MAX_COMPRESSION_RATIO: Final = 100.0


class SourceBundleSecurityError(RuntimeError):
    """Raised when source bundle ZIP verification or safe extraction fails."""


def safe_extract_source_bundle_zip(
    *,
    zip_path: Path,
    expected_sha256: str,
    dest_dir: Path,
    max_archive_bytes: int = DEFAULT_MAX_ARCHIVE_BYTES,
    max_uncompressed_bytes: int = DEFAULT_MAX_UNCOMPRESSED_BYTES,
    max_members: int = DEFAULT_MAX_MEMBERS,
    max_compression_ratio: float = DEFAULT_MAX_COMPRESSION_RATIO,
) -> dict[str, Any]:
    """Verify fixed SHA-256 and safely extract a source bundle ZIP (fail-closed).

    Blocks:
    - SHA-256 mismatch
    - Oversized archive or uncompressed payload
    - Zip bomb compression ratios
    - Excessive member counts or duplicate member paths
    - Symlinks (Unix external_attr 0o120000)
    - Absolute paths or path traversal (`..` / zip-slip)
    """
    if not zip_path.is_file():
        raise SourceBundleSecurityError(f"Source bundle ZIP not found: {zip_path}")
    exp_sha = expected_sha256.strip().lower()
    if len(exp_sha) != 64 or any(c not in "0123456789abcdef" for c in exp_sha):
        raise SourceBundleSecurityError("Invalid expected_sha256 format (must be 64 hex chars).")

    raw_bytes = zip_path.read_bytes()
    archive_size = len(raw_bytes)
    if archive_size <= 0 or archive_size > max_archive_bytes:
        raise SourceBundleSecurityError(
            f"Archive size {archive_size} B outside allowed range 1..{max_archive_bytes} B"
        )
    actual_sha = sha256(raw_bytes).hexdigest()
    if actual_sha != exp_sha:
        raise SourceBundleSecurityError(
            f"Source bundle SHA-256 mismatch: actual={actual_sha} != expected={exp_sha}"
        )

    dest_root = dest_dir.resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    extracted_files: list[str] = []
    seen_names: set[str] = set()
    total_written = 0

    with zipfile.ZipFile(zip_path, "r") as zf:
        infos = zf.infolist()
        if len(infos) == 0 or len(infos) > max_members:
            raise SourceBundleSecurityError(
                f"Archive member count {len(infos)} outside allowed range 1..{max_members}"
            )
        for info in infos:
            name = info.filename
            if name in seen_names:
                raise SourceBundleSecurityError(f"Duplicate ZIP member rejected: {name}")
            seen_names.add(name)

            # Reject symlinks
            mode = (info.external_attr >> 16) & 0o170000
            if mode == 0o120000:
                raise SourceBundleSecurityError(f"Symlink ZIP member rejected: {name}")

            # Reject absolute paths or traversal
            norm_path = Path(name)
            if norm_path.is_absolute() or ".." in norm_path.parts or name.startswith(("/", "\\")):
                raise SourceBundleSecurityError(f"Unsafe ZIP path rejected: {name}")
            target = (dest_root / norm_path).resolve()
            if not target.is_relative_to(dest_root):
                raise SourceBundleSecurityError(f"Zip-slip target rejected: {name}")

            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue

            if info.compress_size > 0:
                ratio = info.file_size / info.compress_size
                if ratio > max_compression_ratio:
                    raise SourceBundleSecurityError(
                        f"Zip-bomb ratio {ratio:.1f}x exceeds {max_compression_ratio}x for {name}"
                    )

            data = zf.read(info)
            total_written += len(data)
            if total_written > max_uncompressed_bytes:
                raise SourceBundleSecurityError(
                    f"Uncompressed size exceeded max_uncompressed_bytes={max_uncompressed_bytes}"
                )
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            extracted_files.append(name)

    return {
        "verified": True,
        "sha256": actual_sha,
        "archive_bytes": archive_size,
        "extracted_files": extracted_files,
        "total_uncompressed_bytes": total_written,
        "dest_dir": str(dest_root).replace("\\", "/"),
    }
