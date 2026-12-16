"""LS-3 Terrain Conditioning Factors, Synthetic Surface Verification, Slope Units, and Isolated PostGIS Tests."""

from __future__ import annotations

import asyncio
import json
import math
import os
import uuid
from pathlib import Path

import httpx
import numpy as np
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from rasterio.transform import from_origin
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import create_async_engine

from afet360_api.config import Settings
from afet360_api.landslide.terrain_factors import (
    TERRAIN_FACTOR_CATALOG,
    circular_aspect_stats,
    compute_hydrological_indicators,
    compute_terrain_derivatives,
    delineate_watershed_slope_units,
)
from afet360_api.main import create_app
from scripts.operations_test_db import isolated_database

REPO_ROOT = Path(__file__).resolve().parents[2]
_TERRAIN_CANDIDATES = (
    REPO_ROOT / ".local" / "landslide" / "terrain",
    REPO_ROOT.parent / "AFET360" / ".local" / "landslide" / "terrain",
)
LOCAL_TERRAIN_DIR = next(
    (p for p in _TERRAIN_CANDIDATES if p.exists()),
    _TERRAIN_CANDIDATES[0],
)
PILOT_MANIFEST_PATH = (
    LOCAL_TERRAIN_DIR / "manifests" / "rize_pilot_pipeline_manifest.json"
)
TILE_MANIFEST_PATH = LOCAL_TERRAIN_DIR / "manifests" / "rize_glo30_tile_manifest.json"


def _make_client_no_db() -> TestClient:
    app = create_app(
        Settings(
            env="test",
            database_url=SecretStr(
                "postgresql+psycopg://testuser:testpass@127.0.0.1:5432/afet360_test"
            ),
        )
    )
    app.state.engine = None
    return TestClient(app, base_url="http://localhost")


# ---------------------------------------------------------------------------
# 1. Synthetic controlled surface scientific verification
# ---------------------------------------------------------------------------


def test_flat_plane_has_zero_slope_and_undefined_aspect() -> None:
    dem = np.full((15, 15), 250.0, dtype=np.float32)
    d = compute_terrain_derivatives(dem, cell_size_m=30.0)
    # Interior [2:-2, 2:-2]
    assert np.allclose(d.slope_deg[1:-1, 1:-1], 0.0, atol=1e-5)
    assert np.all(np.isnan(d.aspect_deg[1:-1, 1:-1]))
    assert np.all(np.isnan(d.northness[1:-1, 1:-1]))
    assert np.all(np.isnan(d.eastness[1:-1, 1:-1]))
    assert np.allclose(d.plan_curvature[1:-1, 1:-1], 0.0, atol=1e-6)
    assert np.allclose(d.profile_curvature[1:-1, 1:-1], 0.0, atol=1e-6)
    assert np.allclose(d.tri[1:-1, 1:-1], 0.0, atol=1e-6)
    assert np.allclose(d.tpi[1:-1, 1:-1], 0.0, atol=1e-6)
    assert np.allclose(d.relative_relief[2:-2, 2:-2], 0.0, atol=1e-6)
    # Perimeter must remain NaN (no border convolution artifact)
    assert np.all(np.isnan(d.slope_deg[0, :]))
    assert np.all(np.isnan(d.slope_deg[-1, :]))
    assert np.all(np.isnan(d.relative_relief[1, :]))


def test_known_inclined_planes_match_exact_slope_and_aspect() -> None:
    cell = 30.0
    rows, cols = 15, 15
    yy, xx = np.mgrid[0:rows, 0:cols]

    # East-facing 45-deg plane: elevation decreases eastward (x increases) at 1 m/m
    dem_east = 1000.0 - xx * cell
    de = compute_terrain_derivatives(dem_east, cell_size_m=cell)
    assert np.allclose(de.slope_deg[2:-2, 2:-2], 45.0, atol=1e-3)
    assert np.allclose(de.aspect_deg[2:-2, 2:-2], 90.0, atol=1e-3)
    assert np.allclose(de.eastness[2:-2, 2:-2], 1.0, atol=1e-4)
    assert np.allclose(de.northness[2:-2, 2:-2], 0.0, atol=1e-4)

    # South-facing plane: elevation decreases southward (row increases)
    dem_south = 1000.0 - yy * cell * math.tan(math.radians(30.0))
    ds = compute_terrain_derivatives(dem_south, cell_size_m=cell)
    assert np.allclose(ds.slope_deg[2:-2, 2:-2], 30.0, atol=1e-3)
    assert np.allclose(ds.aspect_deg[2:-2, 2:-2], 180.0, atol=1e-3)
    assert np.allclose(ds.northness[2:-2, 2:-2], -1.0, atol=1e-4)
    assert np.allclose(ds.eastness[2:-2, 2:-2], 0.0, atol=1e-4)


