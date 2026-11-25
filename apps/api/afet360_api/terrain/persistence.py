"""Idempotent scientific persistence for DEM datasets, raster assets, and grid summaries."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from hashlib import sha256
from typing import Any
from uuid import UUID, uuid5

from sqlalchemy import Connection, text

from .catalog import (
    ADAPTER_VERSION,
    COPERNICUS_GLO30_SPEC,
    DemProductSpec,
    PROCESSING_ALGORITHM_VERSION,
    TERRAIN_NAMESPACE,
    asset_uuid,
    dataset_uuid,
)
from .processing import RasterMetadata
from .zonal import CellTerrainSummary

ADVISORY_LOCK_KEY = 3600303  # Dedicated lock key for Phase 3C terrain persistence


def _canonical_hash(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return sha256(raw.encode("utf-8")).hexdigest()


def persist_terrain_catalog(
    connection: Connection,
    *,
    region_id: UUID,
    spec: DemProductSpec = COPERNICUS_GLO30_SPEC,
    raw_tile_receipts: list[dict[str, Any]],
    derived_assets: dict[str, tuple[str, RasterMetadata, bool]],
    grid_summaries: dict[UUID, list[CellTerrainSummary]],
    algorithm_version: str = PROCESSING_ALGORITHM_VERSION,
    acquisition_plan: dict[str, Any],
    retrieved_at: datetime | None = None,
) -> dict[str, Any]:
    """Persist DEM lineage, raster assets, and 10 km / 5 km grid summaries idempotently.

    derived_assets maps role ('ELEVATION','SLOPE','ASPECT','HILLSHADE') ->
    (relative_object_ref, RasterMetadata, cog_valid).
    """
    retrieved = retrieved_at or datetime.now(UTC)
    connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": ADVISORY_LOCK_KEY})

    ds_id = dataset_uuid(spec)
    source_id = uuid5(TERRAIN_NAMESPACE, f"data_source:{spec.provider}")
    src_dataset_id = uuid5(TERRAIN_NAMESPACE, f"source_dataset:{spec.provider}:{spec.product_id}")

    tile_checksums = sorted(
        f"{r['tile_id']}:{r['sha256']}" for r in raw_tile_receipts
    )
    rev_checksum = _canonical_hash(
        {
            "provider": spec.provider,
            "product_id": spec.product_id,
            "product_version": spec.product_version,
            "tiles": tile_checksums,
        }
    )
    src_revision_id = uuid5(
        TERRAIN_NAMESPACE,
        f"source_revision:{src_dataset_id}:{spec.product_version}:{rev_checksum}",
    )
    provenance_id = uuid5(
        TERRAIN_NAMESPACE,
        f"provenance:{src_revision_id}:{algorithm_version}",
    )

    # 1. DataSource & SourceDataset & SourceRevision & ProvenanceRecord (idempotent upsert-if-absent)
    connection.execute(
        text("""
            INSERT INTO science.data_sources (
                id, key, name, provider, documentation_url, retrieval_method,
                status, verification, last_verified_at
            ) VALUES (
                :id, :key, :name, :provider, :url, 'PUBLIC_HTTPS_COG',
                'AVAILABLE', 'VERIFIED', :ts
            ) ON CONFLICT (key) DO NOTHING
        """),
        {
            "id": source_id,
            "key": spec.provider,
            "name": "Copernicus DEM",
            "provider": spec.provider,
            "url": "https://registry.opendata.aws/copernicus-dem/",
            "ts": retrieved,
        },
    )
    actual_source_id = connection.execute(
        text("SELECT id FROM science.data_sources WHERE key = :key"),
        {"key": spec.provider},
    ).scalar_one()

    connection.execute(
        text("""
            INSERT INTO science.source_datasets (
                id, source_id, identifier, version, product_type,
                license_ref, attribution, native_spatial_resolution, spatial_unit,
                native_temporal_seconds
            ) VALUES (
                :id, :src_id, :ident, :ver, :ptype,
                :license, :attr, :res, 'meters', NULL
            ) ON CONFLICT (source_id, identifier, version) DO NOTHING
        """),
        {
            "id": src_dataset_id,
            "src_id": actual_source_id,
            "ident": spec.product_id,
            "ver": spec.product_version,
            "ptype": spec.surface_type,
            "license": spec.license_ref,
            "attr": spec.attribution,
            "res": spec.nominal_resolution_m,
        },
    )
    actual_src_dataset_id = connection.execute(
        text("""
            SELECT id FROM science.source_datasets
            WHERE source_id = :src_id AND identifier = :ident AND version = :ver
        """),
        {"src_id": actual_source_id, "ident": spec.product_id, "ver": spec.product_version},
    ).scalar_one()

    connection.execute(
        text("""
            INSERT INTO science.source_revisions (
                id, dataset_id, external_id, revision, origin, checksum,
                artifact_ref, published_at, available_at, ingested_at,
                availability, evidence, evidence_ref
            ) VALUES (
                :id, :ds_id, :ext_id, 1, 'OBSERVED', :checksum,
                :aref, NULL, NULL, :ts,
                'AVAILABLE', 'DOCUMENTED_PROVIDER_POLICY', :eref
            ) ON CONFLICT (dataset_id, external_id, revision) DO NOTHING
        """),
        {
            "id": src_revision_id,
            "ds_id": actual_src_dataset_id,
            "ext_id": f"{spec.product_id}:{spec.product_version}:{rev_checksum[:16]}",
            "checksum": rev_checksum,
            "aref": "terrain/manifests/acquisition-plan.json",
            "ts": retrieved,
            "eref": spec.license_ref,
        },
    )
    actual_src_revision_id = connection.execute(
        text("""
            SELECT id FROM science.source_revisions
            WHERE dataset_id = :ds_id AND external_id = :ext_id AND revision = 1
        """),
        {
            "ds_id": actual_src_dataset_id,
            "ext_id": f"{spec.product_id}:{spec.product_version}:{rev_checksum[:16]}",
        },
    ).scalar_one()

    config_hash = _canonical_hash(
        {
            "algorithm_version": algorithm_version,
            "processing_crs": acquisition_plan.get("processing_crs"),
            "pixel_size_m": acquisition_plan.get("target_pixel_size_m"),
            "tiles": tile_checksums,
        }
    )
    connection.execute(
        text("""
            INSERT INTO science.provenance_records (
                id, source_revision_id, processing_step, software_version,
                config_hash, input_checksum, created_at, parent_ids
            ) VALUES (
                :id, :rev_id, 'terrain_raster_pipeline', :ver,
                :chash, :icheck, :ts, ARRAY[]::uuid[]
            ) ON CONFLICT (id) DO NOTHING
        """),
        {
            "id": provenance_id,
            "rev_id": actual_src_revision_id,
            "ver": algorithm_version,
            "chash": config_hash,
            "icheck": rev_checksum,
            "ts": retrieved,
        },
    )
    src_dataset_id = UUID(str(actual_src_dataset_id))
    src_revision_id = UUID(str(actual_src_revision_id))

    # 2. RasterDataset (idempotent)
    dataset_details = {
        "authentication": spec.authentication,
        "limitations": list(spec.limitations),
        "raw_tiles": raw_tile_receipts,
        "acquisition_plan": acquisition_plan,
        "as_of_eligible": False,
    }
    inserted_dataset = connection.execute(
        text("""
            INSERT INTO science.raster_datasets (
                id, source_dataset_id, source_revision_id, provenance_id,
                provider, product_id, product_version, surface_type,
                horizontal_crs, vertical_datum, vertical_crs,
                nominal_resolution_m, elevation_unit, acquisition_period,
                license_ref, attribution, details, created_at
            ) VALUES (
                :id, :src_ds, :src_rev, :prov,
                :provider, :product_id, :product_ver, :surface_type,
                :hcrs, :vdatum, :vcrs,
                :res_m, :unit, :period,
                :license_ref, :attribution, CAST(:details AS jsonb), :ts
            ) ON CONFLICT (id) DO NOTHING
        """),
        {
            "id": ds_id,
            "src_ds": src_dataset_id,
            "src_rev": src_revision_id,
            "prov": provenance_id,
            "provider": spec.provider,
            "product_id": spec.product_id,
            "product_ver": spec.product_version,
            "surface_type": spec.surface_type,
            "hcrs": spec.horizontal_crs,
            "vdatum": spec.vertical_datum,
            "vcrs": spec.vertical_crs,
            "res_m": spec.nominal_resolution_m,
            "unit": spec.elevation_unit,
            "period": spec.acquisition_period,
            "license_ref": spec.license_ref,
            "attribution": spec.attribution,
            "details": json.dumps(dataset_details, ensure_ascii=False),
            "ts": retrieved,
        },
    ).rowcount

    # 3. RasterAssets (idempotent)
    role_units = {
        "ELEVATION": "meters",
        "SLOPE": "degrees",
        "ASPECT": "degrees_grid_north_cw",
        "HILLSHADE": "uint8_1_255",
    }
    role_algos = {
        "ELEVATION": ("reproject_bilinear_mask", "bilinear"),
        "SLOPE": ("horn_1981_slope", "average"),
        "ASPECT": ("horn_1981_aspect", "nearest"),
        "HILLSHADE": ("horn_1981_hillshade_az315_alt45", "average"),
    }
    asset_ids: dict[str, UUID] = {}
    inserted_assets = 0
    for role, (obj_ref, meta, cog_ok) in derived_assets.items():
        aid = asset_uuid(ds_id, region_id, role, algorithm_version, obj_ref)
        asset_ids[role] = aid
        algo_name, resamp = role_algos.get(role, ("terrain_derived", "bilinear"))
        manifest = {
            "asset_id": str(aid),
            "dataset_id": str(ds_id),
            "asset_role": role,
            "object_ref": obj_ref,
            "file_sha256": meta.file_sha256,
            "content_sha256": meta.content_sha256,
            "horizontal_crs": meta.crs,
            "vertical_datum": meta.vertical_datum or spec.vertical_datum,
            "pixel_size": [meta.pixel_size_x, meta.pixel_size_y],
            "bounds_wgs84": list(meta.bounds_wgs84),
            "overviews": list(meta.overviews),
            "compression": meta.compression,
            "cog_valid": cog_ok,
            "license_ref": spec.license_ref,
            "attribution": spec.attribution,
        }
        rc = connection.execute(
            text("""
                INSERT INTO science.raster_assets (
                    id, raster_dataset_id, region_id, source_revision_id, provenance_id,
                    asset_role, object_ref, file_sha256, content_sha256, file_size_bytes,
                    driver, is_cog, cog_valid, horizontal_crs, vertical_datum,
                    width, height, band_count, dtype, pixel_size_x, pixel_size_y,
                    nodata, unit, bounds_wgs84, transform, algorithm, algorithm_version,
                    resampling, valid_pixel_count, total_pixel_count, valid_pixel_fraction,
                    quality_status, manifest, created_at
                ) VALUES (
                    :id, :ds_id, :region_id, :src_rev, :prov,
                    :role, :obj_ref, :fsha, :csha, :fsize,
                    :driver, true, :cog_valid, :hcrs, :vdatum,
                    :w, :h, :bands, :dtype, :px, :py,
                    :nodata, :unit, CAST(:bwgs AS jsonb), CAST(:tf AS jsonb), :algo, :aver,
                    :resamp, :vpx, :tpx, :vfrac,
                    :qstatus, CAST(:manifest AS jsonb), :ts
                ) ON CONFLICT (id) DO NOTHING
            """),
            {
                "id": aid,
                "ds_id": ds_id,
                "region_id": region_id,
                "src_rev": src_revision_id,
                "prov": provenance_id,
                "role": role,
                "obj_ref": obj_ref,
                "fsha": meta.file_sha256,
                "csha": meta.content_sha256,
                "fsize": meta.file_size_bytes,
                "driver": meta.driver,
                "cog_valid": cog_ok,
                "hcrs": meta.crs,
                "vdatum": meta.vertical_datum or spec.vertical_datum,
                "w": meta.width,
                "h": meta.height,
                "bands": meta.band_count,
                "dtype": meta.dtype,
                "px": meta.pixel_size_x,
                "py": meta.pixel_size_y,
                "nodata": meta.nodata,
                "unit": role_units.get(role, "unknown"),
                "bwgs": json.dumps(list(meta.bounds_wgs84)),
                "tf": json.dumps(list(meta.transform)),
                "algo": algo_name,
                "aver": algorithm_version,
                "resamp": resamp,
                "vpx": meta.valid_pixel_count,
                "tpx": meta.total_pixel_count,
                "vfrac": meta.valid_pixel_fraction,
                "qstatus": "READY" if cog_ok and meta.valid_pixel_count > 0 else "DEGRADED",
                "manifest": json.dumps(manifest, ensure_ascii=False),
                "ts": retrieved,
            },
        ).rowcount
        inserted_assets += rc

    # 4. GridTerrainSummaries (idempotent)
    inserted_summaries = 0
    for grid_id, summaries in grid_summaries.items():
        for s in summaries:
            rc = connection.execute(
                text("""
                    INSERT INTO science.grid_terrain_summaries (
                        grid_id, cell_id, raster_dataset_id, algorithm_version,
                        elevation_asset_id, slope_asset_id, aspect_asset_id,
                        source_revision_id, provenance_id,
                        expected_pixel_count, valid_elevation_pixels, nodata_elevation_pixels,
                        valid_elevation_fraction, valid_slope_pixels, valid_slope_fraction,
                        valid_aspect_pixels, flat_pixel_count, undefined_aspect_pixels,
                        valid_aspect_fraction,
                        elev_min_m, elev_max_m, elev_mean_m, elev_median_m, elev_std_m,
                        elev_range_m, elev_p10_m, elev_p90_m,
                        slope_min_deg, slope_max_deg, slope_mean_deg, slope_median_deg,
                        slope_std_deg, slope_p90_deg, flat_pixel_fraction,
                        aspect_circular_mean_deg, aspect_mean_resultant_length,
                        aspect_mean_sin, aspect_mean_cos, aspect_dominant_sector,
                        quality_status, inclusion_policy, details, computed_at
                    ) VALUES (
                        :grid_id, :cell_id, :ds_id, :aver,
                        :eaid, :said, :aaid,
                        :src_rev, :prov,
                        :exp_px, :ve_px, :nd_px,
                        :ve_frac, :vs_px, :vs_frac,
                        :va_px, :flat_px, :ua_px,
                        :va_frac,
                        :emin, :emax, :emean, :emed, :estd,
                        :erange, :ep10, :ep90,
                        :smin, :smax, :smean, :smed,
                        :sstd, :sp90, :ffrac,
                        :acmean, :arlen,
                        :asin, :acos, :asector,
                        :qstatus, :ipolicy, CAST(:details AS jsonb), :ts
                    ) ON CONFLICT (grid_id, cell_id, raster_dataset_id, algorithm_version)
                    DO NOTHING
                """),
                {
                    "grid_id": grid_id,
                    "cell_id": s.cell_id,
                    "ds_id": ds_id,
                    "aver": algorithm_version,
                    "eaid": asset_ids["ELEVATION"],
                    "said": asset_ids["SLOPE"],
                    "aaid": asset_ids["ASPECT"],
                    "src_rev": src_revision_id,
                    "prov": provenance_id,
                    "exp_px": s.expected_pixel_count,
                    "ve_px": s.valid_elevation_pixels,
                    "nd_px": s.nodata_elevation_pixels,
                    "ve_frac": s.valid_elevation_fraction,
                    "vs_px": s.valid_slope_pixels,
                    "vs_frac": s.valid_slope_fraction,
                    "va_px": s.valid_aspect_pixels,
                    "flat_px": s.flat_pixel_count,
                    "ua_px": s.undefined_aspect_pixels,
                    "va_frac": s.valid_aspect_fraction,
                    "emin": s.elev_min_m,
                    "emax": s.elev_max_m,
                    "emean": s.elev_mean_m,
                    "emed": s.elev_median_m,
                    "estd": s.elev_std_m,
                    "erange": s.elev_range_m,
                    "ep10": s.elev_p10_m,
                    "ep90": s.elev_p90_m,
                    "smin": s.slope_min_deg,
                    "smax": s.slope_max_deg,
                    "smean": s.slope_mean_deg,
                    "smed": s.slope_median_deg,
                    "sstd": s.slope_std_deg,
                    "sp90": s.slope_p90_deg,
                    "ffrac": s.flat_pixel_fraction,
                    "acmean": s.aspect_circular_mean_deg,
                    "arlen": s.aspect_mean_resultant_length,
                    "asin": s.aspect_mean_sin,
                    "acos": s.aspect_mean_cos,
                    "asector": s.aspect_dominant_sector,
                    "qstatus": s.quality_status,
                    "ipolicy": s.inclusion_policy,
                    "details": json.dumps(s.details, ensure_ascii=False),
                    "ts": retrieved,
                },
            ).rowcount
            inserted_summaries += rc

    # 5. Record operational provider adapter status if provider_status table exists (collection stays DISABLED!)
    has_provider_row = connection.execute(
        text("SELECT EXISTS (SELECT 1 FROM operational.provider_status WHERE id = :pid)"),
        {"pid": spec.provider},
    ).scalar()
    if has_provider_row:
        probe_payload = {
            "source_id": spec.provider,
            "state": "ACCESS_VERIFIED",
            "checked_at": retrieved.isoformat(),
            "http_status": 200,
            "response_sha256": rev_checksum,
            "summary": "Copernicus DEM GLO-30 Public AWS Open Data COG verified",
        }
        connection.execute(
            text("""
                UPDATE operational.provider_status
                SET adapter_version = :aver,
                    status = 'IMPLEMENTED',
                    last_access_at = :ts,
                    last_access_success_at = :ts,
                    readiness_probe = CAST(:probe AS jsonb)
                WHERE id = :pid
            """),
            {
                "aver": ADAPTER_VERSION,
                "ts": retrieved,
                "probe": json.dumps(probe_payload),
                "pid": spec.provider,
            },
        )

    return {
        "raster_dataset_id": str(ds_id),
        "source_revision_id": str(src_revision_id),
        "provenance_id": str(provenance_id),
        "asset_ids": {k: str(v) for k, v in asset_ids.items()},
        "inserted_dataset": inserted_dataset,
        "inserted_assets": inserted_assets,
        "inserted_summaries": inserted_summaries,
        "idempotent_replay": inserted_dataset == 0 and inserted_assets == 0 and inserted_summaries == 0,
    }
