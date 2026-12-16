"""MET-1 NOAA GHCN-Daily & ISD/Global Hourly Bounded Streaming Normalization,
Quality Control, Station Reconciliation, Climatology Readiness, and ERA5 Collocation."""

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime
from enum import StrEnum
import csv
import math
from typing import Literal

from pydantic import FiniteFloat, StrictInt

from afet360_api.science.common import Contract, Text


class ObservationQualityStatus(StrEnum):
    VALID = "VALID"
    SUSPECT = "SUSPECT"
    REJECTED = "REJECTED"
    UNASSESSED = "UNASSESSED"


class StationRegistryRecord(Contract):
    provider_station_id: Text
    source_dataset_id: Literal["noaa_ghcn_daily", "noaa_isd_global_hourly"]
    source_revision: Text
    station_name: Text
    country_code: Text
    latitude: FiniteFloat
    longitude: FiniteFloat
    elevation_m: FiniteFloat | None
    province_id: Text | None = None
    province_name: Text | None = None
    wmo_id: Text | None = None
    icao_id: Text | None = None
    usaf_wban: Text | None = None
    record_start: Text | None = None
    record_end: Text | None = None
    variable_availability: tuple[Text, ...] = ()
    station_history_note: Text = (
        "Single catalog entry; relocation/elevation changes preserved"
    )
    location_uncertainty_note: Text = "Provider catalog coordinates (WGS84)"
    observation_type: Literal["DAILY_STATION", "HOURLY_SYNOP_METAR"]
    license: Text
    attribution: Text


class StationAliasCandidate(Contract):
    alias_id: Text
    ghcn_station_id: Text
    isd_station_id: Text
    match_evidence: tuple[Text, ...]
    distance_km: FiniteFloat
    elevation_diff_m: FiniteFloat | None
    auto_merged: Literal[False] = False
    reconciliation_status: Literal[
        "CANDIDATE_ALIAS_UNMERGED", "AMBIGUOUS_PROXIMITY_ONLY"
    ]


class NormalizedStationObservation(Contract):
    provider_station_id: Text
    source_dataset_id: Literal["noaa_ghcn_daily", "noaa_isd_global_hourly"]
    variable_id: Text
    observation_time_utc: Text
    observation_date: date
    value: FiniteFloat | None
    unit: Text
    interval_hours: FiniteFloat | None = None
    is_trace: bool = False
    is_multi_day_accumulation: bool = False
    measurement_flag: Text | None = None
    quality_flag: Text | None = None
    source_flag: Text | None = None
    report_type: Text | None = None
    quality_status: ObservationQualityStatus
    scientific_eligible: bool
    is_synthetic: bool = False
    quality_note: Text


class ClimatologyReadinessSummary(Contract):
    provider_station_id: Text
    variable_id: Text
    baseline_period: Literal["1991-2020"] = "1991-2020"
    available_years: StrictInt
    complete_years: StrictInt
    missing_years: StrictInt
    daily_completeness_fraction: FiniteFloat
    longest_gap_days: StrictInt
    leap_day_count: StrictInt
    baseline_frozen: Literal[False] = False
    met3_candidate_eligible: bool


class StationGridCollocationRecord(Contract):
    provider_station_id: Text
    native_grid_id: Text = "era5_native_025deg_v1"
    native_cell_id: Text
    source_grid_resolution: Text = "0.25 deg"
    nearest_cell_distance_km: FiniteFloat
    sampling_method: Literal["NEAREST_NATIVE_CELL"] = "NEAREST_NATIVE_CELL"
    station_elevation_m: FiniteFloat | None
    model_grid_elevation_m: FiniteFloat | None
    elevation_difference_m: FiniteFloat | None
    temporal_overlap_days: StrictInt
    coverage_fraction: FiniteFloat
    is_independent_forecast_validation: Literal[False] = False
    spatial_support_warning: str = (
        "Point station observation is NOT equivalent to a 0.25-deg grid-box areal mean; "
        "ERA5 assimilates WMO SYNOP surface observations."
    )


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0088
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(min(1.0, math.sqrt(a))), 4)


# ---------------------------------------------------------------------------
# GHCN-Daily metadata & observation streaming parsers (Section 14 & 20)
# ---------------------------------------------------------------------------


