"""AFET360 LIVE-0: National Multi-Hazard Live Data Acquisition Foundation.

Strictly read-only/opt-in foundation with `live_scheduler_active=False`,
`forecast_active=False`, `official_warning=False`, `MODEL_NOT_TRAINED`,
`NOT_MODEL_READY`, and `NOT_CALIBRATED` preserved across all modules.
"""

from .scheduler import LIVE_SCHEDULER_ACTIVE
from .source_registry import LIVE_SOURCE_REGISTRY
from .temporal import TemporalScientificEnvelope

__all__ = [
    "LIVE_SCHEDULER_ACTIVE",
    "LIVE_SOURCE_REGISTRY",
    "TemporalScientificEnvelope",
]
