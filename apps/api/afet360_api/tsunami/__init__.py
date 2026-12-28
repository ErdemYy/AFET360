"""AFET360 Turkiye National Tsunami Research Module (TSUNAMI-0 Foundation).

Strict scientific separation:
- Historical event/observation != static coastal susceptibility != physics-based scenario
  != realtime event detection != observational wave confirmation != calibrated probabilistic
  forecast != official authority warning != exposure research.
- Immutable statuses: MODEL_NOT_TRAINED, NOT_MODEL_READY, NOT_CALIBRATED,
  forecast_active=False, operational_tsunami_forecast=False, official_tsunami_warning=False,
  official_tsunami_hazard_zone=False, official_evacuation_zone=False,
  validated_wave_propagation=False, validated_arrival_time_prediction=False,
  validated_inundation_prediction=False, casualty_prediction_active=False,
  building_damage_prediction_active=False, economic_loss_prediction_active=False.
- Zero writes, zero background downloaders, zero wave simulations in TSUNAMI-0.
"""

from __future__ import annotations

TSUNAMI_PHASE: str = "TSUNAMI-1"
TSUNAMI_SCHEMA_REVISION: str = "ts_0003_ts1_coastal_bathymetry"
TSUNAMI_DOWN_REVISION: str = "ts_0002_ts0r_hardening"

IMMUTABLE_TSUNAMI_STATUS: dict[str, object] = {
    "phase": TSUNAMI_PHASE,
    "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "model_status": "MODEL_NOT_TRAINED",
    "readiness_status": "NOT_MODEL_READY",
    "calibration_status": "NOT_CALIBRATED",
    "forecast_active": False,
    "operational_tsunami_forecast": False,
    "official_tsunami_warning": False,
    "official_tsunami_hazard_zone": False,
    "official_evacuation_zone": False,
    "validated_wave_propagation": False,
    "validated_arrival_time_prediction": False,
    "validated_inundation_prediction": False,
    "casualty_prediction_active": False,
    "building_damage_prediction_active": False,
    "economic_loss_prediction_active": False,
    "background_downloader_active": False,
    "is_calibrated_probability": False,
    "earthquake_exact_prediction_claimed": False,
    "tsunami_1_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "tsunami_2_status": "PLANNED_NOT_STARTED",
}

__all__ = [
    "IMMUTABLE_TSUNAMI_STATUS",
    "TSUNAMI_DOWN_REVISION",
    "TSUNAMI_PHASE",
    "TSUNAMI_SCHEMA_REVISION",
]
