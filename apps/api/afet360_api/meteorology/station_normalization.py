"""MET-1 / MET-1R NOAA GHCN-Daily & ISD/Global Hourly Bounded Streaming Normalization,
Field-Specific Quality Control, Duplicate/Conflict Accounting, Non-Overlapping
Precipitation Aggregation, Station Reconciliation, Climatology Readiness, and ERA5 Collocation."""

from collections.abc import Iterable
import csv
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
import math
from typing import Literal, Self

from pydantic import FiniteFloat, StrictInt, model_validator

from afet360_api.science.common import Contract, Text


class ObservationQualityStatus(StrEnum):
    VALID = "VALID"
    SUSPECT = "SUSPECT"
    REJECTED = "REJECTED"
    UNASSESSED = "UNASSESSED"


class ObservationConflictType(StrEnum):
    EXACT_DUPLICATE = "EXACT_DUPLICATE"
    CONFLICTING_VALUE = "CONFLICTING_VALUE"
    DIFFERENT_QUALITY_FLAG = "DIFFERENT_QUALITY_FLAG"
    DIFFERENT_REPORT_TYPE = "DIFFERENT_REPORT_TYPE"
    REVISED_SOURCE_OBSERVATION = "REVISED_SOURCE_OBSERVATION"
    DIFFERENT_ACCUMULATION_INTERVAL = "DIFFERENT_ACCUMULATION_INTERVAL"
    UNRESOLVED_CONFLICT = "UNRESOLVED_CONFLICT"


class PrecipitationAggregationStatus(StrEnum):
    COMPLETE = "COMPLETE"
    PARTIAL = "PARTIAL"
    CONFLICTING_OVERLAP = "CONFLICTING_OVERLAP"
    TRACE_ONLY = "TRACE_ONLY"
    MISSING_DATA = "MISSING_DATA"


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
    wmo_id_derivation_method: Literal[
        "PROVIDER_EXPLICIT_WMO_COLUMN",
        "DERIVED_CANDIDATE_FROM_USAF_PREFIX_UNVERIFIED",
        "NONE",
    ] = "NONE"
    icao_id: Text | None = None
    usaf_wban: Text | None = None
    record_start: Text | None = None
    record_end: Text | None = None
    variable_availability: tuple[Text, ...] = ()
    station_relocation_evidence: Literal["NOT_AVAILABLE_IN_CATALOG"] = (
        "NOT_AVAILABLE_IN_CATALOG"
    )
    station_history_note: Text = "Catalog snapshot only; station relocation history is NOT verified in this catalog"
    location_uncertainty_note: Text = (
        "Provider catalog coordinates (WGS84; nominal precision)"
    )
    observation_type: Literal["DAILY_STATION", "HOURLY_SYNOP_METAR"]
    license: Text
    attribution: Text

    @model_validator(mode="after")
    def validate_station_bounds(self) -> Self:
        if not (-90.0 <= self.latitude <= 90.0) or not (
            -180.0 <= self.longitude <= 180.0
        ):
            raise ValueError("Station coordinates out of WGS84 bounds")
        if (
            self.record_start is not None
            and self.record_end is not None
            and self.record_start > self.record_end
        ):
            raise ValueError(
                f"Invalid station history range: {self.record_start} > {self.record_end}"
            )
        return self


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
    observation_date: date
    provider_climatological_day: date | None = None
    actual_observation_timestamp_utc: Text | None = None
    observation_interval_start_utc: Text | None = None
    observation_interval_end_utc: Text | None = None
    time_precision: Literal[
        "EXACT_UTC",
        "DAILY_LOCAL_NO_TIMESTAMP",
        "DAILY_WITH_OBS_TIME_LOCAL",
        "UNKNOWN",
    ]
    timezone_evidence: Text
    obs_time_raw: Text | None = None
    value: FiniteFloat | None
    unit: Text
    interval_hours: FiniteFloat | None = None
    is_trace: bool = False
    is_multi_day_accumulation: bool = False
    measurement_flag: Text | None = None
    measurement_condition: Text | None = None
    quality_flag: Text | None = None
    provider_qc_interpretation: Text = "UNASSESSED"
    source_flag: Text | None = None
    report_type: Text | None = None
    quality_status: ObservationQualityStatus
    scientific_eligible: bool
    is_synthetic: bool = False
    quality_note: Text


class ObservationConflictRecord(Contract):
    conflict_type: ObservationConflictType
    provider_station_id: Text
    variable_id: Text
    identity_key: Text
    first_value: FiniteFloat | None
    conflicting_value: FiniteFloat | None
    first_quality_flag: Text | None
    conflicting_quality_flag: Text | None
    resolution_status: Literal[
        "UNRESOLVED_CONFLICT_RETAINED", "EXACT_DUPLICATE_ACCOUNTED"
    ]


