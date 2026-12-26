"""AFET360 AVALANCHE-0: Turkiye National Avalanche Research Module Foundation.

Scientific foundation, strict contracts, fail-closed source registry, variable & method
registries, geographic domain taxonomy, canonical historical event contract, and
read-only API endpoints. Zero live forecasting, zero operational warning, zero ML
training, and zero frontend modifications.
"""

from __future__ import annotations

AVALANCHE_MODULE_VERSION: str = "av0r.foundation.v2"
AVALANCHE_PHASE: str = "AVALANCHE-0R"
AVALANCHE_SCHEMA_REVISION: str = "av_0001_foundation"
AVALANCHE_DOWN_REVISION: str = "dr_0010_forecast_verification"

IMMUTABLE_AVALANCHE_STATUS: dict[str, object] = {
    "phase": AVALANCHE_PHASE,
    "module_version": AVALANCHE_MODULE_VERSION,
    "schema_revision": AVALANCHE_SCHEMA_REVISION,
    "review_status": "REVIEW_REQUIRED_WITH_LIMITATIONS",
    "model_status": "MODEL_NOT_TRAINED",
    "readiness_status": "NOT_MODEL_READY",
    "calibration_status": "NOT_CALIBRATED",
    "official_avalanche_warning": False,
    "operational_avalanche_forecast": False,
    "forecast_active": False,
    "is_calibrated_probability": False,
    "background_downloader_active": False,
    "auto_acquisition_enabled": False,
}

__all__ = [
    "AVALANCHE_DOWN_REVISION",
    "AVALANCHE_MODULE_VERSION",
    "AVALANCHE_PHASE",
    "AVALANCHE_SCHEMA_REVISION",
    "IMMUTABLE_AVALANCHE_STATUS",
]
