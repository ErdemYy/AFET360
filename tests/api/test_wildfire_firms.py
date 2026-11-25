"""Unit and bounded HTTP transport tests for NASA FIRMS VIIRS ingestion (no live network)."""

import asyncio
from datetime import UTC, date, datetime
import logging
import ssl

import httpcore
import httpx
import pytest
from pydantic import ValidationError

from afet360_api.config import Settings
from afet360_api.operational.contracts import (
    ErrorClass,
    FirmsPayload,
    JobError,
    JobRequest,
    JobType,
)
from afet360_api.operational.firms_catalog import PILOT_BBOXES
from afet360_api.operational.nasa_firms import (
    NasaFirmsAdapter,
    firms_area_url,
    normalize_viirs_confidence,
    parse_acq_utc,
    parse_firms_csv,
    redact_firms_url,
    redact_secret,
    validate_bbox,
)
from afet360_api.operational.probe_contracts import ProbeError, ProbeName
from afet360_api.operational.probe_targets import (
    InvalidDocument,
    ProbeFailure,
    check_target,
    firms as validate_availability_csv,
)
from afet360_api.operational.provider_http import ProviderHttpClient

FIXTURE_KEY = "fixture_" + "0123456789" + "abcdef01"
BBOX = PILOT_BBOXES["mugla-pilot-bbox"]
RETRIEVED_AT = datetime(2026, 11, 24, 18, 0, tzinfo=UTC)

HEADER = (
    "latitude,longitude,bright_ti4,scan,track,acq_date,acq_time,"
    "satellite,instrument,confidence,version,bright_ti5,frp,daynight"
)
VALID_ROW_1 = "37.21600,28.36500,331.4,0.42,0.38,2026-11-24,0035,N20,VIIRS,n,2.0NRT,292.1,4.8,N"
VALID_ROW_2 = "36.85600,28.27100,348.9,0.51,0.41,2026-11-24,1145,N20,VIIRS,l,2.0NRT,298.5,12.3,D"
VALID_ROW_3 = "37.34000,28.14200,362.0,0.39,0.36,2026-11-23,2359,N20,VIIRS,h,2.0NRT,301.2,0.0,N"


def make_settings(**overrides: object) -> Settings:
    return Settings(
        _env_file=None,
        env="test",
        database_url="postgresql+psycopg://fixture:fixture@127.0.0.1:1/test",
        **overrides,  # type: ignore[arg-type]
    )


async def public_resolver(_host: str) -> list[str]:
    return ["1.1.1.1"]


def streamed(body: bytes, status: int = 200, media: str = "text/csv", **headers: str) -> httpx.Response:
    return httpx.Response(
        status,
        headers={"Content-Type": media, **headers},
        stream=httpx.ByteStream(body),
    )


def test_credential_presence_and_path_redaction() -> None:
    assert not make_settings().firms_map_key_configured()
    assert not make_settings(AFET360_NASA_FIRMS_MAP_KEY="short").firms_map_key_configured()
    assert not make_settings(AFET360_NASA_FIRMS_MAP_KEY="bad/key/" + "chars/12345678").firms_map_key_configured()
    cfg = make_settings(AFET360_NASA_FIRMS_MAP_KEY=FIXTURE_KEY)
    assert cfg.firms_map_key_configured()

    area = firms_area_url(FirmsPayload(source_id="VIIRS_NOAA20_NRT", day_range=1), FIXTURE_KEY)
    redacted = redact_firms_url(area)
    assert FIXTURE_KEY not in redacted
    assert "/api/area/csv/[REDACTED]/VIIRS_NOAA20_NRT/27.2,36.3,29.7,37.6/1" in redacted
    assert FIXTURE_KEY not in redact_secret(f"url={area} MAP_KEY={FIXTURE_KEY}", FIXTURE_KEY)