@dataclass(frozen=True)
class NormalizationAccountingResult:
    observations: list[NormalizedStationObservation]
    source_record_count: int
    exact_duplicate_count: int
    conflicts: list[ObservationConflictRecord]
    malformed_row_count: int
    quarantined_count: int


class PrecipitationWindowSummary(Contract):
    window_start_utc: Text
    window_end_utc: Text
    total_mm: FiniteFloat | None
    coverage_hours: FiniteFloat
    expected_hours: FiniteFloat
    status: PrecipitationAggregationStatus
    used_intervals_count: StrictInt
    overlapping_conflicts_count: StrictInt
    excluded_multiday_count: StrictInt
    trace_only_count: StrictInt
    note: Text


class ClimatologyReadinessSummary(Contract):
    provider_station_id: Text
    variable_id: Text
    baseline_period: Literal["1991-2020"] = "1991-2020"
    valid_observations: StrictInt
    eligible_observations: StrictInt
    unique_observing_days: StrictInt
    available_years: StrictInt
    complete_years: StrictInt
    missing_years: StrictInt
    max_consecutive_missing_years: StrictInt
    monthly_completeness_avg: FiniteFloat
    daily_completeness_fraction: FiniteFloat
    longest_gap_days: StrictInt
    leap_day_count: StrictInt
    homogenization_applied: Literal[False] = False
    provider_date_precision: Text = "DAILY_LOCAL_NO_TIMESTAMP"
    wmo_1203_rule_note: Text = (
        "AFET360 conservative research threshold (>=350 days/yr, >=24/30 yrs) is distinct from "
        "full WMO-No. 1203 monthly 80% / consecutive missing-day guidance."
    )
    baseline_frozen: Literal[False] = False
    af360_conservative_rule_met: bool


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
# GHCN-Daily metadata & observation streaming parsers (MET-1R hardened)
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
        if not (math.isfinite(lat) and math.isfinite(lon) and math.isfinite(elev_raw)):
            continue
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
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
                wmo_id_derivation_method=(
                    "PROVIDER_EXPLICIT_WMO_COLUMN" if wmo else "NONE"
                ),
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


