"""LS-4 Dynamic Triggering Factors: Episode Temporal Registry, Controlled Meteorological Acquisition & Antecedent Features.

Enforces AFET360 scientific and anti-leakage boundaries:
- Separates 5 independently date-verified Eastern Black Sea rainfall episodes (EXACT_DATE)
  from 3 YEAR-only episodes (Hopa_2012, Kaptanpasa_2015, Of_2020).
- Strictly blocks 24h/72h event antecedent features for YEAR/UNKNOWN precision episodes.
- Strict pre-event cutoff (`cutoff - window <= ts < cutoff`) so ZERO event-period rainfall
  leaks into antecedent features; event-period rainfall is stored as a separate product class.
- Missing hourly values are NEVER filled with 0.0; every window reports expected_hours,
  valid_hours, missing_hours, and completeness_fraction.
- Retrospective reanalysis (Open-Meteo ERA5-Land, ~0.1 deg / ~11 km) is NEVER presented as
  station observations or operational as-of forecasts (`as_of_eligible = False`).
- Coarse ~11 km meteorology is NEVER resampled to 30 m DEM or claimed as slope-scale weather.
"""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Literal

import httpx
from pydantic import Field, model_validator

from ..science.common import Contract
from .contracts import DatePrecision

OPEN_METEO_ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
LS4_MAX_TRANSFER_BYTES = 100 * 1024 * 1024  # 100 MiB approved LS-4 ceiling


class EpisodeTemporalEvidence(Contract):
    episode_id: str
    folder_name: str
    province_id: str
    province_name_tr: str
    footprint_count: int = Field(gt=0)
    footprint_share_pct: float = Field(gt=0.0, le=100.0)
    centroid_lon: float = Field(ge=25.0, le=45.0)
    centroid_lat: float = Field(ge=35.0, le=43.0)
    source_reported_start_utc: datetime | None = None
    source_reported_end_utc: datetime | None = None
    date_precision: DatePrecision
    source_timezone: str = "Europe/Istanbul (UTC+3)"
    reference_cutoff_utc: datetime | None = None
    event_period_end_utc: datetime | None = None
    antecedent_feature_eligible: bool
    evidence_doi: str = "10.1016/j.enggeo.2025.108258"
    zenodo_record_id: str = "15017591"
    evidence_urls: tuple[str, ...] = ()
    evidence_classification: Literal[
        "PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED",
        "FILENAME_YEAR_ONLY_UNCORROBORATED_DAY",
    ]
    temporal_uncertainty_note: str
    observation_mapping_note: str = (
        "Post-event high-resolution optical satellite/aerial mapping; individual landslide "
        "exact failure minute within the rainfall episode is unknown."
    )
    publication_date: str = "2025-08"

    @model_validator(mode="after")
    def _enforce_temporal_safety(self) -> EpisodeTemporalEvidence:
        if self.date_precision in {
            DatePrecision.YEAR,
            DatePrecision.DECADE_OR_PERIOD,
            DatePrecision.UNKNOWN,
        }:
            if self.antecedent_feature_eligible:
                raise ValueError(
                    f"Episode {self.episode_id} with precision {self.date_precision} "
                    "cannot be eligible for 24h/72h event antecedent features"
                )
            if self.reference_cutoff_utc is not None:
                raise ValueError(
                    f"Episode {self.episode_id} with precision {self.date_precision} "
                    "must not define a daily/hourly reference_cutoff_utc"
                )
        else:
            if (
                self.reference_cutoff_utc is None
                or self.source_reported_start_utc is None
            ):
                raise ValueError(
                    f"Episode {self.episode_id} with {self.date_precision} requires cutoff and start"
                )
            if self.reference_cutoff_utc > self.source_reported_start_utc:
                raise ValueError(
                    f"Episode {self.episode_id} reference_cutoff_utc must be <= source_reported_start_utc"
                )
        return self