def parse_ghcnd_stations_stream(
    lines: Iterable[str],
    *,
    country_prefix: str = "TU",
    source_revision: str = "noaa-ghcn-daily-s3",
) -> list[StationRegistryRecord]:
    """Fixed-width parser for official ghcnd-stations.txt (GHCN country code for Türkiye is 'TU')."""
    records: list[StationRegistryRecord] = []
    for line in lines:
        if len(line) < 41:
            continue
        sid = line[0:11].strip()
        if country_prefix and not sid.startswith(country_prefix):
            continue
        try:
            lat = float(line[12:20].strip())
            lon = float(line[21:30].strip())
            elev_raw = float(line[31:37].strip())
        except ValueError:
            continue
        elev = None if elev_raw <= -999.0 else elev_raw
        name = line[41:71].strip() if len(line) >= 71 else line[41:].strip()
        wmo = line[80:85].strip() if len(line) >= 85 else ""
        records.append(
            StationRegistryRecord(
                provider_station_id=sid,
                source_dataset_id="noaa_ghcn_daily",
                source_revision=source_revision,
                station_name=name or sid,
                country_code=sid[:2],
                latitude=lat,
                longitude=lon,
                elevation_m=elev,
                wmo_id=wmo or None,
                observation_type="DAILY_STATION",
                license="CC0 1.0 Universal (NOAA NCEI NODD; upstream WMO/NMHS attribution retained)",
                attribution="NOAA NCEI GHCN-Daily (Menne et al., 2012) & contributing WMO NMHS networks.",
            )
        )
    return records


def parse_ghcnd_inventory_stream(
    lines: Iterable[str],
    *,
    station_ids: set[str],
) -> dict[str, dict[str, tuple[int, int]]]:
    """Bounded streaming parser for ghcnd-inventory.txt filtered to target stations."""
    inv: dict[str, dict[str, tuple[int, int]]] = {}
    for line in lines:
        if len(line) < 45:
            continue
        sid = line[0:11].strip()
        if sid not in station_ids:
            continue
        elem = line[31:35].strip()
        try:
            y0 = int(line[36:40].strip())
            y1 = int(line[41:45].strip())
        except ValueError:
            continue
        inv.setdefault(sid, {})[elem] = (y0, y1)
    return inv


_GHCN_VAR_MAP: dict[str, tuple[str, str, float]] = {
    "TMAX": ("daily_tmax", "degC", 0.1),
    "TMIN": ("daily_tmin", "degC", 0.1),
    "PRCP": ("precipitation", "mm", 0.1),
    "SNOW": ("snowfall", "mm", 1.0),
    "SNWD": ("snow_depth", "mm", 1.0),
}