def normalize_ghcn_station_csv_with_accounting(
    lines: Iterable[str],
    *,
    min_year: int = 1991,
    max_year: int = 2025,
    is_synthetic: bool = False,
) -> NormalizationAccountingResult:
    """MET-1R hardened GHCN-Daily stream parser with daily temporal semantics & conflict accounting.

    - NEVER fabricates `00:00:00+00:00` UTC timestamp for daily records (`actual_observation_timestamp_utc=None`).
    - Preserves `OBS_TIME` (column 8) as `obs_time_raw` without fabricating UTC conversion.
    - Tracks exact duplicates vs conflicting values/flags without silent data loss.
    """
    obs_list: list[NormalizedStationObservation] = []
    first_by_key: dict[tuple[str, str, str], NormalizedStationObservation] = {}
    conflicts: list[ObservationConflictRecord] = []
    source_count = 0
    exact_dups = 0
    malformed = 0
    quarantined = 0

    reader = csv.reader(lines)
    for row in reader:
        if len(row) < 7:
            if row and any(c.strip() for c in row):
                malformed += 1
            continue
        sid = row[0].strip()
        ymd = row[1].strip()
        elem = row[2].strip()
        raw_val_str = row[3].strip()
        m_flag = row[4].strip()
        q_flag = row[5].strip()
        s_flag = row[6].strip()
        obs_time_raw = row[7].strip() if len(row) >= 8 and row[7].strip() else None

        if elem not in _GHCN_VAR_MAP:
            continue
        if len(ymd) != 8 or not ymd.isdigit():
            malformed += 1
            continue
        try:
            obs_dt = date(int(ymd[0:4]), int(ymd[4:6]), int(ymd[6:8]))
        except ValueError:
            malformed += 1
            continue
        if obs_dt.year < min_year or obs_dt.year > max_year:
            continue
        source_count += 1

        try:
            raw_int = int(raw_val_str)
        except ValueError:
            malformed += 1
            continue

        var_id, unit, scale = _GHCN_VAR_MAP[elem]
        is_missing = raw_int == -9999
        is_trace = m_flag == "T"
        is_multiday = m_flag in {"A", "L"}
        val: float | None = None if is_missing else round(raw_int * scale, 4)

        if is_missing:
            q_status = ObservationQualityStatus.UNASSESSED
            eligible = False
            qc_interp = "GHCN_MISSING_SENTINEL_-9999"
            note = "GHCN missing sentinel (-9999); kept null"
        elif q_flag:
            q_status = ObservationQualityStatus.REJECTED
            eligible = False
            quarantined += 1
            qc_interp = f"GHCN_PROVIDER_FAILED_QC:{q_flag}"
            note = (
                f"GHCN provider quality flag '{q_flag}'; quarantined without deletion"
            )
        elif is_multiday:
            q_status = ObservationQualityStatus.SUSPECT
            eligible = False
            quarantined += 1
            qc_interp = f"GHCN_MULTIDAY_ACCUMULATION:{m_flag}"
            note = f"Multi-day accumulation flag '{m_flag}'; excluded from single-day totals"
        elif val is not None and (
            (var_id in {"daily_tmax", "daily_tmin"} and (val < -90.0 or val > 65.0))
            or (var_id in {"precipitation", "snowfall", "snow_depth"} and val < 0.0)
        ):
            q_status = ObservationQualityStatus.REJECTED
            eligible = False
            quarantined += 1
            qc_interp = "PHYSICAL_IMPOSSIBILITY_BOUND_VIOLATED"
            note = "Physical impossibility bound violated"
        else:
            q_status = ObservationQualityStatus.VALID
            eligible = True
            qc_interp = "GHCN_PASSED_PROVIDER_QC"
            note = (
                "Trace precipitation (M_FLAG='T'); distinct from measured 0.0 mm"
                if is_trace
                else "Valid GHCN-Daily observation (local station observing day; homogenization not applied)"
            )

        rec = NormalizedStationObservation(
            provider_station_id=sid,
            source_dataset_id="noaa_ghcn_daily",
            variable_id=var_id,
            observation_date=obs_dt,
            provider_climatological_day=obs_dt,
            actual_observation_timestamp_utc=None,
            time_precision=(
                "DAILY_WITH_OBS_TIME_LOCAL"
                if obs_time_raw
                else "DAILY_LOCAL_NO_TIMESTAMP"
            ),
            timezone_evidence="UNKNOWN_PROVIDER_LOCAL_OBSERVING_DAY",
            obs_time_raw=obs_time_raw,
            value=val,
            unit=unit,
            interval_hours=24.0 if elem in {"PRCP", "SNOW"} else None,
            is_trace=is_trace,
            is_multi_day_accumulation=is_multiday,
            measurement_flag=m_flag or None,
            quality_flag=q_flag or None,
            provider_qc_interpretation=qc_interp,
            source_flag=s_flag or None,
            quality_status=q_status,
            scientific_eligible=eligible,
            is_synthetic=is_synthetic,
            quality_note=note,
        )

        key = (sid, ymd, elem)
        if key in first_by_key:
            prev = first_by_key[key]
            if (
                prev.value == rec.value
                and prev.quality_flag == rec.quality_flag
                and prev.measurement_flag == rec.measurement_flag
            ):
                exact_dups += 1
            else:
                c_type = (
                    ObservationConflictType.CONFLICTING_VALUE
                    if prev.value != rec.value
                    else ObservationConflictType.DIFFERENT_QUALITY_FLAG
                )
                conflicts.append(
                    ObservationConflictRecord(
                        conflict_type=c_type,
                        provider_station_id=sid,
                        variable_id=var_id,
                        identity_key=f"{sid}:{ymd}:{elem}",
                        first_value=prev.value,
                        conflicting_value=rec.value,
                        first_quality_flag=prev.quality_flag,
                        conflicting_quality_flag=rec.quality_flag,
                        resolution_status="UNRESOLVED_CONFLICT_RETAINED",
                    )
                )
            continue

        first_by_key[key] = rec
        obs_list.append(rec)

    return NormalizationAccountingResult(
        observations=obs_list,
        source_record_count=source_count,
        exact_duplicate_count=exact_dups,
        conflicts=conflicts,
        malformed_row_count=malformed,
        quarantined_count=quarantined,
    )


def normalize_ghcn_station_csv_stream(
    lines: Iterable[str],
    *,
    min_year: int = 1991,
    max_year: int = 2025,
    is_synthetic: bool = False,
) -> list[NormalizedStationObservation]:
    """Backward-compatible wrapper returning normalized GHCN-Daily observations."""
    return normalize_ghcn_station_csv_with_accounting(
        lines, min_year=min_year, max_year=max_year, is_synthetic=is_synthetic
    ).observations


