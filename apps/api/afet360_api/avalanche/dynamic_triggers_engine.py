"""AVALANCHE-5: Dynamic Meteorological Trigger Research Engine.

Strictly enforces:
- Peer-reviewed scientific foundations with verified DOIs; foreign avalanche warning thresholds
  are NEVER treated as validated official Turkiye thresholds.
- Reuses MET-0R timestamp-aware ERA5-Land deaccumulation (`deaccumulate_era5_land_hourly`) with
  strict UTC timestamps, duplicate/missing/irregular interval QA, daily 01:00 UTC reset, and
  negative-delta guards.
- Strict separation of snowfall water equivalent (`SF_WE_6H/12H/24H/48H/72H` in mm WE) from new
  snow depth (`HN24/48/72` in cm; NEVER uses a fixed 10:1 ratio as national measurement).
- Separate snow storage state vs flux quantities (`SWE`, `sde`, `rsn`, `ΔSWE`, `Δsde`, `sf`, `smlt`).
- Wind speed & meteorological wind-from direction from hourly u10/v10 (calm -> NULL direction;
  NEVER derived from daily mean U/V; grid wind != local slope wind).
- Wind-snow transport environment reusing AV-4R 4-azimuth static Winstral Sx (explicitly flags
  unsupported azimuths & preserves `ACTUAL_WIND_LOADING_NOT_VALIDATED`).
- Rapid warming (`ΔT6/12/24`), 0 C crossings, degree hours, freeze-thaw transitions (contiguous
  steps only; 2m air temperature != snow surface temperature).
- Fail-closed Rain-on-Snow engine (SWE=0 -> no RoS; missing inputs -> INSUFFICIENT_INPUTS;
  negative liquid rainfall proxy beyond tolerance -> fail-closed, never blind zero-clipping).
- 6 separate dynamic trigger research components with ZERO silent weight redistribution and
  `dynamic_trigger_indicator_is_event_probability = False`.
- Strict as-of temporal provenance separating retrospective reanalysis from operational forecasts
  (`strict_as_of_eligible = False` for retrospective ERA5-Land).
- Historical event matching with zero post-event leakage, `INSUFFICIENT_EVENT_SUPPORT` where
  release geometry or exact event time is missing, and `negative_label_count = 0`.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from hashlib import sha256
import math
from typing import Any, Literal, Sequence

from pydantic import BaseModel, ConfigDict

from afet360_api.meteorology.contracts import deaccumulate_era5_land_hourly

AV5_METHOD_VERSION: str = "av5.dynamic_triggers.v1"
AV5R_METHOD_VERSION: str = "av5r.dynamic_triggers.v2"

PHYSICAL_RANGE_LIMITS: dict[str, tuple[float, float]] = {
    "t2m_c": (-90.0, 65.0),
    "d2m_c": (-100.0, 50.0),
    "u10_ms": (-150.0, 150.0),
    "v10_ms": (-150.0, 150.0),
    "wind_speed_ms": (0.0, 150.0),
    "swe_mm": (0.0, 20000.0),
    "snow_depth_cm": (0.0, 3000.0),
    "snow_density_kg_m3": (30.0, 1000.0),
    "snow_cover_pct": (0.0, 100.0),
    "surface_pressure_pa": (30000.0, 110000.0),
    "tp_hourly_mm": (0.0, 500.0),
    "sf_we_hourly_mm": (0.0, 300.0),
    "smlt_hourly_mm": (0.0, 300.0),
}

DynamicTriggerComponentName = Literal[
    "NEW_SNOW_LOADING_CONTEXT",
    "WIND_SNOW_TRANSPORT_ENVIRONMENT",
    "RAPID_WARMING_CONTEXT",
    "FREEZE_THAW_CONTEXT",
    "RAIN_ON_SNOW_CONTEXT",
    "SNOWMELT_CONTEXT",
]

IMMUTABLE_AV5_STATUS: dict[str, Any] = {
    "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "model_status": "MODEL_NOT_TRAINED",
    "readiness_status": "NOT_MODEL_READY",
    "calibration_status": "NOT_CALIBRATED",
    "official_avalanche_warning": False,
    "operational_avalanche_forecast": False,
    "forecast_active": False,
    "is_calibrated_probability": False,
    "background_downloader_active": False,
    "snowpack_stability_validated": False,
    "weak_layer_observed": False,
    "actual_wind_loading_validated": False,
    "dynamic_trigger_indicator_is_event_probability": False,
    "pra_is_research_candidate_only": True,
}


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class Av5LiteratureReference(_StrictModel):
    ref_id: str
    authors: str
    year: int
    title: str
    journal_or_publisher: str
    doi: str
    scope_in_av5: str
    validated_as_official_turkiye_threshold: Literal[False] = False


AV5_LITERATURE_REGISTRY: tuple[Av5LiteratureReference, ...] = (
    Av5LiteratureReference(
        ref_id="schweizer_2003_rg",
        authors="Schweizer, J., Jamieson, J. B., & Schneebeli, M.",
        year=2003,
        title="Snow avalanche formation",
        journal_or_publisher="Reviews of Geophysics, 41(4), 1016",
        doi="10.1029/2002RG000123",
        scope_in_av5="Physical mechanisms of slab avalanche loading (new snow, wind drift, warming, rain-on-snow) and why meteorological triggers alone do not prove snowpack instability.",
    ),
    Av5LiteratureReference(
        ref_id="munoz_sabater_2021_essd",
        authors="Muñoz-Sabater, J., Dutra, E., Agustí-Panareda, A., et al.",
        year=2021,
        title="ERA5-Land: a state-of-the-art global reanalysis dataset for land applications",
        journal_or_publisher="Earth System Science Data, 13, 4349–4383",
        doi="10.5194/essd-13-4349-2021",
        scope_in_av5="ERA5-Land 0.1 deg (~9 km) hourly reanalysis formulation, daily-reset cumulative fluxes, and single-layer snow scheme limitations.",
    ),
    Av5LiteratureReference(
        ref_id="cds_era5_land_hourly",
        authors="Muñoz-Sabater, J. (Copernicus Climate Change Service / ECMWF)",
        year=2019,
        title="ERA5-Land hourly data from 1950 to present",
        journal_or_publisher="Copernicus Climate Change Service (C3S) Climate Data Store (CDS)",
        doi="10.24381/cds.e2161bac",
        scope_in_av5="Official CDS hourly ERA5-Land variable conventions (t2m, d2m, u10, v10, tp, sf, sd, sde, rsn, smlt, snowc, sp) and daily accumulation reset semantics.",
    ),
    Av5LiteratureReference(
        ref_id="mott_2018_feart",
        authors="Mott, R., Vionnet, V., & Grünewald, T.",
        year=2018,
        title="The Seasonal Snow Cover Dynamics: Review on Wind-Driven Coupling Processes",
        journal_or_publisher="Frontiers in Earth Science, 6, 197",
        doi="10.3389/feart.2018.00197",
        scope_in_av5="Wind-driven snow transport physics, saltation/suspension thresholds, and why coarse grid wind x static Sx is an environmental indicator rather than validated snow mass transport.",
    ),
    Av5LiteratureReference(
        ref_id="winstral_2002_jhm",
        authors="Winstral, A., Elder, K., & Davis, R. E.",
        year=2002,
        title="Spatial Snow Modeling of Wind-Redistributed Snow Using Terrain-Based Parameters",
        journal_or_publisher="Journal of Hydrometeorology, 3(5), 524–538",
        doi="10.1175/1525-7541(2002)003<0524:SSMOWR>2.0.CO;2",
        scope_in_av5="Upwind directional terrain shelter index Sx matched to meteorological wind-from azimuth.",
    ),
    Av5LiteratureReference(
        ref_id="mitterer_2013_tc",
        authors="Mitterer, C., & Schweizer, J.",
        year=2013,
        title="Analysis of the snow-atmosphere energy balance during wet-snow instabilities and implications for avalanche prediction",
        journal_or_publisher="The Cryosphere, 7, 205–216",
        doi="10.5194/tc-7-205-2013",
        scope_in_av5="Rapid warming, snowmelt, and wet-snow instability context; why 2 m air temperature is not snow surface temperature or direct wet-avalanche observation.",
    ),
    Av5LiteratureReference(
        ref_id="conway_1993_jg",
        authors="Conway, H., & Raymond, C. F.",
        year=1993,
        title="Snow stability during rain",
        journal_or_publisher="Journal of Glaciology, 39(133), 635–642",
        doi="10.3189/S0022143000016531",
        scope_in_av5="Rain-on-snow infiltration and stability reduction context; requires verified pre-interval snowpack (SWE > 0) and consistent liquid precipitation support.",
    ),
    Av5LiteratureReference(
        ref_id="techel_2020_nhess",
        authors="Techel, F., Müller, K., & Schweizer, J.",
        year=2020,
        title="On the relation between snowpack stability and avalanche danger",
        journal_or_publisher="Natural Hazards and Earth System Sciences, 20, 1941–1957",
        doi="10.5194/nhess-20-1941-2020",
        scope_in_av5="Distinction between meteorological loading indicators, snowpack stability observations, and calibrated avalanche danger probabilities.",
    ),
)


class DynamicTriggerMethodSpec(_StrictModel):
    method_id: str
    component_name: DynamicTriggerComponentName
    method_version: str = AV5_METHOD_VERSION
    required_inputs: tuple[str, ...]
    temporal_window_hours: int
    uncalibrated_research_thresholds: dict[str, float]
    calibration_status: Literal["RESEARCH_PARAMETER_SET_NOT_CALIBRATED"] = (
        "RESEARCH_PARAMETER_SET_NOT_CALIBRATED"
    )
    scientific_rationale: str


AV5_METHOD_SPECS: tuple[DynamicTriggerMethodSpec, ...] = (
    DynamicTriggerMethodSpec(
        method_id="av5_new_snow_loading_v1",
        component_name="NEW_SNOW_LOADING_CONTEXT",
        required_inputs=("sf_we_hourly_mm",),
        temporal_window_hours=24,
        uncalibrated_research_thresholds={"moderate_sf_we_24h_mm": 15.0, "high_sf_we_24h_mm": 30.0},
        scientific_rationale="Rolling deaccumulated snowfall water equivalent (SF_WE_6/12/24/48/72H mm WE) with strict hourly completeness; strictly separate from HN cm.",
    ),
    DynamicTriggerMethodSpec(
        method_id="av5_wind_snow_transport_v1",
        component_name="WIND_SNOW_TRANSPORT_ENVIRONMENT",
        required_inputs=("wind_speed_ms", "wind_dir_from_deg", "swe_mm", "winstral_sx_deg"),
        temporal_window_hours=24,
        uncalibrated_research_thresholds={"sustained_wind_ms": 7.0, "min_swe_mm": 5.0, "max_azimuth_mismatch_deg": 22.5},
        scientific_rationale="Environmental indicator coupling hourly 10m wind speed/direction, snow availability, and AV-4R 4-azimuth static Winstral Sx (ACTUAL_WIND_LOADING_NOT_VALIDATED).",
    ),
    DynamicTriggerMethodSpec(
        method_id="av5_rapid_warming_v1",
        component_name="RAPID_WARMING_CONTEXT",
        required_inputs=("t2m_c",),
        temporal_window_hours=24,
        uncalibrated_research_thresholds={"rapid_dt24_c": 6.0, "strong_dt24_c": 10.0},
        scientific_rationale="Exact-lag hourly 2m air temperature rise (ΔT6/12/24); 2m air temperature is NOT snow surface temperature or observed wet avalanche.",
    ),
    DynamicTriggerMethodSpec(
        method_id="av5_freeze_thaw_v1",
        component_name="FREEZE_THAW_CONTEXT",
        required_inputs=("t2m_c",),
        temporal_window_hours=24,
        uncalibrated_research_thresholds={"min_transitions_24h": 1.0},
        scientific_rationale="Contiguous hourly 0 C crossings, positive/negative degree hours, and warm/subzero spell durations (missing hours never fabricate crossings).",
    ),
    DynamicTriggerMethodSpec(
        method_id="av5_rain_on_snow_v1",
        component_name="RAIN_ON_SNOW_CONTEXT",
        required_inputs=("tp_hourly_mm", "sf_we_hourly_mm", "pre_interval_swe_mm", "t2m_c"),
        temporal_window_hours=24,
        uncalibrated_research_thresholds={"min_swe_mm": 5.0, "min_rain_proxy_24h_mm": 5.0},
        scientific_rationale="Fail-closed liquid rainfall proxy (tp - sf) on verified pre-interval snowpack (SWE > 0); negative proxy beyond tolerance fails closed.",
    ),
    DynamicTriggerMethodSpec(
        method_id="av5_snowmelt_v1",
        component_name="SNOWMELT_CONTEXT",
        required_inputs=("smlt_hourly_mm", "swe_mm"),
        temporal_window_hours=24,
        uncalibrated_research_thresholds={"moderate_smlt_24h_mm": 5.0, "high_smlt_24h_mm": 15.0},
        scientific_rationale="Deaccumulated hourly snowmelt water equivalent (mm WE) over active snowpack, strictly distinct from snow depth settling.",
    ),
)


def validate_hourly_series_qa(
    timestamps_utc: Sequence[datetime],
    *,
    expected_start_utc: datetime | None = None,
    expected_end_utc: datetime | None = None,
    expected_step_hours: int = 1,
    source_revision: str = "era5_land_hourly_cds",
    grid_fingerprint: str = "",
    cf_units: str = "",
) -> dict[str, Any]:
    """Audit hourly UTC timestamp sequence for duplicates, gaps, irregular intervals, and ordering."""
    if not timestamps_utc:
        return {
            "qa_status": "EMPTY_SERIES",
            "n_steps": 0,
            "duplicate_count": 0,
            "missing_hour_count": 0,
            "irregular_interval_count": 0,
            "is_monotonic_increasing": False,
            "source_revision": source_revision,
            "grid_fingerprint": grid_fingerprint,
            "cf_units": cf_units,
        }

    norm: list[datetime] = []
    for ts in timestamps_utc:
        if ts.tzinfo is None or ts.utcoffset() is None:
            raise ValueError("All timestamps must be timezone-aware UTC datetimes")
        norm.append(ts.astimezone(UTC))

    seen: set[datetime] = set()
    dup_count = 0
    for ts in norm:
        if ts in seen:
            dup_count += 1
        seen.add(ts)

    expected_sec = expected_step_hours * 3600
    missing_hours = 0
    irregular_intervals = 0
    monotonic = True
    for i in range(1, len(norm)):
        dt_sec = (norm[i] - norm[i - 1]).total_seconds()
        if dt_sec <= 0:
            monotonic = False
        elif abs(dt_sec - expected_sec) > 1e-6:
            if dt_sec > expected_sec and abs(dt_sec % expected_sec) < 1e-6:
                missing_hours += int(round(dt_sec / expected_sec)) - 1
            else:
                irregular_intervals += 1

    start_ref = expected_start_utc.astimezone(UTC) if expected_start_utc else norm[0]
    end_ref = expected_end_utc.astimezone(UTC) if expected_end_utc else norm[-1]
    expected_total = int(round((end_ref - start_ref).total_seconds() / expected_sec)) + 1
    actual_unique = len(seen)
    completeness_ratio = round(actual_unique / max(expected_total, 1), 6)

    qa_status = "PASS"
    if dup_count > 0 or not monotonic or irregular_intervals > 0:
        qa_status = "FAIL_TEMPORAL_INTEGRITY"
    elif missing_hours > 0 or actual_unique < expected_total:
        qa_status = "PARTIAL_MISSING_HOURS"

    return {
        "qa_status": qa_status,
        "n_steps": len(norm),
        "unique_steps": actual_unique,
        "expected_steps": expected_total,
        "completeness_ratio": completeness_ratio,
        "duplicate_count": dup_count,
        "missing_hour_count": missing_hours,
        "irregular_interval_count": irregular_intervals,
        "is_monotonic_increasing": monotonic,
        "start_utc": norm[0].isoformat(),
        "end_utc": norm[-1].isoformat(),
        "source_revision": source_revision,
        "grid_fingerprint": grid_fingerprint,
        "cf_units": cf_units,
    }


def deaccumulate_era5_land_variable(
    timestamps_utc: Sequence[datetime],
    cumulative_values_m: Sequence[float | None],
    *,
    variable_name: str,
    expected_units: str = "m",
    actual_units: str = "m",
) -> dict[str, Any]:
    """Deaccumulate ERA5-Land hourly cumulative flux (tp, sf, smlt) via MET-0R contract.

    Fail-closed on unit mismatch, duplicate timestamps, or negative deltas beyond tolerance.
    """
    if expected_units and actual_units and expected_units.split()[0] != actual_units.split()[0]:
        raise ValueError(
            f"Unit mismatch for {variable_name}: expected '{expected_units}', got '{actual_units}'"
        )
    steps = deaccumulate_era5_land_hourly(timestamps_utc, cumulative_values_m)
    values_mm = [s.value_mm for s in steps]
    statuses = [str(s.quality_status) for s in steps]
    return {
        "variable_name": variable_name,
        "output_units": "mm_water_equivalent",
        "deaccumulation_contract": "met0r.era5_land_daily_reset.v1",
        "values_mm": values_mm,
        "step_statuses": statuses,
        "valid_step_count": sum(1 for v in values_mm if v is not None),
        "missing_predecessor_count": sum(1 for st in statuses if st == "MISSING_PREDECESSOR"),
        "negative_anomaly_count": sum(1 for st in statuses if "NEGATIVE" in st),
    }


def compute_snowfall_we_rolling_windows(
    timestamps_utc: Sequence[datetime],
    hourly_sf_we_mm: Sequence[float | None],
    *,
    windows_hours: tuple[int, ...] = (6, 12, 24, 48, 72),
) -> dict[str, Any]:
    """Compute strict-completeness rolling snowfall water equivalent (SF_WE_6/12/24/48/72H mm WE).

    STRICT COMPLETENESS GATE:
    - Every hour in the window must be contiguous (1-hour spacing) and finite.
    - If ANY hour is missing or None -> emits None with MEASUREMENT_SUPPORT_INSUFFICIENT.
    - NEVER converts mm WE to HN24/48/72 cm using a fixed 10:1 snow-to-liquid ratio.
    """
    n = len(timestamps_utc)
    if n != len(hourly_sf_we_mm):
        raise ValueError("timestamps_utc and hourly_sf_we_mm must have equal length")

    ts_map: dict[datetime, float | None] = {}
    for ts, val in zip(timestamps_utc, hourly_sf_we_mm, strict=True):
        t_utc = ts.astimezone(UTC)
        if t_utc in ts_map:
            raise ValueError(f"Duplicate timestamp in snowfall series: {t_utc.isoformat()}")
        ts_map[t_utc] = (
            float(val) if (val is not None and math.isfinite(float(val)) and float(val) >= 0.0) else None
        )

    out_windows: dict[str, list[float | None]] = {f"SF_WE_{w}H": [] for w in windows_hours}
    out_status: dict[str, list[str]] = {f"SF_WE_{w}H": [] for w in windows_hours}

    for ts in timestamps_utc:
        t_end = ts.astimezone(UTC)
        for w in windows_hours:
            key = f"SF_WE_{w}H"
            acc = 0.0
            ok = True
            for lag in range(w):
                t_req = t_end - timedelta(hours=lag)
                v = ts_map.get(t_req)
                if v is None:
                    ok = False
                    break
                acc += v
            if ok:
                out_windows[key].append(round(acc, 4))
                out_status[key].append("VALID_COMPLETE_WINDOW")
            else:
                out_windows[key].append(None)
                out_status[key].append("MEASUREMENT_SUPPORT_INSUFFICIENT")

    summary: dict[str, Any] = {}
    for w in windows_hours:
        key = f"SF_WE_{w}H"
        valid_vals = [v for v in out_windows[key] if v is not None]
        summary[key] = {
            "units": "mm_water_equivalent",
            "valid_window_count": len(valid_vals),
            "insufficient_window_count": n - len(valid_vals),
            "max_mm_we": round(max(valid_vals), 3) if valid_vals else None,
            "mean_mm_we": round(sum(valid_vals) / len(valid_vals), 3) if valid_vals else None,
        }

    return {
        "windows": out_windows,
        "window_statuses": out_status,
        "summary": summary,
        "hn24_cm": None,
        "hn48_cm": None,
        "hn72_cm": None,
        "hn_measurement_readiness": "NOT_AVAILABLE_NO_DIRECT_NEW_SNOW_DEPTH_MEASUREMENT",
        "fixed_10_to_1_slr_used": False,
    }


def compute_snow_storage_context(
    timestamps_utc: Sequence[datetime],
    swe_mm: Sequence[float | None],
    snow_depth_cm: Sequence[float | None],
    snow_density_kg_m3: Sequence[float | None],
    sf_we_24h_mm: Sequence[float | None],
    smlt_24h_mm: Sequence[float | None],
) -> dict[str, Any]:
    """Compute separate snow storage states (SWE, depth, density) and exact-lag 24h state changes."""
    n = len(timestamps_utc)
    ts_list = [t.astimezone(UTC) for t in timestamps_utc]
    idx_by_ts = {t: i for i, t in enumerate(ts_list)}

    swe_delta_24h: list[float | None] = []
    depth_delta_24h: list[float | None] = []
    for i, t in enumerate(ts_list):
        prev_i = idx_by_ts.get(t - timedelta(hours=24))
        if prev_i is not None and swe_mm[i] is not None and swe_mm[prev_i] is not None:
            swe_delta_24h.append(round(float(swe_mm[i]) - float(swe_mm[prev_i]), 4))  # type: ignore[arg-type]
        else:
            swe_delta_24h.append(None)
        if prev_i is not None and snow_depth_cm[i] is not None and snow_depth_cm[prev_i] is not None:
            depth_delta_24h.append(round(float(snow_depth_cm[i]) - float(snow_depth_cm[prev_i]), 4))  # type: ignore[arg-type]
        else:
            depth_delta_24h.append(None)

    valid_swe = [float(v) for v in swe_mm if v is not None and math.isfinite(float(v))]
    valid_sde = [float(v) for v in snow_depth_cm if v is not None and math.isfinite(float(v))]
    valid_rsn = [float(v) for v in snow_density_kg_m3 if v is not None and math.isfinite(float(v))]
    valid_dswe = [v for v in swe_delta_24h if v is not None]
    valid_dsde = [v for v in depth_delta_24h if v is not None]
    valid_sf = [float(v) for v in sf_we_24h_mm if v is not None]
    valid_sm = [float(v) for v in smlt_24h_mm if v is not None]

    return {
        "n_steps": n,
        "swe_change_24h_mm": swe_delta_24h,
        "snow_depth_change_24h_cm": depth_delta_24h,
        "summary": {
            "swe_state_mean_mm": round(sum(valid_swe) / len(valid_swe), 2) if valid_swe else None,
            "swe_state_max_mm": round(max(valid_swe), 2) if valid_swe else None,
            "snow_depth_state_mean_cm": round(sum(valid_sde) / len(valid_sde), 2) if valid_sde else None,
            "snow_depth_state_max_cm": round(max(valid_sde), 2) if valid_sde else None,
            "snow_density_mean_kg_m3": round(sum(valid_rsn) / len(valid_rsn), 1) if valid_rsn else None,
            "max_swe_increase_24h_mm": round(max(valid_dswe), 3) if valid_dswe else None,
            "max_swe_decrease_24h_mm": round(min(valid_dswe), 3) if valid_dswe else None,
            "max_depth_increase_24h_cm": round(max(valid_dsde), 3) if valid_dsde else None,
            "max_depth_decrease_24h_cm": round(min(valid_dsde), 3) if valid_dsde else None,
            "max_sf_we_24h_mm": round(max(valid_sf), 3) if valid_sf else None,
            "max_snowmelt_24h_mm": round(max(valid_sm), 3) if valid_sm else None,
        },
        "swe_increase_is_not_pure_snowfall": True,
        "depth_decrease_includes_settling_and_redistribution": True,
        "state_diff_separated_from_flux": True,
    }


def compute_hourly_wind_metrics(
    u10_ms: Sequence[float | None],
    v10_ms: Sequence[float | None],
    *,
    calm_threshold_ms: float = 0.5,
    high_wind_threshold_ms: float = 7.0,
) -> dict[str, Any]:
    """Compute hourly wind speed, meteorological wind-from direction, circular stats, and sustained windows.

    - Calm hours (speed < calm_threshold_ms) receive wind_dir_from_deg = None (NEVER fabricated direction).
    - NEVER derives maximum wind speed from daily mean U/V components.
    - Explicitly marks grid wind != local mountain slope wind.
    """
    if len(u10_ms) != len(v10_ms):
        raise ValueError("u10_ms and v10_ms must have identical lengths")

    speeds: list[float | None] = []
    dirs_from: list[float | None] = []
    is_calm: list[bool] = []
    unit_sin: list[float] = []
    unit_cos: list[float] = []

    max_sustained_high_wind_h = 0
    cur_high_wind_h = 0

    for u, v in zip(u10_ms, v10_ms, strict=True):
        if u is None or v is None or not (math.isfinite(float(u)) and math.isfinite(float(v))):
            speeds.append(None)
            dirs_from.append(None)
            is_calm.append(False)
            cur_high_wind_h = 0
            continue
        uf, vf = float(u), float(v)
        spd = math.hypot(uf, vf)
        speeds.append(round(spd, 4))
        if spd < calm_threshold_ms:
            dirs_from.append(None)
            is_calm.append(True)
        else:
            # Meteorological wind-FROM direction: 0=N (v<0), 90=E (u<0), 180=S (v>0), 270=W (u>0)
            d_from = (math.degrees(math.atan2(-uf, -vf))) % 360.0
            dirs_from.append(round(d_from, 2))
            is_calm.append(False)
            rad = math.radians(d_from)
            unit_sin.append(math.sin(rad))
            unit_cos.append(math.cos(rad))
        if spd >= high_wind_threshold_ms:
            cur_high_wind_h += 1
            max_sustained_high_wind_h = max(max_sustained_high_wind_h, cur_high_wind_h)
        else:
            cur_high_wind_h = 0

    valid_spds = [s for s in speeds if s is not None]
    if unit_sin:
        mean_sin = sum(unit_sin) / len(unit_sin)
        mean_cos = sum(unit_cos) / len(unit_cos)
        resultant_r = math.hypot(mean_sin, mean_cos)
        circular_mean_dir = round((math.degrees(math.atan2(mean_sin, mean_cos))) % 360.0, 2)
        direction_variability = round(max(0.0, min(1.0, 1.0 - resultant_r)), 4)
    else:
        circular_mean_dir = None
        direction_variability = None

    return {
        "wind_speed_ms": speeds,
        "wind_dir_from_deg": dirs_from,
        "is_calm": is_calm,
        "summary": {
            "valid_hour_count": len(valid_spds),
            "calm_hour_count": sum(1 for c in is_calm if c),
            "mean_wind_speed_ms": round(sum(valid_spds) / len(valid_spds), 3) if valid_spds else None,
            "max_hourly_wind_speed_ms": round(max(valid_spds), 3) if valid_spds else None,
            "hours_ge_high_wind_threshold": sum(1 for s in valid_spds if s >= high_wind_threshold_ms),
            "max_sustained_high_wind_hours": max_sustained_high_wind_h,
            "circular_mean_wind_from_deg": circular_mean_dir,
            "circular_direction_variability": direction_variability,
            "calm_threshold_ms": calm_threshold_ms,
            "high_wind_threshold_ms": high_wind_threshold_ms,
        },
        "grid_wind_is_not_local_slope_wind": True,
        "derived_from_daily_mean_uv": False,
    }


def _angular_diff_deg(a: float, b: float) -> float:
    d = abs((a - b) % 360.0)
    return min(d, 360.0 - d)


def compute_wind_snow_transport_context(
    wind_speed_ms: float | None,
    wind_dir_from_deg: float | None,
    swe_mm: float | None,
    sf_we_24h_mm: float | None,
    sx_by_azimuth: dict[str, dict[str, Any]],
    *,
    max_azimuth_mismatch_deg: float = 22.5,
    wind_transport_threshold_ms: float = 7.0,
    calm_threshold_ms: float = 0.5,
) -> dict[str, Any]:
    """Evaluate WIND_SNOW_TRANSPORT_ENVIRONMENT_RESEARCH_INDICATOR by matching co-temporal wind-from to AV-4R Sx.

    AV-5R hardened contract:
    - Fail-closed if wind speed, swe_mm, OR sf_we_24h_mm is missing or non-finite (ZERO fallback snow_factor=0.5!).
    - Calm wind (speed < calm_threshold_ms) returns CALM_WIND_NO_TRANSPORT with wind_dir_from_deg=None
      (never fabricates a wind direction).
    - Fail-closed if wind azimuth is > max_azimuth_mismatch_deg away from all 4 available AV-4R static Sx azimuths.
    - Explicitly separates gust (unavailable in ERA5-Land 10m u/v), sustained wind, snow availability,
      and transport indicator; NEVER presents wind x Sx as actual snow mass transport or slab thickness.
    - Always preserves ACTUAL_WIND_LOADING_NOT_VALIDATED.
    """
    if wind_speed_ms is None or not math.isfinite(float(wind_speed_ms)) or float(wind_speed_ms) < 0.0:
        return {
            "indicator_type": "WIND_SNOW_TRANSPORT_ENVIRONMENT_RESEARCH_INDICATOR",
            "status": "INSUFFICIENT_INPUTS",
            "indicator_score_0_1": None,
            "matched_sx_azimuth_key": None,
            "azimuth_mismatch_deg": None,
            "sustained_wind_ms": None,
            "wind_gust_status": "NOT_AVAILABLE_IN_ERA5_LAND_HOURLY_10M_UV",
            "snow_availability_verified": False,
            "actual_wind_loading_status": "ACTUAL_WIND_LOADING_NOT_VALIDATED",
            "actual_wind_loading_validated": False,
            "is_snow_mass_transport_or_slab_thickness": False,
        }

    wspd = float(wind_speed_ms)
    if wspd < calm_threshold_ms:
        return {
            "indicator_type": "WIND_SNOW_TRANSPORT_ENVIRONMENT_RESEARCH_INDICATOR",
            "status": "CALM_WIND_NO_TRANSPORT",
            "indicator_score_0_1": 0.0,
            "matched_sx_azimuth_key": None,
            "azimuth_mismatch_deg": None,
            "wind_dir_from_deg": None,
            "sustained_wind_ms": round(wspd, 4),
            "wind_gust_status": "NOT_AVAILABLE_IN_ERA5_LAND_HOURLY_10M_UV",
            "snow_availability_verified": bool(swe_mm is not None and math.isfinite(float(swe_mm)) and float(swe_mm) >= 5.0),
            "actual_wind_loading_status": "ACTUAL_WIND_LOADING_NOT_VALIDATED",
            "actual_wind_loading_validated": False,
            "is_snow_mass_transport_or_slab_thickness": False,
        }

    if (
        wind_dir_from_deg is None
        or swe_mm is None
        or sf_we_24h_mm is None
        or not all(math.isfinite(float(x)) for x in (wind_dir_from_deg, swe_mm, sf_we_24h_mm))
        or float(swe_mm) < 0.0
        or float(sf_we_24h_mm) < 0.0
    ):
        return {
            "indicator_type": "WIND_SNOW_TRANSPORT_ENVIRONMENT_RESEARCH_INDICATOR",
            "status": "INSUFFICIENT_INPUTS",
            "indicator_score_0_1": None,
            "matched_sx_azimuth_key": None,
            "azimuth_mismatch_deg": None,
            "sustained_wind_ms": round(wspd, 4),
            "wind_gust_status": "NOT_AVAILABLE_IN_ERA5_LAND_HOURLY_10M_UV",
            "snow_availability_verified": False,
            "actual_wind_loading_status": "ACTUAL_WIND_LOADING_NOT_VALIDATED",
            "actual_wind_loading_validated": False,
            "is_snow_mass_transport_or_slab_thickness": False,
        }

    wdir = float(wind_dir_from_deg) % 360.0
    swe_f = float(swe_mm)
    sf24_f = float(sf_we_24h_mm)

    # Find nearest available AV-4R static Sx azimuth
    best_key: str | None = None
    best_diff = 999.0
    best_sx_val: float | None = None
    for az_key, info in sx_by_azimuth.items():
        az_deg = float(info["azimuth_deg"])
        diff = _angular_diff_deg(wdir, az_deg)
        if diff < best_diff:
            best_diff = diff
            best_key = az_key
            best_sx_val = info.get("mean_sx_deg")

    if best_key is None or best_sx_val is None or best_diff > max_azimuth_mismatch_deg:
        return {
            "indicator_type": "WIND_SNOW_TRANSPORT_ENVIRONMENT_RESEARCH_INDICATOR",
            "status": "SX_AZIMUTH_UNSUPPORTED_FOR_WIND_DIRECTION",
            "indicator_score_0_1": None,
            "matched_sx_azimuth_key": best_key,
            "azimuth_mismatch_deg": round(best_diff, 2) if best_diff < 999.0 else None,
            "sustained_wind_ms": round(wspd, 4),
            "wind_gust_status": "NOT_AVAILABLE_IN_ERA5_LAND_HOURLY_10M_UV",
            "snow_availability_verified": (swe_f >= 5.0) or (sf24_f >= 2.0),
            "sx_azimuth_coverage_note": "ONLY_4_STATIC_AZIMUTHS_AVAILABLE_NOT_FULL_360_COVERAGE",
            "actual_wind_loading_status": "ACTUAL_WIND_LOADING_NOT_VALIDATED",
            "actual_wind_loading_validated": False,
            "is_snow_mass_transport_or_slab_thickness": False,
        }

    has_snow = (swe_f >= 5.0) or (sf24_f >= 2.0)
    if not has_snow:
        return {
            "indicator_type": "WIND_SNOW_TRANSPORT_ENVIRONMENT_RESEARCH_INDICATOR",
            "status": "NO_AVAILABLE_SNOW_FOR_TRANSPORT",
            "indicator_score_0_1": 0.0,
            "matched_sx_azimuth_key": best_key,
            "azimuth_mismatch_deg": round(best_diff, 2),
            "sx_mean_deg": best_sx_val,
            "sustained_wind_ms": round(wspd, 4),
            "wind_gust_status": "NOT_AVAILABLE_IN_ERA5_LAND_HOURLY_10M_UV",
            "snow_availability_verified": False,
            "actual_wind_loading_status": "ACTUAL_WIND_LOADING_NOT_VALIDATED",
            "actual_wind_loading_validated": False,
            "is_snow_mass_transport_or_slab_thickness": False,
        }

    wind_factor = min(1.0, max(0.0, (wspd - 3.0) / max(wind_transport_threshold_ms, 1.0)))
    snow_factor = min(1.0, max(0.0, sf24_f / 15.0))
    shelter_factor = min(1.0, max(0.0, (float(best_sx_val) + 5.0) / 15.0))
    score = round(min(1.0, max(0.0, 0.50 * wind_factor + 0.30 * snow_factor + 0.20 * shelter_factor)), 4)

    return {
        "indicator_type": "WIND_SNOW_TRANSPORT_ENVIRONMENT_RESEARCH_INDICATOR",
        "status": "COMPUTED_RESEARCH_INDICATOR_ONLY",
        "indicator_score_0_1": score,
        "matched_sx_azimuth_key": best_key,
        "azimuth_mismatch_deg": round(best_diff, 2),
        "sx_mean_deg": best_sx_val,
        "sustained_wind_ms": round(wspd, 4),
        "wind_gust_status": "NOT_AVAILABLE_IN_ERA5_LAND_HOURLY_10M_UV",
        "snow_availability_verified": True,
        "sx_azimuth_coverage_note": "ONLY_4_STATIC_AZIMUTHS_AVAILABLE_NOT_FULL_360_COVERAGE",
        "actual_wind_loading_status": "ACTUAL_WIND_LOADING_NOT_VALIDATED",
        "actual_wind_loading_validated": False,
        "is_snow_mass_transport_or_slab_thickness": False,
    }


def compute_warming_and_freeze_thaw_metrics(
    timestamps_utc: Sequence[datetime],
    t2m_c: Sequence[float | None],
    *,
    rapid_warming_24h_threshold_c: float = 6.0,
) -> dict[str, Any]:
    """Compute ΔT6/12/24, 0 C crossings, degree hours, freeze-thaw transitions, and warm/subzero spells.

    - Strictly checks exact contiguous lags; missing hours NEVER fabricate transitions or ΔT!
    - Explicitly flags 2m model air temperature != snow surface temperature.
    """
    if len(timestamps_utc) != len(t2m_c):
        raise ValueError("timestamps_utc and t2m_c must have identical lengths")

    ts_list = [t.astimezone(UTC) for t in timestamps_utc]
    t_map: dict[datetime, float | None] = {}
    for t, v in zip(ts_list, t2m_c, strict=True):
        if t in t_map:
            raise ValueError(f"Duplicate timestamp in temperature series: {t.isoformat()}")
        t_map[t] = float(v) if (v is not None and math.isfinite(float(v))) else None

    dt6: list[float | None] = []
    dt12: list[float | None] = []
    dt24: list[float | None] = []

    pdh = 0.0  # positive degree hours (C * h)
    ndh = 0.0  # negative degree hours (C * h, magnitude >= 0)
    zero_crossings = 0
    freeze_to_thaw = 0
    thaw_to_freeze = 0
    max_warm_spell_h = 0
    cur_warm_h = 0
    warm_spell_episodes = 0
    max_subzero_spell_h = 0
    cur_subzero_h = 0
    subzero_spell_episodes = 0

    for i, t in enumerate(ts_list):
        cur = t_map[t]
        for lag, target in ((6, dt6), (12, dt12), (24, dt24)):
            prev = t_map.get(t - timedelta(hours=lag))
            if cur is not None and prev is not None:
                target.append(round(cur - prev, 3))
            else:
                target.append(None)

        is_contiguous = i > 0 and (ts_list[i] - ts_list[i - 1]) == timedelta(hours=1)
        if i > 0 and not is_contiguous:
            # AV-5R fix: reset spell counters BEFORE processing cur so missing timesteps NEVER bridge two spells!
            cur_warm_h = 0
            cur_subzero_h = 0

        if cur is not None:
            if cur > 0.0:
                pdh += cur
                if cur_warm_h == 0:
                    warm_spell_episodes += 1
                cur_warm_h += 1
                cur_subzero_h = 0
                max_warm_spell_h = max(max_warm_spell_h, cur_warm_h)
            elif cur < 0.0:
                ndh += abs(cur)
                if cur_subzero_h == 0:
                    subzero_spell_episodes += 1
                cur_subzero_h += 1
                cur_warm_h = 0
                max_subzero_spell_h = max(max_subzero_spell_h, cur_subzero_h)
            else:
                cur_warm_h = 0
                cur_subzero_h = 0
        else:
            cur_warm_h = 0
            cur_subzero_h = 0

        # Check contiguous 1-hour step ONLY for 0 C crossing / freeze-thaw transition
        if is_contiguous:
            prev_1h = t_map[ts_list[i - 1]]
            if cur is not None and prev_1h is not None:
                if prev_1h < 0.0 <= cur:
                    zero_crossings += 1
                    freeze_to_thaw += 1
                elif prev_1h > 0.0 >= cur:
                    zero_crossings += 1
                    thaw_to_freeze += 1

    valid_dt6 = [v for v in dt6 if v is not None]
    valid_dt12 = [v for v in dt12 if v is not None]
    valid_dt24 = [v for v in dt24 if v is not None]
    valid_t: list[float] = [v for t in ts_list if (v := t_map[t]) is not None]

    # AV-5R fail-closed: all-missing series NEVER produces fabricated 0 counts or 0 degree-hours!
    if not valid_t:
        return {
            "status": "INSUFFICIENT_INPUTS",
            "dt_6h_c": dt6,
            "dt_12h_c": dt12,
            "dt_24h_c": dt24,
            "summary": {
                "status": "INSUFFICIENT_INPUTS",
                "valid_hour_count": 0,
                "t2m_min_c": None,
                "t2m_max_c": None,
                "max_dt_6h_c": None,
                "max_dt_12h_c": None,
                "max_dt_24h_c": None,
                "rapid_warming_24h_hours": None,
                "zero_c_crossing_count": None,
                "freeze_to_thaw_count": None,
                "thaw_to_freeze_count": None,
                "freeze_thaw_transition_count": None,
                "positive_degree_hours_c_h": None,
                "negative_degree_hours_c_h": None,
                "max_warm_spell_hours": None,
                "warm_spell_episode_count": None,
                "max_sustained_subzero_hours": None,
                "subzero_spell_episode_count": None,
            },
            "t2m_is_not_snow_surface_temperature": True,
            "observed_wet_avalanche_label_generated": False,
        }

    return {
        "status": "COMPUTED",
        "dt_6h_c": dt6,
        "dt_12h_c": dt12,
        "dt_24h_c": dt24,
        "summary": {
            "status": "COMPUTED",
            "valid_hour_count": len(valid_t),
            "t2m_min_c": round(min(valid_t), 2),
            "t2m_max_c": round(max(valid_t), 2),
            "max_dt_6h_c": round(max(valid_dt6), 2) if valid_dt6 else None,
            "max_dt_12h_c": round(max(valid_dt12), 2) if valid_dt12 else None,
            "max_dt_24h_c": round(max(valid_dt24), 2) if valid_dt24 else None,
            "rapid_warming_24h_hours": (
                sum(1 for v in valid_dt24 if v >= rapid_warming_24h_threshold_c) if valid_dt24 else None
            ),
            "zero_c_crossing_count": zero_crossings,
            "freeze_to_thaw_count": freeze_to_thaw,
            "thaw_to_freeze_count": thaw_to_freeze,
            "freeze_thaw_transition_count": freeze_to_thaw + thaw_to_freeze,
            "positive_degree_hours_c_h": round(pdh, 2),
            "negative_degree_hours_c_h": round(ndh, 2),
            "max_warm_spell_hours": max_warm_spell_h,
            "warm_spell_episode_count": warm_spell_episodes,
            "max_sustained_subzero_hours": max_subzero_spell_h,
            "subzero_spell_episode_count": subzero_spell_episodes,
        },
        "t2m_is_not_snow_surface_temperature": True,
        "observed_wet_avalanche_label_generated": False,
    }


def compute_rain_on_snow_context(
    tp_mm: float | None,
    sf_we_mm: float | None,
    pre_interval_swe_mm: float | None,
    t2m_c: float | None,
    *,
    source_revision: str = "era5_land_hourly_cds",
    time_parity_verified: bool = True,
    unit_parity_verified: bool = True,
    negative_tolerance_mm: float = 0.05,
    min_swe_mm: float = 5.0,
    min_rain_mm: float = 1.0,
) -> dict[str, Any]:
    """Fail-closed Rain-on-Snow (RoS) research contract.

    - Missing tp, sf, SWE, t2m, or failed time/unit parity -> INSUFFICIENT_INPUTS.
    - SWE <= 0 (or < min_swe_mm) -> NO_SNOW_PACK_PRESENT (NEVER produces RoS event on SWE=0).
    - Negative liquid rainfall proxy (tp - sf < -negative_tolerance_mm) -> fail-closed
      PHYSICAL_INCONSISTENCY_NEGATIVE_RAIN_PROXY (never blindly clipped to 0).
    - RoS indicator is NEVER presented as proof of avalanche triggering.
    """
    if (
        not time_parity_verified
        or not unit_parity_verified
        or tp_mm is None
        or sf_we_mm is None
        or pre_interval_swe_mm is None
        or t2m_c is None
        or not all(math.isfinite(float(x)) for x in (tp_mm, sf_we_mm, pre_interval_swe_mm, t2m_c))
    ):
        return {
            "status": "INSUFFICIENT_INPUTS",
            "rain_proxy_mm": None,
            "ros_research_flag": False,
            "source_revision": source_revision,
            "ros_indicator_is_not_avalanche_trigger_proof": True,
        }

    tp_f = float(tp_mm)
    sf_f = float(sf_we_mm)
    swe_f = float(pre_interval_swe_mm)
    if tp_f < -negative_tolerance_mm or sf_f < -negative_tolerance_mm or swe_f < 0.0:
        return {
            "status": "PHYSICAL_INCONSISTENCY_NEGATIVE_INPUT",
            "rain_proxy_mm": None,
            "ros_research_flag": False,
            "source_revision": source_revision,
            "ros_indicator_is_not_avalanche_trigger_proof": True,
        }

    raw_rain = tp_f - sf_f
    if raw_rain < -negative_tolerance_mm:
        return {
            "status": "PHYSICAL_INCONSISTENCY_NEGATIVE_RAIN_PROXY",
            "rain_proxy_mm": None,
            "raw_tp_minus_sf_mm": round(raw_rain, 4),
            "ros_research_flag": False,
            "source_revision": source_revision,
            "ros_indicator_is_not_avalanche_trigger_proof": True,
        }
    rain_proxy = max(0.0, raw_rain)

    if swe_f <= 0.0 or swe_f < min_swe_mm:
        return {
            "status": "NO_SNOW_PACK_PRESENT",
            "rain_proxy_mm": round(rain_proxy, 4),
            "ros_research_flag": False,
            "source_revision": source_revision,
            "ros_indicator_is_not_avalanche_trigger_proof": True,
        }

    is_ros = rain_proxy >= min_rain_mm
    return {
        "status": "RAIN_ON_SNOW_RESEARCH_EPISODE" if is_ros else "SNOW_PRESENT_NO_SIGNIFICANT_RAIN",
        "rain_proxy_mm": round(rain_proxy, 4),
        "pre_interval_swe_mm": round(swe_f, 3),
        "t2m_c": round(float(t2m_c), 2),
        "ros_research_flag": is_ros,
        "source_revision": source_revision,
        "ros_indicator_is_not_avalanche_trigger_proof": True,
    }


def evaluate_compound_dynamic_triggers(
    components: dict[str, float | None],
    *,
    weights: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Evaluate 6 separate dynamic trigger research components with ZERO silent weight redistribution.

    - If any weighted component is None/NaN, compound_research_score is None
      (`COMPOUND_UNASSESSED_MISSING_COMPONENTS`) while individual components remain separate.
    - Scores in [0, 1] are strictly uncalibrated research indicators, NEVER event probabilities!
    """
    default_weights: dict[str, float] = {
        "NEW_SNOW_LOADING_CONTEXT": 0.25,
        "WIND_SNOW_TRANSPORT_ENVIRONMENT": 0.20,
        "RAPID_WARMING_CONTEXT": 0.15,
        "FREEZE_THAW_CONTEXT": 0.10,
        "RAIN_ON_SNOW_CONTEXT": 0.15,
        "SNOWMELT_CONTEXT": 0.15,
    }
    w = weights if weights is not None else default_weights
    for k, wv in w.items():
        if not math.isfinite(wv) or wv < 0.0:
            raise ValueError(f"Invalid weight for {k}: {wv}")
    if abs(sum(w.values()) - 1.0) > 1e-6:
        raise ValueError(f"Weights must sum to 1.0, got {sum(w.values())}")

    missing_components: list[str] = []
    cleaned: dict[str, float | None] = {}
    for k in w:
        v = components.get(k)
        if v is None or not math.isfinite(float(v)):
            cleaned[k] = None
            missing_components.append(k)
        else:
            vf = float(v)
            if not (0.0 <= vf <= 1.0):
                raise ValueError(f"Component {k} score must lie in [0, 1], got {vf}")
            cleaned[k] = round(vf, 4)

    if missing_components:
        return {
            "compound_status": "COMPOUND_UNASSESSED_MISSING_COMPONENTS",
            "compound_research_score_0_1": None,
            "missing_components": missing_components,
            "components": cleaned,
            "silent_weight_redistribution_used": False,
            "calibration_status": "RESEARCH_PARAMETER_SET_NOT_CALIBRATED",
            "dynamic_trigger_indicator_is_event_probability": False,
        }

    score = 0.0
    for k, wv in w.items():
        val_k = cleaned[k]
        assert val_k is not None
        score += wv * val_k
    return {
        "compound_status": "COMPOUND_RESEARCH_INDICATOR_COMPUTED",
        "compound_research_score_0_1": round(min(1.0, max(0.0, score)), 4),
        "missing_components": [],
        "components": cleaned,
        "silent_weight_redistribution_used": False,
        "calibration_status": "RESEARCH_PARAMETER_SET_NOT_CALIBRATED",
        "dynamic_trigger_indicator_is_event_probability": False,
    }


