"""Targeted regression tests for MODEL-03E-ACQ-03 National SoilGrids 2.0 acquisition."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_bounds

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from afet360_training.soilgrids_national_acquisition import (  # noqa: E402
    PILOT_TRANSFER_CAP_BYTES,
    SELECTED_DEPTHS,
    SOILGRIDS_PROPERTIES,
    TOTAL_TRANSFER_CAP_BYTES,
    SoilGridsTransferLedger,
    build_wcs_getcoverage_url,
    qa_soilgrids_geotiff,
)


def test_soilgrids_ledger_enforces_10mib_pilot_and_160mib_total_caps() -> None:
    ledger = SoilGridsTransferLedger()
    assert ledger.pilot_cap_bytes == 10 * 1024 * 1024
    assert ledger.total_cap_bytes == 160 * 1024 * 1024

    with pytest.raises(RuntimeError, match="Pilot 10 MiB SoilGrids transfer cap exceeded"):
        ledger.assert_can_spend(PILOT_TRANSFER_CAP_BYTES + 1, is_pilot=True)

    ledger.record_success(
        package_id="pilot_km_clay_0-5cm_mean",
        prop="clay",
        depth="0-5cm",
        url="https://maps.isric.org/test",
        size_bytes=200_000,
        sha256="a" * 64,
        is_pilot=True,
        local_path="pilot.tif",
    )

    with pytest.raises(RuntimeError, match="Total 160 MiB SoilGrids transfer cap exceeded"):
        ledger.assert_can_spend(TOTAL_TRANSFER_CAP_BYTES, is_pilot=False)

    # Cached reuse must not double-count wire bytes
    ledger.record_success(
        package_id="pilot_km_clay_0-5cm_mean",
        prop="clay",
        depth="0-5cm",
        url="https://maps.isric.org/test",
        size_bytes=200_000,
        sha256="a" * 64,
        is_pilot=True,
        local_path="pilot.tif",
        reused_from_cache=True,
    )
    summary = ledger.to_dict()
    assert summary["pilot_bytes_used"] == 200_000
    assert summary["total_bytes_used"] == 200_000
    assert summary["viirs_dem_gfs_sentinel_bytes"] == 0
    assert summary["cloud_upload_bytes"] == 0


def test_soilgrids_property_and_depth_contracts_match_isric_spec() -> None:
    assert set(SOILGRIDS_PROPERTIES.keys()) == {"clay", "sand", "silt", "bdod", "soc", "cfvo"}
    assert SELECTED_DEPTHS == ("0-5cm", "30-60cm")
    assert SOILGRIDS_PROPERTIES["clay"]["scale_factor"] == 0.1
    assert SOILGRIDS_PROPERTIES["bdod"]["scale_factor"] == 0.01
    assert SOILGRIDS_PROPERTIES["soc"]["raw_unit"] == "dg/kg"
    assert SOILGRIDS_PROPERTIES["cfvo"]["raw_unit"] == "cm3/dm3"

    url = build_wcs_getcoverage_url("clay", "0-5cm", (3000000.0, 4000000.0, 3200000.0, 4200000.0))
    assert "COVERAGEID=clay_0-5cm_mean" in url
    assert "FORMAT=GEOTIFF_INT16" in url
    assert "EPSG/0/152160" in url


def test_qa_soilgrids_geotiff_masks_nodata_and_validates_physical_range(tmp_path: Path) -> None:
    tif_path = tmp_path / "bdod_0-5cm_mean.tif"
    # 4x4 pixels at exact 250 m resolution (1000 m x 1000 m)
    arr = np.array(
        [
            [0, 0, 120, 125],
            [-32768, 118, 130, 135],
            [115, 122, 128, 132],
            [110, 120, 126, 140],
        ],
        dtype=np.int16,
    )
    transform = from_bounds(3000000.0, 4000000.0, 3001000.0, 4001000.0, 4, 4)
    with rasterio.open(
        tif_path,
        "w",
        driver="GTiff",
        height=4,
        width=4,
        count=1,
        dtype="int16",
        crs="+proj=igh +lat_0=0 +lon_0=0 +datum=WGS84 +units=m +no_defs",
        transform=transform,
        nodata=-32768,
    ) as dst:
        dst.write(arr, 1)

    qa = qa_soilgrids_geotiff(tif_path, "bdod")
    assert qa["qa_passed"] is True
    assert qa["valid_pixels"] == 13  # excludes two 0 water pixels and one -32768 nodata pixel
    assert qa["out_of_range_pixels"] == 0
    assert qa["converted_unit"] == "g/cm3"
    assert 1.1 <= float(qa["mean_converted"]) <= 1.4
