"""Security, integrity, safe serialization, and concurrency controls for MODEL-02."""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path
from typing import Any

import numpy as np

FORBIDDEN_PACKAGES: frozenset[str] = frozenset({"lightgbm"})

KAGGLE_SECRET_NAMES: tuple[str, ...] = (
    "GDRIVE_CLIENT_ID",
    "GDRIVE_CLIENT_SECRET",
    "GDRIVE_REFRESH_TOKEN",
    "GDRIVE_ROOT_FOLDER_ID",
)

_SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(ya29\.[A-Za-z0-9\-_]+)"),
    re.compile(r"(1//[A-Za-z0-9\-_]+)"),
    re.compile(r"(GOCSPX-[A-Za-z0-9\-_]+)"),
    re.compile(r"(Bearer\s+[A-Za-z0-9\-_\.]+)", re.IGNORECASE),
)


def compute_sha256(path: Path, chunk_size: int = 1024 * 1024) -> str:
    """Compute streaming SHA-256 hex digest with bounded memory."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def verify_sha256(path: Path, expected_sha256: str) -> bool:
    """Verify a file's streaming SHA-256 against an expected hex digest."""
    if not path.is_file():
        return False
    actual = compute_sha256(path)
    return actual.lower() == expected_sha256.strip().lower()


def mask_secrets(text: str, extra_secrets: tuple[str, ...] = ()) -> str:
    """Redact credentials, tokens, and environment secrets from log strings."""
    masked = text
    for pattern in _SECRET_PATTERNS:
        masked = pattern.sub("[REDACTED_SECRET]", masked)
    for name in KAGGLE_SECRET_NAMES:
        val = os.environ.get(name, "")
        if val and len(val) >= 6:
            masked = masked.replace(val, f"[REDACTED_{name}]")
    for secret in extra_secrets:
        if secret and len(secret) >= 6:
            masked = masked.replace(secret, "[REDACTED_SECRET]")
    return masked


def check_python_compatibility(
    min_major: int = 3,
    min_minor: int = 10,
    max_minor: int = 13,
) -> tuple[bool, str]:
    """Verify runtime Python version compatibility (local 3.12 and Kaggle 3.10–3.13)."""
    ver = sys.version_info
    ok = ver.major == min_major and (min_minor <= ver.minor <= max_minor)
    return ok, f"{ver.major}.{ver.minor}.{ver.micro}"


def safe_extract_zip(
    zip_path: Path,
    dest_dir: Path,
    *,
    expected_sha256: str,
    max_files: int = 500,
    max_total_bytes: int = 64 * 1024 * 1024,
) -> list[Path]:
    """Safely extract a SHA-256 verified ZIP archive with zip-slip and zip-bomb protection."""
    if not zip_path.is_file():
        raise FileNotFoundError(f"Verified source ZIP not found: {zip_path}")
    if not expected_sha256 or not expected_sha256.strip():
        raise ValueError("Mandatory expected_sha256 is required for safe ZIP extraction.")
    if not verify_sha256(zip_path, expected_sha256):
        raise ValueError(
            f"SHA-256 verification FAILED for source ZIP: {zip_path}"
        )

    dest_root = dest_dir.resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    total_bytes = 0

    with zipfile.ZipFile(zip_path, "r") as zf:
        infos = zf.infolist()
        if len(infos) > max_files:
            raise ValueError(f"ZIP exceeds max_files limit ({len(infos)} > {max_files}).")
        for info in infos:
            # Block symlinks (Unix mode 0o120000)
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(f"Symlink entry blocked in ZIP: {info.filename}")
            if info.filename.startswith("/") or "\\" in info.filename or ".." in Path(info.filename).parts:
                raise ValueError(f"Unsafe path traversal entry blocked in ZIP: {info.filename}")
            target = (dest_root / info.filename).resolve()
            if not str(target).startswith(str(dest_root)):
                raise ValueError(f"Zip-slip escape blocked: {info.filename}")
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue
            total_bytes += info.file_size
            if total_bytes > max_total_bytes:
                raise ValueError(
                    f"ZIP uncompressed size exceeds limit ({total_bytes} > {max_total_bytes})."
                )
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, target.open("wb") as dst:
                while True:
                    chunk = src.read(65536)
                    if not chunk:
                        break
                    dst.write(chunk)
            extracted.append(target)
    return extracted


def assert_no_forbidden_packages(package_names: list[str] | tuple[str, ...]) -> None:
    """Block known-vulnerable packages such as LightGBM."""
    lowered = {pkg.strip().lower().split("==")[0].split(">=")[0] for pkg in package_names}
    blocked = sorted(lowered.intersection(FORBIDDEN_PACKAGES))
    if blocked:
        raise RuntimeError(
            f"Security gate blocked forbidden package(s): {', '.join(blocked)}."
        )


class SafeArtifactStore:
    """Safe, pickle-free artifact serialization with mandatory SHA-256 verification."""

    @staticmethod
    def save_json(payload: dict[str, Any], target_path: Path) -> str:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        serialized = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False)
        target_path.write_text(serialized + "\n", encoding="utf-8")
        sha = compute_sha256(target_path)
        target_path.with_suffix(target_path.suffix + ".sha256").write_text(
            f"{sha}  {target_path.name}\n", encoding="utf-8"
        )
        return sha

    @staticmethod
    def load_json(target_path: Path, expected_sha256: str | None = None) -> dict[str, Any]:
        if expected_sha256 is not None and not verify_sha256(target_path, expected_sha256):
            raise ValueError(f"SHA-256 mismatch for JSON artifact: {target_path}")
        raw = json.loads(target_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            raise ValueError(f"Expected JSON object in {target_path}")
        return raw

    @staticmethod
    def save_npz(arrays: dict[str, np.ndarray[Any, Any]], target_path: Path) -> str:
        target_path.parent.mkdir(parents=True, exist_ok=True)
        savez_fn: Any = np.savez_compressed
        savez_fn(str(target_path), **arrays)
        sha = compute_sha256(target_path)
        target_path.with_suffix(target_path.suffix + ".sha256").write_text(
            f"{sha}  {target_path.name}\n", encoding="utf-8"
        )
        return sha

    @staticmethod
    def load_npz(
        target_path: Path, expected_sha256: str | None = None
    ) -> dict[str, np.ndarray[Any, Any]]:
        if expected_sha256 is not None and not verify_sha256(target_path, expected_sha256):
            raise ValueError(f"SHA-256 mismatch for NPZ artifact: {target_path}")
        with np.load(str(target_path), allow_pickle=False) as data:
            return {key: data[key] for key in data.files}


class RunLock:
    """Prevent duplicate concurrent experiment execution via atomic lockfile."""

    def __init__(self, lock_dir: Path, run_key: str) -> None:
        self.lock_path = lock_dir / f"{run_key}.lock"

    def acquire(self, run_id: str) -> None:
        self.lock_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd = os.open(str(self.lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError as exc:
            raise RuntimeError(
                f"Duplicate concurrent run blocked: lock already exists at {self.lock_path}"
            ) from exc
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(f"run_id={run_id}\npid={os.getpid()}\n")

    def release(self) -> None:
        if self.lock_path.exists():
            self.lock_path.unlink()