def normalize_ghcn_auto_csv_with_accounting(
    lines: Iterable[str],
    *,
    min_year: int = 1991,
    max_year: int = 2025,
    is_synthetic: bool = False,
) -> NormalizationAccountingResult:
    """Auto-detect and normalize BOTH NOAA GHCN-Daily narrow (`by_station`) AND wide (`daily-summaries`) CSVs.

    Wide format columns: STATION, DATE (YYYY-MM-DD), TMAX/TMAX_ATTRIBUTES, TMIN/TMIN_ATTRIBUTES,
    PRCP/PRCP_ATTRIBUTES, SNOW/SNOW_ATTRIBUTES, SNWD/SNWD_ATTRIBUTES.
    Attributes are comma-separated `M_FLAG,Q_FLAG,S_FLAG` (optional 4th `OBS_TIME`).
    Converted to canonical narrow rows and passed through `normalize_ghcn_station_csv_with_accounting`
    so QC, physical bounds, and duplicate/conflict accounting are 100% identical across both formats.
    """
    it = iter(lines)
    first_line: str | None = None
    for raw in it:
        if raw.strip():
            first_line = raw
            break
    if first_line is None:
        return NormalizationAccountingResult(
            observations=[],
            source_record_count=0,
            exact_duplicate_count=0,
            conflicts=[],
            malformed_row_count=0,
            quarantined_count=0,
        )

    header_cells = next(csv.reader([first_line]))
    upper_header = [c.strip().upper() for c in header_cells]
    is_wide = (
        len(upper_header) >= 2
        and upper_header[0] == "STATION"
        and upper_header[1] == "DATE"
    )
    if not is_wide:
        # Narrow format: skip header row if present, else replay first_line
        def _narrow_gen() -> Iterable[str]:
            if upper_header[0] not in {"ID", "STATION"}:
                yield first_line
            yield from it

        return normalize_ghcn_station_csv_with_accounting(
            _narrow_gen(),
            min_year=min_year,
            max_year=max_year,
            is_synthetic=is_synthetic,
        )

    # Wide format -> emit canonical narrow CSV lines
    def _wide_to_narrow_gen() -> Iterable[str]:
        def _all_lines() -> Iterable[str]:
            yield first_line
            yield from it

        reader = csv.DictReader(_all_lines())
        for row in reader:
            sid = (row.get("STATION") or "").strip()
            dt_raw = (row.get("DATE") or "").strip()
            if not sid or len(dt_raw) < 10:
                continue
            ymd = dt_raw.replace("-", "")
            if len(ymd) != 8 or not ymd.isdigit():
                continue
            yr = int(ymd[0:4])
            if yr < min_year or yr > max_year:
                continue
            for elem in ("TMAX", "TMIN", "PRCP", "SNOW", "SNWD"):
                val_s = (row.get(elem) or "").strip()
                if not val_s:
                    continue
                attrs_raw = (row.get(f"{elem}_ATTRIBUTES") or "").split(",")
                m_flag = attrs_raw[0].strip() if len(attrs_raw) >= 1 else ""
                q_flag = attrs_raw[1].strip() if len(attrs_raw) >= 2 else ""
                s_flag = attrs_raw[2].strip() if len(attrs_raw) >= 3 else ""
                obs_t = attrs_raw[3].strip() if len(attrs_raw) >= 4 else ""
                yield f"{sid},{ymd},{elem},{val_s},{m_flag},{q_flag},{s_flag},{obs_t}"

    return normalize_ghcn_station_csv_with_accounting(
        _wide_to_narrow_gen(),
        min_year=min_year,
        max_year=max_year,
        is_synthetic=is_synthetic,
    )


# ---------------------------------------------------------------------------
# NOAA ISD / Global Hourly metadata & field-specific QC parsers (MET-1R)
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
        if not (math.isfinite(lat) and math.isfinite(lon)):
            continue
        if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0):
            continue
        try:
            elev_raw = float(elev_s) if elev_s else None
            elev = (
                None
                if elev_raw is None or not math.isfinite(elev_raw) or elev_raw <= -999.0
                else elev_raw
            )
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
        if begin and end and begin > end:
            continue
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
                wmo_id_derivation_method=(
                    "DERIVED_CANDIDATE_FROM_USAF_PREFIX_UNVERIFIED" if wmo else "NONE"
                ),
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


_ISD_VERIFIED_GOOD_QC = {"0", "1", "4", "5"}
_ISD_SUSPECT_QC = {"2", "6", "A", "C", "I", "M", "P", "R", "U"}
_ISD_ERRONEOUS_QC = {"3", "7"}


