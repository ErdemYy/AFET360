"""Read-only MET-0 Meteorology API endpoints (`/api/v1/meteorology/*`).

Serves deterministic, versioned scientific registries and readiness contracts.
Does NOT alter or replace the existing Phase 2B `/api/v1/weather/*` pilot API.
"""

from typing import Literal

from fastapi import APIRouter, Query

from afet360_api.science.common import Contract, DataOrigin

from .capabilities import (
    ClimatologyDefinitionsResponse,
    ForecastStatusResponse,
    MeteorologyCapabilitiesResponse,
    ModelStatusResponse,
    get_climatology_definitions,
    get_forecast_status,
    get_geography_overview,
    get_meteorology_capabilities,
    get_model_status,
)
from .contracts import NationalGeographyOverview
from .scientific_readiness import (
    ScientificReadinessResponse,
    evaluate_meteorology_readiness,
)
from .source_registry import (
    METEOROLOGY_SOURCES,
    MeteorologySourceEntry,
    evaluate_source_ingestion_gate,
)
from .taxonomy import (
    CROSS_HAZARD_RELATIONS,
    METEOROLOGICAL_CONCEPTS,
    METEOROLOGICAL_TAXONOMY,
    CrossHazardRelationContract,
    HazardTaxonomyEntry,
    MeteorologicalConceptDefinition,
)
from .variable_registry import METEOROLOGY_VARIABLES, MeteorologicalVariableEntry

router = APIRouter(
    prefix="/api/v1/meteorology",
    tags=["Meteorology"],
)


class TaxonomyResponse(Contract):
    taxonomy_version: Literal["met0.taxonomy.v1"] = "met0.taxonomy.v1"
    hazard_count: int
    concept_count: int
    cross_hazard_relation_count: int
    hazards: tuple[HazardTaxonomyEntry, ...]
    concepts: tuple[MeteorologicalConceptDefinition, ...]
    cross_hazard_relations: tuple[CrossHazardRelationContract, ...]


class SourceRegistryItemWithGate(Contract):
    source: MeteorologySourceEntry
    ingestion_gate: dict[str, object]


class SourcesResponse(Contract):
    registry_version: Literal["met0.sources.v1"] = "met0.sources.v1"
    fail_closed_policy: Literal[True] = True
    total_count: int
    eligible_count: int
    blocked_count: int
    items: tuple[SourceRegistryItemWithGate, ...]


class VariablesResponse(Contract):
    registry_version: Literal["met0.variables.v1"] = "met0.variables.v1"
    total_count: int
    items: tuple[MeteorologicalVariableEntry, ...]


@router.get("/capabilities", response_model=MeteorologyCapabilitiesResponse)
async def capabilities() -> MeteorologyCapabilitiesResponse:
    return get_meteorology_capabilities()


@router.get("/taxonomy", response_model=TaxonomyResponse)
async def taxonomy() -> TaxonomyResponse:
    return TaxonomyResponse(
        hazard_count=len(METEOROLOGICAL_TAXONOMY),
        concept_count=len(METEOROLOGICAL_CONCEPTS),
        cross_hazard_relation_count=len(CROSS_HAZARD_RELATIONS),
        hazards=METEOROLOGICAL_TAXONOMY,
        concepts=METEOROLOGICAL_CONCEPTS,
        cross_hazard_relations=CROSS_HAZARD_RELATIONS,
    )


@router.get("/sources", response_model=SourcesResponse)
async def sources(
    origin: DataOrigin | None = Query(default=None),
    eligible_only: bool = Query(default=False),
) -> SourcesResponse:
    filtered = [
        entry
        for entry in METEOROLOGY_SOURCES
        if (origin is None or entry.data_origin == origin)
        and (not eligible_only or entry.production_ingestion_eligible)
    ]
    items = tuple(
        SourceRegistryItemWithGate(
            source=entry,
            ingestion_gate=evaluate_source_ingestion_gate(entry),
        )
        for entry in filtered
    )
    eligible_count = sum(
        1 for item in items if item.source.production_ingestion_eligible
    )
    return SourcesResponse(
        total_count=len(items),
        eligible_count=eligible_count,
        blocked_count=len(items) - eligible_count,
        items=items,
    )


@router.get("/variables", response_model=VariablesResponse)
async def variables(
    vertical_level: str | None = Query(default=None, max_length=64),
) -> VariablesResponse:
    filtered = [
        entry
        for entry in METEOROLOGY_VARIABLES
        if vertical_level is None
        or vertical_level.lower() in entry.vertical_level.lower()
    ]
    return VariablesResponse(
        total_count=len(filtered),
        items=tuple(filtered),
    )


@router.get("/scientific-readiness", response_model=ScientificReadinessResponse)
async def scientific_readiness() -> ScientificReadinessResponse:
    return evaluate_meteorology_readiness()


@router.get("/geography/overview", response_model=NationalGeographyOverview)
async def geography_overview() -> NationalGeographyOverview:
    return get_geography_overview()


@router.get("/climatology/definitions", response_model=ClimatologyDefinitionsResponse)
async def climatology_definitions() -> ClimatologyDefinitionsResponse:
    return get_climatology_definitions()


@router.get("/forecast-status", response_model=ForecastStatusResponse)
async def forecast_status() -> ForecastStatusResponse:
    return get_forecast_status()


@router.get("/model-status", response_model=ModelStatusResponse)
async def model_status() -> ModelStatusResponse:
    return get_model_status()
