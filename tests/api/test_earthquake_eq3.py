"""EQ-3 Active Faults & Geodesic Proximity unit and isolated PostGIS integration tests."""

from __future__ import annotations

from datetime import UTC, datetime
import asyncio
import hashlib
import json
import os
from uuid import uuid4

import httpx
from pyproj import Geod
import pytest
from sqlalchemy import text

from afet360_api.science.spatial import BoundingBox
from afet360_api.earthquake.faults import (
    GEM_GAF_LICENSE_SPDX,
    OUTER_BUFFER_DEG,
    FaultProximityIndex,
    build_bounded_geojson,
    buffered_bbox,
    get_fault_readiness,
    ingest_gem_geojson,
    parse_gem_tuple,
    point_to_geodesic_segment_m,
    verify_fault_license_gate,
)
from afet360_api.earthquake.storage import (
    persist_fault_bundle,
    persist_fault_proximity_results,
)

_GEOD = Geod(ellps="WGS84")


def _sample_geojson() -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "catalog_id": "TEST_GOKOVA_1",
                    "catalog_name": "EMME",
                    "name": "Gokova Fault Test",
                    "slip_type": "Normal",
                    "average_dip": "(55.0,40.0,70.0)",
                    "average_rake": "(-90.0,-110.0,-70.0)",
                    "net_slip_rate": "(1.2,0.5,2.0)",
                    "upper_seis_depth": "(0.0,,)",
                    "lower_seis_depth": "(14.0,,)",
                    "epistemic_quality": "1",
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[27.0, 37.0], [28.0, 37.0]],
                },
            },
            {
                "type": "Feature",
                "properties": {
                    "catalog_id": "TEST_DUP_1",
                    "catalog_name": "EMME",
                    "slip_type": "Normal",
                },
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[27.0, 37.0], [28.0, 37.0]],
                },
            },
            {
                "type": "Feature",
                "properties": {"catalog_id": "TEST_INVALID_POINT"},
                "geometry": {"type": "Point", "coordinates": [27.5, 37.2]},
            },
            {
                "type": "Feature",
                "properties": {"catalog_id": "TEST_OUT_OF_BOUNDS"},
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[27.5, 37.5], [200.0, 37.5]],
                },
            },
            {
                "type": "Feature",
                "properties": {"catalog_id": "TEST_FAR_OUTSIDE_AEGEAN"},
                "geometry": {
                    "type": "LineString",
                    "coordinates": [[-120.0, 35.0], [-119.0, 36.0]],
                },
            },
        ],
    }


def test_fault_readiness_keeps_restricted_sources_blocked() -> None:
    readiness = get_fault_readiness()
    assert readiness.automatic_collection_enabled is False
    assert readiness.official_warning is False
    assert readiness.official_early_warning is False
    by_code = {s.source_code: s for s in readiness.sources}
    assert by_code["gem_gaf_db"].status == "READY_OPEN_LICENSE"
    assert by_code["gem_gaf_db"].allowed_for_ingestion is True
    assert by_code["mta_active_faults"].status == "BLOCKED_REDISTRIBUTION_RESTRICTED"
    assert by_code["mta_active_faults"].allowed_for_ingestion is False
    assert by_code["afad_tdth"].status == "BLOCKED_RIGHTS_UNKNOWN"
    assert by_code["koeri_boun"].status == "BLOCKED_NO_HTTPS"
    assert by_code["efehr_eshm20"].status == "BLOCKED_TLS_CHAIN"


def test_license_gate_fails_closed() -> None:
    verify_fault_license_gate("CC-BY-SA-4.0")
    verify_fault_license_gate("CC-BY-4.0")
    with pytest.raises(ValueError, match="license gate"):
        verify_fault_license_gate(None)
    with pytest.raises(ValueError, match="license gate"):
        verify_fault_license_gate("PROPRIETARY-RESTRICTED")
    with pytest.raises(ValueError, match="license gate"):
        ingest_gem_geojson(
            _sample_geojson(),
            raw_file_sha256="a" * 64,
            raw_file_bytes=100,
            license_spdx="UNKNOWN",
        )