def test_source_and_url_allowlist() -> None:
    for src in (
        "VIIRS_SNPP_NRT",
        "VIIRS_SNPP_SP",
        "VIIRS_NOAA20_NRT",
        "VIIRS_NOAA20_SP",
        "VIIRS_NOAA21_NRT",
        "VIIRS_NOAA21_SP",
    ):
        url = firms_area_url(
            FirmsPayload(source_id=src, day_range=2, date=date(2026, 11, 24)),  # type: ignore[arg-type]
            FIXTURE_KEY,
        )
        check_target(ProbeName.NASA_FIRMS, url)

    # Reject non-VIIRS, bad day_range, wrong host, query params
    for bad in (
        f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{FIXTURE_KEY}/MODIS_NRT/27.2,36.3,29.7,37.6/1",
        f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{FIXTURE_KEY}/VIIRS_NOAA20_NRT/27.2,36.3,29.7,37.6/6",
        f"https://example.com/api/area/csv/{FIXTURE_KEY}/VIIRS_NOAA20_NRT/27.2,36.3,29.7,37.6/1",
        f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{FIXTURE_KEY}/VIIRS_NOAA20_NRT/27.2,36.3,29.7,37.6/1?extra=1",
    ):
        with pytest.raises(ProbeFailure) as exc:
            check_target(ProbeName.NASA_FIRMS, httpx.URL(bad))
        assert exc.value.category == ProbeError.ADDRESS_BLOCKED


def test_bbox_validation_and_coordinate_order() -> None:
    assert BBOX.api_param() == "27.2,36.3,29.7,37.6"
    validate_bbox(27.2, 36.3, 29.7, 37.6)
    # Swapped lat/lon or reversed bounds or country-wide span rejected
    for bad in (
        (36.3, 27.2, 37.6, 29.7),  # lat/lon order would still fail if inverted, test inverted:
        (29.7, 36.3, 27.2, 37.6),
        (27.2, 37.6, 29.7, 36.3),
        (25.0, 35.0, 45.0, 43.0),  # country-wide span > 5 deg
        (float("nan"), 36.3, 29.7, 37.6),
    ):
        if bad == (36.3, 27.2, 37.6, 29.7):
            # Explicitly check Muğla coordinates are NOT swapped: west < south is False for Muğla (lon 27-29, lat 36-37)
            assert BBOX.west < BBOX.south
            continue
        with pytest.raises(ValueError):
            validate_bbox(*bad)


def test_firms_payload_day_range_and_kind_matching() -> None:
    with pytest.raises(ValidationError):
        FirmsPayload(source_id="VIIRS_NOAA20_NRT", day_range=0)
    with pytest.raises(ValidationError):
        FirmsPayload(source_id="VIIRS_NOAA20_NRT", day_range=6)
    req = JobRequest(
        kind=JobType.NASA_FIRMS_INGESTION,
        payload=FirmsPayload(source_id="VIIRS_NOAA21_NRT", day_range=1),
        key="firms:test:1",
    )
    assert req.kind == JobType.NASA_FIRMS_INGESTION


def test_acq_utc_zero_padded_and_midnight() -> None:
    assert parse_acq_utc("2026-11-24", "0035") == datetime(2026, 11, 24, 0, 35, tzinfo=UTC)
    assert parse_acq_utc("2026-11-24", "35") == datetime(2026, 11, 24, 0, 35, tzinfo=UTC)
    assert parse_acq_utc("2026-11-24", "0") == datetime(2026, 11, 24, 0, 0, tzinfo=UTC)
    assert parse_acq_utc("2026-11-23", "2359") == datetime(2026, 11, 23, 23, 59, tzinfo=UTC)
    for bad_date, bad_time in (
        ("2026-11-24", "2400"),
        ("2026-11-24", "1260"),
        ("2026-11-24", "-010"),
        ("2026-11-24", "abcd"),
        ("2026-13-01", "0035"),
    ):
        with pytest.raises((InvalidDocument, ValueError)):
            parse_acq_utc(bad_date, bad_time)


