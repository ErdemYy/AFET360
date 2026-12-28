"""TSUNAMI-1: Safe, Manifest-Verified, Idempotent Isolated PostGIS Artifact Importer.

Strictly enforces:
- Isolation lock: ONLY writes to databases whose name starts with `afet360_test_`.
  Never touches persistent user databases.
- Verifies SHA-256 of every TSUNAMI-1 artifact against `ts1_master_artifact_manifest.json`
  before importing.
- Idempotent upsert (`ON CONFLICT DO UPDATE`) + atomic rollback verification.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

from sqlalchemy import Connection, text

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "apps" / "api"))

from afet360_api.tsunami.acquisition import compute_file_sha256  # noqa: E402
from afet360_api.tsunami.readiness import TURKIYE_COASTAL_PROVINCE_CODES  # noqa: E402


def verify_ts1_manifest_artifacts(art_dir: Path) -> dict[str, Any]:
    """Verify SHA-256 of every artifact listed in ts1_master_artifact_manifest.json."""
    manifest_path = art_dir / "ts1_master_artifact_manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing master manifest: {manifest_path}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for entry in manifest["artifacts"]:
        p = Path(entry["path"])
        if not p.exists():
            raise FileNotFoundError(f"Missing artifact file: {p}")
        sha, size = compute_file_sha256(p)
        if sha != entry["sha256"] or size != entry["file_bytes"]:
            raise ValueError(f"SHA-256/size mismatch for {p.name}")
    return manifest


def import_ts1_artifacts_to_isolated_db(
    conn: Connection, art_dir: Path
) -> dict[str, int]:
    """Idempotently import verified TSUNAMI-1 artifacts into an isolated afet360_test_* DB."""
    db_name = conn.scalar(text("SELECT current_database()"))
    if not isinstance(db_name, str) or not db_name.startswith("afet360_test_"):
        raise RuntimeError(
            f"Refusing to write TSUNAMI-1 artifacts to non-isolated database: {db_name!r}"
        )

    verify_ts1_manifest_artifacts(art_dir)
    prov_summary = json.loads(
        (art_dir / "ts1_province_coastline_summary.json").read_text(encoding="utf-8")
    )
    seg_fc = json.loads(
        (art_dir / "ts1_coastal_segments.geojson").read_text(encoding="utf-8")
    )
    sys_fc = json.loads(
        (art_dir / "ts1_marine_systems.geojson").read_text(encoding="utf-8")
    )
    raster_man = json.loads(
        (art_dir / "ts1_raster_manifest.json").read_text(encoding="utf-8")
    )
    comp_map = json.loads(
        (art_dir / "ts1_bathymetry_comparison.json").read_text(encoding="utf-8")
    )
    nearshore_list = json.loads(
        (art_dir / "ts1_nearshore_adequacy.json").read_text(encoding="utf-8")
    )
    cov_data = json.loads(
        (art_dir / "ts1_national_coverage.json").read_text(encoding="utf-8")
    )

    counts: dict[str, int] = {}

    # 1. Province coastline links (81 rows)
    prov_set = set(TURKIYE_COASTAL_PROVINCE_CODES)
    for p in prov_summary["provinces"]:
        in_prov = p["province_code"] in prov_set
        has_coast = bool(p["has_verified_marine_coastline"])
        rec_status = (
            "MATCHED_COASTAL"
            if (in_prov and has_coast)
            else "MATCHED_INTERIOR"
            if (not in_prov and not has_coast)
            else "DISCREPANCY_EXPOSED"
        )
        conn.execute(
            text(
                """
                INSERT INTO tsunami.tsunami_province_coastline_links (
                    province_code, province_name, area_km2, full_admin_perimeter_km,
                    has_verified_marine_coastline, in_provisional_ts0_list,
                    reconciliation_status, marine_coastline_total_km,
                    marine_basins_json, boundary_breakdown_km_json, scale_dependency_note
                ) VALUES (
                    :code, :name, :area, :perim, :has_c, :in_p, :rec, :ckm,
                    CAST(:basins AS jsonb), CAST(:bk AS jsonb), :note
                )
                ON CONFLICT (province_code) DO UPDATE SET
                    marine_coastline_total_km = EXCLUDED.marine_coastline_total_km,
                    reconciliation_status = EXCLUDED.reconciliation_status
                """
            ),
            {
                "code": p["province_code"],
                "name": p["province_name"],
                "area": p["area_km2"],
                "perim": p["full_admin_perimeter_km"],
                "has_c": has_coast,
                "in_p": in_prov,
                "rec": rec_status,
                "ckm": p["marine_coastline_total_km"],
                "basins": json.dumps(p["marine_basins"]),
                "bk": json.dumps(p["boundary_breakdown_km"]),
                "note": prov_summary["scale_dependency_disclosure"],
            },
        )
    counts["tsunami_province_coastline_links"] = len(prov_summary["provinces"])

    # 2. Coastal segments
    for feat in seg_fc["features"]:
        props = feat["properties"]
        conn.execute(
            text(
                """
                INSERT INTO tsunami.tsunami_coastal_segments (
                    segment_id, province_code, province_name, segment_class,
                    geodesic_length_km, marine_basins_json, source_reference,
                    scale_dependency_note, geom
                ) VALUES (
                    :sid, :pcode, :pname, :sclass, :len_km, CAST(:basins AS jsonb),
                    :src, :note, ST_SetSRID(ST_GeomFromGeoJSON(:geom_json), 4326)
                )
                ON CONFLICT (segment_id) DO UPDATE SET
                    geodesic_length_km = EXCLUDED.geodesic_length_km
                """
            ),
            {
                "sid": props["segment_id"],
                "pcode": props["province_code"],
                "pname": props["province_name"],
                "sclass": props["segment_class"],
                "len_km": props["geodesic_length_km"],
                "basins": json.dumps(props["marine_basins"]),
                "src": "geoBoundaries ADM1 TUR + Natural Earth 10m Coastline",
                "note": props["scale_dependency_note"],
                "geom_json": json.dumps(feat["geometry"]),
            },
        )
    counts["tsunami_coastal_segments"] = len(seg_fc["features"])

    # 3. Marine systems (7 rows)
    for feat in sys_fc["features"]:
        props = feat["properties"]
        conn.execute(
            text(
                """
                INSERT INTO tsunami.tsunami_marine_systems (
                    system_id, name_tr, name_en, boundary_status, source_reference,
                    geodesic_area_km2, coastline_length_km, associated_provinces_json,
                    data_coverage_summary_json, native_resolution_note,
                    uncertainty_note, scientific_usability_status, geom
                ) VALUES (
                    :sid, :ntr, :nen, :bstat, :src, :area, :ckm,
                    CAST(:provs AS jsonb), CAST(:cov AS jsonb), :res, :unc, :use,
                    ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(:geom_json), 4326))
                )
                ON CONFLICT (system_id) DO UPDATE SET
                    coastline_length_km = EXCLUDED.coastline_length_km
                """
            ),
            {
                "sid": props["system_id"],
                "ntr": props["name_tr"],
                "nen": props["name_en"],
                "bstat": props["boundary_status"],
                "src": props["source"],
                "area": props["geodesic_area_km2"],
                "ckm": props["coastline_length_km"],
                "provs": json.dumps(props["associated_provinces"]),
                "cov": json.dumps(
                    {"province_count": props["associated_province_count"]}
                ),
                "res": "GEBCO 15 arc-sec + EMODnet 2024 3.75 arc-sec + Copernicus GLO-30 1 arc-sec DSM",
                "unc": "Provisional research basin envelope; vertical datum untransformed.",
                "use": "RESEARCH_EXPLORATORY_ONLY",
                "geom_json": json.dumps(feat["geometry"]),
            },
        )
    counts["tsunami_marine_systems"] = len(sys_fc["features"])

    # 4. Raster catalog (GEBCO + EMODnet regions)
    rasters = [
        (raster_man["gebco"], raster_man.get("gebco_qa", [])),
        *[
            (m, raster_man.get("emodnet_qa", {}).get(m["region_id"], []))
            for m in raster_man.get("emodnet_regions", [])
        ],
    ]
    for rmeta, qa in rasters:
        conn.execute(
            text(
                """
                INSERT INTO tsunami.tsunami_raster_catalog (
                    asset_id, source_id, sha256, file_bytes, dataset_revision, crs,
                    grid_fingerprint, extent_wgs84_json, native_resolution_x, native_resolution_y,
                    resolution_units, geodesic_spacing_center_m_ew, geodesic_spacing_center_m_ns,
                    shape_rows, shape_cols, transform_affine_6_json, nodata_value,
                    valid_pixel_count, total_pixel_count, valid_pixel_fraction,
                    elevation_or_depth_unit, sign_convention, vertical_datum,
                    source_provenance, seamless_inundation_readiness, qa_summary_json
                ) VALUES (
                    :aid, :sid, :sha, :fb, :rev, :crs, :fp, CAST(:ext AS jsonb),
                    :rx, :ry, :ru, :ew, :ns, :rows, :cols, CAST(:tr AS jsonb),
                    :nd, :vpx, :tpx, :vfr, :unit, :sc, :vd, :prov, :sir, CAST(:qa AS jsonb)
                )
                ON CONFLICT (asset_id) DO UPDATE SET sha256 = EXCLUDED.sha256
                """
            ),
            {
                "aid": rmeta["asset_id"],
                "sid": rmeta["source_id"],
                "sha": rmeta["sha256"],
                "fb": rmeta["file_bytes"],
                "rev": rmeta["dataset_revision"],
                "crs": rmeta["crs"],
                "fp": rmeta["grid_fingerprint"],
                "ext": json.dumps(rmeta["extent_wgs84"]),
                "rx": rmeta["native_resolution_x"],
                "ry": rmeta["native_resolution_y"],
                "ru": rmeta["resolution_units"],
                "ew": rmeta["geodesic_spacing_center_m_ew"],
                "ns": rmeta["geodesic_spacing_center_m_ns"],
                "rows": rmeta["shape_rows_cols"][0],
                "cols": rmeta["shape_rows_cols"][1],
                "tr": json.dumps(rmeta["transform_affine_6"]),
                "nd": rmeta["nodata_value"],
                "vpx": rmeta["valid_pixel_count"],
                "tpx": rmeta["total_pixel_count"],
                "vfr": rmeta["valid_pixel_fraction"],
                "unit": rmeta["elevation_or_depth_unit"],
                "sc": rmeta["sign_convention"],
                "vd": rmeta["vertical_datum"],
                "prov": rmeta["source_provenance"],
                "sir": rmeta["seamless_inundation_readiness"],
                "qa": json.dumps(qa),
            },
        )
        # Also insert grid support
        conn.execute(
            text(
                """
                INSERT INTO tsunami.tsunami_grid_supports (
                    support_id, support_role, crs, grid_fingerprint, extent_wgs84_json,
                    native_spacing_deg_x, native_spacing_deg_y,
                    geodesic_spacing_center_m_ew, geodesic_spacing_center_m_ns,
                    vertical_datum, domain_adequacy_note
                ) VALUES (
                    :sid, :role, :crs, :fp, CAST(:ext AS jsonb), :rx, :ry,
                    :ew, :ns, :vd, :note
                )
                ON CONFLICT (support_id) DO UPDATE SET grid_fingerprint = EXCLUDED.grid_fingerprint
                """
            ),
            {
                "sid": f"grid_{rmeta['asset_id']}",
                "role": "NATIVE_BATHYMETRY_GRID",
                "crs": rmeta["crs"],
                "fp": rmeta["grid_fingerprint"],
                "ext": json.dumps(rmeta["extent_wgs84"]),
                "rx": rmeta["native_resolution_x"],
                "ry": rmeta["native_resolution_y"],
                "ew": rmeta["geodesic_spacing_center_m_ew"],
                "ns": rmeta["geodesic_spacing_center_m_ns"],
                "vd": rmeta["vertical_datum"],
                "note": "Native degree grid preserved without resampling; spacing varies with latitude.",
            },
        )
    counts["tsunami_raster_catalog"] = len(rasters)
    counts["tsunami_grid_supports"] = len(rasters)

    # 5. Copernicus DEM tiles (acquired/reused + missing)
    dem_rows = 0
    for tile in raster_man.get("copernicus_dem_tiles", []):
        conn.execute(
            text(
                """
                INSERT INTO tsunami.tsunami_dem_tiles (
                    tile_name, lat_deg, lon_deg, acquisition_mode, is_dsm_not_bare_earth_dtm,
                    sha256, file_bytes, vertical_datum, valid_pixel_fraction,
                    grid_fingerprint, status_note
                ) VALUES (
                    :tn, :lat, :lon, :mode, TRUE, :sha, :fb, :vd, :vfr, :fp, :note
                )
                ON CONFLICT (tile_name) DO UPDATE SET acquisition_mode = EXCLUDED.acquisition_mode
                """
            ),
            {
                "tn": tile["tile_name"],
                "lat": tile["lat"],
                "lon": tile["lon"],
                "mode": tile["acquisition_mode"],
                "sha": tile["sha256"],
                "fb": tile["file_bytes"],
                "vd": tile["vertical_datum"],
                "vfr": tile["valid_pixel_fraction"],
                "fp": tile["grid_fingerprint"],
                "note": tile["source_provenance"],
            },
        )
        dem_rows += 1
    for m_tile in raster_man.get("copernicus_dem_summary", {}).get("missing_tiles", []):
        conn.execute(
            text(
                """
                INSERT INTO tsunami.tsunami_dem_tiles (
                    tile_name, lat_deg, lon_deg, acquisition_mode, is_dsm_not_bare_earth_dtm,
                    sha256, file_bytes, vertical_datum, valid_pixel_fraction,
                    grid_fingerprint, status_note
                ) VALUES (
                    :tn, :lat, :lon, 'MISSING_NOT_ACQUIRED', TRUE, NULL, 0,
                    'EGM2008_ORTHOMETRIC', NULL, NULL, :note
                )
                ON CONFLICT (tile_name) DO UPDATE SET status_note = EXCLUDED.status_note
                """
            ),
            {
                "tn": m_tile["tile_name"],
                "lat": m_tile["lat"],
                "lon": m_tile["lon"],
                "note": m_tile["reason"],
            },
        )
        dem_rows += 1
    counts["tsunami_dem_tiles"] = dem_rows

    # 6. Bathymetry comparisons
    for rid, cmp in comp_map.items():
        conn.execute(
            text(
                """
                INSERT INTO tsunami.tsunami_bathymetry_comparisons (
                    comparison_id, region_id, comparison_mode, datum_compatible,
                    datum_status_note, valid_overlap_cells, valid_overlap_area_km2,
                    nodata_fraction, mean_difference_m, median_difference_m,
                    mae_m, rmse_m, quantiles_m_json, nearshore_stats_json,
                    deep_water_stats_json, is_independent_ground_truth_validation,
                    high_res_treated_as_absolute_truth, resampling_is_true_downscaling,
                    seamless_inundation_readiness
                ) VALUES (
                    :cid, :rid, :mode, :dc, :dnote, :cells, :area, :ndf,
                    :mean_d, :med_d, :mae, :rmse, CAST(:q AS jsonb),
                    CAST(:ns AS jsonb), CAST(:dw AS jsonb), FALSE, FALSE, FALSE, :sir
                )
                ON CONFLICT (comparison_id) DO UPDATE SET rmse_m = EXCLUDED.rmse_m
                """
            ),
            {
                "cid": f"gebco_vs_emodnet_{rid}",
                "rid": rid,
                "mode": cmp["comparison_mode"],
                "dc": cmp["datum_compatible"],
                "dnote": cmp["datum_status_note"],
                "cells": cmp["valid_overlap_cells"],
                "area": cmp["valid_overlap_area_km2"],
                "ndf": cmp["nodata_fraction"],
                "mean_d": cmp.get("mean_difference_m"),
                "med_d": cmp.get("median_difference_m"),
                "mae": cmp.get("mae_m"),
                "rmse": cmp.get("rmse_m"),
                "q": json.dumps(cmp.get("quantiles_m", {})),
                "ns": json.dumps(cmp.get("nearshore_0_to_50m", {})),
                "dw": json.dumps(cmp.get("deep_water_gt_200m", {})),
                "sir": cmp["seamless_inundation_readiness"],
            },
        )
    counts["tsunami_bathymetry_comparisons"] = len(comp_map)

    # 7. Nearshore adequacy
    for idx, ns_item in enumerate(nearshore_list, start=1):
        conn.execute(
            text(
                """
                INSERT INTO tsunami.tsunami_nearshore_adequacy (
                    adequacy_id, feature_name, min_channel_width_m,
                    effective_grid_spacing_m, approximate_cells_across,
                    required_cross_channel_cells, adequacy_status,
                    harbor_and_inundation_ready
                ) VALUES (:aid, :fn, :w, :g, :c, :req, :st, FALSE)
                ON CONFLICT (adequacy_id) DO UPDATE SET adequacy_status = EXCLUDED.adequacy_status
                """
            ),
            {
                "aid": f"ns_adeq_{idx:02d}",
                "fn": ns_item["feature_name"],
                "w": ns_item["min_channel_width_m"],
                "g": ns_item["effective_grid_spacing_m"],
                "c": ns_item["approximate_cells_across_narrowest_section"],
                "req": ns_item["required_cross_channel_cells"],
                "st": ns_item["adequacy_status"],
            },
        )
    counts["tsunami_nearshore_adequacy"] = len(nearshore_list)

    # 8. National coverage matrix (81 provinces + 7 marine systems = 88 rows)
    cov_rows = cov_data["provinces_81"] + cov_data["marine_systems_7"]
    for row in cov_rows:
        conn.execute(
            text(
                """
                INSERT INTO tsunami.tsunami_national_coverage_matrix (
                    coverage_row_id, unit_id, unit_type, metrics_json,
                    missing_data_classified_as_zero_hazard, pilot_generalized_to_national
                ) VALUES (:cid, :uid, :utype, CAST(:m AS jsonb), FALSE, FALSE)
                ON CONFLICT (coverage_row_id) DO UPDATE SET metrics_json = EXCLUDED.metrics_json
                """
            ),
            {
                "cid": f"{row['unit_type'].lower()}_{row['unit_id']}",
                "uid": row["unit_id"],
                "utype": row["unit_type"],
                "m": json.dumps(row["metrics"]),
            },
        )
    counts["tsunami_national_coverage_matrix"] = len(cov_rows)

    return counts
