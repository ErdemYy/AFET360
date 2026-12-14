"""Targeted FL-1 unit, analytical terrain, topology, acquisition, and API tests."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from shapely.geometry import Polygon  # type: ignore[import-untyped]

from afet360_api.flood.acquisition import (
    AcquisitionBudget,
    BudgetExceededError,
    SecurityPolicyError,
    check_free_disk,
    validate_https_url,
)
from afet360_api.flood.contracts import (
    OFFICIAL_TURKEY_BASINS,
    PILOT_BASINS,
    AuthorityStatus,
    CapabilityState,
)
from afet360_api.flood.geography import (
    HydroNode,
    ProvinceRecord,
    compute_equal_area_km2,
    compute_geodesic_area_km2,
    compute_spatial_crosswalk,
    ensure_multipolygon,
    validate_hydrological_topology,
    validate_provinces,
)
from afet360_api.flood.terrain import (
    TerrainParameters,
    derive_hydrological_terrain,
    make_synthetic_depression_valley,
    make_synthetic_nodata_barrier,
    make_synthetic_uniform_slope,
    make_synthetic_v_valley,
)
from afet360_api.flood.routes import router as flood_router


# ---------------------------------------------------------------------------
# 1. Geographic Contracts & Crosswalk Tests
# ---------------------------------------------------------------------------


def test_official_basin_registry_has_25_unique_basins() -> None:
    assert len(OFFICIAL_TURKEY_BASINS) == 25
    codes = [b.official_basin_code for b in OFFICIAL_TURKEY_BASINS]
    assert len(set(codes)) == 25
    assert all(
        b.authority_status == AuthorityStatus.OFFICIAL_METADATA_ONLY
        for b in OFFICIAL_TURKEY_BASINS
    )
    transboundary = [
        b for b in OFFICIAL_TURKEY_BASINS if "TRANSBOUNDARY" in b.transboundary_status
    ]
    assert len(transboundary) == 5


def test_pilot_basins_frozen_and_pilot4_holdout_protected() -> None:
    assert len(PILOT_BASINS) == 4
    p4 = [p for p in PILOT_BASINS if p.pilot_id == "pilot-04-lower-seyhan"][0]
    assert p4.holdout_protected is True


def test_geodesic_vs_equal_area_positive_and_close() -> None:
    # ~1 deg x 1 deg square in central Türkiye
    poly = Polygon(
        [(32.0, 39.0), (33.0, 39.0), (33.0, 40.0), (32.0, 40.0), (32.0, 39.0)]
    )
    g_area = compute_geodesic_area_km2(poly)
    l_area = compute_equal_area_km2(poly)
    assert 9000.0 < g_area < 10000.0
    assert abs(g_area - l_area) / g_area < 0.01


def test_ensure_multipolygon_repairs_bowtie_and_records_repair() -> None:
    bowtie = Polygon(
        [(30.0, 38.0), (31.0, 39.0), (31.0, 38.0), (30.0, 39.0), (30.0, 38.0)]
    )
    mp, status, notes = ensure_multipolygon(bowtie)
    assert mp.is_valid and not mp.is_empty
    assert status.value == "REPAIRED"
    assert notes


def test_many_to_many_crosswalk_does_not_force_100_percent() -> None:
    p1 = Polygon([(32.0, 39.0), (33.0, 39.0), (33.0, 40.0), (32.0, 40.0), (32.0, 39.0)])
    # Target covers only half of p1
    b1 = Polygon([(32.0, 39.0), (32.5, 39.0), (32.5, 40.0), (32.0, 40.0), (32.0, 39.0)])
    links = compute_spatial_crosswalk(
        [("06", p1)],
        [("1001", b1)],
        authority_status=AuthorityStatus.APPROXIMATE_CROSSWALK,
    )
    assert len(links) == 1
    assert 0.48 < links[0].source_area_fraction < 0.52
    assert links[0].target_area_fraction == pytest.approx(1.0, abs=1e-3)


def test_validate_provinces_rejects_incomplete_count() -> None:
    poly = Polygon(
        [(32.0, 39.0), (32.5, 39.0), (32.5, 39.5), (32.0, 39.5), (32.0, 39.0)]
    )
    mp, st, notes = ensure_multipolygon(poly)
    rec = ProvinceRecord(
        province_id="tr-prov-06",
        province_code="06",
        province_name_tr="Ankara",
        province_name_en="Ankara",
        source="fixture",
        source_feature_id="f1",
        source_version="v1",
        geometry=mp,
        bounding_box=mp.bounds,  # type: ignore[arg-type]
        area_km2_geodesic=compute_geodesic_area_km2(mp),
        area_km2_laea=compute_equal_area_km2(mp),
        coordinate_reference_system="EPSG:4326",
        geometry_quality_status=st,
        repair_notes=notes,
        license="TEST",
        authority_status=AuthorityStatus.NON_AUTHORITATIVE_OPEN,
    )
    rep = validate_provinces([rec])
    assert rep.passed is False
    assert rep.province_count == 1


# ---------------------------------------------------------------------------
# 2. Hydrological Network Topology Tests
# ---------------------------------------------------------------------------


def test_topology_detects_cycle_and_self_reference() -> None:
    nodes = [
        HydroNode(1, 2, 1, 10, 10.0, 10.0, 0, 0),
        HydroNode(2, 1, 1, 11, 10.0, 20.0, 0, 0),  # cycle 1 <-> 2
        HydroNode(3, 3, 3, 12, 5.0, 5.0, 0, 0),  # self-reference
    ]
    rep = validate_hydrological_topology(nodes)
    assert rep.passed is False
    assert rep.cycle_count >= 1
    assert rep.self_reference_count == 1


def test_topology_valid_dag_with_coastal_and_endorheic_outlets() -> None:
    nodes = [
        HydroNode(10, 20, 20, 101, 50.0, 50.0, 0, 0),
        HydroNode(20, 0, 20, 100, 60.0, 110.0, 0, 1),  # coastal outlet
        HydroNode(30, 0, 30, 200, 40.0, 40.0, 2, 0),  # endorheic outlet
    ]
    rep = validate_hydrological_topology(nodes)
    assert rep.passed is True
    assert rep.coastal_outlet_count == 1
    assert rep.endorheic_outlet_count == 1
    assert rep.connected_components == 2


# ---------------------------------------------------------------------------
# 3. Analytical Hydrological Terrain Conditioning Tests (SYNTHETIC FIXTURES)
# ---------------------------------------------------------------------------


def test_uniform_slope_direction_and_horn_slope() -> None:
    dem = make_synthetic_uniform_slope(rows=15, cols=15, cell_m=30.0)
    res = derive_hydrological_terrain(
        dem, TerrainParameters(cell_size_m=30.0, stream_area_threshold_km2=0.005)
    )
    # 10% grade -> atan(0.10) ~= 5.7106 degrees
    center_slope = float(res.slope_deg[7, 7])
    assert center_slope == pytest.approx(math.degrees(math.atan(0.10)), abs=0.05)
    # Slopes down toward east (higher col index -> D8 code 1)
    assert int(res.flow_direction[7, 7]) == 1
    assert res.diagnostics["depression_filled_cells"] == 0


def test_v_valley_hand_is_zero_on_channel_and_positive_on_hillslopes() -> None:
    dem = make_synthetic_v_valley(rows=21, cols=21, cell_m=30.0)
    res = derive_hydrological_terrain(
        dem, TerrainParameters(cell_size_m=30.0, stream_area_threshold_km2=0.015)
    )
    mid = 10
    assert res.drainage_network[18, mid] == 1
    assert float(res.hand_m[18, mid]) == pytest.approx(0.0, abs=1e-4)
    # Hillslope cell 4 cells away from valley center: 4 * 0.20 * 30 = 24 m above channel
    assert float(res.hand_m[15, mid + 4]) > 20.0
    assert float(res.distance_to_river_m[18, mid]) == 0.0
    assert float(res.distance_to_river_m[15, mid + 4]) > 90.0
    # TWI higher in valley channel than on steep hillslope
    assert float(res.twi[18, mid]) > float(res.twi[15, mid + 4])


def test_interior_depression_filled_by_priority_flood() -> None:
    dem = make_synthetic_depression_valley(rows=21, cols=21, cell_m=30.0)
    res = derive_hydrological_terrain(
        dem, TerrainParameters(cell_size_m=30.0, stream_area_threshold_km2=0.015)
    )
    assert res.diagnostics["depression_filled_cells"] >= 9
    # Flow must pass through filled depression to southern outlet
    assert int(res.flow_accumulation_cells[20, 10]) > 150


def test_nodata_barrier_propagates_nan_cleanly() -> None:
    dem = make_synthetic_nodata_barrier(rows=21, cols=21, cell_m=30.0)
    res = derive_hydrological_terrain(
        dem, TerrainParameters(cell_size_m=30.0, stream_area_threshold_km2=0.01)
    )
    assert np.all(np.isnan(res.hand_m[10, :]))
    assert np.all(np.isnan(res.twi[10, :]))
    assert np.all(res.flow_direction[10, :] == 255)


def test_flat_terrain_twi_clamps_slope_without_inf_or_zero_corruption() -> None:
    dem = np.full((11, 11), 50.0, dtype=np.float32)
    res = derive_hydrological_terrain(
        dem, TerrainParameters(cell_size_m=30.0, stream_area_threshold_km2=0.01)
    )
    assert res.diagnostics["twi_flat_clamped_cells"] == 121
    assert np.all(np.isfinite(res.twi))


# ---------------------------------------------------------------------------
# 4. Acquisition Security & Budget Guard Tests
# ---------------------------------------------------------------------------


def test_acquisition_rejects_http_and_unlisted_hosts() -> None:
    with pytest.raises(SecurityPolicyError):
        validate_https_url("http://copernicus-dem-30m.s3.amazonaws.com/tile.tif")
    with pytest.raises(SecurityPolicyError):
        validate_https_url("https://evil.example.com/data.zip")
    assert validate_https_url(
        "https://data.hydrosheds.org/file/HydroBASINS/standard/hybas_eu_lev06_v1c.zip"
    )


def test_acquisition_free_disk_guard_fails_closed(tmp_path: Path) -> None:
    with pytest.raises(BudgetExceededError):
        check_free_disk(tmp_path, min_free_bytes=10**18)
    assert AcquisitionBudget().max_transfer_bytes == 2 * 1024 * 1024 * 1024


# ---------------------------------------------------------------------------
# 5. Read-Only Flood API Foundation & Fail-Closed Tests
# ---------------------------------------------------------------------------


def test_flood_api_capabilities_and_fail_closed_contracts() -> None:
    app = FastAPI()
    app.include_router(flood_router)
    client = TestClient(app, base_url="http://localhost")

    r_cap = client.get("/api/v1/flood/capabilities")
    assert r_cap.status_code == 200
    body = r_cap.json()
    assert body["module"] == "flood"
    assert body["is_official_warning"] is False
    caps = {c["capability"]: c["state"] for c in body["data"]["capabilities"]}
    assert caps["official_25_basin_metadata"] == CapabilityState.AVAILABLE.value
    assert caps["flood_susceptibility_model"] == CapabilityState.NOT_AVAILABLE.value
    assert (
        caps["hydrological_discharge_forecast"] == CapabilityState.NOT_AVAILABLE.value
    )

    r_basins = client.get("/api/v1/flood/geography/basins")
    assert r_basins.status_code == 200
    assert r_basins.json()["data"]["total"] == 25

    r_pilots = client.get("/api/v1/flood/geography/pilot-areas")
    assert r_pilots.status_code == 200
    assert r_pilots.json()["data"]["total"] == 4

    r_layers = client.get("/api/v1/flood/map/layers")
    assert r_layers.status_code == 200
    assert len(r_layers.json()["data"]["layers"]) == 4

    # Invalid bbox must fail closed with 422
    r_bad = client.get("/api/v1/flood/geography/provinces?bbox=0,0,50,50")
    assert r_bad.status_code == 422

    # Unknown basin returns 404
    r_404 = client.get("/api/v1/flood/geography/basins/nonexistent")
    assert r_404.status_code == 404


def test_flood_migration_sql_contract_and_security_grants() -> None:
    root = Path(__file__).resolve().parents[2]
    mig_py = (
        root / "infrastructure/alembic/versions/0011_flood_geography.py"
    ).read_text(encoding="utf-8")
    mig_sql = (
        root / "infrastructure/alembic/versions/0011_flood_geography_foundation.sql"
    ).read_text(encoding="utf-8")

    assert 'revision = "fl_0001_flood_geography"' in mig_py
    assert 'down_revision = "0010_terrain_raster_foundation"' in mig_py
    for tbl in (
        "flood.flood_geographic_ingestion_runs",
        "flood.flood_provinces",
        "flood.flood_basin_registry",
        "flood.flood_basins",
        "flood.flood_river_reaches",
        "flood.flood_geographic_crosswalk",
        "flood.flood_pilot_areas",
        "flood.flood_terrain_assets",
    ):
        assert f"CREATE TABLE {tbl}" in mig_sql
    assert "USING GIST (geom)" in mig_sql
    assert "ST_IsValid(geom)" in mig_sql
    assert "GRANT SELECT ON ALL TABLES IN SCHEMA flood TO afet360_app;" in mig_sql


def test_flood_api_never_exposes_absolute_local_paths() -> None:
    app = FastAPI()
    app.include_router(flood_router)
    client = TestClient(app, base_url="http://localhost")
    for ep in ("/api/v1/flood/terrain/assets", "/api/v1/flood/geography/overview"):
        txt = client.get(ep).text
        assert "C:\\Users" not in txt
        assert "C:/Users" not in txt
        assert "/home/" not in txt
