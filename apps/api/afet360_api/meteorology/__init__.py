"""AFET360 MET-0 Türkiye National Meteorological Hazards Intelligence foundation.

Read-only scientific taxonomy, contracts, source registry, variable registry,
capabilities, and readiness evaluation. Complements (does not replace or break)
the existing Phase 2B Muğla pilot `/api/v1/weather/*` operational endpoints.
"""

from .capabilities import (
    get_climatology_definitions,
    get_forecast_status,
    get_geography_overview,
    get_meteorology_capabilities,
    get_model_status,
)
from .routes import router
from .scientific_readiness import evaluate_meteorology_readiness
from .source_registry import METEOROLOGY_SOURCES, evaluate_source_ingestion_gate
from .taxonomy import (
    CROSS_HAZARD_RELATIONS,
    METEOROLOGICAL_CONCEPTS,
    METEOROLOGICAL_TAXONOMY,
    MeteorologicalConceptType,
    MeteorologicalHazardType,
)
from .variable_registry import METEOROLOGY_VARIABLES

__all__ = [
    "CROSS_HAZARD_RELATIONS",
    "METEOROLOGICAL_CONCEPTS",
    "METEOROLOGICAL_TAXONOMY",
    "METEOROLOGY_SOURCES",
    "METEOROLOGY_VARIABLES",
    "MeteorologicalConceptType",
    "MeteorologicalHazardType",
    "evaluate_meteorology_readiness",
    "evaluate_source_ingestion_gate",
    "get_climatology_definitions",
    "get_forecast_status",
    "get_geography_overview",
    "get_meteorology_capabilities",
    "get_model_status",
    "router",
]
