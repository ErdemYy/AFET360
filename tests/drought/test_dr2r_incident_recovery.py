"""DROUGHT-2R Incident Recovery, Known-Issue Guard, Convergence & Parameter Artifact Regression Tests."""

from __future__ import annotations

import math
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
import h5py  # type: ignore[import-untyped]
import numpy as np
import pytest

from afet360_api.drought.acquisition import streaming_sha256
from afet360_api.drought.meteorological_drought import (
    ERA5L_PRCP_BASELINE_ID,
    ERA5L_PRCP_BASELINE_V2_ID,
    _gammainc_lower_np,
    compute_true_parameter_artifact_sha256,
    eval_spi_from_fitted_parameters_matrix,
    fit_reference_parameters_matrix_vectorized,
)
from afet360_api.drought.routes import router as drought_router
from afet360_api.drought.source_issues import (
    ERA5_LAND_KNOWN_ACCUMULATION_ISSUE,
    check_known_provider_issues,
    compute_rolling_affected_window_propagation,
)
from afet360_api.operational.routes import operational_connection
from scripts.drought_dr2r_recompute import _read_verified_nc_tp


class _FakeResult:
    def scalar_one(self) -> int:
        return 0

    def mappings(self):
        return []


class _EmptyConn:
    async def execute(self, stmt, params=None):
        return _FakeResult()


def test_dr2r_provider_known_issue_overlap_variables_and_withholding() -> None:
    # Affected accumulated variable (total_precipitation) in 2022-09..2024-02 -> WITHHELD if unrepaired
    ym_18 = (
        [(2022, m) for m in range(9, 13)]
        + [(2023, m) for m in range(1, 13)]
        + [(2024, m) for m in range(1, 3)]
    )
    unrep = check_known_provider_issues(
        dataset_id="reanalysis-era5-land-monthly-means",
        product_type="monthly_averaged_reanalysis",
        variable="total_precipitation",
        ym_list=ym_18,
    )
    assert unrep["status"] == "WITHHELD_PROVIDER_DATA_ISSUE"
    assert unrep["affected_unrepaired_count"] == 18
    assert unrep["eligible_for_spi_evaluation"] is False

    # Future DROUGHT-3 accumulated variable (potential_evaporation) is ALSO guarded!
    pev_check = check_known_provider_issues(
        dataset_id="reanalysis-era5-land-monthly-means",
        product_type="monthly_averaged_reanalysis",
        variable="potential_evaporation",
        ym_list=[(2023, 6)],
    )
    assert pev_check["status"] == "WITHHELD_PROVIDER_DATA_ISSUE"

    # Unaffected state variable (2m_temperature) is UNAFFECTED_ELIGIBLE
    t2m_check = check_known_provider_issues(
        dataset_id="reanalysis-era5-land-monthly-means",
        product_type="monthly_averaged_reanalysis",
        variable="2m_temperature",
        ym_list=ym_18,
    )
    assert t2m_check["status"] == "UNAFFECTED_ELIGIBLE"
    assert t2m_check["eligible_for_spi_evaluation"] is True

    # Repaired all 18 months -> REPAIRED_AND_ELIGIBLE
    rep = check_known_provider_issues(
        dataset_id="reanalysis-era5-land-monthly-means",
        product_type="monthly_averaged_reanalysis",
        variable="total_precipitation",
        ym_list=ym_18,
        repaired_ym=set(ym_18),
    )
    assert rep["status"] == "REPAIRED_AND_ELIGIBLE"
    assert rep["affected_repaired_count"] == 18
    assert rep["eligible_for_spi_evaluation"] is True


def test_dr2r_rolling_affected_window_propagation() -> None:
    ym_all = [(y, m) for y in range(2020, 2027) for m in range(1, 13)]
    affected = (
        {(2022, m) for m in range(9, 13)}
        | {(2023, m) for m in range(1, 13)}
        | {(2024, 1), (2024, 2)}
    )
    expected_last = {
        1: "2024-02",
        3: "2024-04",
        6: "2024-07",
        9: "2024-10",
        12: "2025-01",
        24: "2026-01",
    }
    for w, exp_end in expected_last.items():
        prop = compute_rolling_affected_window_propagation(ym_all, affected, w)
        aff_yms = [p["ym"] for p in prop if p["affected_input_month_count"] > 0]
        assert aff_yms[0] == "2022-09"
        assert aff_yms[-1] == exp_end


