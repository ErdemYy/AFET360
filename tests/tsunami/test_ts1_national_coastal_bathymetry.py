"""TSUNAMI-1: Coastal Geography, Geodesic Length/Area, 7 Marine Systems, 12-Gate Synthetic Raster QA,
GEBCO-EMODnet Comparison, Acquisition Budget, Manifest/Checksum, Migration & 25-GET API Tests.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
import numpy as np
from pydantic import SecretStr
import pytest
from shapely.geometry import LineString, MultiPolygon, Polygon, box  # type: ignore[import-untyped]
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection
from afet360_api.tsunami.acquisition import (
    BudgetExceededError,
    TransferLedgerEntry,
    TsunamiBudgetLedger,
    compute_file_sha256,
)
from afet360_api.tsunami.coastal_geography import (
    build_coastal_research_buffers,
    classify_province_boundaries,
    compute_9_metric_coverage_record,
    geodesic_area_km2,
    geodesic_length_km,
    reconcile_provisional_coastal_provinces,
)
from afet360_api.tsunami.raster_qa import (
    INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION,
    NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL,
    compare_bathymetry_arrays_common_support,
    compute_grid_fingerprint,
    evaluate_nearshore_strait_adequacy,
    geodesic_degree_grid_spacing_m,
    run_12_gate_raster_qa,
)


class _EmptyResult:
    def scalar_one(self) -> int:
        return 0

    def mappings(self) -> _EmptyResult:
        return self

    def all(self) -> list[dict[str, Any]]:
        return []


class _EmptyDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> _EmptyResult:
        return _EmptyResult()


class _BrokenDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> Any:
        raise OperationalError("SELECT 1", {}, Exception("simulated DB down"))


def _make_client(conn_override: Any) -> TestClient:
    settings = Settings.model_validate(
        {
            "env": "development",
            "database_url": SecretStr(
                "postgresql+psycopg://afet360_app:test_pass@127.0.0.1:5432/afet360"
            ),
            "cors_origins": ["http://127.0.0.1:3000"],
        }
    )
    app = create_app(settings)

    async def _dep() -> Any:
        yield conn_override

    app.dependency_overrides[operational_connection] = _dep
    return TestClient(app, base_url="http://127.0.0.1")


def test_ts1_geodesic_length_area_and_coastal_boundary_separation() -> None:
    # 1x1 deg square near 40N: ~85 km E-W x ~111 km N-S -> ~9,400 km^2
    sq = box(28.0, 40.0, 29.0, 41.0)
    area = geodesic_area_km2(sq)
    assert 9000.0 < area < 9800.0
    line_len = geodesic_length_km(LineString([(28.0, 40.0), (29.0, 40.0)]))
    assert 82.0 < line_len < 88.0

    # Degree grid spacing is latitude-dependent (not fixed meter)
    ew_36, ns_36 = geodesic_degree_grid_spacing_m(36.0, 15.0 / 3600.0, 15.0 / 3600.0)
    ew_42, ns_42 = geodesic_degree_grid_spacing_m(42.0, 15.0 / 3600.0, 15.0 / 3600.0)
    assert ew_36 > ew_42  # narrower E-W spacing at higher latitude
    assert abs(ns_36 - ns_42) < 5.0

    # Synthetic 2-province test: coastal province (with detached island) vs interior province
    prov_coastal = {
        "province_code": "TR-34",
        "province_name": "Istanbul",
        "geometry": MultiPolygon(
            [
                Polygon([(28.5, 41.0), (29.5, 41.0), (29.5, 41.2), (28.5, 41.2)]),
                Polygon(
                    [(29.05, 40.86), (29.10, 40.86), (29.10, 40.89), (29.05, 40.89)]
                ),
            ]
        ),
    }
    prov_interior = {
        "province_code": "TR-06",
        "province_name": "Ankara",
        "geometry": MultiPolygon(
            [Polygon([(32.0, 39.5), (33.0, 39.5), (33.0, 40.2), (32.0, 40.2)])]
        ),
    }
    coast_line = LineString([(28.5, 41.2), (29.5, 41.2), (29.08, 40.88)])
    res = classify_province_boundaries([prov_coastal, prov_interior], coast_line, None)
    assert res["verified_coastal_province_count"] == 1
    assert res["verified_coastal_province_codes"] == ["TR-34"]
    assert res["verified_interior_province_count"] == 1

    # Province full perimeter MUST exceed marine coastline (never equate full perimeter to coast)
    tr34 = next(p for p in res["provinces"] if p["province_code"] == "TR-34")
    assert tr34["marine_coastline_total_km"] < tr34["full_admin_perimeter_km"]
    assert tr34["boundary_breakdown_km"]["ISLAND_COASTLINE"] > 0.0
    assert tr34["boundary_breakdown_km"]["STRAIT_COASTLINE"] > 0.0

    # Reconciliation exposes discrepancies transparently
    rec = reconcile_provisional_coastal_provinces(
        ("TR-34", "TR-35"), ["TR-34", "TR-07"]
    )
    assert rec["reconciliation_status"] == "GEOMETRICALLY_RECONCILED_WITH_DISCREPANCIES"
    assert rec["in_provisional_only"] == ["TR-35"]
    assert rec["in_verified_geometric_only"] == ["TR-07"]
    assert rec["discrepancies_hidden"] is False

    # Research coastal buffers are strictly NOT inundation or evacuation zones
    bufs = build_coastal_research_buffers(coast_line, (1.0, 5.0, 10.0))
    assert len(bufs) == 3
    assert all(b["is_tsunami_inundation_boundary"] is False for b in bufs)
    assert all(b["is_official_evacuation_zone"] is False for b in bufs)


def test_ts1_12_gate_synthetic_raster_qa_fault_injection() -> None:
    clean_arr = np.full((10, 10), -100.0, dtype=np.float32)
    clean_t = (0.004, 0.0, 26.0, 0.0, -0.004, 41.0)
    clean_res = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            clean_arr,
            transform_6=clean_t,
            crs="EPSG:4326",
            nodata=-99999.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
            sign_convention="SIGNED_ELEVATION_NEGATIVE_UNDERWATER",
        )
    }
    assert len(clean_res) == 12
    assert all(st == "PASS" for st in clean_res.values())

    # 1. Inverted latitude axis (e > 0)
    inv_res = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            clean_arr,
            transform_6=(0.004, 0.0, 26.0, 0.0, 0.004, 41.0),
            crs="EPSG:4326",
            nodata=-99999.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
        )
    }
    assert inv_res["INVERTED_LATITUDE_AXIS"] == "FAIL"

    # 2. Invalid affine transform (a <= 0)
    bad_t = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            clean_arr,
            transform_6=(0.0, 0.0, 26.0, 0.0, -0.004, 41.0),
            crs="EPSG:4326",
            nodata=-99999.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
        )
    }
    assert bad_t["INVALID_AFFINE_TRANSFORM"] == "FAIL"

    # 3. Half-pixel offset
    hp_res = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            clean_arr,
            transform_6=(0.01, 0.0, 26.005, 0.0, -0.01, 41.005),
            crs="EPSG:4326",
            nodata=-99999.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
            expected_origin_alignment_mod=(26.0, 41.0),
        )
    }
    assert hp_res["HALF_PIXEL_OFFSET"] == "FAIL"

    # 4. NoData == 0.0 confusion
    nd0 = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            clean_arr,
            transform_6=clean_t,
            crs="EPSG:4326",
            nodata=0.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
        )
    }
    assert nd0["NODATA_ZERO_CONFUSION"] == "FAIL"

    # 5. Bathymetry sign flip
    pos_bathy = np.full((10, 10), 250.0, dtype=np.float32)
    sgn_res = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            pos_bathy,
            transform_6=clean_t,
            crs="EPSG:4326",
            nodata=-99999.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
            sign_convention="SIGNED_ELEVATION_NEGATIVE_UNDERWATER",
        )
    }
    assert sgn_res["BATHYMETRY_SIGN_CONVENTION_ERROR"] == "FAIL"

    # 6. NaN / Inf values
    nan_arr = clean_arr.copy()
    nan_arr[0, 0] = math.nan
    nan_res = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            nan_arr,
            transform_6=clean_t,
            crs="EPSG:4326",
            nodata=-99999.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
        )
    }
    assert nan_res["NAN_OR_INF_VALUES"] == "FAIL"

    # 7. Invalid CRS
    crs_res = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            clean_arr,
            transform_6=clean_t,
            crs=None,
            nodata=-99999.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
        )
    }
    assert crs_res["INVALID_OR_MISSING_CRS"] == "FAIL"

    # 8 & 9. Disconnected & Overlapping tiles
    tile_gap = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            clean_arr,
            transform_6=clean_t,
            crs="EPSG:4326",
            nodata=-99999.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
            tile_bounds=[(26.0, 38.0, 27.0, 39.0), (28.0, 38.0, 29.0, 39.0)],
        )
    }
    assert tile_gap["DISCONNECTED_TILES"] == "FAIL"

    tile_ovl = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            clean_arr,
            transform_6=clean_t,
            crs="EPSG:4326",
            nodata=-99999.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
            tile_bounds=[(26.0, 38.0, 27.5, 39.0), (27.0, 38.0, 28.0, 39.0)],
        )
    }
    assert tile_ovl["OVERLAPPING_TILES"] == "FAIL"

    # 10. Wrong vertical unit
    unit_res = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            clean_arr,
            transform_6=clean_t,
            crs="EPSG:4326",
            nodata=-99999.0,
            unit="feet",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
        )
    }
    assert unit_res["WRONG_VERTICAL_UNIT"] == "FAIL"

    # 11. Vertical datum mismatch
    vd_res = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            clean_arr,
            transform_6=clean_t,
            crs="EPSG:4326",
            nodata=-99999.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
            target_datum="EGM2008_ORTHOMETRIC",
        )
    }
    assert vd_res["VERTICAL_DATUM_MISMATCH"] == "FAIL"

    # 12. Coastline mask inconsistency
    land_mask = np.ones((10, 10), dtype=bool)
    cm_res = {
        c.check_id: c.status
        for c in run_12_gate_raster_qa(
            clean_arr,  # -100 m marked as land!
            transform_6=clean_t,
            crs="EPSG:4326",
            nodata=-99999.0,
            unit="m",
            vertical_datum="MEAN_SEA_LEVEL_MSL",
            land_mask=land_mask,
        )
    }
    assert cm_res["COASTLINE_MASK_INCONSISTENCY"] == "FAIL"


def test_ts1_bathymetry_comparison_nearshore_and_coverage_metrics() -> None:
    g = np.array([[-20.0, -300.0], [-45.0, -500.0]], dtype=np.float32)
    e = np.array([[-18.0, -295.0], [-42.0, -510.0]], dtype=np.float32)
    cmp = compare_bathymetry_arrays_common_support(
        g,
        e,
        cell_area_km2=0.01,
        gebco_datum="MEAN_SEA_LEVEL_MSL",
        emodnet_datum="CHART_DATUM_LAT",
    )
    assert cmp["comparison_mode"] == "LIMITED_UNTRANSFORMED_RESEARCH_COMPARISON"
    assert cmp["datum_compatible"] is False
    assert cmp["is_independent_ground_truth_validation"] is False
    assert cmp["high_res_treated_as_absolute_truth"] is False
    assert cmp["resampling_is_true_downscaling"] is False
    assert (
        cmp["seamless_inundation_readiness"]
        == NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL
    )

    adeq = evaluate_nearshore_strait_adequacy("Bosphorus GEBCO", 700.0, 349.0)
    assert adeq["adequacy_status"] == INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION
    assert adeq["harbor_and_inundation_ready"] is False

    cov = compute_9_metric_coverage_record(
        unit_id="TR-34",
        unit_type="PROVINCE",
        total_area_km2=5400.0,
        total_coastline_km=300.0,
        verified_coastline_km=300.0,
        gebco_covered_area_km2=5400.0,
        emodnet_covered_area_km2=5400.0,
        dem_covered_area_km2=5400.0,
        common_support_area_km2=5400.0,
        high_res_nearshore_area_km2=0.0,
        vertical_datum_verified_area_km2=0.0,
    )
    assert len(cov["metrics"]) == 9
    assert cov["missing_data_classified_as_zero_hazard"] is False
    assert cov["pilot_generalized_to_national"] is False
    assert cov["metrics"]["scientific_simulation_readiness"]["numerator"] == 0.0


def test_ts1_acquisition_budget_and_checksum_enforcement(tmp_path: Path) -> None:
    ledger = TsunamiBudgetLedger(
        tmp_path / "ledger.json",
        tmp_path,
        limits={
            "smoke": 1000,
            "coastline": 1000,
            "gebco": 2000,
            "emodnet": 3000,
            "copernicus_dem": 4000,
            "total_transfer": 5000,
            "new_disk": 10_000,
        },
    )
    # Failed/retry transfer MUST be counted in budget totals
    ledger.record(
        TransferLedgerEntry(
            timestamp_utc="2026-12-28T12:00:00+00:00",
            category="gebco",
            url="https://example.org/gebco.nc",
            bytes_transferred=1500,
            status="FAILED_RETRYABLE",
        )
    )
    assert ledger.category_bytes("gebco") == 1500
    assert ledger.summary()["failed_or_retry_bytes"] == 1500
    with pytest.raises(BudgetExceededError):
        ledger.check_budget_before_transfer("gebco", 600)

    # Checksum & grid fingerprint determinism
    sample = tmp_path / "sample.bin"
    sample.write_bytes(b"AFET360-TSUNAMI-1")
    sha1, sz1 = compute_file_sha256(sample)
    sha2, sz2 = compute_file_sha256(sample)
    assert sha1 == sha2 and len(sha1) == 64 and sz1 == sz2 == 17

    fp1 = compute_grid_fingerprint(
        "EPSG:4326", 100, 100, (0.01, 0.0, 26.0, 0.0, -0.01, 41.0)
    )
    fp2 = compute_grid_fingerprint(
        "EPSG:4326", 100, 100, (0.01, 0.0, 26.0, 0.0, -0.01, 41.0)
    )
    assert fp1 == fp2 and len(fp1) == 24


def test_ts1_25_api_routes_empty_503_422_and_migration_integrity() -> None:
    ts1_new_paths = [
        "/api/v1/tsunami/coastal-provinces",
        "/api/v1/tsunami/coastal-segments",
        "/api/v1/tsunami/marine-systems",
        "/api/v1/tsunami/coastline-summary",
        "/api/v1/tsunami/national-coverage",
        "/api/v1/tsunami/bathymetry/catalog",
        "/api/v1/tsunami/rasters",
        "/api/v1/tsunami/dem-tiles",
        "/api/v1/tsunami/grid-supports",
        "/api/v1/tsunami/coastal-profiles",
        "/api/v1/tsunami/bathymetry/comparisons",
        "/api/v1/tsunami/vertical-datums",
        "/api/v1/tsunami/nearshore-adequacy",
        "/api/v1/tsunami/scientific-readiness",
    ]
    with _make_client(_EmptyDbConn()) as client:
        for path in ts1_new_paths:
            resp = client.get(path)
            assert resp.status_code == 200, f"{path} returned {resp.status_code}"
            body = resp.json()
            assert body["database_status"] == "CONNECTED_EMPTY"
            assert body["model_status"] == "MODEL_NOT_TRAINED"
            assert body["official_tsunami_warning"] is False

        # 422 validation checks
        assert (
            client.get("/api/v1/tsunami/coastal-segments?bbox=bad").status_code == 422
        )
        assert (
            client.get("/api/v1/tsunami/coastal-segments?bbox=30,40,25,42").status_code
            == 422
        )
        assert (
            client.get(
                "/api/v1/tsunami/coastal-segments?segment_class=FAKE"
            ).status_code
            == 422
        )
        assert (
            client.get("/api/v1/tsunami/national-coverage?unit_type=FAKE").status_code
            == 422
        )

    with _make_client(_BrokenDbConn()) as broken:
        for path in ts1_new_paths:
            assert broken.get(path).status_code == 503

    # Additive migration SQL integrity
    root = Path(__file__).resolve().parents[2]
    py_text = (
        root
        / "infrastructure"
        / "alembic"
        / "versions"
        / "ts_0003_ts1_coastal_bathymetry.py"
    ).read_text(encoding="utf-8")
    sql_text = (
        root
        / "infrastructure"
        / "alembic"
        / "versions"
        / "ts_0003_ts1_coastal_bathymetry.sql"
    ).read_text(encoding="utf-8")
    assert 'revision = "ts_0003_ts1_coastal_bathymetry"' in py_text
    assert 'down_revision = "ts_0002_ts0r_hardening"' in py_text
    sql_non_comment = "\n".join(
        line for line in sql_text.splitlines() if not line.lstrip().startswith("--")
    )
    assert "BYTEA" not in sql_non_comment.upper()
    assert sql_text.count("CREATE TABLE IF NOT EXISTS tsunami.") == 10
    assert "GRANT SELECT ON" in sql_text
    assert "GRANT INSERT" not in sql_text.upper()