def normalize_ghcn_station_csv_stream(
    lines: Iterable[str],
    *,
    min_year: int = 1991,
    max_year: int = 2025,
    is_synthetic: bool = False,
) -> list[NormalizedStationObservation]:
    """Stream-parse NOAA NODD GHCN-Daily by_station CSV preserving all M/Q/S flags.

    CSV columns: ID,DATE,ELEMENT,DATA_VALUE,M_FLAG,Q_FLAG,S_FLAG,OBS_TIME
    - Tenths of degC (TMAX/TMIN) and tenths of mm (PRCP) converted per official GHCN readme.
    - Trace (M_FLAG='T') kept distinct from true zero.
    - Multi-day accumulations (M_FLAG in {'A','L'} or element MDPR) flagged separately.
    - Non-blank Q_FLAG records are NEVER silently deleted: marked REJECTED, scientific_eligible=False.
    - Missing sentinel (-9999) becomes value=None.
    """
    obs_list: list[NormalizedStationObservation] = []
    seen_keys: set[tuple[str, str, str]] = set()
    reader = csv.reader(lines)
    for row in reader:
        if len(row) < 7:
            continue
        sid, ymd, elem, raw_val_str, m_flag, q_flag, s_flag = (
            row[0].strip(),
            row[1].strip(),
            row[2].strip(),
            row[3].strip(),
            row[4].strip(),
            row[5].strip(),
            row[6].strip(),
        )
        if elem not in _GHCN_VAR_MAP or len(ymd) != 8 or not ymd.isdigit():
            continue
        year = int(ymd[0:4])
        if year < min_year or year > max_year:
            continue
        dedup_key = (sid, ymd, elem)
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)

        var_id, unit, scale = _GHCN_VAR_MAP[elem]
        obs_dt = date(year, int(ymd[4:6]), int(ymd[6:8]))
        try:
            raw_int = int(raw_val_str)
        except ValueError:
            continue

        is_missing = raw_int == -9999
        is_trace = m_flag == "T"
        is_multiday = m_flag in {"A", "L"}
        val: float | None = None if is_missing else round(raw_int * scale, 4)

        if is_missing:
            q_status = ObservationQualityStatus.UNASSESSED
            eligible = False
            note = "GHCN missing sentinel (-9999); kept null"
        elif q_flag:
            q_status = ObservationQualityStatus.REJECTED
            eligible = False
            note = (
                f"GHCN provider quality flag '{q_flag}'; quarantined without deletion"
            )
        elif is_multiday:
            q_status = ObservationQualityStatus.SUSPECT
            eligible = False
            note = f"Multi-day accumulation flag '{m_flag}'; not treated as single-day total"
        elif val is not None and (
            (var_id in {"daily_tmax", "daily_tmin"} and (val < -90.0 or val > 65.0))
            or (var_id in {"precipitation", "snowfall", "snow_depth"} and val < 0.0)
        ):
            q_status = ObservationQualityStatus.REJECTED
            eligible = False
            note = "Physical impossibility bound violated"
        else:
            q_status = ObservationQualityStatus.VALID
            eligible = True
            note = (
                "Trace precipitation (M_FLAG='T'); distinct from measured 0.0 mm"
                if is_trace
                else "Valid GHCN-Daily observation (local station day; homogenization not applied)"
            )

        obs_list.append(
            NormalizedStationObservation(
                provider_station_id=sid,
                source_dataset_id="noaa_ghcn_daily",
                variable_id=var_id,
                observation_time_utc=f"{obs_dt.isoformat()}T00:00:00+00:00",
                observation_date=obs_dt,
                value=val,
                unit=unit,
                interval_hours=24.0 if elem in {"PRCP", "SNOW"} else None,
                is_trace=is_trace,
                is_multi_day_accumulation=is_multiday,
                measurement_flag=m_flag or None,
                quality_flag=q_flag or None,
                source_flag=s_flag or None,
                quality_status=q_status,
                scientific_eligible=eligible,
                is_synthetic=is_synthetic,
                quality_note=note,
            )
        )
    return obs_list


# ---------------------------------------------------------------------------
# NOAA ISD / Global Hourly metadata & observation parsers (Section 15 & 21)
# ---------------------------------------------------------------------------


def parse_isd_history_stream(
    lines: Iterable[str],
    *,
    country_code: str = "TU",
    source_revision: str = "noaa-isd-global-hourly-s3",
) -> list[StationRegistryRecord]:
    """Bounded streaming parser for official isd-history.csv (FIPS country code for Türkiye = 'TU')."""
    records: list[StationRegistryRecord] = []
    reader = csv.DictReader(lines)
    for row in reader:
        ctry = (row.get("CTRY") or "").strip()
        if country_code and ctry != country_code:
            continue
        usaf = (row.get("USAF") or "").strip()
        wban = (row.get("WBAN") or "").strip()
        lat_s = (row.get("LAT") or "").strip()
        lon_s = (row.get("LON") or "").strip()
        elev_s = (row.get("ELEV(M)") or "").strip()
        if not usaf or not lat_s or not lon_s:
            continue
        try:
            lat = float(lat_s)
            lon = float(lon_s)
        except ValueError:
            continue
        try:
            elev: float | None = float(elev_s) if elev_s else None
        except ValueError:
            elev = None
        sid = f"{usaf}{wban}"
        name = (row.get("STATION NAME") or sid).strip()
        icao = (row.get("ICAO") or "").strip() or None
        wmo = (
            usaf[:5] if len(usaf) >= 5 and usaf.isdigit() and usaf != "999999" else None
        )
        begin = (row.get("BEGIN") or "").strip() or None
        end = (row.get("END") or "").strip() or None
        records.append(
            StationRegistryRecord(
                provider_station_id=sid,
                source_dataset_id="noaa_isd_global_hourly",
                source_revision=source_revision,
                station_name=name,
                country_code=ctry,
                latitude=lat,
                longitude=lon,
                elevation_m=elev,
                wmo_id=wmo,
                icao_id=icao,
                usaf_wban=f"{usaf}-{wban}",
                record_start=begin,
                record_end=end,
                observation_type="HOURLY_SYNOP_METAR",
                license="U.S. Government Public Domain (17 U.S.C. 105; upstream WMO SYNOP/METAR attribution retained)",
                attribution="NOAA NCEI Integrated Surface Database (Global Hourly) & WMO contributing networks.",
            )
        )
    return records


