"""Secret management, redaction, notebook safety audit, and hardened ZIP bundle verification."""

from __future__ import annotations

import base64
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import time
from typing import Any
import zipfile

from .cloud_contracts import (
    DEFAULT_MAX_BUNDLE_BYTES,
    CloudBundleManifest,
)

ALLOWED_BUNDLE_EXTENSIONS = frozenset({".json", ".sha256", ".csv", ".parquet"})
FORBIDDEN_BUNDLE_EXTENSIONS = frozenset(
    {
        ".h5",
        ".hdf",
        ".hdf5",
        ".nc",
        ".nc4",
        ".grib",
        ".grib2",
        ".env",
        ".pem",
        ".key",
        ".pkl",
        ".pickle",
        ".joblib",
        ".py",
        ".sh",
        ".ps1",
        ".bat",
        ".exe",
        ".dll",
        ".so",
    }
)
MAX_ZIP_MEMBERS = 500
MAX_COMPRESSION_RATIO = 100.0
VALID_PACKAGE_IDS = frozenset(f"pkg-{i:02d}" for i in range(1, 32))

SECRET_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"Bearer\s+[A-Za-z0-9._\-]{16,}", re.IGNORECASE),
    re.compile(r"Authorization\s*[:=]\s*Bearer\s+[A-Za-z0-9._\-]{16,}", re.IGNORECASE),
    re.compile(r"eyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN (RSA|EC|OPENSSH|PRIVATE) KEY-----"),
    re.compile(
        r"(EARTHDATA_TOKEN|CDSAPI_KEY|FIRMS_MAP_KEY|GITHUB_TOKEN)\s*[:=]\s*['\"]?([A-Za-z0-9._\-:]{8,})['\"]?"
    ),
)


def normalize_earthdata_token(raw_token: str | None) -> str:
    """Safely normalize an Earthdata Bearer token without logging or mutating valid characters.

    Strips leading/trailing whitespace, CR/LF, matching surrounding quotes, and an
    accidental leading `Bearer ` prefix (e.g., pasted from curl/HTTP examples).
    """
    if not raw_token:
        return ""
    val = raw_token.strip()
    while len(val) >= 2 and val[0] == val[-1] and val[0] in {'"', "'"}:
        val = val[1:-1].strip()
    if val.lower().startswith("bearer "):
        val = val[7:].strip()
        while len(val) >= 2 and val[0] == val[-1] and val[0] in {'"', "'"}:
            val = val[1:-1].strip()
    return val


def inspect_earthdata_token_metadata(raw_token: str | None) -> dict[str, Any]:
    """Return strictly non-secret, non-PII structural metadata for an Earthdata token.

    NEVER includes raw token characters, signature, `uid`, or `sub` fields.
    """
    token = normalize_earthdata_token(raw_token)
    if not token:
        return {
            "present": False,
            "format": "missing",
            "has_internal_whitespace": False,
            "is_expired": None,
            "expires_at_utc": None,
            "issuer": None,
        }
    has_internal_ws = any(ch.isspace() for ch in token)
    parts = token.split(".")
    if len(parts) != 3 or has_internal_ws:
        return {
            "present": True,
            "format": "malformed" if has_internal_ws else "opaque",
            "has_internal_whitespace": has_internal_ws,
            "is_expired": None,
            "expires_at_utc": None,
            "issuer": None,
        }
    try:
        pad = "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(parts[1] + pad))
        exp = payload.get("exp")
        iss = payload.get("iss")
        is_expired: bool | None = None
        expires_at_utc: str | None = None
        if isinstance(exp, (int, float)):
            exp_int = int(exp)
            is_expired = int(time.time()) >= exp_int
            expires_at_utc = datetime.fromtimestamp(exp_int, tz=UTC).isoformat()
        return {
            "present": True,
            "format": "jwt",
            "has_internal_whitespace": False,
            "is_expired": is_expired,
            "expires_at_utc": expires_at_utc,
            "issuer": str(iss) if isinstance(iss, str) else None,
        }
    except Exception:
        return {
            "present": True,
            "format": "opaque",
            "has_internal_whitespace": False,
            "is_expired": None,
            "expires_at_utc": None,
            "issuer": None,
        }


class BundleSecurityError(ValueError):
    """Raised when an exported cloud bundle fails security or integrity validation."""