EPISODE_TEMPORAL_REGISTRY: tuple[EpisodeTemporalEvidence, ...] = (
    EpisodeTemporalEvidence(
        episode_id="hopa_2012",
        folder_name="Hopa_2012",
        province_id="TR-08",
        province_name_tr="Artvin",
        footprint_count=26,
        footprint_share_pct=0.25,
        centroid_lon=41.41882,
        centroid_lat=41.37539,
        date_precision=DatePrecision.YEAR,
        antecedent_feature_eligible=False,
        evidence_urls=("https://zenodo.org/records/15017591",),
        evidence_classification="FILENAME_YEAR_ONLY_UNCORROBORATED_DAY",
        temporal_uncertainty_note=(
            "Only year 2012 is present in folder/shapefile name; exact rainfall day is not "
            "independently confirmed in open metadata. 24h/72h antecedent features strictly blocked."
        ),
    ),
    EpisodeTemporalEvidence(
        episode_id="hopa_2015",
        folder_name="Hopa_2015",
        province_id="TR-08",
        province_name_tr="Artvin",
        footprint_count=1367,
        footprint_share_pct=13.39,
        centroid_lon=41.41246,
        centroid_lat=41.37673,
        source_reported_start_utc=datetime(2015, 8, 24, 0, 0, tzinfo=UTC),
        source_reported_end_utc=datetime(2015, 8, 25, 23, 0, tzinfo=UTC),
        date_precision=DatePrecision.EXACT_DATE,
        reference_cutoff_utc=datetime(2015, 8, 24, 0, 0, tzinfo=UTC),
        event_period_end_utc=datetime(2015, 8, 25, 23, 0, tzinfo=UTC),
        antecedent_feature_eligible=True,
        evidence_urls=(
            "https://doi.org/10.1016/j.enggeo.2025.108258",
            "https://zenodo.org/records/15017591",
            "https://floodlist.com/",
        ),
        evidence_classification="PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED",
        temporal_uncertainty_note=(
            "Catastrophic Hopa flash flood & landslide event of 24-25 August 2015 (8 fatalities). "
            "Conservative pre-event cutoff set at 2015-08-24T00:00:00Z; individual slide onset hour unknown."
        ),
    ),
    EpisodeTemporalEvidence(
        episode_id="kaptanpasa_2015",
        folder_name="Kaptanpasa_2015",
        province_id="TR-53",
        province_name_tr="Rize",
        footprint_count=67,
        footprint_share_pct=0.66,
        centroid_lon=40.78450,
        centroid_lat=40.95340,
        date_precision=DatePrecision.YEAR,
        antecedent_feature_eligible=False,
        evidence_urls=("https://zenodo.org/records/15017591",),
        evidence_classification="FILENAME_YEAR_ONLY_UNCORROBORATED_DAY",
        temporal_uncertainty_note=(
            "Only year 2015 is present in folder/shapefile name; multiple 2015 Rize rainfall events exist "
            "without an independently confirmed single-day match in open metadata. 24h/72h antecedent blocked."
        ),
    ),
    EpisodeTemporalEvidence(
        episode_id="persembe_2016",
        folder_name="Persembe",
        province_id="TR-52",
        province_name_tr="Ordu",
        footprint_count=633,
        footprint_share_pct=6.20,
        centroid_lon=37.71925,
        centroid_lat=41.04923,
        source_reported_start_utc=datetime(2016, 7, 4, 0, 0, tzinfo=UTC),
        source_reported_end_utc=datetime(2016, 7, 6, 23, 0, tzinfo=UTC),
        date_precision=DatePrecision.EXACT_DATE,
        reference_cutoff_utc=datetime(2016, 7, 4, 0, 0, tzinfo=UTC),
        event_period_end_utc=datetime(2016, 7, 6, 23, 0, tzinfo=UTC),
        antecedent_feature_eligible=True,
        evidence_urls=(
            "https://doi.org/10.1016/j.enggeo.2025.108258",
            "https://zenodo.org/records/15017591",
            "https://floodlist.com/",
        ),
        evidence_classification="PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED",
        temporal_uncertainty_note=(
            "Shapefile persembe_2016_landslide_poly.shp corroborated with 4-6 July 2016 Ordu/Persembe "
            "flash-flood and landslide episode (peak 5 July 2016). Conservative cutoff 2016-07-04T00:00:00Z."
        ),
    ),
    EpisodeTemporalEvidence(
        episode_id="besikduzu_2016",
        folder_name="Besikduzu_2016",
        province_id="TR-61",
        province_name_tr="Trabzon",
        footprint_count=719,
        footprint_share_pct=7.04,
        centroid_lon=39.19752,
        centroid_lat=41.02258,
        source_reported_start_utc=datetime(2016, 9, 21, 0, 0, tzinfo=UTC),
        source_reported_end_utc=datetime(2016, 9, 22, 23, 0, tzinfo=UTC),
        date_precision=DatePrecision.EXACT_DATE,
        reference_cutoff_utc=datetime(2016, 9, 21, 0, 0, tzinfo=UTC),
        event_period_end_utc=datetime(2016, 9, 22, 23, 0, tzinfo=UTC),
        antecedent_feature_eligible=True,
        evidence_urls=(
            "https://doi.org/10.1016/j.enggeo.2025.108258",
            "https://zenodo.org/records/15017591",
        ),
        evidence_classification="PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED",
        temporal_uncertainty_note=(
            "Besikduzu (Trabzon) torrential rainfall flood and landslide disaster of 21-22 September 2016. "
            "Conservative cutoff set at 2016-09-21T00:00:00Z."
        ),
    ),
    EpisodeTemporalEvidence(
        episode_id="kaptanpasa_2017",
        folder_name="Kaptanpasa_2017",
        province_id="TR-53",
        province_name_tr="Rize",
        footprint_count=1142,
        footprint_share_pct=11.19,
        centroid_lon=40.78634,
        centroid_lat=40.95605,
        source_reported_start_utc=datetime(2017, 9, 27, 0, 0, tzinfo=UTC),
        source_reported_end_utc=datetime(2017, 10, 4, 23, 0, tzinfo=UTC),
        date_precision=DatePrecision.EXACT_DATE,
        reference_cutoff_utc=datetime(2017, 9, 27, 0, 0, tzinfo=UTC),
        event_period_end_utc=datetime(2017, 10, 4, 23, 0, tzinfo=UTC),
        antecedent_feature_eligible=True,
        evidence_urls=(
            "https://doi.org/10.1016/j.enggeo.2025.108258",
            "https://zenodo.org/records/15017591",
        ),
        evidence_classification="PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED",
        temporal_uncertainty_note=(
            "Kaptanpasa (Cayeli/Rize) multi-day extreme rainfall landslide event (27 Sep - 4 Oct 2017, "
            "peak 28-30 Sep 2017). Conservative cutoff set at 2017-09-27T00:00:00Z."
        ),
    ),
    EpisodeTemporalEvidence(
        episode_id="dogankent_2020",
        folder_name="Dogankent_2020",
        province_id="TR-28",
        province_name_tr="Giresun",
        footprint_count=5957,
        footprint_share_pct=58.37,
        centroid_lon=38.79916,
        centroid_lat=40.78426,
        source_reported_start_utc=datetime(2020, 8, 22, 0, 0, tzinfo=UTC),
        source_reported_end_utc=datetime(2020, 8, 23, 23, 0, tzinfo=UTC),
        date_precision=DatePrecision.EXACT_DATE,
        reference_cutoff_utc=datetime(2020, 8, 22, 0, 0, tzinfo=UTC),
        event_period_end_utc=datetime(2020, 8, 23, 23, 0, tzinfo=UTC),
        antecedent_feature_eligible=True,
        evidence_urls=(
            "https://doi.org/10.1016/j.enggeo.2025.108258",
            "https://zenodo.org/records/15017591",
        ),
        evidence_classification="PEER_REVIEWED_AND_DISASTER_REPORT_CORROBORATED",
        temporal_uncertainty_note=(
            "Giresun/Dogankent-Dereli catastrophic rainfall, flood, and landslide disaster of "
            "22-23 August 2020 (11 fatalities; 58.37% of entire Zenodo inventory). Cutoff 2020-08-22T00:00:00Z."
        ),
    ),
    EpisodeTemporalEvidence(
        episode_id="of_2020",
        folder_name="Of",
        province_id="TR-61",
        province_name_tr="Trabzon",
        footprint_count=295,
        footprint_share_pct=2.89,
        centroid_lon=40.30933,
        centroid_lat=40.90098,
        date_precision=DatePrecision.YEAR,
        antecedent_feature_eligible=False,
        evidence_urls=("https://zenodo.org/records/15017591",),
        evidence_classification="FILENAME_YEAR_ONLY_UNCORROBORATED_DAY",
        temporal_uncertainty_note=(
            "Shapefile of_2020_landslide_poly.shp indicates year 2020 only; multiple summer 2020 storms "
            "occurred in Trabzon/Of without an independently verified single event day in open metadata. "
            "24h/72h antecedent features strictly blocked."
        ),
    ),
)