def test_bowl_and_ridge_curvature_and_tpi_sign_conventions() -> None:
    cell = 30.0
    yy, xx = np.mgrid[-10:11, -10:11]
    x_m = xx * cell
    y_m = yy * cell

    # Parabolic bowl: z = 0.001 * (x^2 + y^2) -> concave hollow (plan < 0, tpi < 0 at center)
    bowl = 500.0 + 0.001 * (x_m**2 + y_m**2)
    db = compute_terrain_derivatives(bowl, cell_size_m=cell)
    assert float(db.tpi[10, 10]) < 0.0
    assert float(db.plan_curvature[10, 12]) < 0.0

    # Ridge: z = 500 - 0.001 * x^2 - 0.05 * y -> convex ridge along x=0 (tpi > 0)
    ridge = 500.0 - 0.001 * (x_m**2) - 0.05 * y_m
    dr = compute_terrain_derivatives(ridge, cell_size_m=cell)
    assert float(dr.tpi[10, 10]) > 0.0
    assert float(dr.plan_curvature[10, 10]) > 0.0


def test_controlled_drainage_surface_and_hydrology_invariants() -> None:
    cell = 30.0
    rows, cols = 41, 41
    yy, xx = np.mgrid[0:rows, 0:cols]
    # V-shaped valley draining south along col=20, plus an artificial pit at (15, 20)
    dem = 500.0 + np.abs(xx - 20) * 15.0 - yy * 2.0
    dem[15, 20] -= 25.0  # enclosed depression to verify Priority-Flood filling

    deriv = compute_terrain_derivatives(dem, cell_size_m=cell)
    hydro = compute_hydrological_indicators(
        dem, deriv.slope_deg, cell_size_m=cell, channel_threshold_cells=20
    )
    assert hydro.filled_cell_count >= 1
    assert hydro.max_fill_depth_m >= 20.0
    assert hydro.drainage_distance_method == "two_pass_chamfer_approximate_euclidean"
    # 5-class hydrological edge status must sum to total pixels and flag open V-valley upstream cells
    assert sum(hydro.hydro_edge_counts.values()) == rows * cols
    assert hydro.hydro_edge_counts["boundary_affected"] > 0
    assert hydro.hydro_edge_counts["upstream_coverage_uncertain"] > 0

    # A self-contained interior dome has interior_valid cells whose drainage starts inside the grid
    dome = 500.0 - 0.2 * ((xx - 20) ** 2 + (yy - 20) ** 2)
    dome_deriv = compute_terrain_derivatives(dome, cell_size_m=cell)
    dome_hydro = compute_hydrological_indicators(
        dome, dome_deriv.slope_deg, cell_size_m=cell, channel_threshold_cells=20
    )
    assert dome_hydro.hydro_edge_counts["interior_valid"] > 0
    # Thalweg at col=20 near outlet (row=38) must have highest accumulation
    assert float(hydro.flow_accumulation_cells[38, 20]) > float(
        hydro.flow_accumulation_cells[38, 5]
    )
    assert float(hydro.drainage_distance_m[38, 20]) == 0.0
    assert float(hydro.drainage_distance_m[38, 5]) > 0.0
    # TWI higher in valley bottom than upper slope
    assert float(hydro.twi[35, 20]) > float(hydro.twi[35, 5])
    assert np.all(hydro.spi[np.isfinite(hydro.spi)] >= 0.0)


