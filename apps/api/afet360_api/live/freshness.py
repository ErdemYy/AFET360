"""LIVE-1 Source-Specific Data Freshness QA & Three-Axis Status Separation.

Enforces strict scientific separation between:
1. Source availability (`source_availability_status`) — HTTP / provider reachability.
2. Scientific data freshness (`data_freshness_status`) — actual observation / forecast age
   against source-specific thresholds (earthquake != meteorology != sea-level != satellite).
3. Data coverage (`data_coverage_status`) — pilot geographic / sensor scope.

Also separates all 8 operational & scientific timing dimensions:
- last_successful_http_retrieval_utc
- last_accepted_observation_utc
- last_provider_publication_utc
- last_data_revision_utc
- current_observation_age_seconds (recomputed dynamically at request time against current UTC)
- forecast_valid_time_utc
- provider_latency_seconds
- scheduler_heartbeat_utc

Key invariant: HTTP 304 Not Modified and duplicate-only runs update
`last_successful_http_retrieval_utc` ONLY — they NEVER fabricate or advance
`last_accepted_observation_utc`, `last_provider_publication_utc`, or `last_data_revision_utc`.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from .source_registry import LiveSourceSpec


@dataclass(frozen=True)
class SourceFreshnessPolicy:
    source_id: str
    freshness_class: str
    retrieval_fresh_max_age_seconds: int
    retrieval_degraded_max_age_seconds: int
    observation_fresh_max_age_seconds: int
    observation_stale_max_age_seconds: int
    catalog_only_measurement_unavailable: bool = False
    notes: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def get_freshness_policy(spec: LiveSourceSpec) -> SourceFreshnessPolicy:
    """Return source-specific real freshness thresholds (never a single shared floor)."""
    sid = spec.source_id

    if spec.data_role == "STATIC_REFERENCE":
        return SourceFreshnessPolicy(
            source_id=sid,
            freshness_class="STATIC_REFERENCE",
            retrieval_fresh_max_age_seconds=0,
            retrieval_degraded_max_age_seconds=0,
            observation_fresh_max_age_seconds=0,
            observation_stale_max_age_seconds=0,
            notes="Static local archive reference; no live freshness decay.",
        )

    if sid in ("eq_usgs_comcat", "ts_usgs_seismic_triggers", "eq_afad_catalog", "eq_koeri_kandilli"):
        # Seismic feeds: rapid HTTP polling (10 min), event age depends on real seismicity,
        # but retrieval health and event observation age are evaluated with seismic thresholds.
        return SourceFreshnessPolicy(
            source_id=sid,
            freshness_class="SEISMIC_EVENT_FEED",
            retrieval_fresh_max_age_seconds=30 * 60,        # 30 min
            retrieval_degraded_max_age_seconds=90 * 60,     # 90 min
            observation_fresh_max_age_seconds=6 * 3600,     # 6 h
            observation_stale_max_age_seconds=48 * 3600,    # 48 h
            notes="Seismic event detection feed; sparse real earthquakes do not mean outage if HTTP retrieval is recent.",
        )

    if sid == "ts_ioc_slsmf_stations":
        # Tide-gauge sea-level measurements require rapid freshness (30 min),
        # strictly separated from station catalog metadata!
        return SourceFreshnessPolicy(
            source_id=sid,
            freshness_class="SEA_LEVEL_TIDE_GAUGE",
            retrieval_fresh_max_age_seconds=45 * 60,        # 45 min
            retrieval_degraded_max_age_seconds=180 * 60,    # 3 h
            observation_fresh_max_age_seconds=30 * 60,      # 30 min for real sea-level measurement
            observation_stale_max_age_seconds=180 * 60,     # 3 h
            catalog_only_measurement_unavailable=True,
            notes="Station catalog refresh is NOT a rapid sea-level measurement; measurement freshness stays NOT_AVAILABLE unless real measurement series is acquired.",
        )

    if sid in (
        "met_open_meteo_forecast",
        "ls_precip_nwp_open",
        "av_nwp_snow_temp_wind",
        "wf_fire_weather_open_meteo",
    ):
        return SourceFreshnessPolicy(
            source_id=sid,
            freshness_class="HOURLY_PROVIDER_FORECAST",
            retrieval_fresh_max_age_seconds=90 * 60,        # 90 min
            retrieval_degraded_max_age_seconds=240 * 60,    # 4 h
            observation_fresh_max_age_seconds=120 * 60,     # 2 h
            observation_stale_max_age_seconds=360 * 60,     # 6 h
            notes="External provider meteorological forecast (not AFET360 model); strict as-of requires provider publication/init proof.",
        )

    if sid in ("met_noaa_gfs", "met_noaa_gefs", "met_ecmwf_open_data", "fl_noaa_ecmwf_precip"):
        return SourceFreshnessPolicy(
            source_id=sid,
            freshness_class="SYNOPTIC_NWP_CYCLE",
            retrieval_fresh_max_age_seconds=8 * 3600,       # 8 h
            retrieval_degraded_max_age_seconds=16 * 3600,   # 16 h
            observation_fresh_max_age_seconds=10 * 3600,    # 10 h
            observation_stale_max_age_seconds=24 * 3600,    # 24 h
            notes="6-hourly synoptic NWP cycle with 3.5-7h upstream dissemination lag.",
        )

    if sid in ("dr_modis_mpc_vegetation",):
        return SourceFreshnessPolicy(
            source_id=sid,
            freshness_class="MULTIDAY_SATELLITE_COMPOSITE",
            retrieval_fresh_max_age_seconds=8 * 86400,      # 8 days
            retrieval_degraded_max_age_seconds=16 * 86400,  # 16 days
            observation_fresh_max_age_seconds=16 * 86400,   # 16 days
            observation_stale_max_age_seconds=32 * 86400,   # 32 days
            notes="8/16-day satellite vegetation composite cadence.",
        )

    if sid in ("av_snow_cover_modis_s2", "dr_soil_moisture_smap", "met_noaa_ghcn_isd", "fl_glofas_ewds"):
        return SourceFreshnessPolicy(
            source_id=sid,
            freshness_class="DAILY_OR_MULTI_DAY_OBSERVATION",
            retrieval_fresh_max_age_seconds=36 * 3600,      # 36 h
            retrieval_degraded_max_age_seconds=96 * 3600,   # 4 days
            observation_fresh_max_age_seconds=72 * 3600,    # 3 days
            observation_stale_max_age_seconds=168 * 3600,   # 7 days
            notes="Daily or multi-day reporting/revisit product.",
        )

    if sid in ("dr_era5_land_monthly", "dr_seasonal_c3s"):
        return SourceFreshnessPolicy(
            source_id=sid,
            freshness_class="MONTHLY_CLIMATE_PRODUCT",
            retrieval_fresh_max_age_seconds=35 * 86400,     # 35 days
            retrieval_degraded_max_age_seconds=60 * 86400,  # 60 days
            observation_fresh_max_age_seconds=45 * 86400,   # 45 days
            observation_stale_max_age_seconds=90 * 86400,   # 90 days
            notes="Monthly reanalysis or seasonal forecast product.",
        )

    if sid in ("wf_nasa_firms_viirs_nrt", "wf_modis_active_fire"):
        return SourceFreshnessPolicy(
            source_id=sid,
            freshness_class="SATELLITE_NRT_EVENT",
            retrieval_fresh_max_age_seconds=90 * 60,        # 90 min
            retrieval_degraded_max_age_seconds=360 * 60,    # 6 h
            observation_fresh_max_age_seconds=6 * 3600,     # 6 h
            observation_stale_max_age_seconds=24 * 3600,    # 24 h
            notes="Near-real-time polar-orbiting thermal anomaly feed (~3h LANCE latency).",
        )

    # Default for remaining restricted/institutional sources based on expected_latency_minutes
    base_sec = max(spec.expected_latency_minutes * 60, 1800)
    return SourceFreshnessPolicy(
        source_id=sid,
        freshness_class="STANDARD_LIVE_SOURCE",
        retrieval_fresh_max_age_seconds=base_sec * 2,
        retrieval_degraded_max_age_seconds=base_sec * 6,
        observation_fresh_max_age_seconds=base_sec * 3,
        observation_stale_max_age_seconds=base_sec * 12,
    )


def _parse_utc(value: datetime | str | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        if value.tzinfo is None:
            return value.replace(tzinfo=UTC)
        return value.astimezone(UTC)
    s = str(value).strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso_or_none(dt: datetime | None) -> str | None:
    return dt.astimezone(UTC).isoformat() if dt is not None else None


@dataclass(frozen=True)
class FreshnessEvaluation:
    source_id: str
    hazard_module: str
    data_role: str
    freshness_class: str
    evaluated_at_utc: str

    # 3 strictly separated status axes
    source_availability_status: str  # AVAILABLE | DEGRADED | UNAVAILABLE | BLOCKED_FAIL_CLOSED | NEVER_POLLED
    data_freshness_status: str       # FRESH | STALE | EXPIRED | NOT_AVAILABLE | NEVER_ACQUIRED | STATIC_REFERENCE
    data_coverage_status: str        # PILOT_BBOX | LIMITED_PILOT_POINTS | CATALOG_ONLY_NO_MEASUREMENTS | MEASUREMENT_SERIES_VERIFIED | NOT_ACQUIRED | BLOCKED_FAIL_CLOSED

    # 8 strictly separated timing dimensions
    last_successful_http_retrieval_utc: str | None
    last_accepted_observation_utc: str | None
    last_provider_publication_utc: str | None
    last_data_revision_utc: str | None
    current_observation_age_seconds: float | None
    forecast_valid_time_utc: str | None
    provider_latency_seconds: float | None
    scheduler_heartbeat_utc: str | None

    # Retrieval age & policy thresholds
    http_retrieval_age_seconds: float | None
    observation_fresh_max_age_seconds: int
    observation_stale_max_age_seconds: int
    retrieval_fresh_max_age_seconds: int
    last_http_status: int | None
    last_run_was_not_modified: bool
    has_real_measurements: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def evaluate_source_freshness(
    spec: LiveSourceSpec,
    *,
    last_successful_http_retrieval_utc: datetime | str | None = None,
    last_accepted_observation_utc: datetime | str | None = None,
    last_provider_publication_utc: datetime | str | None = None,
    last_data_revision_utc: datetime | str | None = None,
    forecast_valid_time_utc: datetime | str | None = None,
    scheduler_heartbeat_utc: datetime | str | None = None,
    last_http_status: int | None = None,
    last_run_was_not_modified: bool = False,
    consecutive_failures: int = 0,
    circuit_state: str = "CLOSED",
    has_real_measurements: bool = False,
    data_coverage_status: str | None = None,
    now_utc: datetime | None = None,
) -> FreshnessEvaluation:
    """Dynamically compute source availability, scientific data freshness, and coverage at `now_utc`."""
    now = _parse_utc(now_utc) or datetime.now(UTC)
    policy = get_freshness_policy(spec)

    t_http = _parse_utc(last_successful_http_retrieval_utc)
    t_obs = _parse_utc(last_accepted_observation_utc)
    t_pub = _parse_utc(last_provider_publication_utc)
    t_rev = _parse_utc(last_data_revision_utc)
    t_fvalid = _parse_utc(forecast_valid_time_utc)
    t_hb = _parse_utc(scheduler_heartbeat_utc)

    http_age = round(max(0.0, (now - t_http).total_seconds()), 2) if t_http is not None else None

    # Compute real observation/data age ONLY from actual scientific timestamps (never from 304 retrieval_time!)
    scientific_anchor = t_obs or t_pub
    obs_age = (
        round(max(0.0, (now - scientific_anchor).total_seconds()), 2)
        if scientific_anchor is not None
        else None
    )

    # Provider latency = publication_time - observation_time (if both exist and pub >= obs)
    provider_latency: float | None = None
    if t_pub is not None and t_obs is not None:
        provider_latency = round(max(0.0, (t_pub - t_obs).total_seconds()), 2)
    elif t_http is not None and t_obs is not None:
        provider_latency = round(max(0.0, (t_http - t_obs).total_seconds()), 2)

    # 1. Source availability axis
    if not spec.ingestion_permitted:
        availability = "BLOCKED_FAIL_CLOSED"
    elif circuit_state == "OPEN" or consecutive_failures >= 3:
        availability = "UNAVAILABLE"
    elif t_http is None:
        availability = "NEVER_POLLED"
    elif consecutive_failures > 0:
        availability = "DEGRADED"
    elif http_age is not None and http_age <= policy.retrieval_fresh_max_age_seconds:
        availability = "AVAILABLE"
    elif http_age is not None and http_age <= policy.retrieval_degraded_max_age_seconds:
        availability = "DEGRADED"
    else:
        availability = "DEGRADED"

    # 2. Scientific data freshness axis
    if spec.data_role == "STATIC_REFERENCE":
        freshness = "STATIC_REFERENCE"
    elif not spec.ingestion_permitted:
        freshness = "NOT_AVAILABLE"
    elif policy.catalog_only_measurement_unavailable and not has_real_measurements:
        # IOC SLSMF catalog metadata refresh NEVER counts as fresh rapid sea-level measurements!
        freshness = "NOT_AVAILABLE"
        obs_age = None
    elif obs_age is None:
        # For provider forecasts without publication_time/init_time (e.g. Open-Meteo),
        # check if a valid forecast horizon exists in the future vs retrieval age
        if spec.data_role == "OPERATIONAL_FORECAST" and t_fvalid is not None and t_http is not None:
            if t_fvalid >= now and http_age is not None and http_age <= policy.observation_fresh_max_age_seconds:
                freshness = "FRESH"
            elif t_fvalid >= now and http_age is not None and http_age <= policy.observation_stale_max_age_seconds:
                freshness = "STALE"
            else:
                freshness = "EXPIRED"
        else:
            freshness = "NEVER_ACQUIRED" if t_http is None else "NOT_AVAILABLE"
    elif obs_age <= policy.observation_fresh_max_age_seconds:
        freshness = "FRESH"
    elif obs_age <= policy.observation_stale_max_age_seconds:
        freshness = "STALE"
    else:
        freshness = "EXPIRED"

    # 3. Data coverage axis
    if data_coverage_status is not None:
        coverage = data_coverage_status
    elif not spec.ingestion_permitted:
        coverage = "BLOCKED_FAIL_CLOSED"
    elif t_http is None:
        coverage = "NOT_ACQUIRED"
    elif policy.catalog_only_measurement_unavailable and not has_real_measurements:
        coverage = "CATALOG_ONLY_NO_MEASUREMENTS"
    else:
        coverage = spec.turkey_coverage

    return FreshnessEvaluation(
        source_id=spec.source_id,
        hazard_module=spec.hazard_module,
        data_role=spec.data_role,
        freshness_class=policy.freshness_class,
        evaluated_at_utc=now.isoformat(),
        source_availability_status=availability,
        data_freshness_status=freshness,
        data_coverage_status=coverage,
        last_successful_http_retrieval_utc=_iso_or_none(t_http),
        last_accepted_observation_utc=_iso_or_none(t_obs),
        last_provider_publication_utc=_iso_or_none(t_pub),
        last_data_revision_utc=_iso_or_none(t_rev),
        current_observation_age_seconds=obs_age,
        forecast_valid_time_utc=_iso_or_none(t_fvalid),
        provider_latency_seconds=provider_latency,
        scheduler_heartbeat_utc=_iso_or_none(t_hb),
        http_retrieval_age_seconds=http_age,
        observation_fresh_max_age_seconds=policy.observation_fresh_max_age_seconds,
        observation_stale_max_age_seconds=policy.observation_stale_max_age_seconds,
        retrieval_fresh_max_age_seconds=policy.retrieval_fresh_max_age_seconds,
        last_http_status=last_http_status,
        last_run_was_not_modified=last_run_was_not_modified,
        has_real_measurements=has_real_measurements,
    )