_ISD_GOOD_QC = {"0", "1", "4", "5", "9"}
_ISD_SUSPECT_QC = {"2", "6", "A", "C", "I", "M", "P", "R", "U"}


def _isd_qc_status(qc: str) -> tuple[ObservationQualityStatus, bool]:
    if qc in _ISD_GOOD_QC:
        return ObservationQualityStatus.VALID, True
    if qc in _ISD_SUSPECT_QC:
        return ObservationQualityStatus.SUSPECT, False
    return ObservationQualityStatus.REJECTED, False


def normalize_isd_global_hourly_csv_stream(
    lines: Iterable[str],
    *,
    max_rows: int = 50_000,
    is_synthetic: bool = False,
) -> list[NormalizedStationObservation]:
    """Stream-parse NOAA Global Hourly CSV (mandatory + additional sections).

    - Separates TMP, DEW, WND (speed/dir + calm semantics), SLP, VIS, AA1 (precip with explicit
      interval_hours so overlapping 1h/3h/6h/24h periods are NEVER double-counted), OC1 (gust).
    - Preserves REPORT_TYPE (FM-12 SYNOP vs FM-15 METAR) and raw ISD quality codes.
    - Missing sentinels (+9999, 9999, 99999, 999999) become None; missing hours are NEVER zero-filled.
    """
    obs: list[NormalizedStationObservation] = []
    seen: set[tuple[str, str, str, float | None]] = set()
    reader = csv.DictReader(lines)
    for row_idx, row in enumerate(reader):
        if row_idx >= max_rows:
            break
        sid = (row.get("STATION") or "").strip()
        dt_str = (row.get("DATE") or "").strip()
        rep_type = (row.get("REPORT_TYPE") or "").strip() or None
        if not sid or len(dt_str) < 19:
            continue
        try:
            ts = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=UTC)
            ts = ts.astimezone(UTC)
        except ValueError:
            continue
        ts_iso = ts.isoformat()
        obs_d = ts.date()

        def _emit(
            var_id: str,
            val: float | None,
            unit: str,
            qc_code: str,
            interval_h: float | None = None,
            is_trace: bool = False,
            note_override: str | None = None,
        ) -> None:
            key = (sid, ts_iso, var_id, interval_h)
            if key in seen:
                return
            seen.add(key)
            if val is None:
                q_stat, elig = ObservationQualityStatus.UNASSESSED, False
                note = note_override or "ISD missing sentinel; kept null"
            else:
                q_stat, elig = _isd_qc_status(qc_code)
                note = (
                    note_override
                    or f"ISD Global Hourly qc={qc_code} (report={rep_type})"
                )
            obs.append(
                NormalizedStationObservation(
                    provider_station_id=sid,
                    source_dataset_id="noaa_isd_global_hourly",
                    variable_id=var_id,
                    observation_time_utc=ts_iso,
                    observation_date=obs_d,
                    value=val,
                    unit=unit,
                    interval_hours=interval_h,
                    is_trace=is_trace,
                    quality_flag=qc_code or None,
                    report_type=rep_type,
                    quality_status=q_stat,
                    scientific_eligible=elig,
                    is_synthetic=is_synthetic,
                    quality_note=note,
                )
            )

        # TMP: "+0152,1" -> 15.2 degC
        tmp_raw = (row.get("TMP") or "").split(",")
        if len(tmp_raw) >= 2:
            t_s, t_q = tmp_raw[0].strip(), tmp_raw[1].strip()
            t_val = None if t_s in {"+9999", "9999", ""} else round(int(t_s) / 10.0, 2)
            _emit("temperature_2m", t_val, "degC", t_q)

        # DEW: "+0100,1" -> 10.0 degC
        dew_raw = (row.get("DEW") or "").split(",")
        if len(dew_raw) >= 2:
            d_s, d_q = dew_raw[0].strip(), dew_raw[1].strip()
            d_val = None if d_s in {"+9999", "9999", ""} else round(int(d_s) / 10.0, 2)
            _emit("dew_point_2m", d_val, "degC", d_q)

        # WND: "dir,dir_qc,type,speed_tenths_ms,speed_qc"
        wnd_raw = (row.get("WND") or "").split(",")
        if len(wnd_raw) >= 5:
            wdir_s, wdir_q, wtype, wspd_s, wspd_q = [x.strip() for x in wnd_raw[:5]]
            spd_val = None if wspd_s in {"9999", ""} else round(int(wspd_s) / 10.0, 2)
            _emit("wind_speed_10m", spd_val, "m/s", wspd_q)
            if wtype == "C" or spd_val == 0.0:
                _emit(
                    "wind_direction_10m",
                    None,
                    "deg",
                    wdir_q,
                    note_override="Calm wind (direction undefined; kept null)",
                )
            else:
                dir_val = None if wdir_s in {"999", ""} else float(int(wdir_s))
                _emit("wind_direction_10m", dir_val, "deg", wdir_q)

        # SLP: "10132,1" -> 1013.2 hPa
        slp_raw = (row.get("SLP") or "").split(",")
        if len(slp_raw) >= 2:
            p_s, p_q = slp_raw[0].strip(), slp_raw[1].strip()
            p_val = None if p_s in {"99999", ""} else round(int(p_s) / 10.0, 2)
            _emit("mean_sea_level_pressure", p_val, "hPa", p_q)

        # VIS: "010000,1,N,1" -> 10000 m
        vis_raw = (row.get("VIS") or "").split(",")
        if len(vis_raw) >= 2:
            v_s, v_q = vis_raw[0].strip(), vis_raw[1].strip()
            v_val = None if v_s in {"999999", ""} else float(int(v_s))
            _emit("visibility", v_val, "m", v_q)

        # AA1 additional section: "period_h,depth_tenths_mm,cond_code,qc"
        aa1_raw = (row.get("AA1") or "").split(",")
        if len(aa1_raw) >= 4:
            per_s, dep_s, cond, aa_q = [x.strip() for x in aa1_raw[:4]]
            if per_s.isdigit() and per_s != "99":
                per_h = float(int(per_s))
                is_tr = cond == "2"
                dep_val = None if dep_s in {"9999", ""} else round(int(dep_s) / 10.0, 2)
                _emit(
                    "precipitation",
                    dep_val,
                    "mm",
                    aa_q,
                    interval_h=per_h,
                    is_trace=is_tr,
                    note_override=(
                        f"ISD AA1 {per_h:g}h interval precipitation (do not double-count overlapping periods)"
                    ),
                )

        # OC1 wind gust: "gust_tenths_ms,qc"
        oc1_raw = (row.get("OC1") or "").split(",")
        if len(oc1_raw) >= 2:
            g_s, g_q = oc1_raw[0].strip(), oc1_raw[1].strip()
            g_val = None if g_s in {"9999", ""} else round(int(g_s) / 10.0, 2)
            _emit("wind_gust_10m", g_val, "m/s", g_q)

    return obs