def test_nodata_boundary_propagates_without_fake_values() -> None:
    dem = np.full((15, 15), 300.0, dtype=np.float32)
    dem[7, 7] = np.nan
    d = compute_terrain_derivatives(dem, cell_size_m=30.0)
    # Center and immediate 8 neighbors must be NaN for 3x3 derivatives
    assert np.all(np.isnan(d.slope_deg[6:9, 6:9]))
    assert np.all(np.isnan(d.tri[6:9, 6:9]))
    assert np.all(np.isnan(d.tpi[6:9, 6:9]))
    # 5x5 relative relief must be NaN in [5:10, 5:10]
    assert np.all(np.isnan(d.relative_relief[5:10, 5:10]))


def test_circular_aspect_mean_handles_north_wraparound() -> None:
    mean_deg, circ_var = circular_aspect_stats(np.array([355.0, 5.0, 359.0, 1.0]))
    assert mean_deg is not None
    assert mean_deg < 2.0 or mean_deg > 358.0
    assert circ_var is not None and circ_var < 0.01


def test_slope_unit_topology_on_synthetic_multi_valley_terrain() -> None:
    cell = 30.0
    rows, cols = 60, 60
    yy, xx = np.mgrid[0:rows, 0:cols]
    # Two parallel V-valleys draining south at cols 15 and 45
    v1 = np.abs(xx - 15) * 12.0
    v2 = np.abs(xx - 45) * 12.0
    dem = 200.0 + np.minimum(v1, v2) + (rows - yy) * 3.0
    deriv = compute_terrain_derivatives(dem, cell_size_m=cell)
    hydro = compute_hydrological_indicators(
        dem, deriv.slope_deg, cell_size_m=cell, channel_threshold_cells=40
    )
    tf = from_origin(600000.0, 4550000.0, cell, cell)
    _, units, qa = delineate_watershed_slope_units(
        fdir=hydro.flow_direction_d8,
        acc=hydro.flow_accumulation_cells,
        slope_deg=deriv.slope_deg,
        aspect_deg=deriv.aspect_deg,
        elevation=deriv.elevation,
        transform=tf,
        drainage_threshold_cells=40,
        min_unit_area_km2=0.05,
        max_unit_area_km2=5.0,
    )
    assert qa["r_slopeunits_available"] is False
    assert qa["r_slopeunits_equivalent"] is False
    assert qa["scientific_status"] == "CANDIDATE_RESEARCH_SLOPE_UNITS_ALTERNATIVE"
    assert qa["invalid_geometry_count"] == 0
    assert qa["topological_overlap_count"] == 0
    assert qa["actual_vector_overlap_area_km2"] == 0.0
    assert qa["raster_vector_parity_passed"] is True
    assert qa["unassigned_breakdown"]["path_truncated"] == 0
    assert (
        qa["assigned_pixels"] + qa["unassigned_pixels"]
        == qa["total_eligible_land_pixels"]
    )
    assert 0.0 < qa["coverage_fraction"] <= 1.0
    assert qa["gap_area_km2"] >= 0.0
    assert len(units) >= 2
    for u in units:
        assert u["area_km2"] >= 0.05
        assert u["geom_utm"].is_valid