def test_parse_gem_tuple_preserves_missing_bounds() -> None:
    full = parse_gem_tuple("(55.0,35.0,75.0)", "degrees")
    assert full is not None
    assert full.most_likely == 55.0
    assert full.min_value == 35.0
    assert full.max_value == 75.0
    assert full.unit == "degrees"

    partial = parse_gem_tuple("(14.0,,)", "km")
    assert partial is not None
    assert partial.most_likely == 14.0
    assert partial.min_value is None
    assert partial.max_value is None

    assert parse_gem_tuple(None, "km") is None
    assert parse_gem_tuple("(,,)", "km") is None


def test_ingest_gem_geojson_validates_and_separates_raw_vs_clipped() -> None:
    raw_bytes = json.dumps(_sample_geojson()).encode("utf-8")
    bundle = ingest_gem_geojson(
        _sample_geojson(),
        raw_file_sha256=hashlib.sha256(raw_bytes).hexdigest(),
        raw_file_bytes=len(raw_bytes),
        retrieved_at=datetime(2026, 11, 27, 16, 0, tzinfo=UTC),
    )
    ds = bundle.dataset
    assert ds.license_spdx == GEM_GAF_LICENSE_SPDX
    assert ds.share_alike_required is True
    assert ds.outer_buffer_is_new_aoi is False
    assert ds.outer_buffer_deg == OUTER_BUFFER_DEG
    assert ds.total_global_features == 5
    assert ds.valid_buffered_segments == 2  # Gokova + duplicate
    assert ds.invalid_features_rejected == 2  # Point + out-of-bounds
    assert ds.duplicate_features_flagged == 1
    assert ds.aegean_aoi_segments == 2
    assert ds.mugla_offshore_segments == 2
    assert len(bundle.revisions) == 4  # 2 RAW_IMMUTABLE + 2 DERIVED_AOI_CLIPPED
    roles = {r.geometry_role for r in bundle.revisions}
    assert roles == {"RAW_IMMUTABLE", "DERIVED_AOI_CLIPPED"}

    seg0 = bundle.segments[0]
    assert seg0.catalog_id == "TEST_GOKOVA_1"
    assert seg0.uncertainty.average_dip is not None
    assert seg0.uncertainty.average_dip.most_likely == 55.0
    assert seg0.uncertainty.lower_seis_depth is not None
    assert seg0.uncertainty.lower_seis_depth.min_value is None
    assert "accuracy_scale_denominator" in seg0.uncertainty.missing_attributes
    assert seg0.is_duplicate_flagged is False
    assert bundle.segments[1].is_duplicate_flagged is True


def test_analytical_point_to_line_geodesic_not_vertex_only() -> None:
    # Fault along equator from (0.0, 0.0) to (2.0, 0.0); query point directly above midpoint at (1.0, 0.1)
    dist_m, near_lon, near_lat = point_to_geodesic_segment_m(1.0, 0.1, 0.0, 0.0, 2.0, 0.0)
    _, _, expected_m = _GEOD.inv(1.0, 0.1, 1.0, 0.0)
    _, _, vertex_m = _GEOD.inv(1.0, 0.1, 0.0, 0.0)
    assert abs(dist_m - expected_m) < 1.0  # Sub-meter WGS84 ellipsoidal accuracy
    assert dist_m < vertex_m * 0.2  # Clearly NOT vertex-only (~11 km vs ~111 km)
    assert abs(near_lon - 1.0) < 1e-4
    assert abs(near_lat - 0.0) < 1e-4


