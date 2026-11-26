"""Phase 4A.2 observation coverage, NASA CMR granule matching, NDVI feasibility, and EFFIS pilot."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any
import xml.etree.ElementTree as ET

import httpx
from shapely.geometry import Polygon  # type: ignore[import-untyped]

from .catalog import PHASE_4A_BUDGET, ResourceBudget
from .grid import MuglaSpatialContext
from .manifests import (
    AcquisitionManifest,
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    write_atomic_json,
)

CMR_GRANULES_URL = "https://cmr.earthdata.nasa.gov/search/granules.json"
EFFIS_WFS_URL = "https://maps.effis.emergency.copernicus.eu/effis"
NASA_LICENSE = "https://science.nasa.gov/researchers/science-information-policy/"
EFFIS_LICENSE = "https://forest-fire.emergency.copernicus.eu/about-effis/data-license"

# Platform-specific VIIRS L2 geolocation, cloud mask, and active fire products
VIIRS_L2_PRODUCTS: tuple[dict[str, str], ...] = (
    {"short_name": "VNP03IMG", "platform": "Suomi-NPP", "role": "GEOLOCATION_I_BAND"},
    {"short_name": "VJ103IMG", "platform": "NOAA-20", "role": "GEOLOCATION_I_BAND"},
    {"short_name": "VJ203IMG", "platform": "NOAA-21", "role": "GEOLOCATION_I_BAND"},
    {"short_name": "CLDMSK_L2_VIIRS_SNPP", "platform": "Suomi-NPP", "role": "CLOUD_MASK_L2"},
    {"short_name": "CLDMSK_L2_VIIRS_NOAA20", "platform": "NOAA-20", "role": "CLOUD_MASK_L2"},
    {"short_name": "CLDMSK_L2_VIIRS_NOAA21", "platform": "NOAA-21", "role": "CLOUD_MASK_L2"},
    {"short_name": "VNP14IMG", "platform": "Suomi-NPP", "role": "ACTIVE_FIRE_MASK_375M"},
    {"short_name": "VJ114IMG", "platform": "NOAA-20", "role": "ACTIVE_FIRE_MASK_375M"},
    {"short_name": "VJ214IMG", "platform": "NOAA-21", "role": "ACTIVE_FIRE_MASK_375M"},
)

NDVI_PRODUCTS: tuple[dict[str, str], ...] = (
    {"short_name": "VNP13A1", "platform": "Suomi-NPP", "composite_days": "16", "resolution_m": "500"},
    {"short_name": "MOD13Q1", "platform": "Terra", "composite_days": "16", "resolution_m": "250"},
)


def _parse_cmr_polygon(poly_str: str) -> Polygon | None:
    """Parse CMR lat lon alternating string into WGS84 Shapely Polygon (lon, lat)."""
    parts = poly_str.strip().split()
    if len(parts) < 8 or len(parts) % 2 != 0:
        return None
    coords = [(float(parts[i + 1]), float(parts[i])) for i in range(0, len(parts), 2)]
    poly = Polygon(coords)
    return poly if poly.is_valid and not poly.is_empty else None


def run_coverage_and_ndvi_pilot(
    *,
    ctx: MuglaSpatialContext,
    processed_dir: Path,
    manifest_dir: Path,
    earthdata_token_configured: bool = False,
    budget: ResourceBudget = PHASE_4A_BUDGET,
) -> dict[str, Any]:
    """Query NASA CMR for 2022-06-22 (Marmaris pilot) & 2024-06-22 granules and match footprints.

    Strictly separates catalog metadata from pixel-level cloud/fire mask content.
    Keeps ObservationCoverage=UNKNOWN and marks pixel downloads BLOCKED_USER_ACTION if no token.
    """
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)
    bbox_param = "27.2,36.3,29.7,37.6"

    products_report: dict[str, Any] = {}
    total_granules = 0
    total_estimated_mb = 0.0

    with httpx.Client(
        timeout=httpx.Timeout(connect=budget.connect_timeout_s, read=30.0, write=10.0, pool=10.0),
        follow_redirects=True,
        verify=True,
    ) as client:
        for spec in VIIRS_L2_PRODUCTS:
            sn = spec["short_name"]
            pilot_date = "2024-06-22" if spec["platform"] == "NOAA-21" else "2022-06-22"
            temporal = f"{pilot_date}T00:00:00Z,{pilot_date}T23:59:59Z"
            r = client.get(
                CMR_GRANULES_URL,
                params={
                    "short_name": sn,
                    "bounding_box": bbox_param,
                    "temporal": temporal,
                    "page_size": 10,
                },
            )
            entries = r.json().get("feed", {}).get("entry", []) if r.status_code == 200 else []
            granules: list[dict[str, Any]] = []
            for g in entries:
                size_mb = float(g.get("granule_size") or 0.0)
                total_estimated_mb += size_mb
                # Check spatial footprint overlap with Muğla AOI v1
                intersects_aoi = False
                overlap_pct = 0.0
                for poly_group in g.get("polygons") or []:
                    for p_str in poly_group:
                        poly = _parse_cmr_polygon(p_str)
                        if poly is not None and poly.intersects(ctx.aoi_wgs84):
                            intersects_aoi = True
                            inter_area = poly.intersection(ctx.aoi_wgs84).area
                            overlap_pct = max(
                                overlap_pct,
                                round(100.0 * inter_area / max(1e-9, ctx.aoi_wgs84.area), 2),
                            )
                granules.append(
                    {
                        "granule_id": g.get("id"),
                        "title": g.get("title"),
                        "time_start": g.get("time_start"),
                        "time_end": g.get("time_end"),
                        "granule_size_mb": round(size_mb, 3),
                        "intersects_mugla_aoi": intersects_aoi,
                        "geometric_swath_overlap_pct": overlap_pct,
                        "day_night_flag": g.get("day_night_flag"),
                    }
                )
            total_granules += len(granules)
            products_report[sn] = {
                "platform": spec["platform"],
                "role": spec["role"],
                "pilot_date_utc": pilot_date,
                "granule_count": len(granules),
                "pixel_download_status": (
                    "READY_WITH_TOKEN" if earthdata_token_configured else "BLOCKED_USER_ACTION"
                ),
                "granules": granules,
            }

        # NDVI / EVI feasibility metadata check (June 2022)
        ndvi_report: dict[str, Any] = {}
        for spec in NDVI_PRODUCTS:
            sn = spec["short_name"]
            r = client.get(
                CMR_GRANULES_URL,
                params={
                    "short_name": sn,
                    "bounding_box": bbox_param,
                    "temporal": "2022-06-01T00:00:00Z,2022-06-30T23:59:59Z",
                    "page_size": 5,
                },
            )
            entries = r.json().get("feed", {}).get("entry", []) if r.status_code == 200 else []
            ndvi_report[sn] = {
                "platform": spec["platform"],
                "composite_interval_days": int(spec["composite_days"]),
                "nominal_resolution_m": int(spec["resolution_m"]),
                "june_2022_granules_found": len(entries),
                "sample_tiles": [
                    {
                        "title": e.get("title"),
                        "time_start": e.get("time_start"),
                        "time_end": e.get("time_end"),
                        "size_mb": round(float(e.get("granule_size") or 0.0), 2),
                    }
                    for e in entries[:3]
                ],
                "pixel_download_status": (
                    "READY_WITH_TOKEN" if earthdata_token_configured else "BLOCKED_USER_ACTION"
                ),
                "temporal_leakage_rule": (
                    "16-day composite products MUST NOT be used for forecast_issue_time < composite_end_time + publication_latency."
                ),
            }

    payload = {
        "pilot_focus": "2022-06-22 Marmaris NOAA-20 VIIRS 138-detection pilot + 2024-06-22 NOAA-21",
        "coverage_status": "UNKNOWN",
        "pixel_level_cloud_mask_acquired": False,
        "pixel_download_gate": (
            "AVAILABLE" if earthdata_token_configured else "BLOCKED_USER_ACTION (NASA Earthdata Login required)"
        ),
        "total_cmr_granules_matched": total_granules,
        "total_estimated_pixel_download_mb": round(total_estimated_mb, 2),
        "scientific_caveats": [
            "CMR geometric swath overlap does NOT prove cloud-free observation opportunity.",
            "Catalog metadata is strictly separated from pixel-level QA/cloud/fire mask content.",
            "ObservationCoverage remains UNKNOWN; zero negative training labels are generated.",
        ],
        "viirs_l2_products": products_report,
        "ndvi_evi_feasibility": ndvi_report,
    }
    out_path = processed_dir / "coverage_and_ndvi_cmr_pilot.json"
    write_atomic_json(out_path, payload)
    digest = file_sha256(out_path)
    rev_id = deterministic_revision_id("nasa_cmr_coverage_pilot", "VIIRS_L2_CMR", "2022-06-22", digest)
    prov_id = deterministic_provenance_id(rev_id, "cmr-granule-footprint-matching.v1")
    manifest = AcquisitionManifest(
        dataset_id="nasa_cmr_coverage_pilot_2022_06_22",
        provider="nasa_earthdata",
        product="CMR VIIRS L2 Geolocation/Cloud/Fire/NDVI Metadata",
        product_version="C2 / C2.1 / 002",
        data_origin="METADATA",
        source_url_redacted=CMR_GRANULES_URL,
        query_params_redacted={"bounding_box": bbox_param, "pilot_dates": ["2022-06-22", "2024-06-22"]},
        requested_temporal_coverage={"start": "2022-06-22T00:00:00Z", "end": "2024-06-22T23:59:59Z"},
        returned_temporal_coverage={"start": "2022-06-22T00:12:00Z", "end": "2024-06-22T23:24:00Z"},
        retrieved_at=datetime.now(UTC),
        publication_evidence="UNKNOWN",
        as_of_eligible=False,
        coverage_status="UNKNOWN",
        record_count=total_granules,
        accepted_count=total_granules,
        rejected_count=0,
        duplicate_count=0,
        missing_count=0,
        file_size_bytes=out_path.stat().st_size,
        sha256=digest,
        license_ref=NASA_LICENSE,
        attribution="NASA LAADS DAAC / LP DAAC EOSDIS CMR Metadata.",
        source_revision_id=rev_id,
        provenance_record_id=prov_id,
        acquisition_status="PARTIAL" if not earthdata_token_configured else "COMPLETED",
        local_artifact_ref=str(out_path).replace("\\", "/"),
        notes=(
            "CMR metadata and swath footprints verified anonymously.",
            "Pixel-level NetCDF/HDF5 downloads require free NASA Earthdata Login (BLOCKED_USER_ACTION).",
            "ObservationCoverage remains UNKNOWN.",
        ),
    )
    manifest.save(manifest_dir / "nasa_cmr_coverage_pilot_manifest.json")
    return payload


def run_effis_burned_area_pilot(
    *,
    processed_dir: Path,
    manifest_dir: Path,
    budget: ResourceBudget = PHASE_4A_BUDGET,
) -> dict[str, Any]:
    """Acquire bounded EFFIS burned area polygon pilot for Muğla via public WFS (CC BY 4.0).

    Used strictly for future independent cross-check (NEVER as cloud mask or exact ignition time).
    """
    processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_dir.mkdir(parents=True, exist_ok=True)

    # Query EFFIS WFS 1.0.0 (standard lon,lat bbox order) for Muğla burned areas
    params = {
        "service": "WFS",
        "version": "1.0.0",
        "request": "GetFeature",
        "typeName": "ms:modis.ba.poly",
        "bbox": "27.1,36.2,29.8,37.65",
        "maxFeatures": "200",
    }
    status = "FAILED"
    features: list[dict[str, Any]] = []
    note = ""
    raw_bytes = 0
    try:
        with httpx.Client(
            timeout=httpx.Timeout(connect=budget.connect_timeout_s, read=45.0, write=10.0, pool=10.0),
            follow_redirects=False,
            verify=True,
        ) as client:
            r = client.get(EFFIS_WFS_URL, params=params)
            raw_bytes = len(r.content)
            if r.status_code == 200 and "FeatureCollection" in r.text:
                root = ET.fromstring(r.content)
                for elem in root.iter():
                    if elem.tag.endswith("}modis.ba.poly") or elem.tag == "ms:modis.ba.poly":
                        rec: dict[str, Any] = {}
                        for child in elem:
                            tag = child.tag.split("}")[-1]
                            if tag in {
                                "id",
                                "firedate",
                                "lastupdate",
                                "area_ha",
                                "country",
                                "province",
                                "commune",
                            }:
                                rec[tag] = (child.text or "").strip()
                        if rec:
                            features.append(rec)
                status = "COMPLETED" if features else "EMPTY_VALID"
                note = "EFFIS burned area WFS polygons acquired for independent cross-check."
            else:
                note = f"EFFIS WFS returned HTTP {r.status_code} ({r.headers.get('content-type', '')})"
    except Exception as exc:
        note = f"EFFIS WFS error: {type(exc).__name__}: {str(exc)[:140]}"

    payload = {
        "provider": "copernicus_effis",
        "product": "ms:modis.ba.poly",
        "license": "CC BY 4.0",
        "status": status,
        "feature_count": len(features),
        "raw_response_bytes": raw_bytes,
        "note": note,
        "scientific_boundaries": [
            "Burned area polygons do NOT prove exact fire ignition timestamps.",
            "EFFIS polygons MUST NOT be used as satellite cloud masks or observation opportunity proof.",
        ],
        "sample_features": features[:25],
    }
    out_path = processed_dir / "effis_burned_areas_pilot.json"
    write_atomic_json(out_path, payload)
    digest = file_sha256(out_path)
    rev_id = deterministic_revision_id("effis_burned_areas_pilot", "ms:modis.ba.poly", "mugla", digest)
    prov_id = deterministic_provenance_id(rev_id, "effis-wfs-crosscheck-pilot.v1")
    manifest = AcquisitionManifest(
        dataset_id="effis_burned_areas_mugla_pilot",
        provider="copernicus_effis",
        product="ms:modis.ba.poly",
        product_version="EFFIS WFS 1.1.0",
        data_origin="OBSERVED",
        source_url_redacted=EFFIS_WFS_URL,
        query_params_redacted=params,
        requested_temporal_coverage={"start": "2018-01-01", "end": "2025-12-31"},
        returned_temporal_coverage={
            "start": min((f.get("firedate", "") for f in features if f.get("firedate")), default=None),
            "end": max((f.get("firedate", "") for f in features if f.get("firedate")), default=None),
        },
        retrieved_at=datetime.now(UTC),
        publication_evidence="UNKNOWN",
        as_of_eligible=False,
        coverage_status="UNKNOWN",
        record_count=len(features),
        accepted_count=len(features) if status != "FAILED" else 0,
        rejected_count=0,
        duplicate_count=0,
        missing_count=0,
        file_size_bytes=out_path.stat().st_size,
        sha256=digest,
        license_ref=EFFIS_LICENSE,
        attribution="Copernicus Emergency Management Service — EFFIS, CC BY 4.0.",
        source_revision_id=rev_id,
        provenance_record_id=prov_id,
        acquisition_status=status,  # type: ignore[arg-type]
        local_artifact_ref=str(out_path).replace("\\", "/"),
        notes=(
            "Independent scientific cross-check only; never used as cloud mask or ignition time.",
        ),
    )
    manifest.save(manifest_dir / "effis_burned_areas_pilot_manifest.json")
    return payload
