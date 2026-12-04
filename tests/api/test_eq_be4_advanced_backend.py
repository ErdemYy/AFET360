"""EQ-BE4 MapLibre Hazard Tiles, Atlas Density, Vector Tiles (MVT) & Scientific Extension Tests."""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi.testclient import TestClient
import numpy as np
import pytest

from afet360_api.config import Settings
from afet360_api.earthquake.eshm20 import (
    ESHM20_NODATA_VALUE,
    SourceAccessError,
    build_native_hazard_cog,
)
from afet360_api.earthquake.hazard_tiles import (
    build_hazard_tilejson,
    clamp_density_cell_deg,
    colorize_hazard_array,
    render_hazard_cog_tile,
    validate_mvt_xyz,
    validate_tile_xyz,
)
from afet360_api.earthquake.scientific_extensions import (
    compute_aftershock_sensitivity_grid,
    compute_omori_joint_uncertainty,
    compute_stai_cohort_diagnostics,
)
from afet360_api.main import create_app


# ---------------------------------------------------------------------------
# 1. MapLibre Numerical Hazard Tile & Density Contract Tests (Section 69)
# ---------------------------------------------------------------------------


def test_tile_coordinate_and_mvt_zoom_guards():
    validate_tile_xyz(7, 74, 49)
    with pytest.raises(ValueError, match="Zoom"):
        validate_tile_xyz(2, 0, 0)
    with pytest.raises(ValueError, match="Zoom"):
        validate_tile_xyz(15, 0, 0)
    with pytest.raises(ValueError, match="out of bounds"):
        validate_tile_xyz(5, 999, 0)

    assert validate_mvt_xyz(5, 18, 12) == 500
    assert validate_mvt_xyz(8, 148, 99) == 1500
    assert validate_mvt_xyz(12, 2368, 1584) == 3000
    with pytest.raises(ValueError, match="Zoom"):
        validate_mvt_xyz(2, 0, 0)

    assert clamp_density_cell_deg(0.25) == 0.25
    with pytest.raises(ValueError):
        clamp_density_cell_deg(0.01)
    with pytest.raises(ValueError):
        clamp_density_cell_deg(2.5)


def test_nodata_renders_fully_transparent_and_cog_tile_renders_png(tmp_path: Path):
    arr = np.array([[ESHM20_NODATA_VALUE, 0.25], [0.50, float("nan")]], dtype=np.float32)
    rgba = colorize_hazard_array(arr, vmin=0.1, vmax=0.6, nodata=ESHM20_NODATA_VALUE)
    # NoData and NaN MUST be alpha=0 (fully transparent, NEVER low-hazard colour!)
    assert tuple(rgba[0, 0]) == (0, 0, 0, 0)
    assert tuple(rgba[1, 1]) == (0, 0, 0, 0)
    assert int(rgba[0, 1, 3]) > 0
    assert int(rgba[1, 0, 3]) > 0

    pts = [
        {"lon": 28.0821339, "lat": 37.0, "value": 0.45},
        {"lon": 28.1821339, "lat": 37.0, "value": 0.42},
        {"lon": 28.0821339, "lat": 37.1, "value": 0.48},
        {"lon": 28.1821339, "lat": 37.1, "value": 0.40},
    ]
    cog_path = tmp_path / "cogs" / "mugla_pga.cog.tif"
    meta = build_native_hazard_cog(
        pts, aoi_code="eq-aoi-mugla-offshore-v1", output_path=cog_path
    )

    # Tile covering Mugla at z=6 (x=36, y=24)
    png_bytes, has_data = render_hazard_cog_tile(
        cog_path,
        allowed_root=tmp_path,
        z=6,
        x=36,
        y=24,
        vmin=meta["min_value"],
        vmax=meta["max_value"],
    )
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    assert has_data is True

    # Out-of-bounds tile (Atlantic Ocean z=6, x=10, y=24) returns valid empty transparent PNG
    empty_png, empty_has_data = render_hazard_cog_tile(
        cog_path,
        allowed_root=tmp_path,
        z=6,
        x=10,
        y=24,
        vmin=meta["min_value"],
        vmax=meta["max_value"],
    )
    assert empty_png[:8] == b"\x89PNG\r\n\x1a\n"
    assert empty_has_data is False

    # Path traversal rejected
    with pytest.raises(SourceAccessError, match="Path traversal"):
        render_hazard_cog_tile(
            tmp_path.parent / "escape.tif",
            allowed_root=tmp_path,
            z=6,
            x=36,
            y=24,
            vmin=0.1,
            vmax=0.6,
        )

    tj = build_hazard_tilejson(
        raster_row={
            "id": uuid4(),
            "product_key": "eshm20_pga_475yr_rock800_mean__mugla_offshore",
            "bounds_wgs84": meta["bounds_wgs84"],
            "attribution": "Danciu et al. (2021) CC BY 4.0",
            "source_license": "CC-BY-4.0",
            "source_revision": "ESHM20-v2021",
            "cog_sha256": meta["cog_sha256"],
            "intensity_measure_type": "PGA",
            "oscillator_period_s": None,
            "unit": "g",
            "return_period_years_nominal": 475,
            "return_period_years_exact": 475.01,
            "reference_site_condition": "rock_vs30_800ms-1",
            "reference_vs30_m_s": 800.0,
            "native_resolution_deg": 0.1,
            "nodata_value": ESHM20_NODATA_VALUE,
            "min_value": meta["min_value"],
            "max_value": meta["max_value"],
        },
        tile_url_template="/api/v1/earthquakes/hazard/rasters/x/tiles/{z}/{x}/{y}.png",
    )
    assert tj["tilejson"] == "3.0.0"
    assert tj["nodata_rendering"] == "TRANSPARENT_RGBA_0_0_0_0_NOT_ZERO_HAZARD"
    assert tj["research_only"] is True
    assert tj["official_warning"] is False


