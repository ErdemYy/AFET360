"""Immutable Phase 4A acquisition manifests, atomic writes, checksums, and secret redaction."""

from __future__ import annotations

import ctypes
from datetime import UTC, datetime
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sys
from typing import Any, Literal, Self
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field, model_validator

AcquisitionStatus = Literal[
    "COMPLETED",
    "PARTIAL",
    "EMPTY_VALID",
    "FAILED",
    "BLOCKED_USER_ACTION",
]
PublicationEvidence = Literal[
    "VERIFIED_SOURCE_METADATA",
    "VERIFIED_ARCHIVE_METADATA",
    "DOCUMENTED_PROVIDER_POLICY",
    "ESTIMATED",
    "UNKNOWN",
]
CoverageStatus = Literal["UNKNOWN", "METADATA_ONLY", "SUFFICIENT", "INSUFFICIENT"]

_FIRMS_KEY_PATH_RE = re.compile(
    r"(/api/(?:area|data_availability)/csv/)([A-Za-z0-9_-]{8,128})(/)"
)
_SENSITIVE_PARAM_KEYS = frozenset(
    {
        "map_key",
        "api_key",
        "apikey",
        "token",
        "access_token",
        "password",
        "secret",
        "key",
    }
)
_BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9._-]+", re.IGNORECASE)


def canonical_sha256(payload: Any) -> str:
    encoded = json.dumps(
        payload,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")
    return sha256(encoded).hexdigest()


def file_sha256(path: Path) -> str:
    h = sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def get_process_rss_bytes() -> int:
    """Return real OS process Resident Set Size (WorkingSetSize on Windows, ru_maxrss on POSIX)."""
    if sys.platform == "win32":

        class _ProcessMemoryCounters(ctypes.Structure):
            _fields_ = [
                ("cb", ctypes.c_ulong),
                ("PageFaultCount", ctypes.c_ulong),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        counters = _ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        get_proc = ctypes.windll.kernel32.GetCurrentProcess
        get_proc.restype = ctypes.c_void_p
        get_mem = ctypes.windll.psapi.GetProcessMemoryInfo
        get_mem.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong]
        get_mem.restype = ctypes.c_int
        handle = get_proc()
        if get_mem(handle, ctypes.byref(counters), counters.cb):
            return int(counters.WorkingSetSize)
        return 0
    import resource  # pragma: no cover

    return (
        int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss) * 1024
    )  # pragma: no cover


def redact_url_and_params(
    url: str,
    params: dict[str, Any] | None = None,
    secrets: tuple[str, ...] = (),
) -> tuple[str, dict[str, Any]]:
    """Strip credentials from URLs and query parameter dictionaries."""
    clean_url = _FIRMS_KEY_PATH_RE.sub(r"\1[REDACTED]\3", url)
    clean_url = _BEARER_RE.sub(r"\1[REDACTED]", clean_url)
    for secret in secrets:
        if secret and len(secret) >= 6:
            clean_url = clean_url.replace(secret, "[REDACTED]")
    clean_params: dict[str, Any] = {}
    for k, v in (params or {}).items():
        if k.lower() in _SENSITIVE_PARAM_KEYS:
            clean_params[k] = "[REDACTED]"
        else:
            val_str = str(v)
            for secret in secrets:
                if secret and len(secret) >= 6 and secret in val_str:
                    val_str = val_str.replace(secret, "[REDACTED]")
            clean_params[k] = val_str if isinstance(v, str) else v
    return clean_url, clean_params


def deterministic_revision_id(
    dataset_id: str, product: str, temporal_key: str, content_sha256: str
) -> UUID:
    return uuid5(
        NAMESPACE_URL,
        f"urn:afet360:phase4a:revision:{dataset_id}:{product}:{temporal_key}:{content_sha256}",
    )


def deterministic_provenance_id(revision_id: UUID, processing_step: str) -> UUID:
    return uuid5(revision_id, f"provenance:{processing_step}")