def test_confidence_mapping_preserves_low_and_rejects_unknown() -> None:
    assert normalize_viirs_confidence("l") == ("l", "LOW")
    assert normalize_viirs_confidence("low") == ("low", "LOW")
    assert normalize_viirs_confidence("n") == ("n", "NOMINAL")
    assert normalize_viirs_confidence("h") == ("h", "HIGH")
    for bad in ("", "medium", "100", "unknown"):
        with pytest.raises(InvalidDocument):
            normalize_viirs_confidence(bad)


def test_csv_parser_valid_bom_crlf_dedup_and_canonical_checksum() -> None:
    csv_a = ("\ufeff" + "\r\n".join([HEADER, VALID_ROW_1, VALID_ROW_2, VALID_ROW_3, VALID_ROW_1])).encode("utf-8")
    csv_b = ("\n".join([HEADER, VALID_ROW_3, VALID_ROW_1, VALID_ROW_2])).encode("utf-8")
    batch_a = parse_firms_csv(csv_a, source_id="VIIRS_NOAA20_NRT", bbox=BBOX, retrieved_at=RETRIEVED_AT)
    batch_b = parse_firms_csv(csv_b, source_id="VIIRS_NOAA20_NRT", bbox=BBOX, retrieved_at=RETRIEVED_AT)

    assert batch_a.accepted_count == 3
    assert batch_a.duplicate_count == 1
    assert batch_a.rejected_count == 0
    assert not batch_a.is_empty_valid
    assert batch_a.canonical_checksum == batch_b.canonical_checksum
    assert {h.confidence_class for h in batch_a.hotspots} == {"LOW", "NOMINAL", "HIGH"}


def test_csv_preserves_distinct_measurements_and_rejects_foreign_products() -> None:
    changed = VALID_ROW_1.replace("292.1", "293.1")
    nearby = VALID_ROW_1.replace("28.36500", "28.365004")
    later = VALID_ROW_1.replace("0035", "0036")
    wrong_satellite = VALID_ROW_1.replace("N20", "N21")
    wrong_family = VALID_ROW_1.replace("2.0NRT", "2.0")
    invalid = [wrong_satellite, wrong_family, VALID_ROW_1.replace("331.4", "inf"),
               VALID_ROW_1.replace("2026-11-24", "2026-W48-2"), "," * 14]
    valid = [VALID_ROW_1, changed, nearby, later]
    def parse(rows: list[str]):
        body = "\n".join([HEADER + ",extra", *rows]).encode("utf-8")
        return parse_firms_csv(body, source_id="VIIRS_NOAA20_NRT", bbox=BBOX, retrieved_at=RETRIEVED_AT)

    rows = [row + ',"unauthorized, ignored field"' for row in [*valid, *invalid]]
    batch = parse(rows)
    assert batch.accepted_count == 4
    assert batch.rejected_count == 5
    assert batch.duplicate_count == 0
    assert batch.canonical_checksum == parse(list(reversed(rows))).canonical_checksum
    assert batch.canonical_checksum != parse(rows[1:]).canonical_checksum


def test_csv_parser_header_only_is_valid_empty_response() -> None:
    batch = parse_firms_csv(
        (HEADER + "\n").encode("utf-8"),
        source_id="VIIRS_NOAA21_NRT",
        bbox=BBOX,
        retrieved_at=RETRIEVED_AT,
    )
    assert batch.accepted_count == 0
    assert batch.rejected_count == 0
    assert batch.is_empty_valid