EPISODE_BY_ID: dict[str, EpisodeTemporalEvidence] = {
    ep.episode_id: ep for ep in EPISODE_TEMPORAL_REGISTRY
}


class WindowCompletenessMetrics(Contract):
    window_label: str
    window_start_utc: datetime
    window_end_utc: datetime
    expected_hours: int = Field(gt=0)
    valid_hours: int = Field(ge=0)
    missing_hours: int = Field(ge=0)
    completeness_fraction: float = Field(ge=0.0, le=1.0)
    precip_sum_mm: float | None = None
    max_hourly_precip_mm: float | None = None
    status: Literal["COMPLETE", "PARTIAL_BELOW_THRESHOLD", "NO_VALID_DATA"]


class AntecedentFeatureBundle(Contract):
    episode_id: str
    source_provider: str = "Open-Meteo Historical Weather API (ECMWF ERA5 Reanalysis)"
    source_model: str = "era5"
    native_spatial_resolution_deg: float = 0.25
    native_spatial_resolution_km_approx: float = 27.8
    grid_cell_lat: float
    grid_cell_lon: float
    sampling_method: str = (
        "NATIVE_0P25_DEG_GRID_NEAREST_EPISODE_CENTROID_NO_30M_RESAMPLE"
    )
    as_of_eligible: Literal[False] = False
    is_station_observation: Literal[False] = False
    reference_cutoff_utc: datetime
    event_period_start_utc: datetime
    event_period_end_utc: datetime
    footprint_count_sharing_grid_cell: int = Field(gt=0)
    independent_meteorological_sample_count: Literal[1] = 1
    windows: dict[str, WindowCompletenessMetrics]
    event_period_window: WindowCompletenessMetrics
    max_daily_precip_30d_mm: float | None = None
    antecedent_soil_moisture_0_7cm_mean: float | None = None
    antecedent_soil_moisture_7_28cm_mean: float | None = None
    antecedent_snow_depth_max_m: float | None = None
    antecedent_temp_2m_mean_c: float | None = None
    intensity_duration_24h_mm_per_h: float | None = None
    scientific_disclaimer: str = (
        "Retrospective ECMWF ERA5 reanalysis (~0.25 deg / ~28 km via Open-Meteo) is NOT direct "
        "station observation and NOT operational as-of forecast. Threshold exceedance is NOT a "
        "landslide probability prediction."
    )


