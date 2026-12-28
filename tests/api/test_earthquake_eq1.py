"""Offline unit, security, persistence, and read-only API tests for EQ-1."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
import json
import os
import ssl
import sys
from uuid import NAMESPACE_URL, uuid5

import httpx
import pytest
from sqlalchemy import text

from afet360_api.config import Settings
from afet360_api.earthquake.client import (
    EarthquakeHttpClient,
    check_earthquake_url,
)
from afet360_api.earthquake.contracts import (
    AOI_BY_KEY,
    APPROVED_EARTHQUAKE_AOIS,
    PROVIDER_READINESS_CATALOG,
    ReviewStatus,
    RightsStatus,
    geodesic_distance_km,
)
from afet360_api.earthquake.emsc import fetch_emsc_catalog, parse_emsc_json
from afet360_api.earthquake.isc import (
    fetch_isc_bulletin,
    may_persist_isc,
    parse_isc_quakeml,
)
from afet360_api.earthquake.storage import persist_provider_batch
from afet360_api.earthquake.usgs import (
    fetch_usgs_catalog,
    may_persist_usgs,
    parse_usgs_geojson,
)
from afet360_api.main import create_app
from afet360_api.operational.probe_contracts import ProbeError
from afet360_api.operational.probe_targets import ProbeFailure
from afet360_api.science.spatial import BoundingBox
from scripts.operations_test_db import isolated_database

RETRIEVED = datetime(2026, 11, 27, 15, 0, tzinfo=UTC)
BBOX = BoundingBox(west=26.5, south=35.8, east=30.2, north=38.0)


async def _public_resolver(_host: str) -> list[str]:
    return ["93.184.216.34"]


class _BytesStream(httpx.AsyncByteStream):
    def __init__(self, payload: bytes) -> None:
        self._payload = payload

    async def __aiter__(self):  # type: ignore[no-untyped-def]
        yield self._payload


def _usgs_sample(
    *, mag: float = 6.6, net: str = "us", depth: float | None = 7.0
) -> bytes:
    coords: list[object] = [27.4139, 36.9293]
    if depth is not None:
        coords.append(depth)
    return json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "id": "us20009ynd" if net == "us" else "koeri999",
                    "geometry": {"type": "Point", "coordinates": coords},
                    "properties": {
                        "time": 1500589871390,
                        "updated": 1500599871390,
                        "mag": mag,
                        "magType": "mww",
                        "net": net,
                        "status": "reviewed",
                        "type": "earthquake",
                        "place": "11 km ENE of Kos, Greece",
                        "nst": 42,
                        "gap": 28.5,
                        "rms": 0.72,
                        "horizontalError": 4.2,
                        "depthError": 1.8,
                        "magError": 0.04,
                    },
                }
            ],
        }
    ).encode("utf-8")


def _emsc_sample(*, depth: float | None = 10.0) -> bytes:
    props: dict[str, object] = {
        "unid": "20170720_0000091",
        "source_id": "606436",
        "source_catalog": "EMSC-RTS",
        "auth": "EMSC",
        "time": "2017-07-20T22:31:11.3Z",
        "lastupdate": "2017-07-20T23:10:00.0Z",
        "lat": 36.96,
        "lon": 27.43,
        "mag": 6.6,
        "magtype": "mw",
        "evtype": "ke",
        "flynn_region": "DODECANESE ISLANDS, GREECE",
    }
    if depth is not None:
        props["depth"] = depth
    return json.dumps(
        {
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "id": "20170720_0000091", "properties": props}
            ],
        }
    ).encode("utf-8")


def _isc_quakeml_sample(
    *, depth_type: str = "operator assigned", include_depth: bool = True
) -> bytes:
    depth_block = (
        f"<depth><value>10200.0</value><uncertainty>2100.0</uncertainty></depth>"
        f"<depthType>{depth_type}</depthType>"
        if include_depth
        else ""
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<q:quakeml xmlns:q="http://quakeml.org/xmlns/quakeml/1.2" xmlns="http://quakeml.org/xmlns/bed/1.2">
  <eventParameters publicID="smi:ISC/eventParameters">
    <event publicID="smi:ISC/evid=610790782">
      <type>earthquake</type>
      <description><text>Dodecanese Islands</text></description>
      <preferredOriginID>smi:ISC/origid=1</preferredOriginID>
      <preferredMagnitudeID>smi:ISC/magid=1</preferredMagnitudeID>
      <origin publicID="smi:ISC/origid=1">
        <time><value>2017-07-20T22:31:11.642Z</value><uncertainty>0.18</uncertainty></time>
        <latitude><value>36.9674</value></latitude>
        <longitude><value>27.4232</value></longitude>
        {depth_block}
        <originUncertainty><horizontalUncertainty>3400.0</horizontalUncertainty></originUncertainty>
        <quality><usedStationCount>185</usedStationCount><azimuthalGap>24.0</azimuthalGap><standardError>0.61</standardError></quality>
        <evaluationStatus>reviewed</evaluationStatus>
        <creationInfo><author>ISC</author></creationInfo>
      </origin>
      <origin publicID="smi:ISC/origid=2">
        <time><value>2017-07-20T22:31:11.300Z</value></time>
        <latitude><value>36.95</value></latitude>
        <longitude><value>27.41</value></longitude>
      </origin>
      <magnitude publicID="smi:ISC/magid=1">
        <mag><value>6.64</value><uncertainty>0.05</uncertainty></mag>
        <type>MW</type>
        <creationInfo><author>GCMT</author></creationInfo>
      </magnitude>
      <magnitude publicID="smi:ISC/magid=2">
        <mag><value>6.3</value></mag>
        <type>mb</type>
        <creationInfo><author>ISC</author></creationInfo>
      </magnitude>
    </event>
  </eventParameters>
</q:quakeml>""".encode("utf-8")