def write_atomic_bytes(path: Path, data: bytes) -> Path:
    """Write bytes atomically via temporary file + os.replace to prevent partial artifacts."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + f".tmp.{os.getpid()}")
    try:
        tmp.write_bytes(data)
        tmp.replace(path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise
    return path


def write_atomic_json(path: Path, payload: Any) -> Path:
    raw = (
        json.dumps(
            payload, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False
        )
        + "\n"
    ).encode("utf-8")
    return write_atomic_bytes(path, raw)


class AcquisitionManifest(BaseModel):
    """Immutable Phase 4A acquisition manifest covering all 24 governance fields."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    manifest_version: Literal["phase-4a.v1"] = "phase-4a.v1"
    dataset_id: str
    provider: str
    product: str
    product_version: str
    data_origin: Literal[
        "OBSERVED", "REANALYSIS", "FORECAST", "STATIC_ASSET", "METADATA"
    ]
    source_url_redacted: str
    query_params_redacted: dict[str, Any] = Field(default_factory=dict)
    aoi_version: str = "mugla-research:v1"
    requested_temporal_coverage: dict[str, str | None]
    returned_temporal_coverage: dict[str, str | None]
    retrieved_at: datetime
    publication_evidence: PublicationEvidence = "UNKNOWN"
    published_at: datetime | None = None
    forecast_initialized_at: datetime | None = None
    as_of_eligible: bool = False
    coverage_status: CoverageStatus = "UNKNOWN"
    record_count: int = Field(ge=0)
    accepted_count: int = Field(ge=0)
    rejected_count: int = Field(ge=0)
    duplicate_count: int = Field(ge=0)
    missing_count: int = Field(ge=0)
    file_size_bytes: int = Field(ge=0)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    license_ref: str
    attribution: str
    source_revision_id: UUID
    provenance_record_id: UUID
    acquisition_status: AcquisitionStatus
    local_artifact_ref: str | None = None
    notes: tuple[str, ...] = ()

    @model_validator(mode="after")
    def validate_scientific_invariants(self) -> Self:
        if self.retrieved_at.tzinfo is None:
            raise ValueError("retrieved_at must be timezone-aware UTC")
        if self.published_at is not None and self.published_at.tzinfo is None:
            raise ValueError("published_at must be timezone-aware UTC")
        if (
            self.forecast_initialized_at is not None
            and self.forecast_initialized_at.tzinfo is None
        ):
            raise ValueError("forecast_initialized_at must be timezone-aware UTC")
        if self.as_of_eligible and self.publication_evidence not in {
            "VERIFIED_SOURCE_METADATA",
            "VERIFIED_ARCHIVE_METADATA",
        }:
            raise ValueError(
                "as_of_eligible=True requires verified publication evidence"
            )
        if self.data_origin == "REANALYSIS" and self.as_of_eligible:
            raise ValueError("REANALYSIS data can never be marked as_of_eligible=True")
        if self.acquisition_status == "EMPTY_VALID" and self.accepted_count != 0:
            raise ValueError("EMPTY_VALID manifest must have accepted_count == 0")
        if self.acquisition_status == "FAILED" and self.accepted_count > 0:
            raise ValueError(
                "FAILED manifest cannot report accepted records; use PARTIAL"
            )
        # Ensure no raw MAP_KEY leaked into source_url_redacted
        if _FIRMS_KEY_PATH_RE.search(self.source_url_redacted):
            raise ValueError("Unredacted FIRMS MAP_KEY detected in source_url_redacted")
        return self

    def save(self, path: Path) -> Path:
        return write_atomic_json(path, self.model_dump(mode="json"))


class CheckpointLedger:
    """Resumable JSON checkpoint ledger for interrupted multi-year acquisitions."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.completed: dict[str, dict[str, Any]] = {}
        self.failed: dict[str, str] = {}
        if path.is_file():
            raw = json.loads(path.read_text(encoding="utf-8"))
            self.completed = dict(raw.get("completed", {}))
            self.failed = dict(raw.get("failed", {}))

    def is_done(self, chunk_key: str) -> bool:
        return chunk_key in self.completed

    def mark_done(self, chunk_key: str, meta: dict[str, Any]) -> None:
        self.completed[chunk_key] = {
            **meta,
            "completed_at": datetime.now(UTC).isoformat(),
        }
        self.failed.pop(chunk_key, None)
        self.persist()

    def mark_failed(self, chunk_key: str, reason: str) -> None:
        self.failed[chunk_key] = reason
        self.persist()

    def persist(self) -> None:
        write_atomic_json(
            self.path,
            {
                "updated_at": datetime.now(UTC).isoformat(),
                "completed_count": len(self.completed),
                "failed_count": len(self.failed),
                "completed": self.completed,
                "failed": self.failed,
            },
        )