def interpret_isd_quality_code(
    field_name: str, qc_code: str, *, value_is_missing: bool
) -> tuple[ObservationQualityStatus, bool, str]:
    """Field-aware NOAA Global Hourly QC interpretation (fail-closed; code '9' NOT blindly VALID)."""
    if value_is_missing:
        return (
            ObservationQualityStatus.UNASSESSED,
            False,
            f"{field_name}:MISSING_SENTINEL(qc={qc_code or 'EMPTY'})",
        )
    if qc_code in _ISD_VERIFIED_GOOD_QC:
        return (
            ObservationQualityStatus.VALID,
            True,
            f"{field_name}:PASSED_NCEI_OR_USAF_QC(qc={qc_code})",
        )
    if qc_code == "9":
        # Official ISD manual: '9' = Passed gross limits check if element is present (NOT full NCEI QC!)
        return (
            ObservationQualityStatus.UNASSESSED,
            False,
            f"{field_name}:GROSS_LIMITS_ONLY_NOT_FULL_QC(qc=9)",
        )
    if qc_code in _ISD_SUSPECT_QC:
        return (
            ObservationQualityStatus.SUSPECT,
            False,
            f"{field_name}:SUSPECT_PROVIDER_FLAG(qc={qc_code})",
        )
    if qc_code in _ISD_ERRONEOUS_QC:
        return (
            ObservationQualityStatus.REJECTED,
            False,
            f"{field_name}:ERRONEOUS_PROVIDER_FLAG(qc={qc_code})",
        )
    return (
        ObservationQualityStatus.UNASSESSED,
        False,
        f"{field_name}:UNKNOWN_QC_CODE_FAIL_CLOSED(qc={qc_code or 'EMPTY'})",
    )