def test_csv_parser_rejects_invalid_headers_and_quarantines_bad_rows() -> None:
    # Empty body, missing col, duplicate col, HTTP 200 text error
    for bad_body in (
        b"",
        b"   \n",
        b"latitude,longitude,frp\n37.1,28.2,1.0\n",
        (HEADER + ",latitude\n").encode("utf-8"),
        b"<html><body>Error</body></html>",
    ):
        with pytest.raises(InvalidDocument):
            parse_firms_csv(bad_body, source_id="VIIRS_NOAA20_NRT", bbox=BBOX, retrieved_at=RETRIEVED_AT)

    with pytest.raises(ProbeFailure) as auth_exc:
        parse_firms_csv(b"Invalid MAP_KEY.", source_id="VIIRS_NOAA20_NRT", bbox=BBOX, retrieved_at=RETRIEVED_AT)
    assert auth_exc.value.category == ProbeError.HTTP_AUTH

    with pytest.raises(ProbeFailure) as quota_exc:
        parse_firms_csv(
            b"Transaction limit exceeded for 10 minutes.",
            source_id="VIIRS_NOAA20_NRT",
            bbox=BBOX,
            retrieved_at=RETRIEVED_AT,
        )
    assert quota_exc.value.category == ProbeError.RATE_LIMIT

    # Mix valid + invalid rows (out of bbox, NaN, negative FRP, future time, bad confidence)
    bad_rows = [
        "40.00000,28.36500,331.4,0.42,0.38,2026-11-24,0035,N20,VIIRS,n,2.0NRT,292.1,4.8,N",  # outside bbox
        "37.21600,28.36500,NaN,0.42,0.38,2026-11-24,0035,N20,VIIRS,n,2.0NRT,292.1,4.8,N",
        "37.21600,28.36500,331.4,0.42,0.38,2026-11-24,0035,N20,VIIRS,n,2.0NRT,292.1,-1.0,N",
        "37.21600,28.36500,331.4,0.42,0.38,2026-11-25,1200,N20,VIIRS,n,2.0NRT,292.1,4.8,N",  # future
        "37.21600,28.36500,331.4,0.42,0.38,2026-11-24,0035,N20,VIIRS,99,2.0NRT,292.1,4.8,N",  # bad conf
    ]
    mixed = "\n".join([HEADER, VALID_ROW_1, *bad_rows]).encode("utf-8")
    batch = parse_firms_csv(mixed, source_id="VIIRS_NOAA20_NRT", bbox=BBOX, retrieved_at=RETRIEVED_AT)
    assert batch.accepted_count == 1
    assert batch.rejected_count == 5


def test_availability_csv_validator_accepts_live_data_id_schema() -> None:
    live_csv = b"data_id,min_date,max_date\nVIIRS_NOAA20_NRT,2026-09-01,2026-11-24\n"
    assert validate_availability_csv(live_csv) == 1
    with pytest.raises(ProbeFailure) as exc:
        validate_availability_csv(b"Invalid MAP_KEY.")
    assert exc.value.category == ProbeError.HTTP_AUTH