def test_dr2r_verified_nc_reader_manifest_hash_timestamp_and_cf_packing(
    tmp_path: Path,
) -> None:
    nc_p = tmp_path / "cf_packed.nc"
    with h5py.File(nc_p, "w") as hf:
        # 2023-01-01 00:00:00 UTC = 1672531200
        hf.create_dataset("valid_time", data=np.array([1672531200], dtype=np.int64))
        hf.create_dataset("latitude", data=np.array([40.0, 39.9], dtype=np.float64))
        hf.create_dataset("longitude", data=np.array([30.0, 30.1], dtype=np.float64))
        ds = hf.create_dataset(
            "tp", data=np.array([[[10, 20], [30, -9999]]], dtype=np.int16)
        )
        ds.attrs["units"] = b"m"
        ds.attrs["scale_factor"] = 0.0001
        ds.attrs["add_offset"] = 0.0
        ds.attrs["_FillValue"] = -9999

    good_sha = streaming_sha256(nc_p)
    rec = _read_verified_nc_tp(nc_p, expected_sha256=good_sha, expected_ym=[(2023, 1)])
    # 10 * 0.0001 m/day * 31 days * 1000 = 31.0 mm
    assert abs(float(rec["tp_mm"][0, 0, 0]) - 31.0) < 1e-9
    assert not math.isfinite(float(rec["tp_mm"][0, 1, 1]))

    # Manifest hash mismatch must raise
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        _read_verified_nc_tp(nc_p, expected_sha256="0" * 64, expected_ym=[(2023, 1)])

    # Unexpected decoded timestamp must raise
    with pytest.raises(ValueError, match="timestamps mismatch"):
        _read_verified_nc_tp(nc_p, expected_sha256=good_sha, expected_ym=[(2023, 2)])


def test_dr2r_gamma_convergence_cdf_nan_split_clipping_and_reference_hash_isolation() -> (
    None
):
    # Non-finite / invalid inputs to _gammainc_lower_np must yield NaN (never silently 0.0)
    bad = _gammainc_lower_np(
        np.array([-1.0, np.nan, 2.0]), np.array([1.0, 1.0, np.nan])
    )
    assert np.all(np.isnan(bad))

    # Synthetic 1989-2025 matrix (is_synthetic=True)
    rng = np.random.default_rng(42)
    ym_list = [(y, m) for y in range(1989, 2026) for m in range(1, 13)]
    mat_a = rng.gamma(2.5, 20.0, size=(len(ym_list), 3))
    mat_a[:, 2] = 5.0  # constant cell -> must fail convergence!

    # Alter ONLY 2021-2025 evaluation rows in mat_b -> reference parameter hash MUST remain identical!
    mat_b = mat_a.copy()
    eval_rows = [i for i, (y, _) in enumerate(ym_list) if y >= 2021]
    mat_b[eval_rows, 0] = 1e-9  # force lower-tail clipping
    mat_b[eval_rows, 1] = 1e7  # force upper-tail clipping

    fit_a = fit_reference_parameters_matrix_vectorized(ym_list, mat_a)
    fit_b = fit_reference_parameters_matrix_vectorized(ym_list, mat_b)
    assert fit_a["fit_converged"][:, 2].sum() == 0  # constant rejected
    assert fit_a["max_iter_reached_count"] == 0

    hash_a = compute_true_parameter_artifact_sha256(
        {1: fit_a},
        cell_ids=["c0", "c1", "c2"],
        reference_input_manifest_sha256={"ref": "a" * 64},
        grid_fingerprint="b" * 64,
    )
    hash_b = compute_true_parameter_artifact_sha256(
        {1: fit_b},
        cell_ids=["c0", "c1", "c2"],
        reference_input_manifest_sha256={"ref": "a" * 64},
        grid_fingerprint="b" * 64,
    )
    assert (
        hash_a == hash_b
    )  # zero evaluation leakage into reference parameter artifact!

    eval_b = eval_spi_from_fitted_parameters_matrix(ym_list, mat_b, fit_b)
    assert eval_b["lower_tail_clipped"] > 0
    assert eval_b["upper_tail_clipped"] > 0
    assert eval_b["nonfinite_cdf_rejected"] == 0


def test_dr2r_api_known_issue_status_and_baseline_supersession() -> None:
    app = FastAPI()
    app.include_router(drought_router)

    async def _empty_dep():
        yield _EmptyConn()

    app.dependency_overrides[operational_connection] = _empty_dep
    client = TestClient(app)

    ov = client.get("/api/v1/drought/meteorological/overview").json()
    assert ov["source_issue_id"] == ERA5_LAND_KNOWN_ACCUMULATION_ISSUE.issue_id
    assert ov["source_issue_status"] == "REPAIRED_AND_REVALIDATED"
    assert ov["active_baseline_revision"] == ERA5L_PRCP_BASELINE_V2_ID
    assert ov["superseded_baseline_revision"] == ERA5L_PRCP_BASELINE_ID
    assert ov["tail_clipping_split_tracked"] is True

    bl = client.get("/api/v1/drought/meteorological/baselines").json()
    assert bl["target_research_baseline_id"] == ERA5L_PRCP_BASELINE_V2_ID
    assert bl["superseded_baseline_status"] == "SUPERSEDED_BY_DATA_REPAIR"
    assert bl["global_system_baseline_frozen"] is False

    lim = client.get("/api/v1/drought/meteorological/limitations").json()
    assert len(lim["provider_known_issues"]) >= 1