def normalize_isd_global_hourly_csv_with_accounting(
    lines: Iterable[str],
    *,
    max_rows: int = 50_000,
    is_synthetic: bool = False,
) -> NormalizationAccountingResult:
    """MET-1R hardened Global Hourly parser with field-specific QC, interval start/end, & conflict accounting."""
    obs: list[NormalizedStationObservation] = []
    first_by_key: dict[
        tuple[str, str, str, float | None], NormalizedStationObservation
    ] = {}
    conflicts: list[ObservationConflictRecord] = []
    source_count = 0
    exact_dups = 0
    malformed = 0
    quarantined = 0

    reader = csv.DictReader(lines)
    for row_idx, row in enumerate(reader):
        if row_idx >= max_rows:
            break
        sid = (row.get("STATION") or "").strip()
        dt_str = (row.get("DATE") or "").strip()
        rep_type = (row.get("REPORT_TYPE") or "").strip() or None
        if not sid or len(dt_str) < 19:
            malformed += 1
            continue
        try:
            ts = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=UTC)
            ts = ts.astimezone(UTC)
        except ValueError:
            malformed += 1
            continue
        ts_iso = ts.isoformat()
        obs_d = ts.date()

        def _emit(
            field_name: str,
            var_id: str,
            val: float | None,
            unit: str,
            qc_code: str,
            interval_h: float | None = None,
            is_trace: bool = False,
            cond_code: str | None = None,
            note_override: str | None = None,
        ) -> None:
            nonlocal source_count, exact_dups, quarantined
            source_count += 1
            q_stat, elig, qc_interp = interpret_isd_quality_code(
                field_name, qc_code, value_is_missing=(val is None)
            )
            if q_stat in {
                ObservationQualityStatus.REJECTED,
                ObservationQualityStatus.SUSPECT,
            }:
                quarantined += 1
            interval_start: str | None = None
            interval_end: str | None = None
            if interval_h is not None and interval_h > 0:
                interval_end = ts_iso
                interval_start = (ts - timedelta(hours=interval_h)).isoformat()

            rec = NormalizedStationObservation(
                provider_station_id=sid,
                source_dataset_id="noaa_isd_global_hourly",
                variable_id=var_id,
                observation_date=obs_d,
                provider_climatological_day=None,
                actual_observation_timestamp_utc=ts_iso,
                observation_interval_start_utc=interval_start,
                observation_interval_end_utc=interval_end,
                time_precision="EXACT_UTC",
                timezone_evidence="VERIFIED_UTC_SYNOP_METAR",
                value=val,
                unit=unit,
                interval_hours=interval_h,
                is_trace=is_trace,
                measurement_condition=cond_code,
                quality_flag=qc_code or None,
                provider_qc_interpretation=qc_interp,
                report_type=rep_type,
                quality_status=q_stat,
                scientific_eligible=elig,
                is_synthetic=is_synthetic,
                quality_note=note_override or f"{qc_interp} (report={rep_type})",
            )

            key = (sid, ts_iso, var_id, interval_h)
            if key in first_by_key:
                prev = first_by_key[key]
                if (
                    prev.value == rec.value
                    and prev.quality_flag == rec.quality_flag
                    and prev.report_type == rec.report_type
                ):
                    exact_dups += 1
                else:
                    if prev.value != rec.value:
                        c_type = ObservationConflictType.CONFLICTING_VALUE
                    elif prev.report_type != rec.report_type:
                        c_type = ObservationConflictType.DIFFERENT_REPORT_TYPE
                    else:
                        c_type = ObservationConflictType.DIFFERENT_QUALITY_FLAG
                    conflicts.append(
                        ObservationConflictRecord(
                            conflict_type=c_type,
                            provider_station_id=sid,
                            variable_id=var_id,
                            identity_key=f"{sid}:{ts_iso}:{var_id}:{interval_h}",
                            first_value=prev.value,
                            conflicting_value=rec.value,
                            first_quality_flag=prev.quality_flag,
                            conflicting_quality_flag=rec.quality_flag,
                            resolution_status="UNRESOLVED_CONFLICT_RETAINED",
                        )
                    )
                return

            first_by_key[key] = rec
            obs.append(rec)

        def _safe_int(text_val: str) -> int | None:
            nonlocal malformed
            try:
                return int(text_val)
            except ValueError:
                malformed += 1
                return None

        # TMP
        tmp_raw = (row.get("TMP") or "").split(",")
        if len(tmp_raw) >= 2:
            t_s, t_q = tmp_raw[0].strip(), tmp_raw[1].strip()
            if t_s in {"+9999", "9999", ""}:
                _emit("TMP", "temperature_2m", None, "degC", t_q)
            else:
                iv = _safe_int(t_s)
                if iv is not None:
                    _emit("TMP", "temperature_2m", round(iv / 10.0, 2), "degC", t_q)

        # DEW
        dew_raw = (row.get("DEW") or "").split(",")
        if len(dew_raw) >= 2:
            d_s, d_q = dew_raw[0].strip(), dew_raw[1].strip()
            if d_s in {"+9999", "9999", ""}:
                _emit("DEW", "dew_point_2m", None, "degC", d_q)
            else:
                iv = _safe_int(d_s)
                if iv is not None:
                    _emit("DEW", "dew_point_2m", round(iv / 10.0, 2), "degC", d_q)

        # WND
        wnd_raw = (row.get("WND") or "").split(",")
        if len(wnd_raw) >= 5:
            wdir_s, wdir_q, wtype, wspd_s, wspd_q = [x.strip() for x in wnd_raw[:5]]
            spd_val: float | None = None
            if wspd_s not in {"9999", ""}:
                iv = _safe_int(wspd_s)
                if iv is not None:
                    spd_val = round(iv / 10.0, 2)
            _emit(
                "WND_SPEED",
                "wind_speed_10m",
                spd_val,
                "m/s",
                wspd_q,
                cond_code=wtype or None,
            )
            if wtype == "C" or spd_val == 0.0:
                _emit(
                    "WND_DIR",
                    "wind_direction_10m",
                    None,
                    "deg",
                    wdir_q,
                    cond_code="CALM",
                    note_override="Calm wind (direction undefined; kept null)",
                )
            elif wdir_s in {"999", ""}:
                _emit("WND_DIR", "wind_direction_10m", None, "deg", wdir_q)
            else:
                iv = _safe_int(wdir_s)
                if iv is not None:
                    _emit("WND_DIR", "wind_direction_10m", float(iv), "deg", wdir_q)

        # SLP
        slp_raw = (row.get("SLP") or "").split(",")
        if len(slp_raw) >= 2:
            p_s, p_q = slp_raw[0].strip(), slp_raw[1].strip()
            if p_s in {"99999", ""}:
                _emit("SLP", "mean_sea_level_pressure", None, "hPa", p_q)
            else:
                iv = _safe_int(p_s)
                if iv is not None:
                    _emit(
                        "SLP",
                        "mean_sea_level_pressure",
                        round(iv / 10.0, 2),
                        "hPa",
                        p_q,
                    )

        # VIS
        vis_raw = (row.get("VIS") or "").split(",")
        if len(vis_raw) >= 2:
            v_s, v_q = vis_raw[0].strip(), vis_raw[1].strip()
            if v_s in {"999999", ""}:
                _emit("VIS", "visibility", None, "m", v_q)
            else:
                iv = _safe_int(v_s)
                if iv is not None:
                    _emit("VIS", "visibility", float(iv), "m", v_q)

        # AA1..AA4 additional precipitation sections (explicit interval start/end)
        for aa_col in ("AA1", "AA2", "AA3", "AA4"):
            aa_val = row.get(aa_col)
            if not aa_val:
                continue
            aa_raw = aa_val.split(",")
            if len(aa_raw) >= 4:
                per_s, dep_s, cond, aa_q = [x.strip() for x in aa_raw[:4]]
                if per_s.isdigit() and per_s != "99":
                    per_h = float(int(per_s))
                    is_tr = cond == "2"
                    if dep_s in {"9999", ""}:
                        dep_val: float | None = None
                    else:
                        iv = _safe_int(dep_s)
                        dep_val = round(iv / 10.0, 2) if iv is not None else None
                    _emit(
                        aa_col,
                        "precipitation",
                        dep_val,
                        "mm",
                        aa_q,
                        interval_h=per_h,
                        is_trace=is_tr,
                        cond_code=cond or None,
                        note_override=(
                            f"ISD {aa_col} {per_h:g}h interval precip (cond={cond}; do not sum overlaps)"
                        ),
                    )

        # OC1 wind gust
        oc1_raw = (row.get("OC1") or "").split(",")
        if len(oc1_raw) >= 2:
            g_s, g_q = oc1_raw[0].strip(), oc1_raw[1].strip()
            if g_s in {"9999", ""}:
                _emit("OC1", "wind_gust_10m", None, "m/s", g_q)
            else:
                iv = _safe_int(g_s)
                if iv is not None:
                    _emit("OC1", "wind_gust_10m", round(iv / 10.0, 2), "m/s", g_q)

    return NormalizationAccountingResult(
        observations=obs,
        source_record_count=source_count,
        exact_duplicate_count=exact_dups,
        conflicts=conflicts,
        malformed_row_count=malformed,
        quarantined_count=quarantined,
    )