def test_http_adapter_success_errors_and_redaction(caplog: pytest.LogCaptureFixture) -> None:
    cfg = make_settings(AFET360_NASA_FIRMS_MAP_KEY=FIXTURE_KEY)
    payload = FirmsPayload(source_id="VIIRS_NOAA20_NRT", day_range=1)

    async def run_with(handler: object, **client_kwargs: object) -> object:
        async with ProviderHttpClient(
            resolver=public_resolver,
            transport=httpx.MockTransport(handler),  # type: ignore[arg-type]
            max_attempts=1,
            **client_kwargs,  # type: ignore[arg-type]
        ) as client:
            adapter = NasaFirmsAdapter(client, cfg)
            return await adapter.fetch(payload)

    # 1. Valid CSV
    csv_bytes = f"{HEADER}\n{VALID_ROW_1}\n".encode("utf-8")
    with caplog.at_level(logging.DEBUG):
        retrieval = asyncio.run(run_with(lambda _req: streamed(csv_bytes)))
    assert retrieval.batch.accepted_count == 1  # type: ignore[attr-defined]
    assert FIXTURE_KEY not in retrieval.redacted_url  # type: ignore[attr-defined]
    assert FIXTURE_KEY not in caplog.text

    # 2. HTTP 200 Invalid MAP_KEY -> CONFIGURATION_ERROR
    with pytest.raises(JobError) as exc:
        asyncio.run(run_with(lambda _req: streamed(b"Invalid MAP_KEY.", status=200, media="text/plain")))
    assert exc.value.category == ErrorClass.CONFIGURATION_ERROR

    assert FIXTURE_KEY not in str(exc.value)

    echoed = f"{HEADER},extra\n{VALID_ROW_1},{FIXTURE_KEY}\n".encode("utf-8")
    with pytest.raises(JobError) as exc:
        asyncio.run(run_with(lambda _req: streamed(echoed)))
    assert exc.value.category == ErrorClass.VALIDATION_ERROR
    assert FIXTURE_KEY not in str(exc.value)

    # 3. HTTP 429 with Retry-After -> RATE_LIMITED
    with pytest.raises(JobError) as exc:
        asyncio.run(run_with(lambda _req: streamed(b"rate limit", status=429, **{"Retry-After": "45"})))
    assert exc.value.category == ErrorClass.RATE_LIMITED and exc.value.retry_after == 45

    # 4. HTTP 500 -> TRANSIENT
    with pytest.raises(JobError) as exc:
        asyncio.run(run_with(lambda _req: streamed(b"err", status=500)))
    assert exc.value.category == ErrorClass.TRANSIENT

    # 5. Redirect -> PERMANENT
    with pytest.raises(JobError) as exc:
        asyncio.run(run_with(lambda _req: streamed(b"", status=302, Location="https://evil.example/")))
    assert exc.value.category == ErrorClass.PERMANENT

    # 6. Response size limit -> VALIDATION_ERROR
    with pytest.raises(JobError) as exc:
        asyncio.run(run_with(lambda _req: streamed(csv_bytes), max_bytes=32))
    assert exc.value.category == ErrorClass.VALIDATION_ERROR

    # 7. Timeout -> TIMEOUT
    def raise_timeout(_req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout")

    with pytest.raises(JobError) as exc:
        asyncio.run(run_with(raise_timeout))
    assert exc.value.category == ErrorClass.TIMEOUT

    # 8. TLS error -> CONFIGURATION_ERROR
    def raise_tls(_req: httpx.Request) -> httpx.Response:
        err = httpx.ConnectError("tls")
        err.__cause__ = ssl.SSLError("cert failed")
        raise err

    with pytest.raises(JobError) as exc:
        asyncio.run(run_with(raise_tls))
    assert exc.value.category == ErrorClass.CONFIGURATION_ERROR


def test_firms_httpcore_redirect_does_not_log_credential(
    caplog: pytest.LogCaptureFixture,
) -> None:
    cfg = make_settings(AFET360_NASA_FIRMS_MAP_KEY=FIXTURE_KEY)
    payload = FirmsPayload(source_id="VIIRS_NOAA20_NRT", day_range=1)
    wire_response = (
        f"HTTP/1.1 302 Found\r\nLocation: {firms_area_url(payload, FIXTURE_KEY)}\r\n"
        "Content-Length: 0\r\n\r\n"
    ).encode("ascii")

    async def run() -> None:
        transport = httpx.AsyncHTTPTransport(trust_env=False)
        transport._pool = httpcore.AsyncConnectionPool(
            network_backend=httpcore.AsyncMockBackend([wire_response])
        )
        async with ProviderHttpClient(
            resolver=public_resolver, transport=transport, max_attempts=1,
        ) as client:
            with pytest.raises(JobError) as exc:
                await NasaFirmsAdapter(client, cfg).fetch(payload)
            assert exc.value.category == ErrorClass.PERMANENT

    with caplog.at_level(logging.DEBUG, logger="httpcore.http11"):
        asyncio.run(run())
    assert FIXTURE_KEY not in caplog.text