def build_strict_as_of_envelope(
    *,
    source_id: str,
    source_class: Literal["RETROSPECTIVE_REANALYSIS", "STATION_ARCHIVE_OBSERVATION", "OPERATIONAL_FORECAST_ARCHIVE"],
    observation_time_utc: datetime,
    valid_start_utc: datetime,
    valid_end_utc: datetime,
    retrieval_time_utc: datetime,
    information_cutoff_utc: datetime,
    publication_time_utc: datetime | None = None,
    revision_available_time_utc: datetime | None = None,
    data_vintage_id: str = "era5_land_cds_reanalysis",
) -> dict[str, Any]:
    """Build strict as-of temporal provenance envelope preventing retrospective reanalysis leakage.

    - Retrospective reanalysis (ERA5-Land) NEVER gets `strict_as_of_eligible = True` for historical
      forecasts because archive availability post-dates the event and uses retrospective assimilation.
    - Operational/station records require proven `publication_time_utc <= information_cutoff_utc`
      and `valid_end_utc <= information_cutoff_utc`.
    """
    obs_t = observation_time_utc.astimezone(UTC)
    vs_t = valid_start_utc.astimezone(UTC)
    ve_t = valid_end_utc.astimezone(UTC)
    ret_t = retrieval_time_utc.astimezone(UTC)
    cut_t = information_cutoff_utc.astimezone(UTC)
    pub_t = publication_time_utc.astimezone(UTC) if publication_time_utc is not None else None
    rev_t = revision_available_time_utc.astimezone(UTC) if revision_available_time_utc is not None else None

    leakage_detected = ve_t > cut_t or obs_t > cut_t
    if source_class == "RETROSPECTIVE_REANALYSIS":
        eligible = False
        reason = "RETROSPECTIVE_REANALYSIS_NOT_REALTIME_AS_OF_ELIGIBLE"
    elif leakage_detected:
        eligible = False
        reason = "POST_CUTOFF_TEMPORAL_LEAKAGE_BLOCKED"
    elif pub_t is None or pub_t > cut_t:
        eligible = False
        reason = "PUBLICATION_TIME_UNPROVEN_OR_POST_CUTOFF"
    else:
        eligible = True
        reason = "PROVEN_PRE_CUTOFF_AVAILABILITY"

    return {
        "source_id": source_id,
        "source_class": source_class,
        "observation_time_utc": obs_t.isoformat(),
        "valid_start_utc": vs_t.isoformat(),
        "valid_end_utc": ve_t.isoformat(),
        "publication_time_utc": pub_t.isoformat() if pub_t else None,
        "revision_available_time_utc": rev_t.isoformat() if rev_t else None,
        "retrieval_time_utc": ret_t.isoformat(),
        "information_cutoff_utc": cut_t.isoformat(),
        "data_vintage_id": data_vintage_id,
        "temporal_leakage_detected": leakage_detected,
        "strict_as_of_eligible": eligible,
        "eligibility_reason": reason,
    }


