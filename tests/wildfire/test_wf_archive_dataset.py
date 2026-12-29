"""Comprehensive unit, contract, labeling, leakage, checkpoint, and security tests for WF-ARCHIVE + WF-DATASET."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Literal

import pytest

from afet360_api.wildfire.grid import MUGLA_REFERENCE_SHA256
from afet360_api.wildfire_archive.contracts import (
    ArchiveAuditCheckpoint,
    DatasetReadinessStatus,
    DatasetSampleRecord,
    LabelQualityGrade,
    SpatialCoverageSummary,
    VariableAvailabilityStatus,
    WildfireObservationStatus,
)
from afet360_api.wildfire_archive.dataset_pipeline import (
    PRODUCT_CONTRACTS,
    FireObservationPoint,
    build_cross_hazard_variable_inventory,
    build_dataset_quality_report,
    build_event_grouped_chronological_split,
    classify_cell_observation_status,
    cluster_independent_fire_events,
    validate_sample_temporal_leakage,
    write_dataset_batch,
)
from afet360_api.wildfire_archive.drive_readonly import (
    ArchiveReadOnlyError,
    DriveArchiveConfig,
    ReadOnlyGoogleDriveClient,
    assert_zero_raw_viirs_download,
    redact_secret_text,
)
from afet360_api.wildfire_archive.integrity_audit import (
    audit_archive_files,
    compute_streaming_sha256,
)
from afet360_api.wildfire_archive.reconciliation import reconcile_archive_counts


def _valid_coverage_payload(pair_key: str, platform: str = "NOAA-20") -> bytes:
    obj = {
        "schema_version": "afet360.wildfire.viirs_pair_coverage.v1",
        "data_origin": "OBSERVED",
        "pair_key": pair_key,
        "platform": platform,
        "fire_granule_id": f"G_FIRE_{pair_key}",
        "geo_granule_id": f"G_GEO_{pair_key}",
        "acquisition_timestamp_utc": "2023-07-15T10:30:00.000Z",
        "grid_crs": "EPSG:32635",
        "aoi_reference_sha256": MUGLA_REFERENCE_SHA256,
        "primary_cell_count_total": 229,
        "sensitivity_cell_count_total": 813,
        "primary_cells_observed": 229,
        "sensitivity_cells_observed": 813,
        "aoi_metrics": {"valid_land_fraction": 0.92},
        "primary_cell_records": [],
        "sensitivity_cell_records": [],
    }
    return json.dumps(obj, sort_keys=True).encode("utf-8")


def test_streaming_sha256_and_independent_audit_pass_and_defects() -> None:
    p1 = _valid_coverage_payload("NOAA-20_20230715T103000.000Z")
    p1_sha, p1_len = compute_streaming_sha256([p1[:50], p1[50:]])
    assert p1_len == len(p1)
    assert p1_sha == sha256(p1).hexdigest()

    p2_bad_schema = json.dumps({"schema_version": "wrong", "pair_key": "K2"}).encode("utf-8")
    p2_sha = sha256(p2_bad_schema).hexdigest()

    entries = [
        {
            "pair_key": "NOAA-20_20230715T103000.000Z",
            "package_id": "pkg-14",
            "manifest_sha256": p1_sha,
            "drive_metadata_sha256": p1_sha,
        },
        {
            "pair_key": "K2",
            "package_id": "pkg-14",
            "manifest_sha256": p2_sha,
            "drive_metadata_sha256": p2_sha,
        },
        {
            "pair_key": "K3_HASH_TAMPER",
            "package_id": "pkg-14",
            "manifest_sha256": "0" * 64,
            "drive_metadata_sha256": p1_sha,
        },
        {
            "pair_key": "K4_MISSING",
            "package_id": "pkg-14",
            "manifest_sha256": "1" * 64,
        },
    ]
    blobs: dict[str, bytes] = {
        "NOAA-20_20230715T103000.000Z": p1,
        "K2": p2_bad_schema,
        "K3_HASH_TAMPER": _valid_coverage_payload("K3_HASH_TAMPER"),
    }

    records, summary = audit_archive_files(
        manifest_entries=entries,
        commit_journal_keys={"NOAA-20_20230715T103000.000Z", "K2", "K3_HASH_TAMPER"},
        package_index_by_pair={
            "NOAA-20_20230715T103000.000Z": "pkg-14",
            "K2": "pkg-14",
            "K3_HASH_TAMPER": "pkg-14",
            "K4_MISSING": "pkg-14",
        },
        chunk_provider=lambda e: [blobs[e["pair_key"]]] if e["pair_key"] in blobs else None,
        archive_root_label="LOCAL_TEST_ARCHIVE",
        execution_environment="LOCAL_OFFLINE_TEST",
    )
    assert summary.raw_viirs_bytes_downloaded == 0
    assert summary.passed_pairs == 1
    assert summary.missing_files == 1
    assert summary.hash_mismatches == 1
    assert summary.schema_failures == 1
    assert summary.verdict == "INTEGRITY_DEFECTS_FOUND"
    assert records[0].qc_status == "PASS"
    assert records[1].qc_status == "SCHEMA_INVALID"
    assert records[2].qc_status == "HASH_MISMATCH"
    assert records[3].qc_status == "MISSING"


def test_reconcile_archive_counts_set_difference_proof() -> None:
    manifest_keys = [f"pair_{i:04d}" for i in range(8189)]
    overflow_4 = [f"overflow_{i}" for i in range(4)]
    local_14 = manifest_keys[:14]  # 14 local Jul 2021 keys overlapping manifest

    report = reconcile_archive_counts(
        reference_baseline_count=8193,
        manifest_pair_keys=manifest_keys,
        drive_processed_pair_keys=manifest_keys,
        ledger_completed_pair_keys=manifest_keys,
        journal_committed_pair_keys=manifest_keys,
        cumulative_viirs_counter_reported=8203,
        overflow_pair_keys=overflow_4,
        pilot_reused_pair_keys=manifest_keys[:5],
        local_historical_block_pair_keys=local_14,
        drive_audit_executed=True,
    )
    assert report.delta_baseline_minus_manifest == 4
    assert report.delta_cumulative_minus_manifest == 14
    assert len(report.overflow_pairs_verified) == 4
    assert len(report.local_historical_overlap_with_manifest) == 14
    assert report.unexplained_baseline_delta_count == 0
    assert report.unexplained_cumulative_delta_count == 0
    assert report.reconciliation_status == "FULLY_RECONCILED_BY_SET_PROOF"

    # Without explaining the 14 delta, reconciliation MUST NOT guess and MUST block
    unexplained = reconcile_archive_counts(
        reference_baseline_count=8193,
        manifest_pair_keys=manifest_keys,
        drive_processed_pair_keys=manifest_keys,
        ledger_completed_pair_keys=manifest_keys,
        journal_committed_pair_keys=manifest_keys,
        cumulative_viirs_counter_reported=8203,
        overflow_pair_keys=overflow_4,
        drive_audit_executed=True,
    )
    assert unexplained.unexplained_cumulative_delta_count == 14
    assert unexplained.reconciliation_status == "UNEXPLAINED_DISCREPANCY_BLOCKED"


def test_spatial_coverage_rejects_pilot_as_national() -> None:
    with pytest.raises(ValueError, match="national coverage"):
        SpatialCoverageSummary(
            aoi_name="Mugla Pilot AOI v1",
            aoi_reference_sha256=MUGLA_REFERENCE_SHA256,
            provinces_covered_count=1,
            is_national_coverage=True,
            observed_primary_cells_with_valid_passes=229,
            observed_sensitivity_cells_with_valid_passes=813,
        )


def test_seven_state_label_classification_and_event_clustering() -> None:
    # 1. FIRE_DETECTED
    st, gr, tgt, _ = classify_cell_observation_status(
        fire_pixel_count=3,
        pass_count=2,
        valid_pixel_count=120,
        fire_mask_valid=True,
        cloud_fraction=0.05,
        spatial_coverage_fraction=0.95,
        temporal_completeness_verified=True,
        acquisition_complete=True,
    )
    assert (st, gr, tgt) == (
        WildfireObservationStatus.FIRE_DETECTED,
        LabelQualityGrade.HIGH_VERIFIED,
        1,
    )

    # 2. VALID_OBSERVATION_NO_FIRE_DETECTED (all gates pass)
    st, gr, tgt, _ = classify_cell_observation_status(
        fire_pixel_count=0,
        pass_count=2,
        valid_pixel_count=120,
        fire_mask_valid=True,
        cloud_fraction=0.10,
        spatial_coverage_fraction=0.90,
        temporal_completeness_verified=True,
        acquisition_complete=True,
    )
    assert (st, gr, tgt) == (
        WildfireObservationStatus.VALID_OBSERVATION_NO_FIRE_DETECTED,
        LabelQualityGrade.HIGH_VERIFIED,
        0,
    )

    # 3. NOT_OBSERVED -> NEVER negative (0)
    st, _, tgt, _ = classify_cell_observation_status(
        fire_pixel_count=0,
        pass_count=0,
        valid_pixel_count=0,
        fire_mask_valid=True,
        cloud_fraction=0.0,
        spatial_coverage_fraction=0.0,
        temporal_completeness_verified=True,
        acquisition_complete=True,
    )
    assert st == WildfireObservationStatus.NOT_OBSERVED and tgt is None

    # 4. CLOUD_OBSCURED -> NEVER negative (0)
    st, _, tgt, _ = classify_cell_observation_status(
        fire_pixel_count=0,
        pass_count=2,
        valid_pixel_count=120,
        fire_mask_valid=True,
        cloud_fraction=0.60,
        spatial_coverage_fraction=0.90,
        temporal_completeness_verified=True,
        acquisition_complete=True,
    )
    assert st == WildfireObservationStatus.CLOUD_OBSCURED and tgt is None

    # 5. INVALID_OBSERVATION
    st, _, tgt, _ = classify_cell_observation_status(
        fire_pixel_count=0,
        pass_count=1,
        valid_pixel_count=120,
        fire_mask_valid=False,
        cloud_fraction=0.0,
        spatial_coverage_fraction=0.95,
        temporal_completeness_verified=True,
        acquisition_complete=True,
    )
    assert st == WildfireObservationStatus.INVALID_OBSERVATION and tgt is None

    # 6. INSUFFICIENT_COVERAGE (low pixel coastal cell)
    st, _, tgt, _ = classify_cell_observation_status(
        fire_pixel_count=0,
        pass_count=2,
        valid_pixel_count=12,
        fire_mask_valid=True,
        cloud_fraction=0.0,
        spatial_coverage_fraction=0.95,
        temporal_completeness_verified=True,
        acquisition_complete=True,
    )
    assert st == WildfireObservationStatus.INSUFFICIENT_COVERAGE and tgt is None

    # 7. UNKNOWN (incomplete temporal window)
    st, _, tgt, _ = classify_cell_observation_status(
        fire_pixel_count=0,
        pass_count=2,
        valid_pixel_count=120,
        fire_mask_valid=True,
        cloud_fraction=0.05,
        spatial_coverage_fraction=0.95,
        temporal_completeness_verified=False,
        acquisition_complete=True,
    )
    assert st == WildfireObservationStatus.UNKNOWN and tgt is None

    # Event clustering: 3 overpasses of same fire (within 48h) -> 1 independent event, +1 separate
    t0 = datetime(2023, 7, 15, 10, 0, tzinfo=UTC)
    obs = [
        FireObservationPoint("o1", "cell_001", t0, "NOAA-20"),
        FireObservationPoint("o2", "cell_001", t0 + timedelta(hours=12), "Suomi-NPP"),
        FireObservationPoint("o3", "cell_001", t0 + timedelta(hours=24), "NOAA-21"),
        FireObservationPoint("o4", "cell_001", t0 + timedelta(days=10), "NOAA-20"),
    ]
    mapping = cluster_independent_fire_events(obs, max_temporal_gap_hours=48)
    assert mapping["o1"] == mapping["o2"] == mapping["o3"]
    assert mapping["o4"] != mapping["o1"]
    assert len(set(mapping.values())) == 2


def test_temporal_leakage_monthly_and_reanalysis_guards() -> None:
    cutoff = datetime(2023, 7, 15, 0, 0, tzinfo=UTC)
    sample = DatasetSampleRecord(
        sample_id="s_001",
        grid_id="cell_001",
        spatial_support={"crs": "EPSG:32635", "resolution_m": 10000},
        observation_time=cutoff + timedelta(hours=24),
        information_cutoff_time=cutoff,
        forecast_horizon=24,
        meteorological_features={"t2m": 32.5, "rh2m": None},
        drought_features={"spi_3": -1.4},
        vegetation_features={"ndvi": 0.42},
        terrain_features={"elevation_m": 410.0},
        fire_target=1,
        observation_status=WildfireObservationStatus.FIRE_DETECTED,
        label_quality=LabelQualityGrade.HIGH_VERIFIED,
        independent_event_id="evt_001",
        source_revision="rev_v1",
        provenance={"retrieval_time": cutoff.isoformat()},
        is_synthetic=True,
    )

    # Mid-month July SPI (period_end = July 31 > July 15 cutoff) MUST be flagged
    violations = validate_sample_temporal_leakage(
        sample,
        feature_metadata=[
            {
                "feature_id": "drought_spi_v2",
                "cadence": "MONTHLY",
                "period_end_time": "2023-07-31T23:59:59+00:00",
                "data_class": "RETROSPECTIVE_REANALYSIS",
            },
            {
                "feature_id": "met_temp_2m",
                "observation_time": "2023-07-15T06:00:00+00:00",
                "data_class": "RETROSPECTIVE_REANALYSIS",
            },
        ],
        claim_operational_forecast=True,
    )
    rule_ids = {v["rule_id"] for v in violations}
    assert "LEAK_MONTHLY_BEFORE_MONTH_END" in rule_ids
    assert "LEAK_FUTURE_OBSERVATION_TIME" in rule_ids
    assert "LEAK_REANALYSIS_AS_OPERATIONAL_FORECAST" in rule_ids


def test_split_quality_batch_writer_and_product_contracts(tmp_path: Path) -> None:
    assert len(PRODUCT_CONTRACTS) == 3
    for ptype, pdef in PRODUCT_CONTRACTS.items():
        assert pdef.operational_warning_claim is False
        assert ptype not in pdef.forbidden_substitutions

    inv = build_cross_hazard_variable_inventory()
    vci = next(v for v in inv if v.variable_id == "veg_vci_vhi")
    assert vci.availability_status == VariableAvailabilityStatus.INSUFFICIENT_INPUTS

    base = datetime(2023, 7, 1, 0, 0, tzinfo=UTC)
    samples: list[DatasetSampleRecord] = []
    spec_rows: list[
        tuple[int, str, WildfireObservationStatus, Literal[0, 1] | None, str | None]
    ] = [
        (0, "g1", WildfireObservationStatus.FIRE_DETECTED, 1, "evt_shared"),
        (1, "g1", WildfireObservationStatus.FIRE_DETECTED, 1, "evt_shared"),
        (10, "g1", WildfireObservationStatus.VALID_OBSERVATION_NO_FIRE_DETECTED, 0, None),
        (20, "g1", WildfireObservationStatus.FIRE_DETECTED, 1, "evt_shared"),  # crosses split -> purged
        (25, "g2_holdout", WildfireObservationStatus.VALID_OBSERVATION_NO_FIRE_DETECTED, 0, None),
        (35, "g1", WildfireObservationStatus.VALID_OBSERVATION_NO_FIRE_DETECTED, 0, None),
    ]
    for i, (day_off, grid, status, tgt, ev_id) in enumerate(spec_rows):
        cut = base + timedelta(days=day_off)
        samples.append(
            DatasetSampleRecord(
                sample_id=f"samp_{i}",
                grid_id=grid,
                spatial_support={"crs": "EPSG:32635"},
                observation_time=cut + timedelta(hours=24),
                information_cutoff_time=cut,
                forecast_horizon=24,
                meteorological_features={"t2m": 30.0 + i},
                drought_features={"spi_3": -1.0},
                vegetation_features={"ndvi": None},
                terrain_features={"elev": 500.0},
                fire_target=tgt,
                observation_status=status,
                label_quality=LabelQualityGrade.HIGH_VERIFIED,
                independent_event_id=ev_id,
                source_revision="v1",
                provenance={"source": "test"},
                is_synthetic=True,
            )
        )

    split = build_event_grouped_chronological_split(
        samples,
        train_end_utc=base + timedelta(days=15),
        val_end_utc=base + timedelta(days=30),
        embargo_hours=72,
        spatial_holdout_grids={"g2_holdout"},
    )
    assert split["random_split_prohibited"] is True
    assert split["preprocessing_fit_scope"] == "TRAINING_FOLD_ONLY"
    assert split["assignments"]["samp_3"] == "EMBARGO_PURGED"
    assert split["assignments"]["samp_4"] == "SPATIAL_HOLDOUT_TEST"

    qa = build_dataset_quality_report(
        samples=samples,
        split_manifest=split,
        aoi_coverage_label="Mugla Pilot AOI v1 (synthetic test)",
        is_synthetic=True,
    )
    assert qa.readiness_status == DatasetReadinessStatus.MODEL_DATA_INSUFFICIENT
    assert qa.independent_fire_events == 1
    assert qa.feature_missingness["ndvi"] == 1.0

    batch_info = write_dataset_batch(samples, output_dir=tmp_path, partition_key="2023-07")
    assert batch_info["row_count"] == len(samples)
    assert Path(batch_info["jsonl_gz_path"]).is_file()


def test_security_readonly_drive_checkpoint_and_notebook_contract() -> None:
    # 1. Raw VIIRS download permanently blocked
    with pytest.raises(ArchiveReadOnlyError):
        assert_zero_raw_viirs_download(
            url="https://data.lpdaac.earthdatacloud.nasa.gov/lp-prod-protected/VNP14IMG.002/x.nc"
        )

    # 2. Write outside allowlisted ml_dataset/v1 blocked
    fake_secret = "GOCSPX" + "-unit-test-placeholder"
    fake_refresh = "1//" + "0gUnitTestPlaceholder"
    cfg = DriveArchiveConfig(
        client_id="cid",
        client_secret=fake_secret,
        refresh_token=fake_refresh,
    )
    client = ReadOnlyGoogleDriveClient(cfg)
    with pytest.raises(ArchiveReadOnlyError):
        client.upload_output_bytes("production_folder_id", "evil.json", b"{}")
    client.close()

    # 3. Secret redaction
    fake_access = "ya29." + "UnitTestPlaceholder"
    raw_log = f"token={fake_access} secret={fake_secret} rt={fake_refresh}"
    redacted = redact_secret_text(raw_log, extra_secrets=cfg.secret_values())
    assert fake_secret not in redacted
    assert "ya29." not in redacted
    assert fake_refresh not in redacted

    # 4. Checkpoint contract round-trip
    ckpt = ArchiveAuditCheckpoint(
        session_id="sess_01",
        updated_at_utc=datetime.now(UTC),
        stage="AUDIT_IN_PROGRESS",
        completed_pair_keys=("p1", "p2"),
        drive_scientific_bytes_read=1024,
        raw_viirs_bytes_downloaded=0,
        wall_seconds_elapsed=12.5,
    )
    ckpt2 = ArchiveAuditCheckpoint.model_validate_json(ckpt.model_dump_json())
    assert ckpt2.raw_viirs_bytes_downloaded == 0
    assert ckpt2.completed_pair_keys == ("p1", "p2")

    # 5. Kaggle notebook contract verification (11 code cells, default approval False, 0 secrets)
    nb_path = (
        Path(__file__).resolve().parents[2]
        / "notebooks"
        / "AFET360_Wildfire_Scientific_Archive_And_Dataset_Kaggle.ipynb"
    )
    nb_raw = nb_path.read_text(encoding="utf-8")
    assert redact_secret_text(nb_raw) == nb_raw
    nb: dict[str, Any] = json.loads(nb_raw)
    code_cells = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert len(code_cells) == 11
    assert "APPROVE_REAL_DATASET_PRODUCTION = False" in nb_raw
    assert "39_600.0" in nb_raw
