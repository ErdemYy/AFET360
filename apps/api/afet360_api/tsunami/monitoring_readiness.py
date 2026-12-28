"""TSUNAMI-7: Sea-Level Monitoring & Early-Warning Integration Readiness Contracts.

Live integration status: `CONTRACT_ONLY_NOT_ACTIVE`.
ZERO live downloaders, workers, subscriptions, or schedulers are activated.
AFET360 NEVER publishes official tsunami warnings; expired or cancelled bulletins are
never presented as active. Algorithmic sea-level signal candidates are NOT confirmed
tsunami detections and NOT calibrated for false-alarm rates.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, field_validator

LIVE_INTEGRATION_STATUS = "CONTRACT_ONLY_NOT_ACTIVE"

LIVE_ADAPTER_CONTRACTS: tuple[dict[str, Any], ...] = (
    {
        "adapter_id": "usgs_realtime_earthquakes_fdsn",
        "stream_category": "SEISMIC_EVENT",
        "provider": "USGS Earthquake Hazards Program (FDSNWS)",
        "license_and_redistribution": "US Public Domain (attribution required)",
        "access_status": "OPEN_LICENSE_CONTRACT_READY",
        "live_activation_status": LIVE_INTEGRATION_STATUS,
        "worker_running": False,
    },
    {
        "adapter_id": "afad_kandilli_seismic_streams",
        "stream_category": "SEISMIC_EVENT",
        "provider": "AFAD / KOERI-BDTIM",
        "license_and_redistribution": "Institutional agreement required",
        "access_status": "BLOCKED_PERMISSION_REQUIRED",
        "live_activation_status": LIVE_INTEGRATION_STATUS,
        "worker_running": False,
    },
    {
        "adapter_id": "ioc_slsmf_realtime_sea_level",
        "stream_category": "SEA_LEVEL_OBSERVATION",
        "provider": "UNESCO-IOC Sea Level Station Monitoring Facility",
        "license_and_redistribution": "IOC Open (subject to individual station operator terms)",
        "access_status": "OPEN_METADATA_TERMS_CHECK_REQUIRED",
        "live_activation_status": LIVE_INTEGRATION_STATUS,
        "worker_running": False,
    },
    {
        "adapter_id": "hgm_tudes_realtime_tide_gauges",
        "stream_category": "SEA_LEVEL_OBSERVATION",
        "provider": "Harita Genel Mudurlugu (HGM) TUDES",
        "license_and_redistribution": "Restricted national institutional network",
        "access_status": "BLOCKED_PERMISSION_REQUIRED",
        "live_activation_status": LIVE_INTEGRATION_STATUS,
        "worker_running": False,
    },
    {
        "adapter_id": "official_tsunami_bulletin_providers",
        "stream_category": "OFFICIAL_TSUNAMI_BULLETIN",
        "provider": "KOERI-RETMC / AFAD",
        "license_and_redistribution": "Authorized official dissemination only",
        "access_status": "BLOCKED_PERMISSION_REQUIRED",
        "live_activation_status": LIVE_INTEGRATION_STATUS,
        "worker_running": False,
    },
    {
        "adapter_id": "unesco_ioc_neamtws_messages",
        "stream_category": "OFFICIAL_TSUNAMI_BULLETIN",
        "provider": "UNESCO-IOC NEAMTWS (TSP feed)",
        "license_and_redistribution": "Requires institutional NEAMTWS authorization",
        "access_status": "BLOCKED_PERMISSION_REQUIRED",
        "live_activation_status": LIVE_INTEGRATION_STATUS,
        "worker_running": False,
    },
)


class OfficialTsunamiBulletinContract(BaseModel):
    """Canonical 11-field contract for ingesting external authorized tsunami bulletins.

    AFET360 is strictly prohibited from issuing itself as an official warning authority.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    issuing_authority: str = Field(min_length=2)
    message_id: str = Field(min_length=1)
    issue_time_utc: datetime
    event_time_utc: datetime
    revision_version: str = Field(min_length=1)
    update_or_cancellation: Literal["INITIAL", "UPDATE", "CANCELLATION", "FINAL"]
    affected_region: str = Field(min_length=2)
    official_status: Literal["INFORMATION", "ADVISORY", "WATCH", "WARNING", "CANCELLED"]
    source_provenance: str = Field(min_length=2)
    expiry_utc: datetime
    ingestion_latency_s: float = Field(ge=0.0)

    @field_validator("issuing_authority")
    @classmethod
    def _reject_afet360_self_issuance(cls, v: str) -> str:
        if "afet360" in v.lower():
            raise ValueError(
                "AFET360 research outputs MUST NEVER be issued as an official tsunami bulletin."
            )
        return v