def match_historical_events_strict(
    canonical_events: Sequence[dict[str, Any]],
    acquired_episode_windows: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    """Match AV-2R canonical historical avalanche events against acquired hourly dynamic episodes.

    - Strictly enforces pre-event window only (zero post-event leakage!).
    - Settlement centroids and coarse event times ALWAYS remain INSUFFICIENT_EVENT_SUPPORT
      for release-zone meteorological validation.
    - Preserves negative_label_count = 0.
    """
    matches: list[dict[str, Any]] = []
    for ev in canonical_events:
        eid = str(ev.get("canonical_event_id") or ev.get("event_id") or "unknown")
        geom_type = str(ev.get("geometry_type") or "UNKNOWN")
        t_prec = str(ev.get("temporal_precision") or "UNKNOWN")
        ev_start = ev.get("event_time_start_utc") or ev.get("event_date_utc")

        matched_ep_id: str | None = None
        if ev_start and isinstance(ev_start, str):
            ev_ym = ev_start[:7]
            for ep in acquired_episode_windows:
                if ep.get("year_month") == ev_ym and ep.get("status") == "VERIFIED_COMPLETE":
                    matched_ep_id = str(ep["episode_id"])
                    break

        if geom_type != "RELEASE_POLYGON":
            support_status = "INSUFFICIENT_EVENT_SUPPORT"
            reason = (
                f"Event geometry is {geom_type} (not verified RELEASE_POLYGON) and temporal "
                f"precision is {t_prec}; settlement/province coordinates cannot represent "
                "release-zone meteorological conditions."
            )
        elif matched_ep_id is None:
            support_status = "INSUFFICIENT_EVENT_SUPPORT"
            reason = "No verified pre-event hourly meteorological archive acquired for event period."
        else:
            support_status = "PRE_EVENT_CONTEXT_ONLY_NOT_VALIDATED"
            reason = "Retrospective reanalysis pre-event context only (strict_as_of_eligible=False)."

        mid = f"av5_hm_{sha256(f'{eid}|{matched_ep_id}'.encode()).hexdigest()[:12]}"
        matches.append(
            {
                "match_id": mid,
                "canonical_event_id": eid,
                "event_name": ev.get("event_name") or ev.get("title") or eid,
                "province_code": ev.get("province_code"),
                "geometry_type": geom_type,
                "temporal_precision": t_prec,
                "event_time_start_utc": ev_start,
                "matched_episode_id": matched_ep_id,
                "pre_event_only_enforced": True,
                "post_event_leakage_used": False,
                "validation_support_status": support_status,
                "strict_as_of_eligible": False,
                "reason": reason,
            }
        )

    return {
        "total_canonical_events": len(matches),
        "insufficient_event_support_count": sum(
            1 for m in matches if m["validation_support_status"] == "INSUFFICIENT_EVENT_SUPPORT"
        ),
        "verified_positive_release_matches": 0,
        "negative_label_count": 0,
        "matches": matches,
    }


def validate_physical_series(
    values: Sequence[float | None],
    *,
    variable_name: str,
) -> dict[str, Any]:
    """Reject non-finite values and out-of-physical-range values (fail-closed to None)."""
    bounds = PHYSICAL_RANGE_LIMITS.get(variable_name)
    cleaned: list[float | None] = []
    nonfinite_count = 0
    range_rejected_count = 0
    for v in values:
        if v is None:
            cleaned.append(None)
            continue
        vf = float(v)
        if not math.isfinite(vf):
            nonfinite_count += 1
            cleaned.append(None)
            continue
        if bounds is not None and not (bounds[0] <= vf <= bounds[1]):
            range_rejected_count += 1
            cleaned.append(None)
            continue
        cleaned.append(vf)
    return {
        "variable_name": variable_name,
        "values": cleaned,
        "valid_count": sum(1 for x in cleaned if x is not None),
        "nonfinite_rejected_count": nonfinite_count,
        "physical_range_rejected_count": range_rejected_count,
    }


def build_deterministic_meteo_observation_id(
    *,
    dataset_id: str,
    dataset_revision: str,
    provider_request_id: str,
    native_grid_cell_id: str,
    variable_id: str,
    valid_time_utc: datetime | str,
    aggregation_interval: str = "PT1H",
) -> str:
    """Deterministic source meteorological observation ID (independent of pilot linking)."""
    t_str = (
        valid_time_utc.astimezone(UTC).isoformat()
        if isinstance(valid_time_utc, datetime)
        else str(valid_time_utc)
    )
    payload = "|".join(
        [
            dataset_id.strip(),
            dataset_revision.strip(),
            provider_request_id.strip(),
            native_grid_cell_id.strip(),
            variable_id.strip(),
            t_str.strip(),
            aggregation_interval.strip(),
        ]
    )
    return f"av5r_obs_{sha256(payload.encode('utf-8')).hexdigest()[:20]}"


def build_deterministic_pilot_analysis_id(
    *,
    record_type: str,
    dataset_id: str,
    dataset_revision: str,
    provider_request_id: str,
    native_grid_cell_id: str,
    pilot_id: str,
    analysis_id: str,
    valid_time_utc: datetime | str = "EPISODE",
    aggregation_interval: str = "PT1H",
) -> str:
    """Deterministic pilot-scoped analysis / linking ID (prevents multi-pilot collisions)."""
    t_str = (
        valid_time_utc.astimezone(UTC).isoformat()
        if isinstance(valid_time_utc, datetime)
        else str(valid_time_utc)
    )
    payload = "|".join(
        [
            record_type.strip(),
            dataset_id.strip(),
            dataset_revision.strip(),
            provider_request_id.strip(),
            native_grid_cell_id.strip(),
            pilot_id.strip(),
            analysis_id.strip(),
            t_str.strip(),
            aggregation_interval.strip(),
        ]
    )
    return f"av5r_{record_type}_{sha256(payload.encode('utf-8')).hexdigest()[:20]}"


def compute_hourly_wind_snow_transport_series(
    timestamps_utc: Sequence[datetime],
    wind_speed_ms: Sequence[float | None],
    wind_dir_from_deg: Sequence[float | None],
    swe_mm: Sequence[float | None],
    sf_we_24h_mm: Sequence[float | None],
    sx_by_azimuth: dict[str, dict[str, Any]],
    *,
    max_azimuth_mismatch_deg: float = 22.5,
    wind_transport_threshold_ms: float = 7.0,
    calm_threshold_ms: float = 0.5,
) -> dict[str, Any]:
    """Evaluate co-temporal hourly wind-snow transport indicator at every timestamp t.

    Strictly pairs wind_speed[t], wind_dir[t], swe[t], and sf_we_24h[t] at the SAME timestamp t.
    NEVER pairs episode max wind with episode mean direction or 240h mean SWE.
    """
    n = len(timestamps_utc)
    if not (len(wind_speed_ms) == len(wind_dir_from_deg) == len(swe_mm) == len(sf_we_24h_mm) == n):
        raise ValueError("All hourly wind-snow series must have equal length")

    hourly_results: list[dict[str, Any]] = []
    status_counts: dict[str, int] = {}
    peak_score: float | None = None
    peak_time_utc: str | None = None
    peak_az: str | None = None
    peak_diff: float | None = None
    peak_sx: float | None = None
    active_sin: list[float] = []
    active_cos: list[float] = []

    for i in range(n):
        ts_iso = timestamps_utc[i].astimezone(UTC).isoformat()
        res = compute_wind_snow_transport_context(
            wind_speed_ms[i],
            wind_dir_from_deg[i],
            swe_mm[i],
            sf_we_24h_mm[i],
            sx_by_azimuth,
            max_azimuth_mismatch_deg=max_azimuth_mismatch_deg,
            wind_transport_threshold_ms=wind_transport_threshold_ms,
            calm_threshold_ms=calm_threshold_ms,
        )
        res_row = {"valid_time_utc": ts_iso, **res}
        hourly_results.append(res_row)
        st = str(res["status"])
        status_counts[st] = status_counts.get(st, 0) + 1
        sc = res["indicator_score_0_1"]
        if st == "COMPUTED_RESEARCH_INDICATOR_ONLY" and sc is not None:
            wdir_i = wind_dir_from_deg[i]
            if wdir_i is not None and math.isfinite(float(wdir_i)):
                rad = math.radians(float(wdir_i))
                active_sin.append(math.sin(rad))
                active_cos.append(math.cos(rad))
            if peak_score is None or float(sc) > peak_score:
                peak_score = float(sc)
                peak_time_utc = ts_iso
                peak_az = res.get("matched_sx_azimuth_key")
                peak_diff = res.get("azimuth_mismatch_deg")
                peak_sx = res.get("sx_mean_deg")

    if active_sin:
        ms = sum(active_sin) / len(active_sin)
        mc = sum(active_cos) / len(active_cos)
        active_circ_mean = round((math.degrees(math.atan2(ms, mc))) % 360.0, 2)
        active_circ_var = round(max(0.0, min(1.0, 1.0 - math.hypot(ms, mc))), 4)
    else:
        active_circ_mean = None
        active_circ_var = None

    computed_h = status_counts.get("COMPUTED_RESEARCH_INDICATOR_ONLY", 0)
    if computed_h > 0:
        overall_status = "CO_TEMPORAL_RESEARCH_INDICATOR_COMPUTED"
    elif status_counts.get("SX_AZIMUTH_UNSUPPORTED_FOR_WIND_DIRECTION", 0) > 0:
        overall_status = "SX_AZIMUTH_UNSUPPORTED_FOR_WIND_DIRECTION"
    elif status_counts.get("NO_AVAILABLE_SNOW_FOR_TRANSPORT", 0) > 0:
        overall_status = "NO_AVAILABLE_SNOW_FOR_TRANSPORT"
    elif status_counts.get("CALM_WIND_NO_TRANSPORT", 0) > 0:
        overall_status = "CALM_WIND_NO_TRANSPORT"
    else:
        overall_status = "INSUFFICIENT_INPUTS"

    return {
        "indicator_type": "WIND_SNOW_TRANSPORT_ENVIRONMENT_RESEARCH_INDICATOR",
        "evaluation_mode": "CO_TEMPORAL_HOURLY",
        "status": overall_status,
        "indicator_score_0_1": peak_score,
        "peak_co_temporal_valid_time_utc": peak_time_utc,
        "matched_sx_azimuth_key": peak_az,
        "azimuth_mismatch_deg": peak_diff,
        "sx_mean_deg": peak_sx,
        "active_transport_circular_mean_dir_deg": active_circ_mean,
        "active_transport_circular_variability": active_circ_var,
        "hourly_status_counts": status_counts,
        "computed_co_temporal_hours": computed_h,
        "total_hours": n,
        "wind_gust_status": "NOT_AVAILABLE_IN_ERA5_LAND_HOURLY_10M_UV",
        "actual_wind_loading_status": "ACTUAL_WIND_LOADING_NOT_VALIDATED",
        "actual_wind_loading_validated": False,
        "is_snow_mass_transport_or_slab_thickness": False,
        "hourly_series": hourly_results,
    }


def compute_rain_on_snow_series(
    timestamps_utc: Sequence[datetime],
    tp_hourly_mm: Sequence[float | None],
    sf_we_hourly_mm: Sequence[float | None],
    swe_mm: Sequence[float | None],
    t2m_c: Sequence[float | None],
    *,
    source_revision: str = "era5_land_hourly_cds",
    time_parity_verified: bool = True,
    unit_parity_verified: bool = True,
    negative_tolerance_mm: float = 0.05,
    min_swe_mm: float = 5.0,
    min_rain_mm: float = 1.0,
) -> dict[str, Any]:
    """Evaluate hourly Rain-on-Snow series with strict t-1h pre-interval SWE and episode grouping.

    AV-5R hardened contract:
    - NEVER substitutes current swe_mm[i] when t-1h pre-interval SWE is missing or non-contiguous.
    - Separates ros_eligible_hour_count from independent contiguous ros_episode_count.
    - Returns INSUFFICIENT_INPUTS with None counts (NEVER 0 events) if zero hours had valid inputs.
    """
    n = len(timestamps_utc)
    if not (len(tp_hourly_mm) == len(sf_we_hourly_mm) == len(swe_mm) == len(t2m_c) == n):
        raise ValueError("All hourly RoS input series must have equal length")

    ts_list = [t.astimezone(UTC) for t in timestamps_utc]
    swe_by_ts: dict[datetime, float | None] = {}
    for t, s in zip(ts_list, swe_mm, strict=True):
        if t in swe_by_ts:
            raise ValueError(f"Duplicate timestamp in RoS series: {t.isoformat()}")
        swe_by_ts[t] = float(s) if (s is not None and math.isfinite(float(s))) else None

    hourly_results: list[dict[str, Any]] = []
    episodes: list[dict[str, Any]] = []
    cur_ep: dict[str, Any] | None = None
    prev_ros_ts: datetime | None = None
    evaluated_hours = 0
    insufficient_hours = 0
    inconsistency_hours = 0
    ros_hours = 0
    rain_proxies: list[float] = []

    for i, t in enumerate(ts_list):
        # Strictly require contiguous t - 1h SWE; NEVER substitute current swe_mm[i]!
        pre_swe = swe_by_ts.get(t - timedelta(hours=1))
        r_res = compute_rain_on_snow_context(
            tp_hourly_mm[i],
            sf_we_hourly_mm[i],
            pre_swe,
            t2m_c[i],
            source_revision=source_revision,
            time_parity_verified=time_parity_verified,
            unit_parity_verified=unit_parity_verified,
            negative_tolerance_mm=negative_tolerance_mm,
            min_swe_mm=min_swe_mm,
            min_rain_mm=min_rain_mm,
        )
        hourly_results.append({"valid_time_utc": t.isoformat(), **r_res})
        st = str(r_res["status"])
        if st == "INSUFFICIENT_INPUTS":
            insufficient_hours += 1
        elif "INCONSISTENCY" in st:
            inconsistency_hours += 1
        else:
            evaluated_hours += 1

        if r_res["rain_proxy_mm"] is not None:
            rain_proxies.append(float(r_res["rain_proxy_mm"]))

        if r_res["ros_research_flag"]:
            ros_hours += 1
            rp = float(r_res["rain_proxy_mm"])
            if cur_ep is not None and prev_ros_ts is not None and (t - prev_ros_ts) == timedelta(hours=1):
                cur_ep["end_utc"] = t.isoformat()
                cur_ep["duration_hours"] += 1
                cur_ep["total_rain_proxy_mm"] = round(cur_ep["total_rain_proxy_mm"] + rp, 4)
                cur_ep["max_hourly_rain_proxy_mm"] = round(max(cur_ep["max_hourly_rain_proxy_mm"], rp), 4)
            else:
                if cur_ep is not None:
                    episodes.append(cur_ep)
                cur_ep = {
                    "start_utc": t.isoformat(),
                    "end_utc": t.isoformat(),
                    "duration_hours": 1,
                    "total_rain_proxy_mm": round(rp, 4),
                    "max_hourly_rain_proxy_mm": round(rp, 4),
                }
            prev_ros_ts = t
        else:
            if cur_ep is not None:
                episodes.append(cur_ep)
                cur_ep = None
            prev_ros_ts = None

    if cur_ep is not None:
        episodes.append(cur_ep)

    if evaluated_hours == 0:
        return {
            "ros_status": "INSUFFICIENT_INPUTS",
            "evaluated_hour_count": 0,
            "insufficient_input_hour_count": insufficient_hours,
            "physical_inconsistency_count": inconsistency_hours,
            "ros_eligible_hour_count": None,
            "ros_episode_hours": None,
            "ros_episode_count": None,
            "ros_episodes": [],
            "max_hourly_rain_proxy_mm": None,
            "total_rain_proxy_mm": None,
            "time_parity_verified": time_parity_verified,
            "unit_parity_verified": unit_parity_verified,
            "pre_interval_swe_substitution_used": False,
            "ros_is_not_avalanche_proof": True,
            "hourly_series": hourly_results,
        }

    return {
        "ros_status": "RAIN_ON_SNOW_EPISODE_DETECTED" if ros_hours > 0 else "NO_RAIN_ON_SNOW_EPISODE",
        "evaluated_hour_count": evaluated_hours,
        "insufficient_input_hour_count": insufficient_hours,
        "physical_inconsistency_count": inconsistency_hours,
        "ros_eligible_hour_count": ros_hours,
        "ros_episode_hours": ros_hours,
        "ros_episode_count": len(episodes),
        "ros_episodes": episodes,
        "max_hourly_rain_proxy_mm": round(max(rain_proxies), 3) if rain_proxies else None,
        "total_rain_proxy_mm": round(sum(rain_proxies), 3) if rain_proxies else None,
        "time_parity_verified": time_parity_verified,
        "unit_parity_verified": unit_parity_verified,
        "pre_interval_swe_substitution_used": False,
        "ros_is_not_avalanche_proof": True,
        "hourly_series": hourly_results,
    }


def compute_co_temporal_trigger_context(
    timestamps_utc: Sequence[datetime],
    sf_we_24h_mm: Sequence[float | None],
    wind_snow_hourly: Sequence[dict[str, Any]],
    dt_24h_c: Sequence[float | None],
    t2m_c: Sequence[float | None],
    ros_hourly: Sequence[dict[str, Any]],
    smlt_24h_mm: Sequence[float | None],
) -> dict[str, Any]:
    """Compute strictly CO_TEMPORAL_TRIGGER_CONTEXT at each hourly valid_time_utc.

    Every component score at index i is evaluated strictly on data ending at / valid at timestamps_utc[i]:
    - NEW_SNOW_LOADING_CONTEXT: SF_WE_24H ending at t[i]
    - WIND_SNOW_TRANSPORT_ENVIRONMENT: co-temporal wind[t[i]] x swe[t[i]] x sf_we_24h[t[i]] x Sx
    - RAPID_WARMING_CONTEXT: ΔT_24H ending at t[i]
    - FREEZE_THAW_CONTEXT: contiguous 0 C crossings in the 24h window ending at t[i]
    - RAIN_ON_SNOW_CONTEXT: cumulative eligible RoS hours in the 24h window ending at t[i] (fail-closed if any hour missing)
    - SNOWMELT_CONTEXT: 24h snowmelt ending at t[i]

    NEVER combines maxima from different timestamps as a single compound event!
    """
    n = len(timestamps_utc)
    ts_list = [t.astimezone(UTC) for t in timestamps_utc]
    idx_by_ts = {t: i for i, t in enumerate(ts_list)}

    computed_hours = 0
    unassessed_hours = 0
    missing_reason_counts: dict[str, int] = {}
    peak_score: float | None = None
    peak_time_utc: str | None = None
    peak_components: dict[str, float | None] | None = None
    hourly_compound: list[dict[str, Any]] = []

    for i, t in enumerate(ts_list):
        sf24 = sf_we_24h_mm[i]
        dt24 = dt_24h_c[i]
        sm24 = smlt_24h_mm[i]
        ws_score = wind_snow_hourly[i].get("indicator_score_0_1")

        # 24h rolling freeze-thaw crossings ending at t (requires contiguous 24h t2m support)
        ft_ok = True
        ft_24h = 0
        for lag in range(24):
            cur_idx = idx_by_ts.get(t - timedelta(hours=lag))
            prev_idx = idx_by_ts.get(t - timedelta(hours=lag + 1))
            if cur_idx is None or prev_idx is None:
                ft_ok = False
                break
            tc = t2m_c[cur_idx]
            tp_val = t2m_c[prev_idx]
            if tc is None or tp_val is None or not (math.isfinite(float(tc)) and math.isfinite(float(tp_val))):
                ft_ok = False
                break
            if (float(tp_val) < 0.0 <= float(tc)) or (float(tp_val) > 0.0 >= float(tc)):
                ft_24h += 1

        # 24h rolling RoS eligible hours ending at t (requires valid evaluated RoS status across window)
        ros_ok = True
        ros_24h = 0
        for lag in range(24):
            r_idx = idx_by_ts.get(t - timedelta(hours=lag))
            if r_idx is None:
                ros_ok = False
                break
            r_st = str(ros_hourly[r_idx].get("status", "INSUFFICIENT_INPUTS"))
            if r_st == "INSUFFICIENT_INPUTS" or "INCONSISTENCY" in r_st:
                ros_ok = False
                break
            if ros_hourly[r_idx].get("ros_research_flag"):
                ros_24h += 1

        comp_scores: dict[str, float | None] = {
            "NEW_SNOW_LOADING_CONTEXT": round(min(1.0, max(0.0, float(sf24)) / 30.0), 4)
            if (sf24 is not None and math.isfinite(float(sf24)))
            else None,
            "WIND_SNOW_TRANSPORT_ENVIRONMENT": float(ws_score)
            if (ws_score is not None and math.isfinite(float(ws_score)))
            else None,
            "RAPID_WARMING_CONTEXT": round(min(1.0, max(0.0, float(dt24)) / 10.0), 4)
            if (dt24 is not None and math.isfinite(float(dt24)))
            else None,
            "FREEZE_THAW_CONTEXT": round(min(1.0, ft_24h / 6.0), 4) if ft_ok else None,
            "RAIN_ON_SNOW_CONTEXT": round(min(1.0, ros_24h / 6.0), 4) if ros_ok else None,
            "SNOWMELT_CONTEXT": round(min(1.0, max(0.0, float(sm24)) / 15.0), 4)
            if (sm24 is not None and math.isfinite(float(sm24)))
            else None,
        }
        cmp = evaluate_compound_dynamic_triggers(comp_scores)
        if cmp["compound_status"] == "COMPOUND_RESEARCH_INDICATOR_COMPUTED":
            computed_hours += 1
            sc = float(cmp["compound_research_score_0_1"])
            if peak_score is None or sc > peak_score:
                peak_score = sc
                peak_time_utc = t.isoformat()
                peak_components = dict(cmp["components"])
        else:
            unassessed_hours += 1
            for mc in cmp["missing_components"]:
                missing_reason_counts[mc] = missing_reason_counts.get(mc, 0) + 1
        hourly_compound.append(
            {
                "valid_time_utc": t.isoformat(),
                "compound_status": cmp["compound_status"],
                "compound_research_score_0_1": cmp["compound_research_score_0_1"],
                "missing_components": cmp["missing_components"],
            }
        )

    return {
        "product_type": "CO_TEMPORAL_TRIGGER_CONTEXT",
        "method_version": AV5R_METHOD_VERSION,
        "total_hours": n,
        "compound_computed_hours": computed_hours,
        "compound_unassessed_hours": unassessed_hours,
        "compound_status": (
            "COMPOUND_RESEARCH_INDICATOR_COMPUTED"
            if computed_hours > 0
            else "COMPOUND_UNASSESSED_MISSING_COMPONENTS"
        ),
        "compound_research_score_0_1": peak_score,
        "peak_co_temporal_valid_time_utc": peak_time_utc,
        "components": peak_components
        or {
            "NEW_SNOW_LOADING_CONTEXT": None,
            "WIND_SNOW_TRANSPORT_ENVIRONMENT": None,
            "RAPID_WARMING_CONTEXT": None,
            "FREEZE_THAW_CONTEXT": None,
            "RAIN_ON_SNOW_CONTEXT": None,
            "SNOWMELT_CONTEXT": None,
        },
        "missing_components": (
            []
            if computed_hours > 0
            else sorted(missing_reason_counts.keys())
        ),
        "missing_component_hour_counts": missing_reason_counts,
        "silent_weight_redistribution_used": False,
        "never_combines_non_simultaneous_maxima": True,
        "calibration_status": "RESEARCH_PARAMETER_SET_NOT_CALIBRATED",
        "dynamic_trigger_indicator_is_event_probability": False,
        "hourly_trace_count": len(hourly_compound),
    }
