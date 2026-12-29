"""LIVE-1 Source-Specific Pilot Adapters & 29-Source Adapter Readiness Catalog.

First live pilot strictly uses the 3 LIVE-0 verified open sources:
  A. USGS ComCat (`eq_usgs_comcat`) — Turkey + surrounding bbox, M>=2.0, event/revision separation.
  B. Open-Meteo (`met_open_meteo_forecast`) — 5 bounded research points (NEVER national grid),
     strict_as_of_eligible=False when publication/init proof is absent.
  C. IOC UNESCO SLSMF (`ts_ioc_slsmf_stations`) — strictly separates station catalog metadata
     from actual sea-level measurement series; keeps NOT_AVAILABLE if no real measurements.

Also provides adapter readiness contracts for all 29 registered sources including
NOAA GFS/GEFS, ECMWF Open Data, GloFAS, GPM IMERG, MODIS, and NASA FIRMS (fail-closed
for auth-required sources; NASA FIRMS MAP_KEY requires separate user approval).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from urllib.parse import urlparse
from uuid import uuid4

from .ingestion import (
    LiveHttpClient,
    NormalizedLiveRecord,
    QuarantineItem,
    SourcePermissionError,
    parse_ioc_slsmf_measurement_json,
    parse_ioc_slsmf_stations_json,
    parse_open_meteo_forecast_json,
    parse_usgs_comcat_geojson,
)
from .repository import LiveRepository, PersistedBatchSummary
from .scheduler import JobExecutionResult
from .source_registry import LIVE_SOURCE_REGISTRY, LiveSourceSpec

# Turkey + surrounding tectonic research bounding box (USGS ComCat)
TURKIYE_SEISMIC_BBOX: dict[str, float] = {
    "minlatitude": 34.5,
    "maxlatitude": 43.0,
    "minlongitude": 24.5,
    "maxlongitude": 45.5,
}

# Controlled 5-point meteorological pilot (explicitly NOT a national grid)
PILOT_OPEN_METEO_POINTS: tuple[dict[str, Any], ...] = (
    {"location_key": "TR_ANKARA_PILOT", "latitude": 39.9334, "longitude": 32.8597},
    {"location_key": "TR_ISTANBUL_PILOT", "latitude": 41.0082, "longitude": 28.9784},
    {"location_key": "TR_IZMIR_PILOT", "latitude": 38.4237, "longitude": 27.1428},
    {"location_key": "TR_MUGLA_PILOT", "latitude": 37.2153, "longitude": 28.3636},
    {"location_key": "TR_ERZURUM_PILOT", "latitude": 39.9043, "longitude": 41.2679},
)

# Bounded subset of regional IOC SLSMF tide-gauge codes for measurement verification
PILOT_IOC_MEASUREMENT_CANDIDATE_CODES: tuple[str, ...] = (
    "ant1",
    "bodr",
    "erdk",
    "marm",
    "sino",
)

LIVE1_FIRST_PILOT_SOURCES: frozenset[str] = frozenset(
    {
        "eq_usgs_comcat",
        "met_open_meteo_forecast",
        "ts_ioc_slsmf_stations",
    }
)


@dataclass(frozen=True)
class AdapterReadinessSpec:
    source_id: str
    hazard_module: str
    provider: str
    adapter_status: str  # PILOT_ACTIVE_VERIFIED | ADAPTER_CONTRACT_READY | AUTH_GATED_FAIL_CLOSED | INSTITUTIONAL_BLOCKED | OFFICIAL_WARNING_PROHIBITED | STATIC_LOCAL
    live1_pilot_enabled: bool
    auth_required: bool
    requires_separate_user_approval: bool
    large_archive_download_disabled: bool
    allowed_hosts: tuple[str, ...]
    notes: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def build_adapter_readiness_catalog() -> list[dict[str, object]]:
    """Return adapter readiness status for all 29 registered live sources."""
    out: list[dict[str, object]] = []
    for spec in LIVE_SOURCE_REGISTRY:
        host = urlparse(spec.endpoint_url).hostname if spec.endpoint_url else None
        allowed = (host,) if host else ()

        if spec.source_id in LIVE1_FIRST_PILOT_SOURCES:
            status = "PILOT_ACTIVE_VERIFIED"
            pilot_on = True
            sep_approval = False
            notes = "Verified in LIVE-0; included in controlled LIVE-1 pilot allowlist."
        elif spec.official_warning_channel:
            status = "OFFICIAL_WARNING_PROHIBITED"
            pilot_on = False
            sep_approval = True
            notes = "Official warning channel activation prohibited (official_warning=false)."
        elif spec.data_role == "STATIC_REFERENCE":
            status = "STATIC_LOCAL"
            pilot_on = False
            sep_approval = False
            notes = "Static local reference archive; no live polling required."
        elif spec.source_id in ("wf_nasa_firms_viirs_nrt", "wf_modis_active_fire"):
            status = "AUTH_GATED_FAIL_CLOSED"
            pilot_on = False
            sep_approval = True
            notes = "Adapter contract ready; NASA FIRMS MAP_KEY requires separate explicit user approval; Kaggle/Drive isolated."
        elif spec.auth_required:
            status = "AUTH_GATED_FAIL_CLOSED"
            pilot_on = False
            sep_approval = True
            notes = "Adapter contract ready; credentials/terms required (fail-closed)."
        elif not spec.ingestion_permitted:
            status = "INSTITUTIONAL_BLOCKED"
            pilot_on = False
            sep_approval = True
            notes = f"Fail-closed: access_status={spec.access_status}."
        else:
            # Open sources like NOAA GFS/GEFS, ECMWF Open Data, MODIS STAC, etc.
            status = "ADAPTER_CONTRACT_READY"
            pilot_on = False
            sep_approval = False
            notes = "Adapter readiness defined; excluded from LIVE-1 first pilot to avoid bulk meteorological archive downloads."

        out.append(
            AdapterReadinessSpec(
                source_id=spec.source_id,
                hazard_module=spec.hazard_module,
                provider=spec.provider,
                adapter_status=status,
                live1_pilot_enabled=pilot_on,
                auth_required=spec.auth_required,
                requires_separate_user_approval=sep_approval,
                large_archive_download_disabled=True,
                allowed_hosts=allowed,
                notes=notes,
            ).to_dict()
        )
    return out


def execute_usgs_comcat_acquisition(
    spec: LiveSourceSpec,
    *,
    client: LiveHttpClient,
    repo: LiveRepository,
    now_utc: datetime,
    dataset_revision: str = "live1-usgs-v1",
    lookback_days: int = 7,
) -> tuple[JobExecutionResult, PersistedBatchSummary | None]:
    """Acquire recent Turkey + surrounding USGS ComCat earthquakes with event/revision separation."""
    if not spec.ingestion_permitted or not spec.endpoint_url:
        raise SourcePermissionError(f"Source {spec.source_id} is not permitted.")

    health = repo.get_source_health(spec.source_id) or {}
    budget = repo.load_rate_budget(spec)
    client.register_rate_budget(budget)
    run_id = f"live1-usgs-{now_utc.strftime('%Y%m%dT%H%M%SZ')}-{uuid4().hex[:6]}"

    watermark_dt = health.get("watermark_utc")
    if isinstance(watermark_dt, datetime):
        # Overlap by 2 hours to safely capture provider revisions and late-arriving detections!
        start_dt = watermark_dt.astimezone(UTC) - timedelta(hours=2)
    else:
        start_dt = now_utc - timedelta(days=lookback_days)

    params: dict[str, Any] = {
        "format": "geojson",
        "starttime": start_dt.strftime("%Y-%m-%dT%H:%M:%S"),
        "endtime": now_utc.strftime("%Y-%m-%dT%H:%M:%S"),
        "minmagnitude": 2.0,
        "orderby": "time",
        "limit": 200,
        **TURKIYE_SEISMIC_BBOX,
    }
    host = urlparse(spec.endpoint_url).hostname
    allowed_hosts = (host,) if host else ()

    try:
        fetch_res = client.fetch(
            spec.endpoint_url,
            params=params,
            etag=health.get("etag"),
            last_modified=health.get("last_modified"),
            allowed_hosts=allowed_hosts,
            source_id=spec.source_id,
        )
        records: list[NormalizedLiveRecord] = []
        quarantined: list[QuarantineItem] = []
        if not fetch_res.not_modified:
            records, quarantined = parse_usgs_comcat_geojson(spec, fetch_res, dataset_revision)
        summary = repo.persist_acquisition_batch(
            spec,
            run_id=run_id,
            dataset_revision=dataset_revision,
            fetch_res=fetch_res,
            records=records,
            quarantined=quarantined,
            rate_budget=budget,
            data_coverage_status="TURKIYE_SURROUNDING_BBOX_M2P0_PLUS",
            started_at_utc=now_utc,
        )
        return (
            JobExecutionResult(
                run_id=run_id,
                source_id=spec.source_id,
                success=True,
                outcome_status=summary.outcome_status,
                transfer_bytes=fetch_res.transfer_bytes + fetch_res.failed_or_retried_bytes,
            ),
            summary,
        )
    except Exception as exc:
        repo.record_failed_run(
            spec,
            run_id=run_id,
            dataset_revision=dataset_revision,
            endpoint_url=spec.endpoint_url,
            error_code=type(exc).__name__,
            error_detail=str(exc),
            failed_or_retried_bytes=client.failed_transfer_bytes,
            rate_budget=budget,
            started_at_utc=now_utc,
        )
        return (
            JobExecutionResult(
                run_id=run_id,
                source_id=spec.source_id,
                success=False,
                outcome_status="FAILED",
                transfer_bytes=0,
                error_detail=str(exc),
            ),
            None,
        )


def execute_open_meteo_pilot_acquisition(
    spec: LiveSourceSpec,
    *,
    client: LiveHttpClient,
    repo: LiveRepository,
    now_utc: datetime,
    dataset_revision: str = "live1-openmeteo-v1",
    points: tuple[dict[str, Any], ...] = PILOT_OPEN_METEO_POINTS,
) -> tuple[JobExecutionResult, list[PersistedBatchSummary]]:
    """Acquire bounded 5-point Open-Meteo hourly provider forecasts (NOT national grid, NOT AFET360 model)."""
    if not spec.ingestion_permitted or not spec.endpoint_url:
        raise SourcePermissionError(f"Source {spec.source_id} is not permitted.")

    budget = repo.load_rate_budget(spec)
    client.register_rate_budget(budget)
    host = urlparse(spec.endpoint_url).hostname
    allowed_hosts = (host,) if host else ()

    summaries: list[PersistedBatchSummary] = []
    total_bytes = 0
    errors: list[str] = []

    for pt in points:
        loc_key = str(pt["location_key"])
        run_id = f"live1-om-{loc_key.lower()}-{now_utc.strftime('%Y%m%dT%H%M%SZ')}-{uuid4().hex[:5]}"
        params = {
            "latitude": pt["latitude"],
            "longitude": pt["longitude"],
            "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,wind_direction_10m,precipitation",
            "forecast_days": 2,
            "timezone": "UTC",
        }
        try:
            fetch_res = client.fetch(
                spec.endpoint_url,
                params=params,
                allowed_hosts=allowed_hosts,
                source_id=spec.source_id,
            )
            records, quarantined = parse_open_meteo_forecast_json(
                spec, fetch_res, dataset_revision, location_label=loc_key
            )
            summary = repo.persist_acquisition_batch(
                spec,
                run_id=run_id,
                dataset_revision=dataset_revision,
                fetch_res=fetch_res,
                records=records,
                quarantined=quarantined,
                rate_budget=budget,
                data_coverage_status=f"LIMITED_PILOT_{len(points)}_POINTS_NOT_NATIONAL_GRID",
                started_at_utc=now_utc,
            )
            summaries.append(summary)
            total_bytes += fetch_res.transfer_bytes + fetch_res.failed_or_retried_bytes
        except Exception as exc:
            errors.append(f"{loc_key}: {exc}")
            repo.record_failed_run(
                spec,
                run_id=run_id,
                dataset_revision=dataset_revision,
                endpoint_url=spec.endpoint_url,
                error_code=type(exc).__name__,
                error_detail=str(exc),
                rate_budget=budget,
                started_at_utc=now_utc,
            )

    ok = len(summaries) > 0 and len(errors) == 0
    return (
        JobExecutionResult(
            run_id=summaries[-1].run_id if summaries else f"live1-om-fail-{uuid4().hex[:6]}",
            source_id=spec.source_id,
            success=ok,
            outcome_status="SUCCESS" if ok else ("DEGRADED" if summaries else "FAILED"),
            transfer_bytes=total_bytes,
            error_detail="; ".join(errors) if errors else None,
        ),
        summaries,
    )


def execute_ioc_slsmf_acquisition(
    spec: LiveSourceSpec,
    *,
    client: LiveHttpClient,
    repo: LiveRepository,
    now_utc: datetime,
    dataset_revision: str = "live1-ioc-v1",
    probe_measurements: bool = True,
    candidate_station_codes: tuple[str, ...] = PILOT_IOC_MEASUREMENT_CANDIDATE_CODES,
) -> tuple[JobExecutionResult, list[PersistedBatchSummary]]:
    """Acquire IOC SLSMF station catalog separately from real sea-level measurement series.

    Catalog refresh is stored as `STATION_CATALOG` and NEVER masquerades as rapid tide-gauge data.
    If real measurement endpoint returns valid observations, stores them as `OBSERVATION`;
    otherwise preserves `has_real_measurements=False` and `CATALOG_ONLY_NO_MEASUREMENTS`.
    """
    if not spec.ingestion_permitted or not spec.endpoint_url:
        raise SourcePermissionError(f"Source {spec.source_id} is not permitted.")

    health = repo.get_source_health(spec.source_id) or {}
    budget = repo.load_rate_budget(spec)
    client.register_rate_budget(budget)
    host = urlparse(spec.endpoint_url).hostname
    allowed_hosts = (host,) if host else ()

    summaries: list[PersistedBatchSummary] = []
    total_bytes = 0
    station_coords: dict[str, tuple[float | None, float | None]] = {}

    # 1. Station catalog metadata
    cat_run_id = f"live1-ioc-cat-{now_utc.strftime('%Y%m%dT%H%M%SZ')}-{uuid4().hex[:5]}"
    try:
        cat_fetch = client.fetch(
            spec.endpoint_url,
            params={"query": "stationlist", "showall": "all"},
            etag=health.get("etag"),
            last_modified=health.get("last_modified"),
            allowed_hosts=allowed_hosts,
            source_id=spec.source_id,
        )
        cat_records: list[NormalizedLiveRecord] = []
        cat_quarantine: list[QuarantineItem] = []
        if not cat_fetch.not_modified:
            cat_records, cat_quarantine = parse_ioc_slsmf_stations_json(
                spec, cat_fetch, dataset_revision
            )
            for rec in cat_records:
                if rec.location_key:
                    station_coords[rec.location_key.lower()] = (rec.latitude, rec.longitude)
        cat_summary = repo.persist_acquisition_batch(
            spec,
            run_id=cat_run_id,
            dataset_revision=dataset_revision,
            fetch_res=cat_fetch,
            records=cat_records,
            quarantined=cat_quarantine,
            rate_budget=budget,
            data_coverage_status="CATALOG_ONLY_NO_MEASUREMENTS",
            started_at_utc=now_utc,
        )
        summaries.append(cat_summary)
        total_bytes += cat_fetch.transfer_bytes + cat_fetch.failed_or_retried_bytes
    except Exception as exc:
        repo.record_failed_run(
            spec,
            run_id=cat_run_id,
            dataset_revision=dataset_revision,
            endpoint_url=spec.endpoint_url,
            error_code=type(exc).__name__,
            error_detail=str(exc),
            rate_budget=budget,
            started_at_utc=now_utc,
        )
        return (
            JobExecutionResult(
                run_id=cat_run_id,
                source_id=spec.source_id,
                success=False,
                outcome_status="FAILED",
                transfer_bytes=0,
                error_detail=str(exc),
            ),
            summaries,
        )

    # 2. Optional permitted sea-level measurement series check for bounded regional stations
    if probe_measurements:
        t_stop = now_utc.strftime("%Y-%m-%dT%H:%M:%S")
        t_start = (now_utc - timedelta(hours=6)).strftime("%Y-%m-%dT%H:%M:%S")
        meas_codes = [c for c in candidate_station_codes if c.lower() in station_coords] or list(
            candidate_station_codes[:3]
        )
        for code in meas_codes[:3]:
            m_run_id = f"live1-ioc-data-{code}-{now_utc.strftime('%Y%m%dT%H%M%SZ')}-{uuid4().hex[:5]}"
            lat, lon = station_coords.get(code.lower(), (None, None))
            try:
                m_fetch = client.fetch(
                    spec.endpoint_url,
                    params={
                        "query": "data",
                        "code": code,
                        "timestart": t_start,
                        "timestop": t_stop,
                    },
                    allowed_hosts=allowed_hosts,
                    source_id=spec.source_id,
                )
                m_records, m_quarantine = parse_ioc_slsmf_measurement_json(
                    spec,
                    m_fetch,
                    dataset_revision,
                    station_code=code,
                    latitude=lat,
                    longitude=lon,
                )
                cov = (
                    "MEASUREMENT_SERIES_VERIFIED"
                    if any(r.value is not None for r in m_records)
                    else "CATALOG_ONLY_NO_MEASUREMENTS"
                )
                m_summary = repo.persist_acquisition_batch(
                    spec,
                    run_id=m_run_id,
                    dataset_revision=dataset_revision,
                    fetch_res=m_fetch,
                    records=m_records,
                    quarantined=m_quarantine,
                    rate_budget=budget,
                    data_coverage_status=cov,
                    started_at_utc=now_utc,
                )
                summaries.append(m_summary)
                total_bytes += m_fetch.transfer_bytes + m_fetch.failed_or_retried_bytes
            except Exception as exc:
                # Measurement series unavailable for this station; log cleanly without failing catalog
                repo.record_failed_run(
                    spec,
                    run_id=m_run_id,
                    dataset_revision=dataset_revision,
                    endpoint_url=spec.endpoint_url,
                    error_code=type(exc).__name__,
                    error_detail=str(exc),
                    rate_budget=budget,
                    started_at_utc=now_utc,
                )

    return (
        JobExecutionResult(
            run_id=summaries[-1].run_id,
            source_id=spec.source_id,
            success=True,
            outcome_status=summaries[-1].outcome_status,
            transfer_bytes=total_bytes,
        ),
        summaries,
    )
