"""AFET360 Phase 4A multi-year wildfire scientific data acquisition and readiness package."""

from .catalog import (
    CANDIDATE_END_DATE,
    CANDIDATE_START_DATE,
    FWI_REQUIRED_VARIABLES,
    METEOROLOGY_VARIABLES,
    PHASE_4A_BUDGET,
    WILDFIRE_DATA_SOURCES,
    WORLDCOVER_CLASSES,
    ResourceBudget,
    SourceCatalogEntry,
)
from .manifests import (
    AcquisitionManifest,
    AcquisitionStatus,
    PublicationEvidence,
    canonical_sha256,
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    redact_url_and_params,
    write_atomic_bytes,
    write_atomic_json,
)

__all__ = [
    "AcquisitionManifest",
    "AcquisitionStatus",
    "CANDIDATE_END_DATE",
    "CANDIDATE_START_DATE",
    "FWI_REQUIRED_VARIABLES",
    "METEOROLOGY_VARIABLES",
    "PHASE_4A_BUDGET",
    "PublicationEvidence",
    "ResourceBudget",
    "SourceCatalogEntry",
    "WILDFIRE_DATA_SOURCES",
    "WORLDCOVER_CLASSES",
    "canonical_sha256",
    "deterministic_provenance_id",
    "deterministic_revision_id",
    "file_sha256",
    "redact_url_and_params",
    "write_atomic_bytes",
    "write_atomic_json",
]