def test_soilgrids_candidate_elevation_vs_official_wbm_separation(
    tmp_path: Path,
) -> None:
    import rasterio
    from rasterio.transform import from_bounds

    from afet360_api.landslide.soilgrids_validation import (
        SOILGRIDS_DEPTHS,
        SOILGRIDS_PROPERTIES,
        SOILGRIDS_STATS,
        validate_soilgrids_pilot_directory,
    )

    tf = from_bounds(40.4, 40.8, 41.0, 41.2, 4, 4)
    for prop in SOILGRIDS_PROPERTIES:
        for depth in SOILGRIDS_DEPTHS:
            for stat_name in SOILGRIDS_STATS:
                arr = np.zeros((4, 4), dtype=np.int16)
                val = 300 if prop != "bdod" else 120
                if prop == "silt":
                    val = 400
                arr[2:, :] = val  # 8 valid soil pixels, 8 zero-coded pixels
                with rasterio.open(
                    tmp_path / f"{prop}_{depth}_{stat_name}.tif",
                    "w",
                    driver="GTiff",
                    height=4,
                    width=4,
                    count=1,
                    dtype="int16",
                    crs="EPSG:4326",
                    transform=tf,
                    nodata=None,
                ) as dst:
                    dst.write(arr, 1)

    # Heuristic elevation <= 0 MUST classify as candidate_water, NEVER verified_water
    cand_mask = np.zeros((4, 4), dtype=bool)
    cand_mask[0, :] = True
    r_cand = validate_soilgrids_pilot_directory(
        tmp_path, candidate_water_mask=cand_mask, mask_source="elev_le_0_heuristic"
    )
    assert r_cand.mask_authority == "CANDIDATE_ELEVATION_HEURISTIC"
    assert r_cand.rasters[0].verified_water_pixel_count == 0
    assert r_cand.rasters[0].candidate_water_pixel_count == 4
    assert r_cand.rasters[0].unresolved_zero_coded_pixel_count == 4

    # Official WBM (row 0 = ocean 1, row 1 = verified land 0)
    wbm = np.zeros((4, 4), dtype=np.uint8)
    wbm[0, :] = 1  # ocean
    r_wbm = validate_soilgrids_pilot_directory(
        tmp_path, official_wbm_array=wbm, mask_source="official_glo30_wbm"
    )
    assert r_wbm.mask_authority == "OFFICIAL_WBM"
    assert r_wbm.rasters[0].verified_water_pixel_count == 4
    assert r_wbm.rasters[0].verified_land_zero_coded_pixel_count == 4
    assert r_wbm.rasters[0].unresolved_zero_coded_pixel_count == 0
    assert r_wbm.wbm_water_class_breakdown["ocean_zero_coded"] == 4


# ---------------------------------------------------------------------------
# 2. LS-3 Read-only API contracts & 503 / pagination checks
# ---------------------------------------------------------------------------


def test_ls3_metadata_endpoints_preserve_scientific_boundaries() -> None:
    client = _make_client_no_db()
    ov = client.get("/api/v1/landslide/terrain/overview")
    assert ov.status_code == 200
    body = ov.json()
    assert body["phase"] == "LS-3"
    assert body["capability_state"] == "RESEARCH_ONLY"
    assert body["forecast_active"] is False
    assert body["official_warning"] is False
    assert body["data"]["negative_label_count"] == 0
    assert body["data"]["model_training_performed"] is False

    fac = client.get("/api/v1/landslide/terrain/factors")
    assert fac.status_code == 200
    assert fac.json()["record_count"] == len(TERRAIN_FACTOR_CATALOG)


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/landslide/terrain/assets",
        "/api/v1/landslide/terrain/assets/asset-1",
        "/api/v1/landslide/terrain/coverage",
        "/api/v1/landslide/terrain/quality",
        "/api/v1/landslide/terrain/slope-units",
        "/api/v1/landslide/terrain/slope-units/su-1",
        "/api/v1/landslide/inventory/rec-1/terrain",
    ],
)
def test_ls3_db_endpoints_return_503_when_db_unavailable(path: str) -> None:
    client = _make_client_no_db()
    assert client.get(path).status_code == 503


def test_ls3_endpoints_enforce_pagination_and_bbox_limits() -> None:
    from afet360_api.landslide.geography_routes import landslide_connection

    app = create_app(
        Settings(
            env="test",
            database_url=SecretStr(
                "postgresql+psycopg://testuser:testpass@127.0.0.1:5432/afet360_test"
            ),
        )
    )

    async def _dummy_conn() -> object:
        yield object()

    app.dependency_overrides[landslide_connection] = _dummy_conn
    client = TestClient(app, base_url="http://localhost")
    assert client.get("/api/v1/landslide/terrain/assets?limit=500").status_code == 422
    assert (
        client.get("/api/v1/landslide/terrain/slope-units?limit=500").status_code == 422
    )
    assert (
        client.get("/api/v1/landslide/terrain/slope-units?bbox=bad").status_code == 422
    )