def test_approved_research_aois_and_geodesic_distance() -> None:
    assert len(APPROVED_EARTHQUAKE_AOIS) == 2
    aegean = AOI_BY_KEY["eq-aoi-aegean-v1"]
    mugla = AOI_BY_KEY["eq-aoi-mugla-offshore-v1"]
    assert aegean.aoi_id == uuid5(
        NAMESPACE_URL, "afet360:earthquake:aoi:eq-aoi-aegean-v1"
    )
    assert mugla.aoi_id == uuid5(
        NAMESPACE_URL, "afet360:earthquake:aoi:eq-aoi-mugla-offshore-v1"
    )
    assert aegean.bounds_wgs84.west == 25.0 and aegean.bounds_wgs84.east == 31.5
    assert aegean.bounds_wgs84.south == 35.0 and aegean.bounds_wgs84.north == 40.5
    assert mugla.parent_aoi_code == "eq-aoi-aegean-v1"
    assert aegean.distance_method == "WGS84_GEODESIC"
    assert len(aegean.utm_zones_spanned) == 2
    # Bodrum (27.43, 37.03) to Kos (27.29, 36.89) is ~20 km geodesically.
    dist = geodesic_distance_km(27.43, 37.03, 27.29, 36.89)
    assert 15.0 < dist < 25.0


def test_usgs_parsing_rights_and_missing_depth() -> None:
    parsed = parse_usgs_geojson(_usgs_sample(depth=None), retrieved_at=RETRIEVED)
    assert parsed.invalid_count == 0 and len(parsed.records) == 1
    rec = parsed.records[0]
    assert rec.depth_km is None  # Missing depth NEVER filled with 0.0
    assert rec.depth_fixed is None
    assert rec.magnitude_type == "mww"
    assert (
        rec.station_count == 42
        and rec.azimuthal_gap_deg == 28.5
        and rec.rms_residual_s == 0.72
    )
    assert rec.horizontal_uncertainty_km == 4.2 and rec.vertical_uncertainty_km == 1.8
    assert rec.review_status == ReviewStatus.REVIEWED
    assert rec.published_at is None and rec.as_of_eligible is False
    assert may_persist_usgs(rec)

    # Third-party ComCat contributor MUST NOT inherit USGS public-domain persistence.
    contrib = parse_usgs_geojson(
        _usgs_sample(net="koeri"), retrieved_at=RETRIEVED
    ).records[0]
    assert contrib.rights_status == RightsStatus.CONTRIBUTOR_RIGHTS_UNVERIFIED
    assert not may_persist_usgs(contrib)


def test_emsc_parsing_preserves_provider_semantics_and_missing_fields() -> None:
    parsed = parse_emsc_json(_emsc_sample(depth=None), retrieved_at=RETRIEVED)
    assert parsed.invalid_count == 0 and len(parsed.records) == 1
    rec = parsed.records[0]
    assert rec.provider == "emsc" and rec.provider_event_id == "20170720_0000091"
    assert rec.depth_km is None and rec.depth_fixed is None
    assert rec.magnitude == 6.6 and rec.magnitude_type == "mw"
    assert rec.station_count is None and rec.rms_residual_s is None
    assert rec.rights_status == RightsStatus.OPEN_CC_BY_4_0
    assert "CC BY 4.0" in rec.attribution


