"""Canonical PR #9 production archive schema adapters for WF-ARCHIVE-R.

Ensures 1-to-1 compatibility with:
- `production_ledger.json` (`afet360.wildfire.production_ledger.v1`)
- `commit_journal.jsonl` (`event == "PAIR_COMMITTED"`, plus legacy fallbacks)
- `*_inventory.json` (`afet360.wildfire.production_package_inventory.v1`)
- `progress_summary.json` (`afet360.wildfire.production_progress_summary.v1`)
- `processed/<pkg_id>/*.coverage.json` (`afet360.wildfire.viirs_pair_coverage.v1`)

Never guesses canonical `pair_key` solely from filenames without verifying against
manifest/ledger/payload identity, and never silently overwrites duplicate remote files.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Any, Final

from .contracts import MUGLA_AOI_REFERENCE_SHA256

EXPECTED_LEDGER_SCHEMA: Final = "afet360.wildfire.production_ledger.v1"
EXPECTED_INVENTORY_SCHEMA: Final = "afet360.wildfire.production_package_inventory.v1"
EXPECTED_PROGRESS_SCHEMA: Final = "afet360.wildfire.production_progress_summary.v1"

# PR #9 cloud_production.py writes "PAIR_COMMITTED"; keep legacy aliases for read safety.
COMMITTED_JOURNAL_EVENTS: Final[frozenset[str]] = frozenset(
    {"PAIR_COMMITTED", "COMMITTED", "COMPLETED", "REUSED_PILOT"}
)


@dataclass(frozen=True)
class ParsedCommitJournal:
    committed_pair_keys: frozenset[str]
    committed_by_pair: dict[str, list[dict[str, Any]]]
    duplicate_journal_keys: tuple[str, ...]
    malformed_lines: tuple[int, ...]
    total_lines: int


@dataclass(frozen=True)
class ParsedPackageInventories:
    manifest_pair_keys: tuple[str, ...]
    duplicate_manifest_pair_keys: tuple[str, ...]
    package_index_by_pair: dict[str, str]
    pair_specs_by_key: dict[str, dict[str, Any]]
    package_ids: tuple[str, ...]
    schema_errors: tuple[str, ...]


@dataclass(frozen=True)
class ParsedProductionLedger:
    schema_valid: bool
    pair_records: dict[str, dict[str, Any]]
    completed_pair_keys: tuple[str, ...]
    pilot_reused_pair_keys: tuple[str, ...]
    duplicate_ledger_pair_keys: tuple[str, ...]
    schema_errors: tuple[str, ...]


@dataclass(frozen=True)
class RemoteProcessedIndex:
    """Lossless index of Drive `processed/<pkg_id>/*.coverage.json` files."""

    files_by_filename_key: dict[str, list[dict[str, Any]]]
    all_filename_keys_raw: tuple[str, ...]
    duplicate_filename_keys: tuple[str, ...]
    total_files_discovered: int


def parse_commit_journal(journal_text: str) -> ParsedCommitJournal:
    """Parse PR #9 `commit_journal.jsonl` (recognizing `PAIR_COMMITTED` events)."""
    committed_by_pair: dict[str, list[dict[str, Any]]] = {}
    malformed: list[int] = []
    total_lines = 0

    for lineno, raw_line in enumerate(journal_text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        total_lines += 1
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            malformed.append(lineno)
            continue
        if not isinstance(rec, dict):
            malformed.append(lineno)
            continue
        event = str(rec.get("event", "")).strip()
        pair_key = str(rec.get("pair_key", "")).strip()
        if pair_key and event in COMMITTED_JOURNAL_EVENTS:
            committed_by_pair.setdefault(pair_key, []).append(rec)

    dupes = tuple(sorted(k for k, recs in committed_by_pair.items() if len(recs) > 1))
    return ParsedCommitJournal(
        committed_pair_keys=frozenset(committed_by_pair.keys()),
        committed_by_pair=committed_by_pair,
        duplicate_journal_keys=dupes,
        malformed_lines=tuple(malformed),
        total_lines=total_lines,
    )


def parse_package_inventories(
    inventory_payloads: list[tuple[str, dict[str, Any]]],
) -> ParsedPackageInventories:
    """Parse and validate PR #9 `*_inventory.json` files, preserving duplicates."""
    manifest_keys: list[str] = []
    package_index_by_pair: dict[str, str] = {}
    pair_specs_by_key: dict[str, dict[str, Any]] = {}
    package_ids: list[str] = []
    errors: list[str] = []

    for filename, inv_obj in sorted(inventory_payloads, key=lambda x: x[0]):
        schema_ver = inv_obj.get("schema_version")
        if schema_ver != EXPECTED_INVENTORY_SCHEMA:
            errors.append(f"{filename}:unexpected_schema_version:{schema_ver}")
        aoi_sha = inv_obj.get("aoi_reference_sha256")
        if aoi_sha and aoi_sha != MUGLA_AOI_REFERENCE_SHA256:
            errors.append(f"{filename}:aoi_reference_sha256_mismatch")
        grid_crs = inv_obj.get("grid_crs")
        if grid_crs and grid_crs != "EPSG:32635":
            errors.append(f"{filename}:unexpected_grid_crs:{grid_crs}")

        pid = str(inv_obj.get("package_id") or filename.replace("_inventory.json", "")).strip()
        package_ids.append(pid)

        pairs = inv_obj.get("pairs", [])
        if not isinstance(pairs, list):
            errors.append(f"{filename}:invalid_pairs_list")
            continue
        for p in pairs:
            if not isinstance(p, dict) or not p.get("pair_key"):
                errors.append(f"{filename}:pair_missing_pair_key")
                continue
            pk = str(p["pair_key"]).strip()
            manifest_keys.append(pk)
            if pk not in package_index_by_pair:
                package_index_by_pair[pk] = pid
                pair_specs_by_key[pk] = {"package_id": pid, **p}

    counts = Counter(manifest_keys)
    dupes = tuple(sorted(k for k, c in counts.items() if c > 1))
    return ParsedPackageInventories(
        manifest_pair_keys=tuple(manifest_keys),
        duplicate_manifest_pair_keys=dupes,
        package_index_by_pair=package_index_by_pair,
        pair_specs_by_key=pair_specs_by_key,
        package_ids=tuple(sorted(set(package_ids))),
        schema_errors=tuple(errors),
    )


def parse_production_ledger(ledger: dict[str, Any]) -> ParsedProductionLedger:
    """Parse PR #9 `production_ledger.json` without silently dropping cross-package duplicates."""
    errors: list[str] = []
    schema_ver = ledger.get("schema_version")
    if schema_ver != EXPECTED_LEDGER_SCHEMA:
        errors.append(f"unexpected_ledger_schema:{schema_ver}")

    packages = ledger.get("packages")
    if not isinstance(packages, dict):
        errors.append("missing_packages_dict")
        return ParsedProductionLedger(
            schema_valid=False,
            pair_records={},
            completed_pair_keys=(),
            pilot_reused_pair_keys=(),
            duplicate_ledger_pair_keys=(),
            schema_errors=tuple(errors),
        )

    pair_records: dict[str, dict[str, Any]] = {}
    seen_keys: list[str] = []
    completed: list[str] = []
    pilot_reused: list[str] = []

    for pid, prec in sorted(packages.items()):
        if not isinstance(prec, dict):
            errors.append(f"invalid_package_record:{pid}")
            continue
        prs = prec.get("pair_records", {})
        if not isinstance(prs, dict):
            errors.append(f"invalid_pair_records:{pid}")
            continue
        for pk, pr in sorted(prs.items()):
            if not isinstance(pr, dict):
                errors.append(f"invalid_pair_entry:{pid}:{pk}")
                continue
            canonical_pk = str(pr.get("pair_key") or pk).strip()
            seen_keys.append(canonical_pk)
            if canonical_pk not in pair_records:
                pair_records[canonical_pk] = {"package_id": str(pid), **pr}
            if pr.get("status") == "COMPLETED":
                completed.append(canonical_pk)
                if pr.get("reused_from_pilot"):
                    pilot_reused.append(canonical_pk)

    dupes = tuple(sorted(k for k, c in Counter(seen_keys).items() if c > 1))
    return ParsedProductionLedger(
        schema_valid=(len(errors) == 0),
        pair_records=pair_records,
        completed_pair_keys=tuple(sorted(set(completed))),
        pilot_reused_pair_keys=tuple(sorted(set(pilot_reused))),
        duplicate_ledger_pair_keys=dupes,
        schema_errors=tuple(errors),
    )


def validate_progress_summary(progress_summary: dict[str, Any]) -> tuple[bool, tuple[str, ...]]:
    """Validate PR #9 `progress_summary.json` structure."""
    errors: list[str] = []
    if progress_summary.get("schema_version") != EXPECTED_PROGRESS_SCHEMA:
        errors.append(
            f"unexpected_progress_schema:{progress_summary.get('schema_version')}"
        )
    if "completed_granule_count_total_viirs" not in progress_summary:
        errors.append("missing_completed_granule_count_total_viirs")
    return (len(errors) == 0), tuple(errors)


def index_remote_processed_files(
    remote_files_by_package: dict[str, list[dict[str, Any]]],
) -> RemoteProcessedIndex:
    """Index remote Drive `processed/<pkg_id>/*.coverage.json` WITHOUT silently overwriting duplicates."""
    files_by_key: dict[str, list[dict[str, Any]]] = {}
    all_keys_raw: list[str] = []
    total_files = 0

    for pid in sorted(remote_files_by_package.keys()):
        for fmeta in remote_files_by_package[pid]:
            name = str(fmeta.get("name", ""))
            if not name.endswith(".coverage.json"):
                continue
            total_files += 1
            derived_key = name.removesuffix(".coverage.json")
            all_keys_raw.append(derived_key)
            entry = {"package_id": pid, **fmeta}
            files_by_key.setdefault(derived_key, []).append(entry)

    dupes = tuple(sorted(k for k, recs in files_by_key.items() if len(recs) > 1))
    return RemoteProcessedIndex(
        files_by_filename_key=files_by_key,
        all_filename_keys_raw=tuple(all_keys_raw),
        duplicate_filename_keys=dupes,
        total_files_discovered=total_files,
    )


def compute_manifest_fingerprint(
    *,
    manifest_pair_keys: tuple[str, ...] | list[str],
    package_index_by_pair: dict[str, str],
    ledger_pair_records: dict[str, dict[str, Any]],
) -> str:
    """Compute deterministic SHA-256 fingerprint of the canonical manifest + expected hashes."""
    canonical_rows: list[str] = []
    for pk in sorted(set(manifest_pair_keys)):
        pid = package_index_by_pair.get(pk, "")
        lrec = ledger_pair_records.get(pk, {})
        exp_sha = str(lrec.get("output_sha256") or "")
        exp_rel = str(lrec.get("output_relative_path") or f"processed/{pid}/{pk}.coverage.json")
        canonical_rows.append(f"{pk}|{pid}|{exp_sha}|{exp_rel}")
    return sha256("\n".join(canonical_rows).encode("utf-8")).hexdigest()


def build_audit_entries_from_archive(
    *,
    inventories: ParsedPackageInventories,
    ledger: ParsedProductionLedger,
    remote_index: RemoteProcessedIndex,
) -> list[dict[str, Any]]:
    """Build canonical audit entry list preserving remote file conflicts and byte sizes."""
    entries: list[dict[str, Any]] = []
    for pk in inventories.manifest_pair_keys:
        pid = inventories.package_index_by_pair[pk]
        lrec = ledger.pair_records.get(pk, {})
        candidates = remote_index.files_by_filename_key.get(pk, [])

        # Prefer file inside the expected package directory if present, while recording full conflict count
        matching_pkg = [c for c in candidates if c.get("package_id") == pid]
        chosen = matching_pkg[0] if matching_pkg else (candidates[0] if candidates else {})

        expected_size: int | None = None
        for size_key in ("output_byte_size", "file_size_bytes", "byte_size"):
            if lrec.get(size_key) is not None:
                expected_size = int(lrec[size_key])
                break
        if expected_size is None and chosen.get("size") is not None:
            expected_size = int(chosen["size"])

        entries.append(
            {
                "pair_key": pk,
                "package_id": pid,
                "relative_path": str(
                    lrec.get("output_relative_path")
                    or f"processed/{pid}/{pk}.coverage.json"
                ),
                "manifest_sha256": lrec.get("output_sha256"),
                "drive_metadata_sha256": chosen.get("sha256Checksum"),
                "expected_byte_size": expected_size,
                "file_id": chosen.get("id"),
                "duplicate_remote_file_count": len(candidates),
                "remote_file_ids": [str(c.get("id", "")) for c in candidates],
            }
        )
    return entries