# ---------------------------------------------------------------------------
# 3. Real Rize pilot artifact verification (skipped in CI when local cache absent)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    not PILOT_MANIFEST_PATH.exists() or not TILE_MANIFEST_PATH.exists(),
    reason="Local Rize pilot DEM/terrain artifacts are excluded from Git/CI",
)
def test_real_rize_pilot_manifests_and_budgets() -> None:
    tile_m = json.loads(TILE_MANIFEST_PATH.read_text(encoding="utf-8"))
    assert tile_m["tile_count"] == 2
    assert tile_m["within_budget"] is True
    assert tile_m["total_transferred_bytes"] <= 104_857_600
    assert all(t["upstream_etag_parity_verified"] for t in tile_m["tiles"])

    pilot_m = json.loads(PILOT_MANIFEST_PATH.read_text(encoding="utf-8"))
    assert pilot_m["processing_crs"] == "EPSG:32637"
    assert pilot_m["derived_assets_count"] == 17
    assert pilot_m["measured_benchmark"]["within_1gib_disk_budget"] is True
    assert pilot_m["measured_benchmark"]["within_2gib_ram_budget"] is True
    assert pilot_m["measured_benchmark"]["peak_rss_measured"] is True
    assert pilot_m["measured_benchmark"]["peak_rss_mib"] > 0.0
    assert pilot_m["slope_unit_qa"]["raster_vector_parity_passed"] is True
    assert pilot_m["slope_unit_qa"]["actual_vector_overlap_area_km2"] == 0.0
    enr = pilot_m["enrichment_summary"]
    assert enr["total_zenodo_footprints"] == 10206
    assert enr["in_pilot_coverage_count"] == 1211
    assert enr["out_of_pilot_coverage_count"] == 8995