def normalize_isd_global_hourly_csv_stream(
    lines: Iterable[str],
    *,
    max_rows: int = 50_000,
    is_synthetic: bool = False,
) -> list[NormalizedStationObservation]:
    """Backward-compatible wrapper returning normalized ISD Global Hourly observations."""
    return normalize_isd_global_hourly_csv_with_accounting(
        lines, max_rows=max_rows, is_synthetic=is_synthetic
    ).observations


# ---------------------------------------------------------------------------
# Non-overlapping Precipitation Accumulation Aggregator (Section 9)
# ---------------------------------------------------------------------------


def aggregate_precipitation_intervals(
    observations: Iterable[NormalizedStationObservation],
    *,
    window_start_utc: datetime,
    window_end_utc: datetime,
) -> PrecipitationWindowSummary:
    """Deterministically aggregate precipitation intervals without double-counting overlaps.

    - Excludes GHCN multi-day accumulations (`is_multi_day_accumulation=True`).
    - Detects identical, fully overlapping, and partially overlapping intervals.
    - NEVER sums overlapping intervals; marks conflicts as `CONFLICTING_OVERLAP`.
    - NEVER zero-fills missing intervals; marks incomplete coverage as `PARTIAL`.
    """
    ws = window_start_utc.astimezone(UTC)
    we = window_end_utc.astimezone(UTC)
    expected_h = round((we - ws).total_seconds() / 3600.0, 6)
    if expected_h <= 0:
        raise ValueError("window_end_utc must be after window_start_utc")

    excluded_multiday = 0
    trace_count = 0
    intervals: list[tuple[datetime, datetime, float, bool]] = []

    for o in observations:
        if o.variable_id != "precipitation":
            continue
        if o.is_multi_day_accumulation:
            excluded_multiday += 1
            continue
        if not o.scientific_eligible or o.value is None:
            continue
        if not o.observation_interval_start_utc or not o.observation_interval_end_utc:
            continue
        istart = datetime.fromisoformat(o.observation_interval_start_utc).astimezone(
            UTC
        )
        iend = datetime.fromisoformat(o.observation_interval_end_utc).astimezone(UTC)
        if iend <= ws or istart >= we:
            continue
        if istart < ws or iend > we:
            # Interval crosses target window boundary -> cannot split without assumption
            continue
        if o.is_trace:
            trace_count += 1
        intervals.append((istart, iend, o.value, o.is_trace))

    if not intervals:
        return PrecipitationWindowSummary(
            window_start_utc=ws.isoformat(),
            window_end_utc=we.isoformat(),
            total_mm=None,
            coverage_hours=0.0,
            expected_hours=expected_h,
            status=PrecipitationAggregationStatus.MISSING_DATA,
            used_intervals_count=0,
            overlapping_conflicts_count=0,
            excluded_multiday_count=excluded_multiday,
            trace_only_count=trace_count,
            note="No eligible bounded precipitation intervals in window; missing hours NOT zero-filled",
        )

    # Sort by start ascending, then longer duration first
    intervals.sort(key=lambda x: (x[0], -(x[1] - x[0]).total_seconds()))
    selected: list[tuple[datetime, datetime, float, bool]] = []
    overlap_conflicts = 0

    for item in intervals:
        istart, iend, val, is_tr = item
        if not selected:
            selected.append(item)
            continue
        last_s, last_e, last_v, _ = selected[-1]
        if istart >= last_e:
            # Adjacent or gapped non-overlapping
            selected.append(item)
        elif istart == last_s and iend == last_e and abs(val - last_v) < 1e-6:
            # Exact duplicate interval -> ignore without double counting
            continue
        else:
            # Fully overlapping (e.g., 1h inside 6h) or partially overlapping or conflicting value
            overlap_conflicts += 1

    if overlap_conflicts > 0:
        return PrecipitationWindowSummary(
            window_start_utc=ws.isoformat(),
            window_end_utc=we.isoformat(),
            total_mm=None,
            coverage_hours=round(
                sum((e - s).total_seconds() / 3600.0 for s, e, _, _ in selected), 6
            ),
            expected_hours=expected_h,
            status=PrecipitationAggregationStatus.CONFLICTING_OVERLAP,
            used_intervals_count=len(selected),
            overlapping_conflicts_count=overlap_conflicts,
            excluded_multiday_count=excluded_multiday,
            trace_only_count=trace_count,
            note="Overlapping or conflicting precipitation intervals detected; sum withheld to prevent double counting",
        )

    cov_h = round(sum((e - s).total_seconds() / 3600.0 for s, e, _, _ in selected), 6)
    total_mm = round(sum(v for _, _, v, _ in selected), 4)
    all_trace = all(tr for _, _, _, tr in selected)
    if all_trace and total_mm == 0.0:
        status = PrecipitationAggregationStatus.TRACE_ONLY
    elif abs(cov_h - expected_h) < 1e-6:
        status = PrecipitationAggregationStatus.COMPLETE
    else:
        status = PrecipitationAggregationStatus.PARTIAL

    return PrecipitationWindowSummary(
        window_start_utc=ws.isoformat(),
        window_end_utc=we.isoformat(),
        total_mm=total_mm,
        coverage_hours=cov_h,
        expected_hours=expected_h,
        status=status,
        used_intervals_count=len(selected),
        overlapping_conflicts_count=0,
        excluded_multiday_count=excluded_multiday,
        trace_only_count=trace_count,
        note=(
            "Complete non-overlapping accumulation"
            if status == PrecipitationAggregationStatus.COMPLETE
            else "Partial window coverage; missing hours NOT zero-filled"
        ),
    )