@dataclass(frozen=True)
class SecretResolutionStatus:
    """Safe metadata summary of secret availability — NEVER stores plaintext values."""

    available: dict[str, bool]
    sources: dict[str, str]
    missing: tuple[str, ...]


def resolve_cloud_secrets(
    secret_names: tuple[str, ...],
    *,
    secret_file: Path | None = None,
    allow_colab: bool = True,
    allow_kaggle: bool = True,
) -> tuple[dict[str, str], SecretResolutionStatus]:
    """Resolve runtime secrets safely without printing, logging, or copying `.env`.

    Precedence:
    1. Explicit process environment variables.
    2. Optional user-supplied local JSON/key=value secret file.
    3. Google Colab Secrets (`google.colab.userdata`), if available.
    4. Kaggle Secrets (`kaggle_secrets.UserSecretsClient`), if available.
    """
    resolved: dict[str, str] = {}
    sources: dict[str, str] = {}

    file_values: dict[str, str] = {}
    if secret_file is not None and secret_file.is_file():
        raw_text = secret_file.read_text(encoding="utf-8")
        if secret_file.suffix.lower() == ".json":
            parsed = json.loads(raw_text)
            if isinstance(parsed, dict):
                file_values = {str(k): str(v) for k, v in parsed.items() if v}
        else:
            for line in raw_text.splitlines():
                stripped = line.strip()
                if stripped and not stripped.startswith("#") and "=" in stripped:
                    k, v = stripped.split("=", 1)
                    val = v.strip().strip('"').strip("'")
                    if val:
                        file_values[k.strip()] = val

    colab_userdata: Any = None
    if allow_colab:
        try:
            from google.colab import userdata as _colab_userdata  # type: ignore[import-not-found]

            colab_userdata = _colab_userdata
        except Exception:
            colab_userdata = None

    kaggle_client: Any = None
    if allow_kaggle:
        try:
            from kaggle_secrets import UserSecretsClient  # type: ignore[import-not-found]

            kaggle_client = UserSecretsClient()
        except Exception:
            kaggle_client = None

    for name in secret_names:
        env_val = os.environ.get(name, "").strip()
        if env_val:
            cleaned = (
                normalize_earthdata_token(env_val)
                if name == "EARTHDATA_TOKEN"
                else env_val
            )
            if cleaned:
                resolved[name] = cleaned
                sources[name] = "ENV_VAR"
                continue
        if name in file_values and file_values[name]:
            cleaned = (
                normalize_earthdata_token(file_values[name])
                if name == "EARTHDATA_TOKEN"
                else file_values[name]
            )
            if cleaned:
                resolved[name] = cleaned
                sources[name] = "USER_SECRET_FILE"
                continue
        if colab_userdata is not None:
            try:
                cv = colab_userdata.get(name)
                if cv:
                    cleaned = (
                        normalize_earthdata_token(str(cv))
                        if name == "EARTHDATA_TOKEN"
                        else str(cv).strip()
                    )
                    if cleaned:
                        resolved[name] = cleaned
                        sources[name] = "COLAB_SECRETS"
                        continue
            except Exception:
                pass
        if kaggle_client is not None:
            try:
                kv = kaggle_client.get_secret(name)
                if kv:
                    cleaned = (
                        normalize_earthdata_token(str(kv))
                        if name == "EARTHDATA_TOKEN"
                        else str(kv).strip()
                    )
                    if cleaned:
                        resolved[name] = cleaned
                        sources[name] = "KAGGLE_SECRETS"
                        continue
            except Exception:
                pass
        sources[name] = "MISSING"

    available = {name: (name in resolved) for name in secret_names}
    missing = tuple(name for name in secret_names if name not in resolved)
    return resolved, SecretResolutionStatus(
        available=available, sources=sources, missing=missing
    )


def redact_secrets(text: str, known_secrets: dict[str, str] | None = None) -> str:
    """Scrub known secret values and common credential patterns from logs and reports."""
    out = text
    if known_secrets:
        for val in sorted(known_secrets.values(), key=len, reverse=True):
            if val and len(val) >= 6:
                out = out.replace(val, "[REDACTED_SECRET]")
    for pat in SECRET_PATTERNS:
        out = pat.sub("[REDACTED_CREDENTIAL]", out)
    return out