def evaluate_bulletin_active_state(
    bulletin: OfficialTsunamiBulletinContract,
    now_utc: datetime | None = None,
) -> Literal["ACTIVE_OFFICIAL_BULLETIN", "EXPIRED_NOT_ACTIVE", "CANCELLED_NOT_ACTIVE"]:
    """Never show expired or cancelled official bulletins as active."""
    ref_now = now_utc or datetime.now(timezone.utc)
    if bulletin.update_or_cancellation == "CANCELLATION" or bulletin.official_status == "CANCELLED":
        return "CANCELLED_NOT_ACTIVE"
    if ref_now >= bulletin.expiry_utc:
        return "EXPIRED_NOT_ACTIVE"
    return "ACTIVE_OFFICIAL_BULLETIN"


def analyze_sea_level_signal_replay(
    timestamps_s: list[float],
    raw_levels_m: list[float | None],
    *,
    anomaly_threshold_m: float = 0.08,
    outlier_mad_sigma: float = 6.0,
) -> dict[str, Any]:
    """Offline sea-level signal QC, detrending, M2/S2 harmonic tide removal, gap & outlier
    detection, and wave-arrival candidate identification.

    - Preserves both positive and negative anomalies (never clips negative withdrawal).
    - Never classifies missing gaps or smooth tidal drift as tsunami.
    - Algorithmic candidates are strictly NOT confirmed tsunami detections and NOT calibrated.
    """
    n = len(timestamps_s)
    if n < 6 or len(raw_levels_m) != n:
        return {
            "status": "INSUFFICIENT_SAMPLES_FOR_REPLAY",
            "algorithmic_candidate_is_confirmed_tsunami": False,
            "calibrated_detection_performance_claimed": False,
        }

    t = np.asarray(timestamps_s, dtype=np.float64)
    dts = np.diff(t)
    median_dt = float(np.median(dts)) if len(dts) > 0 else 0.0
    gap_count = int(np.count_nonzero(dts > 2.5 * median_dt)) if median_dt > 0 else 0

    vals = np.array([np.nan if v is None else float(v) for v in raw_levels_m], dtype=np.float64)
    missing_count = int(np.count_nonzero(~np.isfinite(vals)))
    valid_mask = np.isfinite(vals)
    if int(np.count_nonzero(valid_mask)) < 6:
        return {
            "status": "INSUFFICIENT_VALID_SAMPLES",
            "missing_count": missing_count,
            "gap_count": gap_count,
            "algorithmic_candidate_is_confirmed_tsunami": False,
            "calibrated_detection_performance_claimed": False,
        }

    t_v = t[valid_mask] - t[valid_mask][0]
    y_v = vals[valid_mask]

    # 1. Linear detrend + M2 (12.4206 h) & S2 (12.0 h) harmonic tide fit via least squares
    w_m2 = 2.0 * np.pi / (12.4206 * 3600.0)
    w_s2 = 2.0 * np.pi / (12.0 * 3600.0)
    X = np.column_stack(
        [
            np.ones_like(t_v),
            t_v / max(float(t_v[-1]), 1.0),
            np.cos(w_m2 * t_v),
            np.sin(w_m2 * t_v),
            np.cos(w_s2 * t_v),
            np.sin(w_s2 * t_v),
        ]
    )
    coef, _, _, _ = np.linalg.lstsq(X, y_v, rcond=None)
    predicted_tide_and_trend = X @ coef
    residual = y_v - predicted_tide_and_trend

    # 2. Robust MAD spike/outlier QC (single-sample spike vs sustained wave)
    med = float(np.median(residual))
    mad = float(np.median(np.abs(residual - med)))
    sigma_est = max(1.4826 * mad, 1e-6)
    outlier_mask = np.abs(residual - med) > outlier_mad_sigma * sigma_est
    # Require >= 2 consecutive points exceeding threshold for a wave arrival candidate (filters isolated 1-pt spikes)
    exceed = np.abs(residual) >= anomaly_threshold_m
    arrival_candidate_t: float | None = None
    for i in range(len(exceed) - 1):
        if exceed[i] and exceed[i + 1]:
            arrival_candidate_t = float(t[valid_mask][i])
            break

    return {
        "status": "OFFLINE_REPLAY_QC_COMPLETE",
        "total_samples": n,
        "valid_samples": int(np.count_nonzero(valid_mask)),
        "missing_count": missing_count,
        "gap_count": gap_count,
        "median_sampling_interval_s": round(median_dt, 2),
        "outlier_spike_count": int(np.count_nonzero(outlier_mask)),
        "max_positive_residual_m": round(float(np.max(residual)), 4),
        "min_negative_residual_m": round(float(np.min(residual)), 4),
        "negative_withdrawals_preserved": True,
        "wave_arrival_candidate_s": arrival_candidate_t,
        "candidate_classification": (
            "ALGORITHMIC_WAVE_CANDIDATE_UNCONFIRMED"
            if arrival_candidate_t is not None
            else "NO_CANDIDATE_ABOVE_THRESHOLD"
        ),
        "algorithmic_candidate_is_confirmed_tsunami": False,
        "calibrated_detection_performance_claimed": False,
        "false_alarm_rate_calibrated": False,
    }
