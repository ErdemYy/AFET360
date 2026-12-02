"""Build the local, gitignored AFET360 Cloud Pilot Source Bundle ZIP for Google Colab.

Packages ONLY the minimal Python modules, CLI, verified real pilot plan, Muğla AOI v1
reference GeoJSON (hash-verified), minimal requirements, setup instructions, manifest,
and SHA-256 checksums. Strictly excludes `.env`, tokens, CDS keys, GitHub PAT, raw
archives, `.venv`, DB dumps, and binary artifacts.
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import zipfile

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.wildfire.cloud_security import SECRET_PATTERNS  # noqa: E402
from afet360_api.wildfire.grid import MUGLA_REFERENCE_SHA256  # noqa: E402

REQUIREMENTS_COLAB_PILOT = """# Minimal Google Colab (Python 3.12/3.13) runtime requirements for AFET360 Controlled Real VIIRS Pilot
httpx>=0.27.0,<1.0.0
pydantic>=2.10.0,<3.0.0
pyproj>=3.7.0,<4.0.0
shapely>=2.0.6,<3.0.0
h5py>=3.12.0,<4.0.0
numpy>=1.26.0,<3.0.0
psutil>=5.9.0,<7.0.0
"""

COLAB_SETUP_TXT = """AFET360 Controlled Real Google Colab VIIRS Pilot — Drive-First One-Click Bundle
===============================================================================
1. Drag-and-drop BOTH files ONCE into Google Drive:
   MyDrive/AFET360_Cloud_Outputs/source_bundle/
   - AFET360_Cloud_Pilot_Source_Bundle.zip
   - AFET360_Cloud_Pilot_Source_Bundle.zip.sha256 (mandatory — fail-closed if missing)
