"""DROUGHT-5 Comprehensive Scientific & API Contract Test Suite.

Covers:
1. MODIS C6.1 pixel_reliability & 8-bit LST QC bitmask decoding (no zero-fill, negative NDVI preserved).
2. Kelvin-to-degC LST conversion & Day/Night separation.
3. 2001-2020 satellite-specific climatology with zero 2021-2025 leakage.
4. VCI, TCI (Day/Night), VHI (alpha=0.5, NULL when component missing, zero-denominator guard,
   raw/bounded separation, energy-limited cold-context caveat).
5. Exploratory ERA5-Land evaporative fraction (e / et0, NULL when et0 <= 0, not standard ALEXI ESI).
6. ESA WorldCover 2021 10m fractional land-cover breakdown (irrigation NOT_AVAILABLE).
7. Method fingerprint & canonical climatology hash round-trip determinism.
8. FastAPI route count (104 read-only GET routes; zero write routes) & migration revision chain.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from afet360_api.drought.routes import router as drought_router
from afet360_api.drought.vegetation_stress import (
    CROSS_HAZARD_HANDOFF_CONTRACTS,
    DROUGHT5_BASELINE_ID,
    DROUGHT5_SCHEMA_REVISION,
    IMMUTABLE_SCIENTIFIC_STATUS,
    SATELLITE_PRODUCT_REGISTRY,
    apply_modis_lst_qa_celsius,
    apply_modis_vi_qa,
    compute_canonical_climatology_hash,
    compute_empirical_percentile_gringorten,
    compute_evaporative_fraction_exploratory,
    compute_method_artifact_fingerprint,
    compute_tci,
    compute_vci,
    compute_vhi,
    decode_modis_lst_qc,
    decode_modis_vi_reliability,
    fit_vegetation_climatology_2001_2020,
    summarize_worldcover_fractions,
)


def test_modis_vi_reliability_and_negative_ndvi_preservation() -> None:
    raw_vi = np.array([5000, -500, 3000, 4000, -3000, 12000], dtype=np.int16)
    raw_rel = np.array([0, 1, 2, 3, 0, 0], dtype=np.uint8)
    masks = decode_modis_vi_reliability(raw_rel)
    assert int(np.sum(masks["good"])) == 3
    assert int(np.sum(masks["marginal"])) == 1
    assert int(np.sum(masks["snow_ice"])) == 1
    assert int(np.sum(masks["cloudy"])) == 1

    scaled, stats = apply_modis_vi_qa(raw_vi, raw_rel, allow_marginal=True)
    assert np.isclose(scaled[0], 0.5)
    assert np.isclose(scaled[1], -0.05)  # valid negative NDVI preserved!
    assert np.isnan(scaled[2])  # snow/ice -> NaN, NEVER 0
    assert np.isnan(scaled[3])  # cloudy -> NaN, NEVER 0
    assert np.isnan(scaled[4])  # fill -3000 -> NaN
    assert np.isnan(scaled[5])  # out of range >10000 -> NaN
    assert stats["valid_pixels"] == 2
    assert stats["negative_valid_vi_pixels"] == 1
    assert stats["cloudy_masked_pixels"] == 1
    assert stats["snow_ice_masked_pixels"] == 1


def test_modis_lst_qc_bitmask_and_kelvin_to_celsius() -> None:
    # 15000 * 0.02 = 300.0 K = 26.85 C; 13657 * 0.02 = 273.14 K = -0.01 C
    raw_lst = np.array([15000, 13657, 15500, 0, 15200], dtype=np.uint16)
    # QC: 0b00000000 (good), 0b01000001 (other <=2K), 0b00000010 (cloud), 0, 0b11000001 (other >3K)
    raw_qc = np.array([0, 0b01000001, 0b00000010, 0, 0b11000001], dtype=np.uint8)
    masks = decode_modis_lst_qc(raw_qc)
    assert masks["good_quality"][0]
    assert masks["other_quality"][1] and masks["err_le_2k"][1]
    assert masks["cloud_not_produced"][2]
    assert masks["err_gt_3k"][4]

    out_c, stats = apply_modis_lst_qa_celsius(raw_lst, raw_qc, max_error_flag=2)
    assert np.isclose(out_c[0], 26.85, atol=1e-4)
    assert np.isclose(out_c[1], -0.01, atol=1e-2)
    assert np.isnan(out_c[2])  # cloud -> NaN
    assert np.isnan(out_c[3])  # fill 0 -> NaN
    assert np.isnan(out_c[4])  # error > 3K excluded
    assert stats["valid_pixels"] == 2
    assert stats["subzero_lst_pixels"] == 1


def test_climatology_2001_2020_zero_evaluation_leakage() -> None:
    years = np.arange(2001, 2026, dtype=np.int32)
    vals_a = np.linspace(0.25, 0.55, 25)
    vals_b = vals_a.copy()
    vals_b[20:] = np.array([0.01, 0.99, np.nan, -0.15, 0.95])  # mutate 2021-2025 wildly

    clim_a = fit_vegetation_climatology_2001_2020(years, vals_a)
    clim_b = fit_vegetation_climatology_2001_2020(years, vals_b)

    assert clim_a["status"] == "VALID_REFERENCE"
    assert clim_a["sample_count"] == 20
    assert compute_canonical_climatology_hash(
        clim_a
    ) == compute_canonical_climatology_hash(clim_b)


def test_vci_tci_vhi_guards_and_energy_limited_caveat() -> None:
    # Zero-denominator guard
    assert compute_vci(0.4, 0.4, 0.4)["status"] == "CONSTANT_REFERENCE_RANGE"
    assert compute_tci(30.0, 30.0, 30.0)["status"] == "CONSTANT_REFERENCE_RANGE"

    # Tail raw vs bounded separation
    vci_low = compute_vci(0.15, 0.20, 0.60)
    assert vci_low["vci_raw"] is not None and vci_low["vci_raw"] < 0.0
    assert vci_low["vci_bounded"] == 0.0
    assert vci_low["status"] == "BELOW_REFERENCE_MIN"

    # TCI direction: hotter -> lower TCI
    tci_hot = compute_tci(42.0, 30.0, 40.0)
    assert tci_hot["tci_raw"] is not None and tci_hot["tci_raw"] < 0.0
    assert tci_hot["tci_bounded"] == 0.0
    assert tci_hot["status"] == "ABOVE_REFERENCE_MAX_LST_THERMAL_EXTREME"

    # VHI missing component -> NULL (never substitutes 50 or 0)
    vhi_miss = compute_vhi(35.0, None, alpha=0.5)
    assert vhi_miss["vhi_bounded"] is None
    assert vhi_miss["status"] == "MISSING_COMPONENT"

    # VHI valid & energy-limited caveat
    vhi_cold = compute_vhi(15.0, 15.0, alpha=0.5, cold_energy_limited=True)
    assert vhi_cold["vhi_bounded"] == pytest.approx(15.0)
    assert vhi_cold["energy_limited_caveat"] is True
    assert "ENERGY_LIMITED" in vhi_cold["severity_class"]


def test_empirical_percentile_and_evaporative_fraction_exploratory() -> None:
    ref = np.linspace(0.2, 0.6, 20)
    p_low = compute_empirical_percentile_gringorten(0.1, ref)
    assert p_low["status"] == "BELOW_REFERENCE_MIN"
    assert p_low["percentile"] is not None and p_low["percentile"] < 5.0

    ef, qa = compute_evaporative_fraction_exploratory(
        np.array([20.0, 10.0, -1.0, np.nan]),
        np.array([40.0, 0.0, 30.0, 30.0]),
    )
    assert np.isclose(ef[0], 0.5)
    assert np.isnan(ef[1])  # et0 <= 0 -> NaN
    assert np.isnan(ef[2])  # neg evap -> NaN
    assert np.isnan(ef[3])
    assert qa["zero_or_neg_et0_masked"] == 1


def test_worldcover_fractions_and_immutable_contracts() -> None:
    wc = np.array([40, 40, 40, 10, 50, 80, 99], dtype=np.uint8)
    s = summarize_worldcover_fractions(wc)
    assert s["dominant_class"] == "cropland"
    assert np.isclose(s["fraction_sum"], 1.0, atol=1e-4)
    assert s["irrigation_distinction_status"] == "NOT_AVAILABLE_IN_ESA_WORLDCOVER"
    assert s["license"] == "CC-BY-4.0"

    assert IMMUTABLE_SCIENTIFIC_STATUS["official_drought_declaration"] is False
    assert IMMUTABLE_SCIENTIFIC_STATUS["crop_yield_prediction_active"] is False
    assert IMMUTABLE_SCIENTIFIC_STATUS["model_training_status"] == "MODEL_NOT_TRAINED"
    assert len(CROSS_HAZARD_HANDOFF_CONTRACTS) == 6
    assert any(
        p["product_id"] == "MOD13C2.061" and p["access_status"] == "AUTH_REQUIRED"
        for p in SATELLITE_PRODUCT_REGISTRY
    )

    fp1 = compute_method_artifact_fingerprint()
    fp2 = compute_method_artifact_fingerprint()
    assert fp1 == fp2 and len(fp1["method_artifact_sha256"]) == 64


def test_drought5_routes_readonly_and_migration_revision() -> None:
    get_routes = [
        r for r in drought_router.routes if getattr(r, "methods", None) == {"GET"}
    ]
    non_get = [
        r for r in drought_router.routes if getattr(r, "methods", None) != {"GET"}
    ]
    assert len(non_get) == 0
    assert len(get_routes) == 104  # 90 prior + 14 DROUGHT-5 read-only GET routes

    repo_root = Path(__file__).resolve().parents[2]
    mig_py = (
        repo_root
        / "infrastructure"
        / "alembic"
        / "versions"
        / "dr_0006_satellite_vegetation_stress.py"
    )
    mig_sql = mig_py.with_suffix(".sql")
    assert mig_py.exists() and mig_sql.exists()
    text_py = mig_py.read_text(encoding="utf-8")
    assert f'revision = "{DROUGHT5_SCHEMA_REVISION}"' in text_py
    assert 'down_revision = "dr_0005_soil_moisture_agri"' in text_py
    assert len(DROUGHT5_SCHEMA_REVISION) <= 32
    assert DROUGHT5_BASELINE_ID == "MODIS_TERRA_C61_VEGETATION_2001_2020_V1"


def test_drought5_all_14_endpoints_empty_db_and_503() -> None:
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from sqlalchemy.exc import OperationalError

    from afet360_api.operational.routes import operational_connection

    class _EmptyRes:
        def scalar(self) -> int:
            return 0

        def scalar_one(self) -> int:
            return 0

        def mappings(self) -> "_EmptyRes":
            return self

        def all(self) -> list[dict[str, object]]:
            return []

    class _EmptyConn:
        async def execute(self, *_a: object, **_k: object) -> _EmptyRes:
            return _EmptyRes()

    class _FailConn:
        async def execute(self, *_a: object, **_k: object) -> None:
            raise OperationalError("SELECT 1", {}, Exception("db down"))

    async def _empty_dep():
        yield _EmptyConn()

    app = FastAPI()
    app.include_router(drought_router)
    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app)

    dr5_paths = [
        "/api/v1/drought/vegetation/products",
        "/api/v1/drought/vegetation/coverage",
        "/api/v1/drought/vegetation/vi-observations",
        "/api/v1/drought/vegetation/lst-observations",
        "/api/v1/drought/vegetation/climatology",
        "/api/v1/drought/vegetation/indices",
        "/api/v1/drought/vegetation/vci",
        "/api/v1/drought/vegetation/tci",
        "/api/v1/drought/vegetation/vhi",
        "/api/v1/drought/vegetation/land-cover",
        "/api/v1/drought/vegetation/evaporative-stress",
        "/api/v1/drought/vegetation/episodes",
        "/api/v1/drought/vegetation/cross-indicator",
        "/api/v1/drought/vegetation/limitations",
    ]
    assert len(dr5_paths) == 14
    for path in dr5_paths:
        resp = client.get(path)
        assert resp.status_code == 200, f"{path}: {resp.text}"
        assert resp.json()["database_status"] == "CONNECTED_EMPTY"

    async def _fail_dep():
        yield _FailConn()

    app.dependency_overrides[operational_connection] = _fail_dep
    resp_503 = client.get("/api/v1/drought/vegetation/products")
    assert resp_503.status_code == 503
