"""AVALANCHE-1R: Terrain Scientific QA, Spatial Accounting, Seam & WorldCover Regression Tests."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from afet360_api.avalanche.terrain_engine import (
    ESA_WORLDCOVER_CLASSES,
    TERRAIN_METHOD_VERSION,
    compute_reference_horn_zt_pixel,
    compute_safe_masked_area_weighted_mean,
    compute_terrain_derivatives_block,
    geodesic_pixel_spacings_m,
    run_analytical_numerical_validation,
)


def test_av1r_method_version_bumped() -> None:
    assert TERRAIN_METHOD_VERSION == "av1r.terrain_engine.horn1981_zt1987_riley1999.v2"


def test_av1r_all_12_analytical_numerical_validations_pass() -> None:
    res = run_analytical_numerical_validation()
    assert res["is_synthetic_test_fixture_only"] is True
    assert len(res["tests"]) == 12
    for name, check in res["tests"].items():
        assert check["passed"] is True, f"Analytical test failed: {name} -> {check}"
    assert res["all_passed"] is True


def test_flat_surface_aspect_and_curvatures_are_strictly_nan() -> None:
    flat = np.full((9, 9), 2150.0, dtype=np.float64)
    out = compute_terrain_derivatives_block(flat, 30.0, 30.0)
    inner = (slice(1, -1), slice(1, -1))
    assert np.all(out["validity_mask"][inner] == 1)
    assert np.all(out["slope_deg"][inner] == 0.0)
    assert np.all(np.isnan(out["aspect_deg"][inner]))
    assert np.all(np.isnan(out["profile_curvature_m_inv"][inner]))
    assert np.all(np.isnan(out["plan_curvature_m_inv"][inner]))


def test_empty_or_all_nodata_returns_null_not_zero() -> None:
    empty = np.full((7, 7), -9999.0, dtype=np.float64)
    out = compute_terrain_derivatives_block(empty, 30.0, 30.0, nodata=-9999.0)
    assert int(np.sum(out["validity_mask"] == 1)) == 0
    areas = np.ones((7, 7), dtype=np.float64)
    assert (
        compute_safe_masked_area_weighted_mean(
            out["slope_deg"], areas, out["validity_mask"] == 1
        )
        is None
    )


def test_identical_mask_numerator_and_denominator_under_nodata_holes() -> None:
    n = 11
    dx = dy = 30.0
    xs = np.arange(n, dtype=np.float64) * dx
    ys = (n - 1 - np.arange(n, dtype=np.float64)) * dy
    xx, _ = np.meshgrid(xs, ys)
    z = 1000.0 + math.tan(math.radians(32.0)) * xx
    z[5, 5] = -9999.0
    out = compute_terrain_derivatives_block(z, dx, dy, nodata=-9999.0)
    areas = np.full((n, n), 0.0009, dtype=np.float64)
    mean_slope = compute_safe_masked_area_weighted_mean(
        out["slope_deg"], areas, out["validity_mask"] == 1
    )
    assert mean_slope is not None
    assert abs(mean_slope - 32.0) < 1e-4


def test_scalar_reference_parity_on_anisotropic_geodesic_spacing() -> None:
    lat0 = 38.5
    dlat = 1.0 / 3600.0
    dlon = 1.0 / 3600.0
    dx_arr, dy_arr = geodesic_pixel_spacings_m(np.array([lat0]), dlon, dlat)
    dx, dy = float(dx_arr[0]), float(dy_arr[0])
    assert 20.0 < dx < 26.0
    assert 30.0 < dy < 32.0

    w3 = np.array(
        [
            [2120.0, 2135.0, 2155.0],
            [2105.0, 2118.0, 2140.0],
            [2080.0, 2095.0, 2112.0],
        ],
        dtype=np.float64,
    )
    out = compute_terrain_derivatives_block(w3, dx, dy)
    ref = compute_reference_horn_zt_pixel(w3, dx, dy)
    assert abs(float(out["slope_deg"][1, 1]) - ref["slope_deg"]) < 1e-4
    assert abs(float(out["aspect_deg"][1, 1]) - ref["aspect_deg"]) < 1e-4
    assert (
        abs(
            float(out["profile_curvature_m_inv"][1, 1])
            - ref["profile_curvature_m_inv"]
        )
        < 1e-5
    )
    assert (
        abs(float(out["plan_curvature_m_inv"][1, 1]) - ref["plan_curvature_m_inv"])
        < 1e-5
    )
    assert abs(float(out["tri_m"][1, 1]) - ref["tri_m"]) < 1e-4
    assert abs(float(out["local_relief_m"][1, 1]) - ref["local_relief_m"]) < 1e-4


def test_worldcover_allowlist_excludes_zero_and_unknown_codes() -> None:
    assert 0 not in ESA_WORLDCOVER_CLASSES
    assert 10 in ESA_WORLDCOVER_CLASSES
    assert 70 in ESA_WORLDCOVER_CLASSES
    assert 100 in ESA_WORLDCOVER_CLASSES
    assert len(ESA_WORLDCOVER_CLASSES) == 11


def test_isolated_importer_artifact_hash_verification(tmp_path: Path) -> None:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "avalanche_av1_import_isolated",
        Path(__file__).resolve().parents[2]
        / "scripts"
        / "avalanche_av1_import_isolated.py",
    )
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    f = tmp_path / "dummy.tif"
    f.write_bytes(b"av1r-test-bytes")
    good_sha = mod._file_sha256(f)
    res = mod.verify_artifact_manifest_hashes(
        {"artifacts_manifest": [{"artifact_id": "a1", "storage_uri": str(f), "output_sha256": good_sha}]}
    )
    assert res["verified_artifacts"] == 1

    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        mod.verify_artifact_manifest_hashes(
            {"artifacts_manifest": [{"artifact_id": "a1", "storage_uri": str(f), "output_sha256": "0" * 64}]}
        )
