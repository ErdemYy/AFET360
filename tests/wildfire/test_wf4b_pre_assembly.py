"""Offline deterministic tests for WF-4A archive freeze manifest and WF-4B staging pre-assembly."""

from __future__ import annotations

import gzip
import json
from datetime import date
from pathlib import Path

from afet360_api.wildfire.pre_assembly import (
    FROZEN_FEATURE_REGISTRY_VERSION,
    build_calendar_staging,
    build_gfs_archived_forecast_staging,
    build_static_land_cover_staging,
    build_vegetation_vnp13a1_staging,
)


def test_calendar_staging_2021_2025_is_deterministic_and_non_model_ready(
    tmp_path: Path,
) -> None:
    out1 = tmp_path / "cal1.json.gz"
    out2 = tmp_path / "cal2.json.gz"
    res1 = build_calendar_staging(
        start_date=date(2021, 1, 1), end_date=date(2025, 12, 31), output_path=out1
    )
    res2 = build_calendar_staging(
        start_date=date(2021, 1, 1), end_date=date(2025, 12, 31), output_path=out2
    )
    assert res1["row_count"] == 1826
    assert res1["is_model_ready_final_dataset"] is False
    assert res1["sha256"] == res2["sha256"]
    with gzip.open(out1, "rt", encoding="utf-8") as handle:
        payload = json.load(handle)
    assert payload["negative_label_generation_blocked"] is True
    assert payload["feature_registry_version"] == FROZEN_FEATURE_REGISTRY_VERSION


def test_land_cover_staging_maps_all_7_frozen_features_with_zero_missing(
    tmp_path: Path,
) -> None:
    wc_src = tmp_path / "wc.json"
    wc_src.write_text(
        json.dumps(
            {
                "primary_grid_summaries": [
                    {
                        "cell_key": "g10km_r400_c50",
                        "all_class_fractions": {
                            "forest": 0.4,
                            "shrubland": 0.2,
                            "grassland": 0.1,
                            "cropland": 0.1,
                            "built_up": 0.05,
                            "bare_ground": 0.05,
                            "water": 0.1,
                        },
                    }
                ],
                "sensitivity_grid_summaries": [],
            }
        ),
        encoding="utf-8",
    )
    out = tmp_path / "lc.json.gz"
    res = build_static_land_cover_staging(
        worldcover_summary_path=wc_src, output_path=out
    )
    assert res["row_count"] == 1
    assert all(v == 0 for v in res["missing_counts"].values())
    assert res["is_model_ready_final_dataset"] is False


def test_vegetation_and_gfs_staging_preserve_temporal_and_as_of_boundaries(
    tmp_path: Path,
) -> None:
    vnp_dir = tmp_path / "vnp"
    vnp_dir.mkdir()
    for idx, (start, end, ndvi) in enumerate(
        [
            ("2021-01-01T00:00:00Z", "2021-01-16T23:59:59Z", 0.50),
            ("2021-01-09T00:00:00Z", "2021-01-24T23:59:59Z", 0.55),
        ]
    ):
        with gzip.open(
            vnp_dir / f"VNP13A1.A2021{idx:03d}_mugla_summary.json.gz",
            "wt",
            encoding="utf-8",
        ) as handle:
            json.dump(
                {
                    "granule_title": f"VNP13A1.A2021{idx:03d}",
                    "composite_start_utc": start,
                    "composite_end_utc": end,
                    "primary_cell_summaries": [
                        {
                            "cell_key": "g10km_r400_c50",
                            "total_pixels": 100,
                            "hq_rank_0_2_pixels": 80,
                            "hq_fraction": 0.8,
                            "ndvi_mean": ndvi,
                            "evi_mean": 0.3,
                        }
                    ],
                },
                handle,
            )
    vnp_out = tmp_path / "vnp_staging.json.gz"
    vnp_res = build_vegetation_vnp13a1_staging(
        vnp_series_dir=vnp_dir, output_path=vnp_out
    )
    assert vnp_res["composite_count"] == 2
    assert vnp_res["row_count"] == 2
    assert vnp_res["deferred_split_fit_features"] == ["vnp13a1_ndvi_seasonal_anomaly"]
    assert vnp_res["missing_counts"]["vnp13a1_ndvi_delta_prev"] == 1

    gfs_dir = tmp_path / "gfs"
    gfs_dir.mkdir()
    with gzip.open(
        gfs_dir / "gfs_mugla_20210501_00z.jsonl.gz", "wt", encoding="utf-8"
    ) as handle:
        for var, val in (("t2m", 22.5), ("apcp", 0.0)):
            handle.write(
                json.dumps(
                    {
                        "initialization_utc": "2021-05-01T00:00:00+00:00",
                        "lead_hours": 12,
                        "valid_time_utc": "2021-05-01T12:00:00+00:00",
                        "strict_as_of_eligible": False,
                        "variable": var,
                        "mean": val,
                        "valid_cells": 96,
                    }
                )
                + "\n"
            )
    gfs_out = tmp_path / "gfs_staging.json.gz"
    gfs_res = build_gfs_archived_forecast_staging(gfs_dir=gfs_dir, output_path=gfs_out)
    assert gfs_res["run_count"] == 1
    assert gfs_res["strict_as_of_eligible_count"] == 0
    assert gfs_res["is_model_ready_final_dataset"] is False
