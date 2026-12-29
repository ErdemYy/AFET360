"""CLI for WF-ARCHIVE-R + WF-DATASET-R offline verification and Kaggle source bundle creation.

All operations enforce:
- 0 B raw VIIRS re-download.
- Read-only inspection of existing archive artifacts.
- Zero secret emission.
- Compatible, pinned Kaggle runtime dependencies with zero heavy GIS C-extension imports.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.wildfire_archive.bundle_security import (  # noqa: E402
    safe_extract_source_bundle_zip,
)
from afet360_api.wildfire_archive.dataset_pipeline import (  # noqa: E402
    PRODUCT_CONTRACTS,
    build_cross_hazard_variable_inventory,
)
from afet360_api.wildfire_archive.drive_readonly import (  # noqa: E402
    ML_DATASET_OUTPUT_SUBPATH,
    redact_secret_text,
)

BUNDLE_REQUIRED_FILES: tuple[str, ...] = (
    "apps/api/afet360_api/__init__.py",
    "apps/api/afet360_api/science/__init__.py",
    "apps/api/afet360_api/science/common.py",
    "apps/api/afet360_api/science/forecasts.py",
    "apps/api/afet360_api/science/observations.py",
    "apps/api/afet360_api/science/research.py",
    "apps/api/afet360_api/wildfire_archive/__init__.py",
    "apps/api/afet360_api/wildfire_archive/bundle_security.py",
    "apps/api/afet360_api/wildfire_archive/checkpoint_store.py",
    "apps/api/afet360_api/wildfire_archive/contracts.py",
    "apps/api/afet360_api/wildfire_archive/dataset_pipeline.py",
    "apps/api/afet360_api/wildfire_archive/drive_readonly.py",
    "apps/api/afet360_api/wildfire_archive/feature_store.py",
    "apps/api/afet360_api/wildfire_archive/integrity_audit.py",
    "apps/api/afet360_api/wildfire_archive/reconciliation.py",
    "apps/api/afet360_api/wildfire_archive/schema_adapters.py",
    "scripts/wildfire_archive_dataset.py",
)

# Pinned, audited CPU-only requirements for Kaggle WF-ARCHIVE-R + WF-DATASET-R3
KAGGLE_REQUIREMENTS = """# Pinned minimal Kaggle CPU-only requirements for AFET360 WF-ARCHIVE-R + WF-DATASET-R3
httpx==0.28.1
pydantic==2.12.5
pyarrow==27.0.0
"""


def build_kaggle_dataset_source_bundle(output_dir: Path) -> tuple[Path, Path, str]:
    """Package all WF-ARCHIVE-R + WF-DATASET-R executable modules into a verified ZIP bundle."""
    output_dir.mkdir(parents=True, exist_ok=True)
    members: dict[str, bytes] = {}
    for rel in BUNDLE_REQUIRED_FILES:
        fpath = REPO_ROOT / rel
        if not fpath.is_file():
            raise FileNotFoundError(f"Required bundle file missing: {fpath}")
        raw = fpath.read_bytes()
        text = raw.decode("utf-8")
        if redact_secret_text(text) != text:
            raise ValueError(
                f"Secret-like pattern detected in {rel}; aborting bundle build."
            )
        members[rel] = raw

    members["requirements_kaggle_dataset.txt"] = KAGGLE_REQUIREMENTS.encode("utf-8")
    file_hashes = {k: sha256(v).hexdigest() for k, v in sorted(members.items())}
    manifest = {
        "schema_version": "afet360.wildfire.archive_dataset_bundle.v2",
        "built_at_utc": datetime.now(UTC).isoformat(),
        "output_drive_subpath": "/".join(ML_DATASET_OUTPUT_SUBPATH),
        "raw_viirs_download_allowed": False,
        "file_count": len(members),
        "files": file_hashes,
    }
    members["bundle_manifest.json"] = (
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")

    zip_path = output_dir / "AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip"
    sha_path = output_dir / "AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip.sha256"
    tmp_zip = zip_path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, data in sorted(members.items()):
            zf.writestr(rel, data)
    tmp_zip.replace(zip_path)
    digest = sha256(zip_path.read_bytes()).hexdigest()
    sha_path.write_text(f"{digest}  {zip_path.name}\n", encoding="utf-8")
    return zip_path, sha_path, digest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="AFET360 WF-ARCHIVE-R + WF-DATASET-R CLI"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser(
        "inventory", help="Print cross-hazard scientific variable inventory JSON"
    )
    sub.add_parser("products", help="Print separated wildfire product contracts JSON")
    b_cmd = sub.add_parser(
        "build-bundle", help="Build Kaggle WF-ARCHIVE-R + WF-DATASET-R source bundle"
    )
    b_cmd.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "wildfire_dataset_release",
    )
    v_cmd = sub.add_parser(
        "verify-bundle", help="Safely extract and verify a source bundle ZIP"
    )
    v_cmd.add_argument("--zip-path", type=Path, required=True)
    v_cmd.add_argument("--sha256", type=str, required=True)
    v_cmd.add_argument("--dest-dir", type=Path, required=True)

    args = parser.parse_args(argv)
    if args.cmd == "inventory":
        items = [
            v.model_dump(mode="json") for v in build_cross_hazard_variable_inventory()
        ]
        print(
            json.dumps(
                {"variable_count": len(items), "variables": items},
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0
    if args.cmd == "products":
        prods = {
            k.value: v.model_dump(mode="json") for k, v in PRODUCT_CONTRACTS.items()
        }
        print(
            json.dumps(
                {"product_count": len(prods), "products": prods},
                indent=2,
                ensure_ascii=False,
            )
        )
        return 0
    if args.cmd == "build-bundle":
        zpath, spath, digest = build_kaggle_dataset_source_bundle(args.output_dir)
        print(
            json.dumps(
                {
                    "bundle_zip": str(zpath),
                    "bundle_sha256_file": str(spath),
                    "sha256": digest,
                    "raw_viirs_bytes_downloaded": 0,
                },
                indent=2,
            )
        )
        return 0
    if args.cmd == "verify-bundle":
        res = safe_extract_source_bundle_zip(
            zip_path=args.zip_path,
            expected_sha256=args.sha256,
            dest_dir=args.dest_dir,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