2. Open Google Colab (https://colab.research.google.com) and upload:
   notebooks/AFET360_Wildfire_Cloud_Acquisition_Colab.ipynb
3. In Colab left sidebar -> Secrets (key icon), add:
   Name: EARTHDATA_TOKEN   (enable Notebook access)
4. Click Runtime -> Run all (Ctrl+F9). Cell 2 runs full setup, SHA-256 verification,
   dependency install, dry-run, synthetic smoke test, and 8/8 readiness automatically
   with 0 B real NASA transfer.
5. When ready for the 5-pair (<= 1 GiB) real pilot, set ENABLE_REAL_CLOUD_PILOT = True
   in Cell 3 and run Cell 4. Output ZIP is saved automatically to Google Drive.
"""

REQUIRED_PYTHON_FILES: tuple[str, ...] = (
    "apps/api/afet360_api/__init__.py",
    "apps/api/afet360_api/science/__init__.py",
    "apps/api/afet360_api/science/common.py",
    "apps/api/afet360_api/wildfire/__init__.py",
    "apps/api/afet360_api/wildfire/catalog.py",
    "apps/api/afet360_api/wildfire/cloud_contracts.py",
    "apps/api/afet360_api/wildfire/cloud_production.py",
    "apps/api/afet360_api/wildfire/cloud_real_pilot.py",
    "apps/api/afet360_api/wildfire/cloud_runner.py",
    "apps/api/afet360_api/wildfire/cloud_security.py",
    "apps/api/afet360_api/wildfire/coverage_feasibility.py",
    "apps/api/afet360_api/wildfire/coverage_streaming.py",
    "apps/api/afet360_api/wildfire/earthdata_coverage.py",
    "apps/api/afet360_api/wildfire/grid.py",
    "apps/api/afet360_api/wildfire/manifests.py",
    "apps/api/afet360_api/wildfire/package_runner.py",
    "scripts/wildfire_cloud_acquire.py",
    "scripts/pilot_plans/pkg-04-pilot-s001.json",
    "scripts/pilot_plans/pkg-04-validation-5gib.json",
    "scripts/pilot_plans/pkg-04_inventory.json",
)


def _git_head_sha(repo_root: Path) -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(repo_root),
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout.strip()
    except Exception:
        return "unknown"


def build_source_bundle(
    *,
    repo_root: Path,
    aoi_source_path: Path,
    output_dir: Path,
) -> tuple[Path, Path, str]:
    """Create AFET360_Cloud_Pilot_Source_Bundle.zip and .sha256 with strict secret scanning."""
    if not aoi_source_path.is_file():
        raise FileNotFoundError(
            f"Muğla AOI v1 reference GeoJSON not found: {aoi_source_path}"
        )
    aoi_bytes = aoi_source_path.read_bytes()
    aoi_sha = sha256(aoi_bytes).hexdigest()
    if aoi_sha != MUGLA_REFERENCE_SHA256:
        raise ValueError(
            f"Muğla AOI v1 SHA-256 mismatch: expected {MUGLA_REFERENCE_SHA256}, got {aoi_sha}"
        )

    members: dict[str, bytes] = {}
    for rel in REQUIRED_PYTHON_FILES:
        fpath = repo_root / rel
        if not fpath.is_file():
            raise FileNotFoundError(f"Required source bundle file missing: {fpath}")
        data = fpath.read_bytes()
        text = data.decode("utf-8")
        for pat in SECRET_PATTERNS:
            if pat.search(text):
                raise ValueError(
                    f"Secret pattern detected in {rel}; aborting bundle build!"
                )
        members[rel] = data

    # Include all materialized VIIRS package inventories (pkg-04..pkg-31) if present locally
    mat_inv_dir = repo_root / ".local" / "cloud_prep" / "materialized_inventories"
    if mat_inv_dir.is_dir():
        for inv_file in sorted(mat_inv_dir.glob("pkg-*_inventory.json")):
            rel_inv = f"scripts/pilot_plans/{inv_file.name}"
            if rel_inv not in members:
                members[rel_inv] = inv_file.read_bytes()
        rec_rep = mat_inv_dir / "inventory_reconciliation_report.json"
        if rec_rep.is_file():
            members["scripts/pilot_plans/inventory_reconciliation_report.json"] = (
                rec_rep.read_bytes()
            )

    members[".local/phase-2-def/mugla-reference.geojson"] = aoi_bytes
    members["requirements_colab_pilot.txt"] = REQUIREMENTS_COLAB_PILOT.encode("utf-8")
    members["COLAB_SETUP.txt"] = COLAB_SETUP_TXT.encode("utf-8")

    file_checksums = {
        rel: sha256(data).hexdigest() for rel, data in sorted(members.items())
    }
    manifest = {
        "schema_version": "afet360.wildfire.cloud_pilot_source_bundle.v1",
        "built_at_utc": datetime.now(UTC).isoformat(),
        "source_git_head": _git_head_sha(repo_root),
        "aoi_reference_sha256": aoi_sha,
        "pilot_plan": "scripts/pilot_plans/pkg-04-pilot-s001.json",
        "file_count": len(members),
        "excluded_classes": [
            ".env",
            "EARTHDATA_TOKEN",
            "CDSAPI_KEY",
            "FIRMS_MAP_KEY",
            "GITHUB_TOKEN",
            "raw_hdf5_netcdf",
            ".venv",
            "db_dumps",
            "model_weights",
        ],
        "files": file_checksums,
    }
    members["source_manifest.json"] = (
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    file_checksums["source_manifest.json"] = sha256(
        members["source_manifest.json"]
    ).hexdigest()

    checksums_txt = (
        "\n".join(f"{digest}  {rel}" for rel, digest in sorted(file_checksums.items()))
        + "\n"
    )
    members["checksums.sha256"] = checksums_txt.encode("utf-8")

    output_dir.mkdir(parents=True, exist_ok=True)
    zip_path = output_dir / "AFET360_Cloud_Pilot_Source_Bundle.zip"
    sha_path = output_dir / "AFET360_Cloud_Pilot_Source_Bundle.zip.sha256"

    tmp_zip = zip_path.with_suffix(".zip.tmp")
    with zipfile.ZipFile(tmp_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel, data in sorted(members.items()):
            zf.writestr(rel, data)
    tmp_zip.replace(zip_path)

    zip_digest = sha256(zip_path.read_bytes()).hexdigest()
    sha_path.write_text(f"{zip_digest}  {zip_path.name}\n", encoding="utf-8")
    return zip_path, sha_path, zip_digest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build AFET360 Cloud Pilot Source Bundle ZIP and SHA-256"
    )
    parser.add_argument(
        "--aoi-path",
        type=Path,
        default=REPO_ROOT.parent
        / "AFET360"
        / ".local"
        / "phase-2-def"
        / "mugla-reference.geojson",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=REPO_ROOT / ".local" / "cloud_pilot_release",
    )
    args = parser.parse_args(argv)
    zip_path, sha_path, digest = build_source_bundle(
        repo_root=REPO_ROOT,
        aoi_source_path=args.aoi_path,
        output_dir=args.output_dir,
    )
    print(
        json.dumps(
            {
                "status": "BUILT",
                "zip_path": str(zip_path),
                "sha256_path": str(sha_path),
                "sha256": digest,
                "size_bytes": zip_path.stat().st_size,
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