# ---------------------------------------------------------------------------
# GHCN <-> ISD Reconciliation & 1991-2020 Climatology Readiness (MET-1R)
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
                evidence.append(
                    f"WMO_CANDIDATE_MATCH:{g.wmo_id}({i.wmo_id_derivation_method})"
                )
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
    total_valid_observations: int | None = None,
) -> ClimatologyReadinessSummary:
    """Compute 1991-2020 completeness explicitly distinguishing AFET360 rule from WMO-No. 1203."""
    raw_list = [d for d in valid_dates if start_year <= d.year <= end_year]
    in_window = sorted(set(raw_list))
    total_years = end_year - start_year + 1
    by_year: dict[int, int] = {}
    by_ym: dict[tuple[int, int], int] = {}
    leap_days = 0
    for d in in_window:
        by_year[d.year] = by_year.get(d.year, 0) + 1
        by_ym[(d.year, d.month)] = by_ym.get((d.year, d.month), 0) + 1
        if d.month == 2 and d.day == 29:
            leap_days += 1

    avail_years = len(by_year)
    complete_years = sum(1 for cnt in by_year.values() if cnt >= 350)
    missing_years = total_years - avail_years

    # Max consecutive missing years
    max_consec_missing = 0
    cur_consec = 0
    for y in range(start_year, end_year + 1):
        if y not in by_year:
            cur_consec += 1
            max_consec_missing = max(max_consec_missing, cur_consec)
        else:
            cur_consec = 0

    # Average monthly completeness across all 360 months
    monthly_fracs = [
        min(1.0, by_ym.get((y, m), 0) / 30.0)
        for y in range(start_year, end_year + 1)
        for m in range(1, 13)
    ]
    monthly_avg = round(sum(monthly_fracs) / len(monthly_fracs), 6)

    total_expected_days = (date(end_year, 12, 31) - date(start_year, 1, 1)).days + 1
    daily_comp = round(len(in_window) / total_expected_days, 6)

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

    return ClimatologyReadinessSummary(
        provider_station_id=station_id,
        variable_id=variable_id,
        valid_observations=total_valid_observations
        if total_valid_observations is not None
        else len(raw_list),
        eligible_observations=len(in_window),
        unique_observing_days=len(in_window),
        available_years=avail_years,
        complete_years=complete_years,
        missing_years=missing_years,
        max_consecutive_missing_years=max_consec_missing,
        monthly_completeness_avg=monthly_avg,
        daily_completeness_fraction=daily_comp,
        longest_gap_days=longest_gap,
        leap_day_count=leap_days,
        af360_conservative_rule_met=(complete_years >= 24),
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