# ---------------------------------------------------------------------------
# 2. STAI, Omori Joint NHPP Bootstrap & Sensitivity Tests (Section 70)
# ---------------------------------------------------------------------------


def test_stai_omori_joint_uncertainty_and_sensitivity_reproducibility():
    sid = uuid4()
    # Synthetic Omori-like sequence (N=80 eligible events over 0.1..85 days)
    rng = np.random.default_rng(42)
    u = rng.uniform(0.0, 1.0, size=80)
    times = sorted(float(0.1 * ((90.1 / 0.1) ** ui) - 0.05) for ui in u)
    times = [max(0.05, min(89.5, t)) for t in times]
    members = [
        {
            "elapsed_days": t,
            "magnitude": 3.5 if i % 4 != 0 else 2.8,
            "eligibility_status": "ELIGIBLE" if i % 4 != 0 else "EXCLUDED_BELOW_MC",
        }
        for i, t in enumerate(times)
    ]

    stai = compute_stai_cohort_diagnostics(
        sequence_id=sid,
        sequence_key="test_seq_v1",
        snapshot_label="eq2-aegean-v1",
        mc_threshold=3.0,
        members=members,
    )
    assert stai["result_payload"]["stai_correction_status"] == "FEASIBILITY_ONLY"
    assert len(stai["result_payload"]["windows"]) == 6

    # Insufficient sample STAI & uncertainty
    small_stai = compute_stai_cohort_diagnostics(
        sequence_id=sid,
        sequence_key="small_seq",
        snapshot_label="eq2-aegean-v1",
        mc_threshold=3.0,
        members=members[:5],
    )
    assert small_stai["validity_status"] == "INSUFFICIENT_SAMPLE"

    small_unc = compute_omori_joint_uncertainty(
        sequence_id=sid,
        sequence_key="small_seq",
        snapshot_label="eq2-aegean-v1",
        mc_threshold=3.0,
        eligible_times_days=[0.5, 1.2, 3.4],
        replicates=15,
        random_seed=20261204,
    )
    assert small_unc["validity_status"] == "INSUFFICIENT_SAMPLE"

    # Reproducible joint bootstrap uncertainty
    elig_times = [m["elapsed_days"] for m in members if m["eligibility_status"] == "ELIGIBLE"]
    u1 = compute_omori_joint_uncertainty(
        sequence_id=sid,
        sequence_key="test_seq_v1",
        snapshot_label="eq2-aegean-v1",
        mc_threshold=3.0,
        eligible_times_days=elig_times,
        replicates=20,
        random_seed=20261204,
    )
    u2 = compute_omori_joint_uncertainty(
        sequence_id=sid,
        sequence_key="test_seq_v1",
        snapshot_label="eq2-aegean-v1",
        mc_threshold=3.0,
        eligible_times_days=elig_times,
        replicates=20,
        random_seed=20261204,
    )
    assert u1["output_checksum"] == u2["output_checksum"]
    assert u1["validity_status"] == "VALID_JOINT_UNCERTAINTY"
    assert (
        u1["result_payload"]["uncertainty_semantics"]
        == "PARAMETER_UNCERTAINTY_BAND_NOT_FUTURE_PREDICTION_INTERVAL"
    )
    for pt in u1["result_payload"]["curve_band"]:
        assert pt["p05_rate_per_day"] <= pt["p50_rate_per_day"] <= pt["p95_rate_per_day"]

    sens = compute_aftershock_sensitivity_grid(
        sequence_id=sid,
        sequence_key="test_seq_v1",
        snapshot_label="eq2-aegean-v1",
        base_mc=3.0,
        members=members,
    )
    assert sens["result_payload"]["total_cases"] == 16
    assert sens["result_payload"]["primary_cohort_preserved"] is True


def test_openapi_registers_all_82_read_only_earthquake_routes():
    settings = Settings(
        env="test",
        database_url="postgresql+psycopg://afet360_app:localdev@127.0.0.1:55439/afet360_eq_runtime",
    )
    app = create_app(settings)
    client = TestClient(app, base_url="http://127.0.0.1")
    spec = client.get("/openapi.json").json()
    eq_paths = {
        p: list(ops.keys())
        for p, ops in spec["paths"].items()
        if p.startswith("/api/v1/earthquakes")
    }
    assert len(eq_paths) == 82
    for path, methods in eq_paths.items():
        assert methods == ["get"], f"Non-GET method on {path}: {methods}"
    for expected in (
        "/api/v1/earthquakes/hazard/rasters/{raster_id}/tilejson",
        "/api/v1/earthquakes/hazard/rasters/{raster_id}/tiles/{z}/{x}/{y}.png",
        "/api/v1/earthquakes/canonical-events/density",
        "/api/v1/earthquakes/canonical-events/tiles/{z}/{x}/{y}.mvt",
        "/api/v1/earthquakes/aftershocks/sequences/{sequence_id}/stai",
        "/api/v1/earthquakes/aftershocks/sequences/{sequence_id}/uncertainty",
    ):
        assert expected in eq_paths