def _contains_secret_material(raw_bytes: bytes) -> bool:
    sample = raw_bytes.decode("utf-8", errors="ignore")
    return any(pat.search(sample) is not None for pat in SECRET_PATTERNS)


def validate_and_inspect_bundle_zip(
    bundle_path: Path,
    *,
    max_bundle_bytes: int = DEFAULT_MAX_BUNDLE_BYTES,
    expected_package_id: str | None = None,
    allowed_source_revisions: set[str] | None = None,
) -> tuple[CloudBundleManifest, dict[str, bytes]]:
    """Strictly validate a cloud export ZIP bundle against all 11 security & integrity threats.

    Checks:
    1. Path traversal (`..`, absolute, drive letter, backslash).
    2. Symlink escape (`S_IFLNK` mode bits).
    3. Zip bomb (member count, uncompressed size, compression ratio).
    4. Unexpected / forbidden file extensions (rejects raw HDF5/NetCDF/env/pickle/executables).
    5. Duplicate archive member names.
    6. Missing or invalid `bundle_manifest.json` / `checksums.sha256`.
    7. Content SHA-256 mismatch.
    8. Oversized bundle file.
    9. Unknown `package_id` (outside `pkg-01..pkg-31`).
    10. Unexpected or missing `source_revision`.
    11. Secret / credential inclusion inside member contents or filenames.
    """
    if not bundle_path.is_file():
        raise BundleSecurityError(f"Bundle file does not exist: {bundle_path}")
    if bundle_path.stat().st_size > max_bundle_bytes:
        raise BundleSecurityError(
            f"Bundle exceeds maximum allowed size ({bundle_path.stat().st_size} > {max_bundle_bytes} bytes)."
        )

    members_bytes: dict[str, bytes] = {}
    total_uncompressed = 0

    try:
        zf = zipfile.ZipFile(bundle_path, mode="r")
    except zipfile.BadZipFile as exc:
        raise BundleSecurityError(f"Corrupted ZIP archive: {exc}") from exc

    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_ZIP_MEMBERS:
            raise BundleSecurityError(
                f"Zip bomb guard triggered: too many archive members ({len(infos)} > {MAX_ZIP_MEMBERS})."
            )

        seen_names: set[str] = set()
        for info in infos:
            raw_name = info.filename
            if raw_name in seen_names:
                raise BundleSecurityError(
                    f"Duplicate archive member detected: {raw_name}"
                )
            seen_names.add(raw_name)

            if "\\" in raw_name or raw_name.startswith("/") or ":" in raw_name:
                raise BundleSecurityError(
                    f"Path traversal or absolute path blocked: {raw_name}"
                )
            posix = PurePosixPath(raw_name)
            if any(part in ("..", "") for part in posix.parts):
                raise BundleSecurityError(
                    f"Path traversal component blocked: {raw_name}"
                )

            # Symlink escape check (Unix external_attr upper 16 bits)
            unix_mode = info.external_attr >> 16
            if stat.S_ISLNK(unix_mode):
                raise BundleSecurityError(f"Symlink archive member blocked: {raw_name}")

            if info.is_dir():
                continue

            lower_name = posix.name.lower()
            if (
                lower_name.startswith(".env")
                or "secret" in lower_name
                or "credential" in lower_name
                or "token" in lower_name
            ):
                raise BundleSecurityError(
                    f"Potential secret file blocked inside bundle: {raw_name}"
                )

            ext = posix.suffix.lower()
            if (
                ext in FORBIDDEN_BUNDLE_EXTENSIONS
                or ext not in ALLOWED_BUNDLE_EXTENSIONS
            ):
                raise BundleSecurityError(
                    f"Unexpected or forbidden file extension in bundle: {raw_name} (ext={ext!r})"
                )

            if info.file_size > max_bundle_bytes:
                raise BundleSecurityError(
                    f"Zip bomb guard: member {raw_name} uncompressed size {info.file_size} exceeds limit."
                )
            if (
                info.compress_size > 0
                and (info.file_size / info.compress_size) > MAX_COMPRESSION_RATIO
            ):
                raise BundleSecurityError(
                    f"Zip bomb guard: member {raw_name} compression ratio exceeds {MAX_COMPRESSION_RATIO}x."
                )
            total_uncompressed += info.file_size
            if total_uncompressed > max_bundle_bytes:
                raise BundleSecurityError(
                    f"Zip bomb guard: total uncompressed size {total_uncompressed} exceeds {max_bundle_bytes}."
                )

            data = zf.read(info)
            if _contains_secret_material(data):
                raise BundleSecurityError(
                    f"Secret/credential pattern detected inside bundle member: {raw_name}"
                )
            members_bytes[raw_name] = data

    if "bundle_manifest.json" not in members_bytes:
        raise BundleSecurityError("Missing required bundle_manifest.json")
    if "checksums.sha256" not in members_bytes:
        raise BundleSecurityError("Missing required checksums.sha256")

    try:
        manifest = CloudBundleManifest.model_validate_json(
            members_bytes["bundle_manifest.json"].decode("utf-8")
        )
    except Exception as exc:
        raise BundleSecurityError(
            f"Invalid bundle_manifest.json schema: {exc}"
        ) from exc

    if manifest.package_id not in VALID_PACKAGE_IDS:
        raise BundleSecurityError(
            f"Unknown package_id in bundle manifest: {manifest.package_id}"
        )
    if expected_package_id is not None and manifest.package_id != expected_package_id:
        raise BundleSecurityError(
            f"Package mismatch: expected {expected_package_id}, got {manifest.package_id}"
        )
    if not manifest.source_revisions:
        raise BundleSecurityError(
            "Bundle manifest must declare at least one source_revision."
        )
    if allowed_source_revisions is not None:
        unexpected = [
            sr for sr in manifest.source_revisions if sr not in allowed_source_revisions
        ]
        if unexpected:
            raise BundleSecurityError(
                f"Unexpected source revision(s) in bundle: {unexpected}"
            )

    # Verify every file digest in manifest AND checksums.sha256
    for rel_path, expected_sha in manifest.files.items():
        if rel_path not in members_bytes:
            raise BundleSecurityError(f"Manifest references missing member: {rel_path}")
        actual_sha = sha256(members_bytes[rel_path]).hexdigest()
        if actual_sha != expected_sha:
            raise BundleSecurityError(
                f"SHA-256 mismatch for {rel_path}: expected {expected_sha}, got {actual_sha}"
            )

    chk_lines = [
        ln.strip()
        for ln in members_bytes["checksums.sha256"].decode("utf-8").splitlines()
        if ln.strip()
    ]
    parsed_chks: dict[str, str] = {}
    for ln in chk_lines:
        parts = ln.split("  ", 1)
        if len(parts) != 2:
            raise BundleSecurityError(f"Malformed checksums.sha256 line: {ln}")
        parsed_chks[parts[1]] = parts[0]

    for rel_path, expected_sha in parsed_chks.items():
        if rel_path not in members_bytes:
            raise BundleSecurityError(
                f"checksums.sha256 references missing member: {rel_path}"
            )
        actual_sha = sha256(members_bytes[rel_path]).hexdigest()
        if actual_sha != expected_sha:
            raise BundleSecurityError(
                f"checksums.sha256 mismatch for {rel_path}: expected {expected_sha}, got {actual_sha}"
            )

    return manifest, members_bytes


def audit_notebook_for_secret_leakage(notebook_path: Path) -> dict[str, Any]:
    """Verify a Jupyter notebook has cleared outputs, no plaintext secrets, and an execution guard."""
    nb = json.loads(notebook_path.read_text(encoding="utf-8"))
    cells = nb.get("cells", [])
    non_empty_outputs = 0
    secret_hits: list[int] = []
    has_real_exec_guard = False

    for idx, cell in enumerate(cells):
        if cell.get("cell_type") == "code":
            if cell.get("outputs"):
                non_empty_outputs += 1
        src = "".join(cell.get("source", []))
        if any(pat.search(src) for pat in SECRET_PATTERNS):
            secret_hits.append(idx)
        if "ENABLE_REAL_CLOUD_ACQUISITION = False" in src:
            has_real_exec_guard = True

    return {
        "notebook": notebook_path.name,
        "cell_count": len(cells),
        "non_empty_code_outputs": non_empty_outputs,
        "secret_pattern_hits": secret_hits,
        "has_real_execution_guard": has_real_exec_guard,
        "passed": (
            non_empty_outputs == 0 and len(secret_hits) == 0 and has_real_exec_guard
        ),
    }