def _eval_window(
    label: str,
    start_utc: datetime,
    end_utc: datetime,
    timestamps: list[datetime],
    precip_vals: list[float | None],
    *,
    inclusive_end: bool = False,
    min_completeness: float = 0.80,
) -> WindowCompletenessMetrics:
    """Evaluate precipitation window strictly without filling missing hours with 0.0."""
    expected_hours = int(round((end_utc - start_utc).total_seconds() / 3600.0)) + (
        1 if inclusive_end else 0
    )
    valid_vals: list[float] = []
    for ts, val in zip(timestamps, precip_vals, strict=True):
        in_win = (
            (start_utc <= ts <= end_utc)
            if inclusive_end
            else (start_utc <= ts < end_utc)
        )
        if in_win and val is not None:
            valid_vals.append(float(val))
    valid_cnt = len(valid_vals)
    missing_cnt = max(0, expected_hours - valid_cnt)
    comp = round(min(1.0, valid_cnt / expected_hours), 6) if expected_hours > 0 else 0.0
    if valid_cnt == 0:
        status: Literal["COMPLETE", "PARTIAL_BELOW_THRESHOLD", "NO_VALID_DATA"] = (
            "NO_VALID_DATA"
        )
        psum = None
        pmax = None
    elif comp < min_completeness:
        status = "PARTIAL_BELOW_THRESHOLD"
        psum = round(sum(valid_vals), 3)
        pmax = round(max(valid_vals), 3)
    else:
        status = "COMPLETE"
        psum = round(sum(valid_vals), 3)
        pmax = round(max(valid_vals), 3)

    return WindowCompletenessMetrics(
        window_label=label,
        window_start_utc=start_utc,
        window_end_utc=end_utc,
        expected_hours=max(1, expected_hours),
        valid_hours=valid_cnt,
        missing_hours=missing_cnt,
        completeness_fraction=comp,
        precip_sum_mm=psum,
        max_hourly_precip_mm=pmax,
        status=status,
    )