def test_isc_quakeml_parsing_fixed_depth_multiple_magnitudes_and_fail_closed() -> None:
    fixed = parse_isc_quakeml(
        _isc_quakeml_sample(depth_type="operator assigned"), retrieved_at=RETRIEVED
    ).records[0]
    assert fixed.provider_event_id == "610790782"
    assert fixed.depth_km == pytest.approx(10.2)
    assert fixed.depth_fixed is True
    assert fixed.alternative_origins_count == 1
    assert len(fixed.alternative_magnitudes) == 2
    assert fixed.magnitude == pytest.approx(6.64) and fixed.magnitude_type == "MW"
    assert {m.magnitude_type for m in fixed.alternative_magnitudes} == {"MW", "mb"}
    assert fixed.station_count == 185 and fixed.azimuthal_gap_deg == 24.0
    assert fixed.horizontal_uncertainty_km == pytest.approx(3.4)
    assert fixed.vertical_uncertainty_km == pytest.approx(2.1)
    assert fixed.origin_time_uncertainty_s == pytest.approx(0.18)

    missing_depth = parse_isc_quakeml(
        _isc_quakeml_sample(include_depth=False), retrieved_at=RETRIEVED
    ).records[0]
    assert missing_depth.depth_km is None and missing_depth.depth_fixed is None

    # ISC-CEL and unknown products fail closed.
    assert not may_persist_isc("isc-cel")
    with pytest.raises(PermissionError):
        parse_isc_quakeml(
            _isc_quakeml_sample(), retrieved_at=RETRIEVED, product_id="isc-cel"
        )

    # DTD/XXE rejected.
    with pytest.raises(ValueError):
        parse_isc_quakeml(b"<!DOCTYPE foo><q/>", retrieved_at=RETRIEVED)


def test_provider_readiness_blockers_preserved() -> None:
    by_id = {item.provider_id: item for item in PROVIDER_READINESS_CATALOG}
    assert by_id["afad"].rights_status == RightsStatus.BLOCKED_RIGHTS_UNKNOWN
    assert not by_id["afad"].ingestion_allowed
    assert by_id["koeri"].rights_status == RightsStatus.BLOCKED_NO_HTTPS
    assert by_id["mta"].rights_status == RightsStatus.BLOCKED_REDISTRIBUTION_RESTRICTED
    assert by_id["efehr"].rights_status == RightsStatus.BLOCKED_TLS_CHAIN
    assert by_id["gem_gaf"].rights_status == RightsStatus.DEFERRED_EQ3
    assert all(
        not item.automatic_collection_enabled for item in PROVIDER_READINESS_CATALOG
    )


