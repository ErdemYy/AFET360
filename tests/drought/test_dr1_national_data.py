"""DROUGHT-1: Comprehensive Tests for Resumable Acquisition, Budget/Zip Safety,
ERA5-Land Monthly Unit/Physics QA, Geometry QA, Crosswalk Conservation,
Window-Specific Readiness, Station-Grid Comparison & 33 Read-Only APIs.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
import zipfile

from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest
from shapely.geometry import Polygon, box
from sqlalchemy.exc import OperationalError

from afet360_api.config import Settings
from afet360_api.drought.acquisition import (
    DROUGHT1_MAX_TOTAL_BYTES,
    DROUGHT1_SMOKE_GATE_BYTES,
    Drought1AssetRecord,
    Drought1TransferLedger,
    check_duplicate_request,
    safe_extract_zip,
    streaming_sha256,
    verify_magic_signature,
)
from afet360_api.drought.national_data import (
    compute_area_conserving_crosswalk,
    compute_station_grid_comparison,
    convert_era5_land_monthly_value,
    days_in_calendar_month,
    evaluate_monthly_window_readiness,
    geodesic_area_km2,
    validate_and_normalize_polygon,
)
from afet360_api.main import create_app
from afet360_api.operational.routes import operational_connection


class _EmptyResult:
    def scalar_one(self) -> int:
        return 0

    def mappings(self) -> _EmptyResult:
        return self

    def __iter__(self) -> Any:
        return iter([])

    def first(self) -> None:
        return None


class _EmptyDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> _EmptyResult:
        return _EmptyResult()


class _BrokenDbConn:
    async def execute(self, *_args: Any, **_kwargs: Any) -> Any:
        raise OperationalError("SELECT 1", {}, Exception("simulated DB down"))


def test_dr1_resumable_budget_duplicate_sha256_and_zip_safety(tmp_path: Path) -> None:
    ledger = Drought1TransferLedger()
    assert ledger.separate_from_met3_era5_ledger is True
    assert ledger.max_total_bytes == DROUGHT1_MAX_TOTAL_BYTES
    assert ledger.smoke_gate_bytes == DROUGHT1_SMOKE_GATE_BYTES

    # Smoke gate blocks >50 MiB before smoke_gate_passed
    with pytest.raises(ValueError, match="50 MiB smoke gate"):
        ledger.record_bytes(
            asset_id="big_smoke",
            category="era5_land_monthly",
            num_bytes=51 * 1024 * 1024,
        )

    # Record retry/failed bytes accounting & hard 500 MiB cap
    ledger = ledger.record_bytes(
        asset_id="smoke_1",
        category="era5_land_monthly",
        num_bytes=1024,
        is_retry_or_failed=True,
    )
    assert ledger.retry_failed_bytes == 1024
    ledger = ledger.model_copy(update={"smoke_gate_passed": True})
    with pytest.raises(ValueError, match="500 MiB hard transfer cap"):
        ledger.record_bytes(
            asset_id="too_big",
            category="era5_land_monthly",
            num_bytes=500 * 1024 * 1024,
        )

    # Duplicate request prevention for VERIFIED_COMPLETE & QUEUED
    assets = {
        "a1": Drought1AssetRecord(
            asset_id="a1",
            source_id="era5_land",
            category="era5_land_monthly",
            dataset_version="v1",
            source_revision="r1",
            native_crs="EPSG:4326",
            native_resolution="0.1 deg",
            time_range="2024-07",
            expected_format="NETCDF4_HDF5",
            state="VERIFIED_COMPLETE",
        ),
        "a2": Drought1AssetRecord(
            asset_id="a2",
            source_id="era5_land",
            category="era5_land_monthly",
            dataset_version="v1",
            source_revision="r1",
            native_crs="EPSG:4326",
            native_resolution="0.1 deg",
            time_range="2024-08",
            expected_format="NETCDF4_HDF5",
            state="QUEUED",
        ),
    }
    assert check_duplicate_request(assets, "a1")[0] is False
    assert check_duplicate_request(assets, "a2")[0] is False
    assert check_duplicate_request(assets, "a3")[0] is True

    # SHA-256 & magic signature check
    sample_json = tmp_path / "sample.json"
    sample_json.write_text('{"ok": true}', encoding="utf-8")
    assert len(streaming_sha256(sample_json)) == 64
    assert verify_magic_signature(sample_json, "JSON") is True
    assert verify_magic_signature(sample_json, "NETCDF4_HDF5") is False

    # Unsafe ZipSlip archive rejection
    bad_zip = tmp_path / "zipslip.zip"
    with zipfile.ZipFile(bad_zip, "w") as zf:
        zf.writestr("../evil.txt", "blocked")
    with pytest.raises(ValueError, match="ZipSlip"):
        safe_extract_zip(bad_zip, tmp_path / "out")


def test_dr1_era5_land_monthly_units_leap_year_and_physics_qa() -> None:
    # Leap year calendar days
    assert days_in_calendar_month(2020, 2) == 29
    assert days_in_calendar_month(2021, 2) == 28
    assert days_in_calendar_month(2024, 7) == 31

    # Precipitation: 0.002 m/day in Feb 2020 (29 days) -> 58.0 mm/month
    val_p, unit_p, qc_p = convert_era5_land_monthly_value(
        variable_key="tp", raw_value=0.002, year=2020, month=2
    )
    assert val_p == pytest.approx(58.0) and unit_p == "mm" and qc_p == "VALID"

    # Negative precip flagged
    _, _, qc_neg = convert_era5_land_monthly_value(
        variable_key="tp", raw_value=-0.01, year=2020, month=2
    )
    assert qc_neg == "QC_FLAG_NEGATIVE_PRECIPITATION"

    # Instantaneous 2m temperature: NOT multiplied by days_in_month!
    val_t, unit_t, qc_t = convert_era5_land_monthly_value(
        variable_key="t2m", raw_value=293.15, year=2020, month=2
    )
    assert val_t == pytest.approx(20.0) and unit_t == "degC" and qc_t == "VALID"

    # Evaporation ECMWF negative sign convention -> positive upward mm/month
    val_e, unit_e, qc_e = convert_era5_land_monthly_value(
        variable_key="e", raw_value=-0.003, year=2024, month=7
    )
    assert val_e == pytest.approx(93.0) and unit_e == "mm" and qc_e == "VALID"

    # Soil moisture out-of-range flagged; NaN rejected; None -> MISSING
    _, _, qc_sm = convert_era5_land_monthly_value(
        variable_key="swvl1", raw_value=1.2, year=2024, month=7
    )
    assert qc_sm == "QC_FLAG_INVALID_SOIL_MOISTURE"
    assert (
        convert_era5_land_monthly_value(
            variable_key="tp", raw_value=None, year=2024, month=7
        )[2]
        == "MISSING"
    )
    with pytest.raises(ValueError, match="Non-finite"):
        convert_era5_land_monthly_value(
            variable_key="tp", raw_value=float("nan"), year=2024, month=7
        )


def test_dr1_geometry_qa_crosswalk_conservation_readiness_and_comparison() -> None:
    # Self-intersecting bowtie polygon repaired with distinct hashes
    bowtie = Polygon(
        [(30.0, 39.0), (31.0, 40.0), (31.0, 39.0), (30.0, 40.0), (30.0, 39.0)]
    )
    mp, was_valid, was_repaired, h_orig, h_rep = validate_and_normalize_polygon(
        bowtie, "bowtie"
    )
    assert was_valid is False and was_repaired is True and h_orig != h_rep
    assert mp.is_valid and geodesic_area_km2(mp) > 0.0

    # Empty geometry rejected
    with pytest.raises(ValueError, match="Empty geometry"):
        validate_and_normalize_polygon(Polygon(), "empty")

    # Crosswalk area conservation on non-nested single level
    src = {"c1": box(30.0, 39.0, 30.5, 40.0), "c2": box(30.5, 39.0, 31.0, 40.0)}
    tgt = {"p1": box(30.0, 39.0, 31.0, 40.0)}
    links, summary = compute_area_conserving_crosswalk(
        src,
        tgt,
        source_group_name="grid",
        target_group_name="province",
        target_level_tag="ADM1",
    )
    assert len(links) == 2
    assert summary["coverage_fraction"] == pytest.approx(1.0, abs=1e-3)
    assert sum(lk["target_weight"] for lk in links) == pytest.approx(1.0, abs=1e-3)

    # Window-specific readiness: 360 reference months WITHOUT 1989-1990 warm-up -> SPI-24 INSUFFICIENT!
    ref_only = {(y, m) for y in range(1991, 2021) for m in range(1, 13)}
    rd_no_wu = evaluate_monthly_window_readiness(ref_only)
    assert rd_no_wu["baseline_frozen"] is False
    assert (
        rd_no_wu["window_readiness"]["1m"]["candidate_status"]
        == "CANDIDATE_QC_ELIGIBLE"
    )
    assert (
        rd_no_wu["window_readiness"]["24m"][
            "min_complete_rolling_years_across_12_months"
        ]
        == 28
    )
    assert rd_no_wu["window_readiness"]["24m"]["candidate_status"] == "PARTIAL"

    # With 1989-1990 warm-up -> SPI-24 reaches 30/30 CANDIDATE_QC_ELIGIBLE (still baseline_frozen=False!)
    with_wu = {(y, m) for y in range(1989, 2026) for m in range(1, 13)}
    rd_wu = evaluate_monthly_window_readiness(with_wu)
    assert (
        rd_wu["window_readiness"]["24m"]["min_complete_rolling_years_across_12_months"]
        == 30
    )
    assert (
        rd_wu["window_readiness"]["24m"]["candidate_status"] == "CANDIDATE_QC_ELIGIBLE"
    )
    assert rd_wu["baseline_frozen"] is False

    # Station-grid comparison: insufficient sample -> NULL; sufficient -> computed
    insuff = compute_station_grid_comparison([10.0, 20.0], [12.0, 18.0], min_samples=12)
    assert insuff["status"] == "INSUFFICIENT_DATA" and insuff["rmse"] is None
    ok_cmp = compute_station_grid_comparison(
        [float(i) for i in range(12)], [float(i + 1) for i in range(12)], min_samples=12
    )
    assert ok_cmp["bias"] == pytest.approx(1.0) and ok_cmp["rmse"] == pytest.approx(1.0)


def test_dr1_33_readonly_drought_apis_empty_db_503_bbox_and_migration() -> None:
    app = create_app(
        Settings(
            database_url=SecretStr(
                "postgresql+psycopg://afet360_app:test_only@127.0.0.1:5432/afet360"
            )
        )
    )
    schema = app.openapi()
    drought_get_paths = sorted(
        p
        for p, ops in schema["paths"].items()
        if p.startswith("/api/v1/drought") and "get" in ops
    )
    assert len(drought_get_paths) == 33

    async def _empty_dep() -> Any:
        yield _EmptyDbConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app, base_url="http://127.0.0.1")

    new_list_paths = [
        "/api/v1/drought/geography/provinces",
        "/api/v1/drought/geography/basins",
        "/api/v1/drought/geography/coverage",
        "/api/v1/drought/grids",
        "/api/v1/drought/grids/era5_land_native_0p10_v1/cells",
        "/api/v1/drought/grids/crosswalk",
        "/api/v1/drought/land-cover/classes",
        "/api/v1/drought/land-cover/coverage",
        "/api/v1/drought/land-cover/summaries",
        "/api/v1/drought/acquisition/status",
        "/api/v1/drought/acquisition/packages",
        "/api/v1/drought/assets",
        "/api/v1/drought/observations/coverage",
        "/api/v1/drought/observations/monthly-availability",
        "/api/v1/drought/baselines/readiness",
        "/api/v1/drought/quality/station-grid-comparison",
        "/api/v1/drought/map/layers",
    ]
    for path in new_list_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path} failed: {resp.text}"
        assert resp.json()["database_status"] == "CONNECTED_EMPTY"

    # 404 on unknown detail IDs & 422 on invalid bbox
    assert client.get("/api/v1/drought/geography/basins/missing_b").status_code == 404
    assert (
        client.get("/api/v1/drought/geography/basins/missing_b/geometry").status_code
        == 404
    )
    assert client.get("/api/v1/drought/assets/missing_a").status_code == 404
    assert client.get("/api/v1/drought/grids/g1/cells?bbox=bad").status_code == 422

    # 503 on broken DB
    async def _broken_dep() -> Any:
        yield _BrokenDbConn()

    app.dependency_overrides[operational_connection] = _broken_dep
    assert client.get("/api/v1/drought/geography/basins").status_code == 503
    assert client.get("/api/v1/drought/acquisition/status").status_code == 503

    # Verify dr_0002_national_data SQL has zero BYTEA in DDL and SELECT-only grants
    mig_sql = (
        Path(__file__).resolve().parents[2]
        / "infrastructure"
        / "alembic"
        / "versions"
        / "dr_0002_national_data.sql"
    ).read_text(encoding="utf-8")
    non_comment = "\n".join(
        ln for ln in mig_sql.splitlines() if not ln.lstrip().startswith("--")
    )
    assert "BYTEA" not in non_comment.upper()
    assert "GRANT SELECT ON" in non_comment
    assert "TO afet360_app" in non_comment