def compute_antecedent_features(
    episode: EpisodeTemporalEvidence,
    hourly_payload: dict[str, Any],
) -> AntecedentFeatureBundle:
    """Compute strict pre-event antecedent features & separate event-period rainfall.

    Fail-closed: raises ValueError if episode lacks EXACT_DATE / EXACT_TIMESTAMP precision
    or has no reference_cutoff_utc.
    """
    if not episode.antecedent_feature_eligible or episode.reference_cutoff_utc is None:
        raise ValueError(
            f"Episode {episode.episode_id} (precision={episode.date_precision}) is BLOCKED "
            "from 24h/72h event antecedent feature generation."
        )
    assert episode.source_reported_start_utc is not None
    assert episode.event_period_end_utc is not None

    cutoff = episode.reference_cutoff_utc
    hourly = hourly_payload["hourly"]
    raw_times: list[str] = hourly["time"]
    timestamps = [
        datetime.fromisoformat(t).replace(tzinfo=UTC)
        if datetime.fromisoformat(t).tzinfo is None
        else datetime.fromisoformat(t).astimezone(UTC)
        for t in raw_times
    ]
    precip: list[float | None] = hourly.get("precipitation", [None] * len(timestamps))
    sm_0_7: list[float | None] = hourly.get(
        "soil_moisture_0_to_7cm", [None] * len(timestamps)
    )
    sm_7_28: list[float | None] = hourly.get(
        "soil_moisture_7_to_28cm", [None] * len(timestamps)
    )
    snow: list[float | None] = hourly.get("snow_depth", [None] * len(timestamps))
    temp: list[float | None] = hourly.get("temperature_2m", [None] * len(timestamps))

    # Strict pre-event antecedent windows: [cutoff - delta, cutoff)
    win_defs = (
        ("24h", timedelta(hours=24)),
        ("72h", timedelta(hours=72)),
        ("7d", timedelta(days=7)),
        ("30d", timedelta(days=30)),
    )
    windows: dict[str, WindowCompletenessMetrics] = {}
    for label, delta in win_defs:
        windows[label] = _eval_window(
            label, cutoff - delta, cutoff, timestamps, precip, inclusive_end=False
        )

    # Separate event-period rainfall class: [event_start, event_end]
    event_win = _eval_window(
        "event_period",
        episode.source_reported_start_utc,
        episode.event_period_end_utc,
        timestamps,
        precip,
        inclusive_end=True,
    )

    # Max daily precipitation within strict 30d pre-event window
    daily_totals: dict[str, float] = {}
    w30_start = cutoff - timedelta(days=30)
    pre_sm_0_7: list[float] = []
    pre_sm_7_28: list[float] = []
    pre_snow: list[float] = []
    pre_temp: list[float] = []
    w7_start = cutoff - timedelta(days=7)

    for i, ts in enumerate(timestamps):
        if w30_start <= ts < cutoff:
            pv = precip[i]
            if pv is not None:
                day_key = ts.strftime("%Y-%m-%d")
                daily_totals[day_key] = daily_totals.get(day_key, 0.0) + float(pv)
            if snow[i] is not None:
                pre_snow.append(float(snow[i]))  # type: ignore[arg-type]
        if w7_start <= ts < cutoff:
            if sm_0_7[i] is not None:
                pre_sm_0_7.append(float(sm_0_7[i]))  # type: ignore[arg-type]
            if sm_7_28[i] is not None:
                pre_sm_7_28.append(float(sm_7_28[i]))  # type: ignore[arg-type]
            if temp[i] is not None:
                pre_temp.append(float(temp[i]))  # type: ignore[arg-type]

    p24 = windows["24h"].precip_sum_mm
    return AntecedentFeatureBundle(
        episode_id=episode.episode_id,
        grid_cell_lat=float(hourly_payload.get("latitude", episode.centroid_lat)),
        grid_cell_lon=float(hourly_payload.get("longitude", episode.centroid_lon)),
        reference_cutoff_utc=cutoff,
        event_period_start_utc=episode.source_reported_start_utc,
        event_period_end_utc=episode.event_period_end_utc,
        footprint_count_sharing_grid_cell=episode.footprint_count,
        windows=windows,
        event_period_window=event_win,
        max_daily_precip_30d_mm=round(max(daily_totals.values()), 3)
        if daily_totals
        else None,
        antecedent_soil_moisture_0_7cm_mean=round(sum(pre_sm_0_7) / len(pre_sm_0_7), 4)
        if pre_sm_0_7
        else None,
        antecedent_soil_moisture_7_28cm_mean=round(
            sum(pre_sm_7_28) / len(pre_sm_7_28), 4
        )
        if pre_sm_7_28
        else None,
        antecedent_snow_depth_max_m=round(max(pre_snow), 4) if pre_snow else None,
        antecedent_temp_2m_mean_c=round(sum(pre_temp) / len(pre_temp), 2)
        if pre_temp
        else None,
        intensity_duration_24h_mm_per_h=round(p24 / 24.0, 4)
        if p24 is not None
        else None,
    )


