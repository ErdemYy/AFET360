"""AFET360 Turkiye National Avalanche Research Module (AVALANCHE-2).

Strict scientific separation:
- Static avalanche susceptibility != dynamic hazard != active probability != observed event != official warning.
- Immutable statuses: MODEL_NOT_TRAINED, NOT_MODEL_READY, NOT_CALIBRATED,
  official_avalanche_warning=False, operational_avalanche_forecast=False, forecast_active=False.
- Zero writes, zero background downloaders, zero ML training in AV-2.
"""

from __future__ import annotations

AVALANCHE_PHASE: str = "AVALANCHE-8"
AVALANCHE_SCHEMA_REVISION: str = "av_0009_model_verification"
AVALANCHE_DOWN_REVISION: str = "av_0008_exposure_research"

IMMUTABLE_AVALANCHE_STATUS: dict[str, object] = {
    "phase": AVALANCHE_PHASE,
    "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "model_status": "MODEL_NOT_TRAINED",
    "readiness_status": "NOT_MODEL_READY",
    "calibration_status": "NOT_CALIBRATED",
    "official_avalanche_warning": False,
    "operational_avalanche_forecast": False,
    "official_avalanche_hazard_zone": False,
    "validated_runout_prediction": False,
    "official_evacuation_zone": False,
    "casualty_prediction_active": False,
    "building_damage_prediction_active": False,
    "economic_loss_prediction_active": False,
    "attribution_claim": False,
    "forecast_active": False,
    "is_calibrated_probability": False,
    "background_downloader_active": False,
    "snowpack_stability_validated": False,
    "weak_layer_observed": False,
    "actual_wind_loading_validated": False,
    "dynamic_trigger_indicator_is_event_probability": False,
    "observed_snow_cover_is_avalanche_probability": False,
    "pra_is_research_candidate_only": True,
    "static_susceptibility_is_not_event_probability": True,
}

__all__ = [
    "AVALANCHE_DOWN_REVISION",
    "AVALANCHE_PHASE",
    "AVALANCHE_SCHEMA_REVISION",
    "IMMUTABLE_AVALANCHE_STATUS",
]
