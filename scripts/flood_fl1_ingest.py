"""Idempotent CLI to ingest FL-1 real geospatial datasets into PostgreSQL/PostGIS and emit manifests."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import create_engine

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

from afet360_api.flood.acquisition import sha256_file  # noqa: E402
from afet360_api.flood.ingestion import DSM_HAND_TWI_DISCLAIMER, ingest_fl1_to_postgis  # noqa: E402

FL1_ROOT = REPO_ROOT / ".local" / "research" / "flood" / "fl1"
MANIFEST_DIR = FL1_ROOT / "manifests"


def _normalize_sync_url(url: str) -> str:
    if url.startswith("postgresql+psycopg://"):
        return url
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+psycopg://", 1)
    return url


def write_fl1_manifests(fl1_root: Path, summary_dict: dict[str, object]) -> None:
    """Write data_sources_manifest, data_license_manifest, data_lineage, and data_quality_report."""
    manifest_dir = fl1_root / "manifests"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    raw = fl1_root / "raw"
    now = datetime.now(timezone.utc).isoformat()

    def _safe_sha(name: str) -> str | None:
        p = raw / name
        return sha256_file(p) if p.is_file() else None

    sources_manifest = {
        "phase": "FL-1",
        "generated_at": now,
        "sources": [
            {
                "source_id": "geoboundaries-tur-adm1",
                "source_name": "geoBoundaries gbOpen TUR ADM1",
                "dataset_version": "gbOpen-current",
                "file": "raw/geoBoundaries-TUR-ADM1.geojson",
                "sha256": _safe_sha("geoBoundaries-TUR-ADM1.geojson"),
                "authority_status": "NON_AUTHORITATIVE_OPEN",
                "crs": "EPSG:4326",
            },
            {
                "source_id": "sygm-25-basins-metadata",
                "source_name": "SYGM 25-Basin National Classification",
                "dataset_version": "25-Basin-National-Classification",
                "file": None,
                "geometry_status": "NOT_AVAILABLE",
                "authority_status": "OFFICIAL_METADATA_ONLY",
            },
            {
                "source_id": "hydrosheds-hydrobasins-l6",
                "source_name": "WWF HydroSHEDS HydroBASINS v1c (Europe/Middle East Level 6)",
                "dataset_version": "v1c",
                "file": "raw/hybas_eu_lev06_v1c.zip",
                "sha256": _safe_sha("hybas_eu_lev06_v1c.zip"),
                "authority_status": "ALTERNATIVE_GEOMETRY_AVAILABLE",
                "crs": "EPSG:4326",
            },
            {
                "source_id": "hydrosheds-hydrobasins-l8",
                "source_name": "WWF HydroSHEDS HydroBASINS v1c (Europe/Middle East Level 8)",
                "dataset_version": "v1c",
                "file": "raw/hybas_eu_lev08_v1c.zip",
                "sha256": _safe_sha("hybas_eu_lev08_v1c.zip"),
                "authority_status": "ALTERNATIVE_GEOMETRY_AVAILABLE",
                "crs": "EPSG:4326",
            },
            {
                "source_id": "hydrosheds-hydrorivers-v10",
                "source_name": "WWF HydroSHEDS HydroRIVERS v10 (Europe/Middle East)",
                "dataset_version": "v10",
                "file": "raw/HydroRIVERS_v10_eu_shp.zip",
                "sha256": _safe_sha("HydroRIVERS_v10_eu_shp.zip"),
                "authority_status": "ALTERNATIVE_GEOMETRY_AVAILABLE",
                "crs": "EPSG:4326",
            },
            {
                "source_id": "copernicus-dem-glo30",
                "source_name": "Copernicus DEM GLO-30 (AWS Open Data Public COG)",
                "dataset_version": "2023_1",
                "surface_type": "DSM",
                "vertical_datum": "EGM2008",
                "tile_count": 6,
                "scientific_disclaimer": DSM_HAND_TWI_DISCLAIMER,
            },
        ],
    }

    license_manifest = {
        "phase": "FL-1",
        "generated_at": now,
        "redistribution_policy": "RAW_SOURCES_EXCLUDED_FROM_PUBLIC_REPO_AND_ASSETS",
        "licenses": [
            {
                "source_id": "geoboundaries-tur-adm1",
                "license": "Creative Commons Attribution-ShareAlike 2.0 (CC BY-SA 2.0)",
                "commercial_use": "ALLOWED_WITH_ATTRIBUTION_AND_SHAREALIKE",
                "public_redistribution_verified": True,
                "attribution_required": True,
            },
            {
                "source_id": "sygm-25-basins-metadata",
                "license": "Public Administrative Classification Metadata (SYGM Türkiye)",
                "geometry_redistribution": "NOT_APPLICABLE_GEOMETRY_NOT_AVAILABLE",
            },
            {
                "source_id": "hydrosheds-hydrobasins-l6",
                "license": "HydroSHEDS Academic/Research Licence (WWF)",
                "commercial_use": "RESTRICTED_ACADEMIC_RESEARCH_ONLY_UNLESS_SEPARATE_LICENSE",
                "public_redistribution_verified": False,
                "attribution_required": True,
                "citation": "Lehner, B., Grill G. (2013): Global river hydrography and network routing. Hydrological Processes, 27(15), 2171-2186.",
            },
            {
                "source_id": "hydrosheds-hydrobasins-l8",
                "license": "HydroSHEDS Academic/Research Licence (WWF)",
                "commercial_use": "RESTRICTED_ACADEMIC_RESEARCH_ONLY_UNLESS_SEPARATE_LICENSE",
                "public_redistribution_verified": False,
                "attribution_required": True,
            },
            {
                "source_id": "hydrosheds-hydrorivers-v10",
                "license": "HydroSHEDS Academic/Research Licence (WWF)",
                "commercial_use": "RESTRICTED_ACADEMIC_RESEARCH_ONLY_UNLESS_SEPARATE_LICENSE",
                "public_redistribution_verified": False,
                "attribution_required": True,
            },
            {
                "source_id": "copernicus-dem-glo30",
                "license": "Copernicus DEM Licence (ESA / European Union)",
                "commercial_use": "ALLOWED_UNDER_COPERNICUS_TERMS_WITH_ATTRIBUTION",
                "public_redistribution_verified": True,
                "attribution_required": True,
            },
        ],
    }

    lineage = {
        "phase": "FL-1",
        "generated_at": now,
        "pipeline_steps": [
            {
                "step": "1_provinces_verification",
                "inputs": [
                    "raw/geoBoundaries-TUR-ADM1.geojson",
                    "provinces_ref.TURKEY_PROVINCES_81",
                ],
                "outputs": ["flood.flood_provinces", "flood.flood_national_boundary"],
                "notes": "81 plate codes verified independently for TR diacritics and EN romanization; national boundary dissolved via ADM1 union (NON_AUTHORITATIVE_OPEN).",
            },
            {
                "step": "2_official_basin_registry",
                "inputs": ["contracts.OFFICIAL_TURKEY_BASINS"],
                "outputs": ["flood.flood_basin_registry"],
                "notes": "25 official SYGM basins stored as metadata only (geometry_status=NOT_AVAILABLE).",
            },
            {
                "step": "3_hydrobasins_hydrorivers_postgis",
                "inputs": [
                    "raw/hybas_eu_lev06_v1c.zip",
                    "raw/hybas_eu_lev08_v1c.zip",
                    "raw/HydroRIVERS_v10_eu_shp.zip",
                ],
                "outputs": [
                    "flood.flood_basins",
                    "flood.flood_river_reaches",
                    "flood.flood_coverage_metrics",
                ],
                "notes": "Invalid polygons repaired via shapely.make_valid and logged; PostGIS ST_Intersects/ST_Within/ST_Intersection separate Turkey-interior from regional bbox context.",
            },
            {
                "step": "4_equal_area_crosswalk",
                "inputs": ["flood.flood_provinces", "flood.flood_basins (level=6)"],
                "outputs": ["flood.flood_geographic_crosswalk"],
                "notes": "EPSG:3035 equal-area many-to-many intersection; sliver_threshold_km2=0.25 flagged (not silently deleted).",
            },
            {
                "step": "5_pilot_terrain_derivation",
                "inputs": ["6 Copernicus DEM GLO-30 DSM tiles"],
                "outputs": [
                    "28 derived 30 m UTM GeoTIFFs",
                    "flood.flood_terrain_assets",
                ],
                "notes": DSM_HAND_TWI_DISCLAIMER,
            },
        ],
    }

    quality_report = {
        "phase": "FL-1",
        "generated_at": now,
        "ingestion_summary": summary_dict,
        "scientific_boundaries": {
            "glo30_is_dsm": True,
            "hand_twi_are_flood_probabilities": False,
            "hydrobasins_replaces_official_25_basins": False,
            "realtime_flood_forecast_active": False,
            "official_warning_service": False,
        },
    }

    for fname, payload in (
        ("data_sources_manifest.json", sources_manifest),
        ("data_license_manifest.json", license_manifest),
        ("data_lineage.json", lineage),
        ("data_quality_report.json", quality_report),
    ):
        (manifest_dir / fname).write_text(
            json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database-url",
        default=os.environ.get("AFET360_ADMIN_DATABASE_URL")
        or os.environ.get("DATABASE_URL"),
        help="PostgreSQL admin connection URL (defaults to AFET360_ADMIN_DATABASE_URL / DATABASE_URL).",
    )
    parser.add_argument(
        "--fl1-root",
        type=Path,
        default=FL1_ROOT,
        help="Path to local FL-1 data root.",
    )
    parser.add_argument(
        "--run-id",
        default=None,
        help="Optional deterministic ingestion run_id.",
    )
    parser.add_argument(
        "--skip-rivers",
        action="store_true",
        help="Skip HydroRIVERS ingestion (for quick tests only).",
    )
    args = parser.parse_args()
    if not args.database_url:
        raise SystemExit(
            "Database URL required via --database-url, AFET360_ADMIN_DATABASE_URL, or DATABASE_URL."
        )

    engine = create_engine(_normalize_sync_url(args.database_url), future=True)
    try:
        summary = ingest_fl1_to_postgis(
            engine,
            args.fl1_root,
            run_id=args.run_id,
            include_rivers=not args.skip_rivers,
        )
        summary_dict = asdict(summary)
        write_fl1_manifests(args.fl1_root, summary_dict)
        print(json.dumps(summary_dict, indent=2, ensure_ascii=False))
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