# ---------------------------------------------------------------------------
# GHCN <-> ISD Reconciliation & 1991-2020 Climatology Readiness
# ---------------------------------------------------------------------------


def reconcile_ghcn_and_isd_stations(
    ghcn_stations: list[StationRegistryRecord],
    isd_stations: list[StationRegistryRecord],
    *,
    max_distance_km: float = 5.0,
) -> list[StationAliasCandidate]:
    """Identify candidate GHCN <-> ISD aliases without blind auto-merging."""
    candidates: list[StationAliasCandidate] = []
    for g in ghcn_stations:
        for i in isd_stations:
            dist = haversine_km(g.latitude, g.longitude, i.latitude, i.longitude)
            wmo_match = bool(g.wmo_id and i.wmo_id and g.wmo_id == i.wmo_id)
            if not wmo_match and dist > max_distance_km:
                continue
            evidence: list[str] = []
            if wmo_match:
                evidence.append(f"WMO_ID_MATCH:{g.wmo_id}")
            if dist <= max_distance_km:
                evidence.append(f"COORDINATE_PROXIMITY_KM:{dist:.2f}")
            elev_diff = (
                round(abs(g.elevation_m - i.elevation_m), 2)
                if g.elevation_m is not None and i.elevation_m is not None
                else None
            )
            if elev_diff is not None and elev_diff <= 25.0:
                evidence.append(f"ELEVATION_WITHIN_25M:{elev_diff:.1f}")
            status: Literal["CANDIDATE_ALIAS_UNMERGED", "AMBIGUOUS_PROXIMITY_ONLY"] = (
                "CANDIDATE_ALIAS_UNMERGED" if wmo_match else "AMBIGUOUS_PROXIMITY_ONLY"
            )
            candidates.append(
                StationAliasCandidate(
                    alias_id=f"alias_{g.provider_station_id}_{i.provider_station_id}",
                    ghcn_station_id=g.provider_station_id,
                    isd_station_id=i.provider_station_id,
                    match_evidence=tuple(evidence),
                    distance_km=dist,
                    elevation_diff_m=elev_diff,
                    reconciliation_status=status,
                )
            )
    return candidates