def acquire_verified_episode_meteorology(
    output_dir: Path,
    *,
    max_transfer_bytes: int = LS4_MAX_TRANSFER_BYTES,
) -> dict[str, Any]:
    """Acquire Open-Meteo ERA5-Land hourly series ONLY for the 5 date-verified episodes."""
    raw_dir = output_dir / "raw"
    proc_dir = output_dir / "processed"
    man_dir = output_dir / "manifests"
    for d in (raw_dir, proc_dir, man_dir):
        d.mkdir(parents=True, exist_ok=True)

    hourly_vars = ",".join(
        [
            "precipitation",
            "temperature_2m",
            "snow_depth",
            "soil_moisture_0_to_7cm",
            "soil_moisture_7_to_28cm",
            "soil_moisture_28_to_100cm",
            "soil_temperature_0_to_7cm",
        ]
    )

    total_transferred = 0
    episode_results: list[dict[str, Any]] = []
    blocked_episodes: list[dict[str, Any]] = []

    with httpx.Client(
        timeout=httpx.Timeout(connect=15.0, read=45.0, write=15.0, pool=15.0),
        follow_redirects=False,
        verify=True,
    ) as client:
        for ep in EPISODE_TEMPORAL_REGISTRY:
            if not ep.antecedent_feature_eligible or ep.reference_cutoff_utc is None:
                blocked_episodes.append(
                    {
                        "episode_id": ep.episode_id,
                        "date_precision": ep.date_precision.value,
                        "status": "BLOCKED_YEAR_PRECISION_ONLY",
                        "reason": ep.temporal_uncertainty_note,
                    }
                )
                continue
            assert ep.event_period_end_utc is not None
            start_d = (ep.reference_cutoff_utc - timedelta(days=32)).strftime(
                "%Y-%m-%d"
            )
            end_d = (ep.event_period_end_utc + timedelta(days=2)).strftime("%Y-%m-%d")
            raw_path = raw_dir / f"{ep.episode_id}_openmeteo_era5.json"

            if raw_path.exists() and raw_path.stat().st_size > 0:
                payload_bytes = raw_path.read_bytes()
                reused = True
                transferred = 0
            else:
                params = {
                    "latitude": str(ep.centroid_lat),
                    "longitude": str(ep.centroid_lon),
                    "start_date": start_d,
                    "end_date": end_d,
                    "hourly": hourly_vars,
                    "models": "era5",
                    "timezone": "UTC",
                }
                resp = client.get(OPEN_METEO_ARCHIVE_URL, params=params)
                resp.raise_for_status()
                payload_bytes = resp.content
                transferred = len(payload_bytes)
                if total_transferred + transferred > max_transfer_bytes:
                    raise RuntimeError("LS-4 transfer budget exceeded")
                raw_path.write_bytes(payload_bytes)
                reused = False
                total_transferred += transferred

            sha256 = hashlib.sha256(payload_bytes).hexdigest()
            payload = json.loads(payload_bytes.decode("utf-8"))
            bundle = compute_antecedent_features(ep, payload)

            episode_results.append(
                {
                    "episode_id": ep.episode_id,
                    "raw_file_name": raw_path.name,
                    "byte_size": len(payload_bytes),
                    "transferred_bytes": transferred,
                    "reused_existing": reused,
                    "sha256": sha256,
                    "request_start_date": start_d,
                    "request_end_date": end_d,
                    "retrieved_at_utc": datetime.now(UTC).isoformat(),
                    "features": bundle.model_dump(mode="json"),
                }
            )

    manifest = {
        "phase": "LS-4",
        "source_provider": "Open-Meteo Historical Weather API",
        "source_model": "era5",
        "native_spatial_resolution_deg": 0.25,
        "license": "CC BY 4.0 (Open-Meteo / Copernicus CDS ECMWF ERA5)",
        "as_of_eligible": False,
        "is_station_observation": False,
        "total_transferred_bytes": total_transferred,
        "budget_limit_bytes": max_transfer_bytes,
        "within_budget": total_transferred <= max_transfer_bytes,
        "acquired_episode_count": len(episode_results),
        "blocked_episode_count": len(blocked_episodes),
        "blocked_episodes": blocked_episodes,
        "episodes": episode_results,
    }
    (man_dir / "ls4_meteorological_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    return manifest