def test_proximity_edge_effects_and_scientific_boundaries() -> None:
    raw_bytes = json.dumps(_sample_geojson()).encode("utf-8")
    bundle = ingest_gem_geojson(
        _sample_geojson(),
        raw_file_sha256=hashlib.sha256(raw_bytes).hexdigest(),
        raw_file_bytes=len(raw_bytes),
    )
    idx = FaultProximityIndex(bundle.dataset, bundle.segments)

    # 1. Interior point close to Gokova test fault (midpoint 27.5, 37.1 -> ~11.1 km)
    ok_res = idx.compute_proximity(event_id="ev-ok", latitude=37.1, longitude=27.5, depth_km=10.0)
    assert ok_res.coverage_status == "OK"
    assert ok_res.boundary_warning is None
    assert ok_res.distance_km is not None
    assert 10.5 < ok_res.distance_km < 11.5
    assert ok_res.nearest_point_longitude is not None
    assert 27.4 < ok_res.nearest_point_longitude < 27.6  # Interior midpoint, not vertex!
    assert ok_res.is_3d_fault_plane_distance is False
    assert ok_res.fault_association_confirmed is False
    assert ok_res.causal_attribution == "NOT_ESTABLISHED"
    assert ok_res.official_warning is False
    assert ok_res.official_early_warning is False
    assert ok_res.as_of_eligible is False

    # 2. Near-boundary point where nearest fault (~250 km) > distance to coverage edge (~5.5 km)
    edge_res = idx.compute_proximity(event_id="ev-edge", latitude=34.55, longitude=24.55)
    assert edge_res.coverage_status == "BOUNDARY_LIMITED"
    assert edge_res.boundary_warning is not None
    assert edge_res.distance_to_coverage_boundary_km is not None
    assert edge_res.distance_km is not None
    assert edge_res.distance_km > edge_res.distance_to_coverage_boundary_km

    # 3. Outside buffered coverage bounds -> INSUFFICIENT_FAULT_COVERAGE, no fabricated distance
    out_res = idx.compute_proximity(event_id="ev-out", latitude=45.0, longitude=10.0)
    assert out_res.coverage_status == "INSUFFICIENT_FAULT_COVERAGE"
    assert out_res.distance_m is None
    assert out_res.distance_km is None

    # 4. Empty segment dataset -> INSUFFICIENT_FAULT_COVERAGE
    empty_idx = FaultProximityIndex(bundle.dataset, ())
    empty_res = empty_idx.compute_proximity(event_id="ev-empty", latitude=37.1, longitude=27.5)
    assert empty_res.coverage_status == "INSUFFICIENT_FAULT_COVERAGE"
    assert empty_res.distance_km is None


def test_bounded_geojson_attribution_and_limits() -> None:
    raw_bytes = json.dumps(_sample_geojson()).encode("utf-8")
    bundle = ingest_gem_geojson(
        _sample_geojson(),
        raw_file_sha256=hashlib.sha256(raw_bytes).hexdigest(),
        raw_file_bytes=len(raw_bytes),
    )
    gj = build_bounded_geojson(
        bundle.dataset,
        list(bundle.segments),
        bbox=BoundingBox(west=26.5, south=36.0, east=28.5, north=38.0),
        limit=1,
    )
    assert gj["type"] == "FeatureCollection"
    assert gj["metadata"]["license_spdx"] == "CC-BY-SA-4.0"
    assert gj["metadata"]["share_alike_required"] is True
    assert gj["metadata"]["feature_count"] == 1
    assert gj["metadata"]["truncated"] is True
    assert gj["metadata"]["official_warning"] is False

    with pytest.raises(ValueError, match="limit"):
        build_bounded_geojson(bundle.dataset, list(bundle.segments), limit=501)