# ---------------------------------------------------------------------------
# 4. Isolated PostGIS integration test (runs in CI when AFET360_RUN_OPERATIONS_DB_TESTS=1)
# ---------------------------------------------------------------------------


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_OPERATIONS_DB_TESTS") != "1",
    reason="Requires isolated PostGIS database with ls_0005_terrain_foundation applied",
)
def test_ls3_isolated_postgis_schema_constraints_and_readonly_api() -> None:
    async def _run(owner_url: str, runtime_url: str) -> None:
        engine = create_async_engine(owner_url)
        rev_dem_id = str(uuid.uuid4())
        rev_inv_id = str(uuid.uuid4())
        rev_rest_id = str(uuid.uuid4())
        try:
            async with engine.begin() as conn:
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_source_registry (
                            dataset_id, provider, dataset_title, scope, turkey_coverage,
                            license_status, acquisition_status, production_ingestion_eligible,
                            redistribution_eligible, official_url, license_text, attribution
                        ) VALUES
                        ('ls3_test_cop_glo30', 'ESA Copernicus', 'Copernicus DEM GLO-30', 'INTERNATIONAL', 'NATIONAL',
                         'OPEN_WITH_ATTRIBUTION', 'REUSED_FROM_CORE_PLATFORM', TRUE, TRUE,
                         'https://copernicus-dem-30m.s3.amazonaws.com', 'Copernicus DEM Licence', 'DLR/Airbus'),
                        ('ls3_test_zenodo_inv', 'Zenodo', 'EBS Landslide Inventory', 'TURKEY_REGIONAL', 'REGIONAL_ONLY',
                         'OPEN_VERIFIED', 'METADATA_PROBED_ONLY', TRUE, TRUE,
                         'https://zenodo.org/records/15017591', 'CC BY 4.0', 'Comert et al.'),
                        ('ls3_test_restricted_dem', 'Restricted DEM', 'Restricted DEM', 'TURKEY_NATIONAL', 'NATIONAL',
                         'RESTRICTED_INSTITUTIONAL', 'LICENSE_REVIEW_REQUIRED', FALSE, FALSE,
                         'https://example.org/restricted-dem', 'Restricted', 'Test')
                        ON CONFLICT (dataset_id) DO NOTHING
                        """
                    )
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_source_revisions (
                            revision_id, dataset_id, version_label, content_sha256, retrieved_at,
                            byte_size, manifest_json
                        ) VALUES
                        (CAST(:r1 AS uuid), 'ls3_test_cop_glo30', '2022_1', :h1, now(), 44583905, '{}'::jsonb),
                        (CAST(:r2 AS uuid), 'ls3_test_zenodo_inv', 'v1', :h2, now(), 5677777, '{}'::jsonb),
                        (CAST(:r3 AS uuid), 'ls3_test_restricted_dem', 'v1', :h3, now(), 1024, '{}'::jsonb)
                        ON CONFLICT (revision_id) DO NOTHING
                        """
                    ),
                    {
                        "r1": rev_dem_id,
                        "r2": rev_inv_id,
                        "r3": rev_rest_id,
                        "h1": "a" * 64,
                        "h2": "b" * 64,
                        "h3": "e" * 64,
                    },
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_terrain_processing_runs (
                            run_id, pilot_id, source_dataset_id, source_revision_id,
                            data_origin, processing_crs, target_resolution_m, algorithm_version, status
                        ) VALUES
                        ('ls3-run-rize-1', 'rize_ebs_pilot_v1', 'ls3_test_cop_glo30', CAST(:r1 AS uuid),
                         'DERIVED', 'EPSG:32637', 30.0, 'ls3-v1.0', 'COMPLETED'),
                        ('ls3-run-restricted', 'rize_ebs_pilot_v1', 'ls3_test_restricted_dem', CAST(:r3 AS uuid),
                         'DERIVED', 'EPSG:32637', 30.0, 'ls3-v1.0', 'COMPLETED')
                        ON CONFLICT (run_id) DO NOTHING
                        """
                    ),
                    {"r1": rev_dem_id, "r3": rev_rest_id},
                )

                # Absolute local path MUST be rejected by ck_ls_tasset_integrity
                with pytest.raises(IntegrityError):
                    async with conn.begin_nested():
                        await conn.execute(
                            text(
                                """
                                INSERT INTO landslide.landslide_terrain_assets (
                                    asset_id, run_id, source_dataset_id, source_revision_id,
                                    asset_role, factor_id, file_format, logical_artifact_name,
                                    sha256_digest, algorithm_version, source_crs, processing_crs,
                                    resolution_m, unit, scientific_classification,
                                    license_text, attribution, byte_size
                                ) VALUES (
                                    'ls3-bad-path', 'ls3-run-rize-1', 'ls3_test_cop_glo30', CAST(:r1 AS uuid),
                                    'DERIVED_COG', 'slope_deg', 'COG', 'C:\\Users\\secret\\slope.tif',
                                    :h1, 'ls3-v1.0', 'EPSG:4326', 'EPSG:32637',
                                    30.0, 'degrees', 'TOPOGRAPHIC_CONDITIONING',
                                    'Copernicus', 'DLR', 1024
                                )
                                """
                            ),
                            {"r1": rev_dem_id, "h1": "c" * 64},
                        )

                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_terrain_assets (
                            asset_id, run_id, source_dataset_id, source_revision_id,
                            asset_role, factor_id, file_format, logical_artifact_name,
                            sha256_digest, algorithm_version, source_crs, processing_crs,
                            resolution_m, unit, scientific_classification,
                            license_text, attribution, byte_size
                        ) VALUES (
                            'ls3-asset-slope-1', 'ls3-run-rize-1', 'ls3_test_cop_glo30', CAST(:r1 AS uuid),
                            'DERIVED_COG', 'slope_deg', 'COG', 'rize_ebs_pilot_v1/slope_deg_30m.cog.tif',
                            :h1, 'ls3-v1.0', 'EPSG:4326', 'EPSG:32637',
                            30.0, 'degrees', 'TOPOGRAPHIC_CONDITIONING',
                            'Copernicus DEM Licence', 'DLR/Airbus', 2048000
                        ) ON CONFLICT (asset_id) DO NOTHING
                        """
                    ),
                    {"r1": rev_dem_id, "h1": "d" * 64},
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_slope_units (
                            unit_id, run_id, pilot_id, delineation_method,
                            area_km2, pixel_count, slope_mean_deg, aspect_circular_variance, geom
                        ) VALUES
                        (
                            'ls3-su-1', 'ls3-run-rize-1', 'rize_ebs_pilot_v1',
                            'WATERSHED_DIVIDE_VALLEY_SIDE_HALF_BASIN', 0.25, 278, 24.5, 0.18,
                            ST_Multi(ST_GeomFromText('POLYGON((40.76 40.94, 40.77 40.94, 40.77 40.95, 40.76 40.95, 40.76 40.94))', 4326))
                        ),
                        (
                            'ls3-su-restricted', 'ls3-run-restricted', 'rize_ebs_pilot_v1',
                            'WATERSHED_DIVIDE_VALLEY_SIDE_HALF_BASIN', 0.25, 278, 24.5, 0.18,
                            ST_Multi(ST_GeomFromText('POLYGON((40.78 40.94, 40.79 40.94, 40.79 40.95, 40.78 40.95, 40.78 40.94))', 4326))
                        ) ON CONFLICT (unit_id) DO NOTHING
                        """
                    )
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_inventory_records (
                            record_id, source_dataset_id, source_revision_id,
                            data_origin, license_status, occurrence_date_precision, geometry_precision
                        ) VALUES (
                            'ls3-rec-1', 'ls3_test_zenodo_inv', CAST(:r2 AS uuid),
                            'OBSERVED', 'OPEN_VERIFIED', 'UNKNOWN', 'EXACT_FOOTPRINT'
                        ) ON CONFLICT (record_id) DO NOTHING
                        """
                    ),
                    {"r2": rev_inv_id},
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_inventory_terrain_features (
                            feature_id, record_id, run_id, coverage_status,
                            terrain_coverage_fraction, valid_pixel_count, insufficient_pixel_support,
                            elevation_mean_m, slope_mean_deg, soilgrids_native_resolution_m
                        ) VALUES (
                            'ls3-tf-1', 'ls3-rec-1', 'ls3-run-rize-1', 'IN_PILOT_COVERAGE',
                            1.0, 12, FALSE, 640.5, 28.2, 250
                        ) ON CONFLICT (feature_id) DO NOTHING
                        """
                    )
                )
                await conn.execute(
                    text(
                        """
                        INSERT INTO landslide.landslide_terrain_quality (
                            quality_id, run_id, source_dataset_id, source_revision_id,
                            check_name, status
                        ) VALUES (
                            'ls3-tq-1', 'ls3-run-rize-1', 'ls3_test_cop_glo30', CAST(:r1 AS uuid),
                            'synthetic_surface_verification', 'PASS'
                        ) ON CONFLICT (quality_id) DO NOTHING
                        """
                    ),
                    {"r1": rev_dem_id},
                )

            # Query via read-only afet360_app role
            app = create_app(Settings(env="test", database_url=SecretStr(runtime_url)))
            async with app.router.lifespan_context(app):
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(
                    transport=transport, base_url="http://localhost"
                ) as ac:
                    assert (await ac.get("/api/v1/landslide/terrain/assets")).json()[
                        "record_count"
                    ] == 1
                    assert (
                        await ac.get(
                            "/api/v1/landslide/terrain/assets/ls3-asset-slope-1"
                        )
                    ).status_code == 200
                    assert (await ac.get("/api/v1/landslide/terrain/coverage")).json()[
                        "record_count"
                    ] == 1
                    assert (await ac.get("/api/v1/landslide/terrain/quality")).json()[
                        "record_count"
                    ] == 1
                    assert (
                        await ac.get("/api/v1/landslide/terrain/slope-units")
                    ).json()["record_count"] == 1
                    assert (
                        await ac.get("/api/v1/landslide/terrain/slope-units/ls3-su-1")
                    ).status_code == 200
                    assert (
                        await ac.get(
                            "/api/v1/landslide/terrain/slope-units/ls3-su-restricted"
                        )
                    ).status_code == 404
                    tf_resp = await ac.get(
                        "/api/v1/landslide/inventory/ls3-rec-1/terrain"
                    )
                    assert tf_resp.status_code == 200
                    assert (
                        tf_resp.json()["data"]["soilgrids_native_resolution_m"] == 250
                    )
        finally:
            await engine.dispose()

    with isolated_database() as (urls, _owner, _runtime):
        asyncio.run(_run(urls.owner, urls.runtime))