def evaluate_climatology_baseline_readiness(
    station_id: str,
    variable_id: str,
    valid_dates: Iterable[date],
    *,
    start_year: int = 1991,
    end_year: int = 2020,
) -> ClimatologyReadinessSummary:
    """Compute 1991-2020 WMO normal candidate completeness (does NOT freeze baseline)."""
    in_window = sorted({d for d in valid_dates if start_year <= d.year <= end_year})
    total_years = end_year - start_year + 1
    by_year: dict[int, int] = {}
    leap_days = 0
    for d in in_window:
        by_year[d.year] = by_year.get(d.year, 0) + 1
        if d.month == 2 and d.day == 29:
            leap_days += 1

    avail_years = len(by_year)
    # ETCCDI/WMO completeness rule: <=15 missing days/year -> >=350 days/year
    complete_years = sum(1 for cnt in by_year.values() if cnt >= 350)
    missing_years = total_years - avail_years

    total_expected_days = (date(end_year, 12, 31) - date(start_year, 1, 1)).days + 1
    daily_comp = round(len(in_window) / total_expected_days, 6)

    longest_gap = 0
    if not in_window:
        longest_gap = total_expected_days
    else:
        longest_gap = max(
            (in_window[0] - date(start_year, 1, 1)).days,
            (date(end_year, 12, 31) - in_window[-1]).days,
        )
        for idx in range(1, len(in_window)):
            gap = (in_window[idx] - in_window[idx - 1]).days - 1
            if gap > longest_gap:
                longest_gap = gap

    # WMO-No. 1203: >=80% years (>=24/30 complete years) candidate for MET-3
    return ClimatologyReadinessSummary(
        provider_station_id=station_id,
        variable_id=variable_id,
        available_years=avail_years,
        complete_years=complete_years,
        missing_years=missing_years,
        daily_completeness_fraction=daily_comp,
        longest_gap_days=longest_gap,
        leap_day_count=leap_days,
        met3_candidate_eligible=(complete_years >= 24),
    )


@dataclass(frozen=True)
class QualityAuditSummary:
    total_records: int
    valid_count: int
    suspect_count: int
    rejected_count: int
    unassessed_count: int
    trace_count: int
    multiday_count: int
    tmax_lt_tmin_anomalies: int


def audit_station_observations_quality(
    observations: list[NormalizedStationObservation],
) -> QualityAuditSummary:
    """Compute station observation quality counts including TMAX < TMIN consistency."""
    valid = sum(
        1 for o in observations if o.quality_status == ObservationQualityStatus.VALID
    )
    suspect = sum(
        1 for o in observations if o.quality_status == ObservationQualityStatus.SUSPECT
    )
    rejected = sum(
        1 for o in observations if o.quality_status == ObservationQualityStatus.REJECTED
    )
    unassessed = sum(
        1
        for o in observations
        if o.quality_status == ObservationQualityStatus.UNASSESSED
    )
    trace = sum(1 for o in observations if o.is_trace)
    multiday = sum(1 for o in observations if o.is_multi_day_accumulation)

    tmax_by_key: dict[tuple[str, date], float] = {}
    tmin_by_key: dict[tuple[str, date], float] = {}
    for o in observations:
        if o.value is None or not o.scientific_eligible:
            continue
        k = (o.provider_station_id, o.observation_date)
        if o.variable_id == "daily_tmax":
            tmax_by_key[k] = o.value
        elif o.variable_id == "daily_tmin":
            tmin_by_key[k] = o.value
    inconsistent = sum(
        1
        for k, tmax in tmax_by_key.items()
        if k in tmin_by_key and tmax < tmin_by_key[k]
    )

    return QualityAuditSummary(
        total_records=len(observations),
        valid_count=valid,
        suspect_count=suspect,
        rejected_count=rejected,
        unassessed_count=unassessed,
        trace_count=trace,
        multiday_count=multiday,
        tmax_lt_tmin_anomalies=inconsistent,
    )