def test_buffered_bbox_is_valid() -> None:
    b = buffered_bbox(BoundingBox(west=25.0, south=35.0, east=31.5, north=40.5), 0.5)
    assert (b.west, b.south, b.east, b.north) == (24.5, 34.5, 32.0, 41.0)


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_SCIENCE_DB_TESTS") != "1",
    reason="Requires isolated PostGIS",
)
def test_eq3_isolated_postgis_persistence_immutability_and_api() -> None:
    from afet360_api.main import create_app
    from afet360_api.config import Settings
    from scripts.operations_test_db import isolated_database

    raw_bytes = json.dumps(_sample_geojson()).encode("utf-8")
    bundle = ingest_gem_geojson(
        _sample_geojson(),
        raw_file_sha256=hashlib.sha256(raw_bytes).hexdigest(),
        raw_file_bytes=len(raw_bytes),
        retrieved_at=datetime(2026, 11, 27, 16, 0, tzinfo=UTC),
    )
    idx = FaultProximityIndex(bundle.dataset, bundle.segments)
    prox = idx.compute_proximity(event_id="synthetic-ev-1", latitude=37.1, longitude=27.5, depth_km=8.0)

    with isolated_database() as (_name, owner, app_engine):
        with owner.begin() as conn:
            res1 = persist_fault_bundle(conn, bundle)
            assert res1["replayed"] is False
            assert res1["segments_inserted"] == 2
            res2 = persist_fault_bundle(conn, bundle)
            assert res2["replayed"] is True
            inserted_p = persist_fault_proximity_results(conn, [prox])
            assert inserted_p == 1
            assert persist_fault_proximity_results(conn, [prox]) == 0

        # Verify immutability trigger rejects mutation on fault tables
        with pytest.raises(Exception):
            with owner.begin() as conn:
                conn.execute(
                    text("UPDATE science.earthquake_fault_datasets SET doi = 'tampered'")
                )

        # Verify all 7 read-only EQ-3 endpoints
        settings = Settings(
            _env_file=None,
            env="development",
            database_url=app_engine.url.render_as_string(hide_password=False),
        )

        async def check_api() -> None:
            app = create_app(settings)
            async with (
                app.router.lifespan_context(app),
                httpx.AsyncClient(
                    base_url="http://127.0.0.1",
                    transport=httpx.ASGITransport(app=app),
                ) as client,
            ):
                r_ready = await client.get("/api/v1/earthquakes/faults/readiness")
                assert r_ready.status_code == 200
                assert r_ready.json()["persisted_datasets"] == 1
                assert r_ready.json()["readiness"]["automatic_collection_enabled"] is False

                r_ds = await client.get("/api/v1/earthquakes/faults/datasets")
                assert r_ds.status_code == 200
                assert len(r_ds.json()["items"]) == 1

                r_segs = await client.get("/api/v1/earthquakes/faults/segments?aoi=eq-aoi-mugla-offshore-v1")
                assert r_segs.status_code == 200
                seg_items = r_segs.json()["items"]
                assert len(seg_items) == 2
                seg_id = seg_items[0]["id"]

                r_detail = await client.get(f"/api/v1/earthquakes/faults/segments/{seg_id}")
                assert r_detail.status_code == 200
                assert "raw_geometry_wkt" in r_detail.json()["segment"]

                r_prov = await client.get(f"/api/v1/earthquakes/faults/segments/{seg_id}/provenance")
                assert r_prov.status_code == 200
                assert len(r_prov.json()["geometry_revisions"]) == 2
                assert r_prov.json()["provenance"]["license_spdx"] == "CC-BY-SA-4.0"

                r_gj = await client.get(
                    "/api/v1/earthquakes/faults/geojson?west=26.5&south=36.0&east=28.5&north=38.0&limit=1"
                )
                assert r_gj.status_code == 200
                assert r_gj.json()["metadata"]["truncated"] is True
                assert r_gj.json()["metadata"]["license_spdx"] == "CC-BY-SA-4.0"

                r_bad_bbox = await client.get(
                    "/api/v1/earthquakes/faults/geojson?west=30&east=25&south=35&north=40"
                )
                assert r_bad_bbox.status_code == 422

                r_404 = await client.get(f"/api/v1/earthquakes/faults/segments/{uuid4()}")
                assert r_404.status_code == 404

                r_prox_404 = await client.get(
                    f"/api/v1/earthquakes/canonical-events/{uuid4()}/fault-proximity"
                )
                assert r_prox_404.status_code == 404

        asyncio.run(check_api())