def test_http_client_security_tls_oversized_rate_limit_and_pagination() -> None:
    # Plaintext HTTP and untrusted host rejected.
    with pytest.raises(ProbeFailure) as exc:
        check_earthquake_url(
            "usgs", httpx.URL("http://earthquake.usgs.gov/fdsnws/event/1/query")
        )
    assert exc.value.category == ProbeError.ADDRESS_BLOCKED

    with pytest.raises(ProbeFailure) as exc2:
        check_earthquake_url(
            "emsc", httpx.URL("https://evil.example/fdsnws/event/1/query")
        )
    assert exc2.value.category == ProbeError.ADDRESS_BLOCKED

    # Non-strict SSLContext rejected.
    insecure = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    insecure.check_hostname = False
    insecure.verify_mode = ssl.CERT_NONE
    with pytest.raises(ValueError):
        EarthquakeHttpClient(ssl_context=insecure)

    async def run_checks() -> None:
        # 1. Oversized response rejected.
        def serve_big(_req: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                headers={"Content-Type": "application/json"},
                stream=_BytesStream(b"x" * 2048),
            )

        async with EarthquakeHttpClient(
            max_bytes=512,
            min_interval_s=0.0,
            max_attempts=1,
            resolver=_public_resolver,
            transport=httpx.MockTransport(serve_big),
        ) as client:
            with pytest.raises(ProbeFailure) as ov:
                await client.get(
                    "usgs",
                    httpx.URL(
                        "https://earthquake.usgs.gov/fdsnws/event/1/query?format=geojson"
                    ),
                    allowed_media=("application/json",),
                )
            assert ov.value.category == ProbeError.RESPONSE_SIZE

        # 2. 429 rate limit retries and succeeds on 2nd attempt.
        calls = {"n": 0}

        def serve_429(_req: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            if calls["n"] == 1:
                return httpx.Response(429, headers={"Retry-After": "0"})
            return httpx.Response(
                200,
                headers={"Content-Type": "application/json"},
                stream=_BytesStream(_usgs_sample()),
            )

        async with EarthquakeHttpClient(
            min_interval_s=0.0,
            max_attempts=2,
            resolver=_public_resolver,
            transport=httpx.MockTransport(serve_429),
        ) as client:
            batch = await fetch_usgs_catalog(
                client,
                start=datetime(2017, 7, 20, 22, 0, tzinfo=UTC),
                end=datetime(2017, 7, 20, 23, 0, tzinfo=UTC),
                bbox=BBOX,
                limit=5,
            )
            assert calls["n"] == 2 and len(batch.records) == 1

        # 3. TLS failure never retried and classified as ProbeError.TLS.
        def serve_tls(_req: httpx.Request) -> httpx.Response:
            err = httpx.ConnectError("tls failed")
            err.__cause__ = ssl.SSLCertVerificationError("bad cert")
            raise err

        async with EarthquakeHttpClient(
            min_interval_s=0.0,
            max_attempts=3,
            resolver=_public_resolver,
            transport=httpx.MockTransport(serve_tls),
        ) as client:
            with pytest.raises(ProbeFailure) as tls_exc:
                await client.get(
                    "isc",
                    httpx.URL("https://www.isc.ac.uk/fdsnws/event/1/query?format=xml"),
                    allowed_media=("application/xml",),
                )
            assert tls_exc.value.category == ProbeError.TLS

        # 4. Bounded pagination stops at max_pages.
        page_calls = {"n": 0}

        def serve_pages(_req: httpx.Request) -> httpx.Response:
            page_calls["n"] += 1
            return httpx.Response(
                200,
                headers={"Content-Type": "application/json"},
                stream=_BytesStream(_emsc_sample()),
            )

        async with EarthquakeHttpClient(
            min_interval_s=0.0,
            max_attempts=1,
            resolver=_public_resolver,
            transport=httpx.MockTransport(serve_pages),
        ) as client:
            batch_emsc = await fetch_emsc_catalog(
                client,
                start=datetime(2017, 7, 20, 22, 0, tzinfo=UTC),
                end=datetime(2017, 7, 20, 23, 0, tzinfo=UTC),
                bbox=BBOX,
                limit=1,
                max_pages=2,
            )
            assert page_calls["n"] == 2 and batch_emsc.downloaded_count == 2

    asyncio.run(run_checks())


@pytest.mark.skipif(
    os.environ.get("AFET360_RUN_SCIENCE_DB_TESTS") != "1",
    reason="Requires isolated PostGIS",
)
def test_eq1_isolated_db_persistence_revisions_and_readonly_api() -> None:
    with isolated_database() as (_, owner, app_engine):
        cfg = Settings(
            _env_file=None,
            env="development",
            database_url=app_engine.url.render_as_string(hide_password=False),
        )

        async def run_db_checks() -> None:
            def serve_usgs(_req: httpx.Request) -> httpx.Response:
                return httpx.Response(
                    200,
                    headers={"Content-Type": "application/json"},
                    stream=_BytesStream(_usgs_sample(mag=6.6)),
                )

            def serve_usgs_v2(_req: httpx.Request) -> httpx.Response:
                return httpx.Response(
                    200,
                    headers={"Content-Type": "application/json"},
                    stream=_BytesStream(_usgs_sample(mag=6.7)),
                )

            def serve_emsc(_req: httpx.Request) -> httpx.Response:
                return httpx.Response(
                    200,
                    headers={"Content-Type": "application/json"},
                    stream=_BytesStream(_emsc_sample()),
                )

            def serve_isc(_req: httpx.Request) -> httpx.Response:
                return httpx.Response(
                    200,
                    headers={"Content-Type": "application/xml"},
                    stream=_BytesStream(_isc_quakeml_sample()),
                )

            w_start = datetime(2017, 7, 20, 22, 25, tzinfo=UTC)
            w_end = datetime(2017, 7, 20, 22, 40, tzinfo=UTC)

            async with EarthquakeHttpClient(
                min_interval_s=0.0,
                resolver=_public_resolver,
                transport=httpx.MockTransport(serve_usgs),
            ) as c_usgs:
                b_usgs = await fetch_usgs_catalog(
                    c_usgs, start=w_start, end=w_end, bbox=BBOX
                )
            async with EarthquakeHttpClient(
                min_interval_s=0.0,
                resolver=_public_resolver,
                transport=httpx.MockTransport(serve_usgs_v2),
            ) as c_usgs2:
                b_usgs_v2 = await fetch_usgs_catalog(
                    c_usgs2, start=w_start, end=w_end, bbox=BBOX
                )
            async with EarthquakeHttpClient(
                min_interval_s=0.0,
                resolver=_public_resolver,
                transport=httpx.MockTransport(serve_emsc),
            ) as c_emsc:
                b_emsc = await fetch_emsc_catalog(
                    c_emsc, start=w_start, end=w_end, bbox=BBOX
                )
            async with EarthquakeHttpClient(
                min_interval_s=0.0,
                resolver=_public_resolver,
                transport=httpx.MockTransport(serve_isc),
            ) as c_isc:
                b_isc = await fetch_isc_bulletin(
                    c_isc, start=w_start, end=w_end, bbox=BBOX
                )

            with owner.begin() as conn:
                s1 = persist_provider_batch(
                    conn,
                    b_usgs,
                    aoi_code="eq-aoi-mugla-offshore-v1",
                    window_start=w_start,
                    window_end=w_end,
                    cutoff_at=RETRIEVED,
                )
                # Duplicate replay is idempotent (0 new revisions, 1 replayed).
                s_dup = persist_provider_batch(
                    conn,
                    b_usgs,
                    aoi_code="eq-aoi-mugla-offshore-v1",
                    window_start=w_start,
                    window_end=w_end,
                    cutoff_at=RETRIEVED,
                )
                # Updated magnitude creates revision 2 while preserving revision 1.
                s2 = persist_provider_batch(
                    conn,
                    b_usgs_v2,
                    aoi_code="eq-aoi-mugla-offshore-v1",
                    window_start=w_start,
                    window_end=w_end,
                    cutoff_at=RETRIEVED,
                )
                s_emsc = persist_provider_batch(
                    conn,
                    b_emsc,
                    aoi_code="eq-aoi-mugla-offshore-v1",
                    window_start=w_start,
                    window_end=w_end,
                    cutoff_at=RETRIEVED,
                )
                s_isc = persist_provider_batch(
                    conn,
                    b_isc,
                    aoi_code="eq-aoi-mugla-offshore-v1",
                    window_start=w_start,
                    window_end=w_end,
                    cutoff_at=RETRIEVED,
                )
                assert s1.inserted_revisions == 1 and s_dup.replayed_duplicates == 1
                assert s2.inserted_revisions == 1
                assert s_emsc.inserted_revisions == 1 and s_isc.inserted_revisions == 1

            # Verify immutability trigger rejects UPDATE on earthquake_provider_records.
            with pytest.raises(Exception):
                with owner.begin() as conn:
                    conn.execute(
                        text(
                            "UPDATE science.earthquake_provider_records SET magnitude = 9.0"
                        )
                    )

            app = create_app(cfg)
            async with (
                app.router.lifespan_context(app),
                httpx.AsyncClient(
                    base_url="http://127.0.0.1",
                    transport=httpx.ASGITransport(app=app),
                ) as api,
            ):
                # Existing Phase 2D endpoints remain backward-compatible.
                st = await api.get("/api/v1/earthquakes/status")
                assert (
                    st.status_code == 200
                    and st.json()["automatic_collection_enabled"] is False
                )

                # New EQ-1 endpoints.
                rd = await api.get("/api/v1/earthquakes/providers/readiness")
                assert (
                    rd.status_code == 200
                    and rd.json()["official_early_warning"] is False
                )

                aois = await api.get("/api/v1/earthquakes/aois")
                assert aois.status_code == 200 and len(aois.json()["items"]) == 2

                evs = await api.get(
                    "/api/v1/earthquakes/provider-events?aoi=eq-aoi-mugla-offshore-v1"
                )
                assert evs.status_code == 200 and len(evs.json()["items"]) == 3
                # Multi-source records remain separate (canonical_event_id is None in EQ-1).
                assert all(
                    item["canonical_event_id"] is None for item in evs.json()["items"]
                )

                revs = await api.get(
                    "/api/v1/earthquakes/provider-events/usgs/us20009ynd/revisions"
                )
                assert revs.status_code == 200 and len(revs.json()["items"]) == 2
                assert revs.json()["items"][0]["magnitude"] == 6.7
                assert revs.json()["items"][1]["magnitude"] == 6.6

                prov = await api.get(
                    "/api/v1/earthquakes/provider-events/isc/610790782/provenance"
                )
                assert prov.status_code == 200 and len(prov.json()["items"]) == 1

        asyncio.run(
            run_db_checks(),
            loop_factory=asyncio.SelectorEventLoop if sys.platform == "win32" else None,
        )
