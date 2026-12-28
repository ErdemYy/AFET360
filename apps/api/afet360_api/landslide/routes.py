"""Read-only FastAPI routes for AFET360 Landslide Intelligence (LS-0).

All endpoints under `/api/v1/landslide/*` are strictly read-only metadata and
scientific foundation endpoints. No database writes, no outbound network calls,
no active forecasts, and no official warnings are emitted.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from ..science.common import DataOrigin
from .capabilities import (
    SCIENTIFIC_BOUNDARIES,
    get_landslide_capabilities,
    get_landslide_model_status,
    get_scientific_readiness,
)
from .contracts import (
    AcquisitionStatus,
    CapabilityState,
    LandslideConceptClass,
    LandslideEnvelope,
)
from .geography import get_national_geography_overview
from .geography_routes import geo_router
from .inventory_routes import inv_router
from .source_registry import list_landslide_sources
from .taxonomy import get_landslide_taxonomy
from .terrain_routes import terrain_router
from .trigger_routes import trigger_router

router = APIRouter(prefix="/api/v1/landslide", tags=["landslide"])
router.include_router(geo_router, prefix="")
router.include_router(inv_router, prefix="")
router.include_router(terrain_router, prefix="")
router.include_router(trigger_router, prefix="")


def _now() -> datetime:
    return datetime.now(UTC)


@router.get("/capabilities", response_model=LandslideEnvelope)
async def landslide_capabilities() -> LandslideEnvelope:
    items = get_landslide_capabilities()
    return LandslideEnvelope(
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=len(items),
        data=items,
    )


@router.get("/sources", response_model=LandslideEnvelope)
async def landslide_sources(
    scope: Annotated[
        Literal["TURKEY_NATIONAL", "TURKEY_REGIONAL", "INTERNATIONAL"] | None,
        Query(description="Filter by source geographic scope"),
    ] = None,
    acquisition_status: Annotated[
        AcquisitionStatus | None,
        Query(description="Filter by acquisition / governance status"),
    ] = None,
    eligible_only: Annotated[
        bool,
        Query(
            description="Return only sources currently eligible for production ingestion"
        ),
    ] = False,
) -> LandslideEnvelope:
    items = list_landslide_sources(
        scope=scope,
        acquisition_status=acquisition_status,
        eligible_only=eligible_only,
    )
    return LandslideEnvelope(
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=(
            "Metadata-only source registry; no bulk landslide data has been ingested in LS-0.",
            "Sources marked LICENSE_REVIEW_REQUIRED, AUTH_REQUIRED, PURCHASE_REQUIRED, or NO_TURKEY_COVERAGE fail closed.",
            "Open international catalogs (e.g., NASA COOLR) are NOT complete substitutes for national Turkish inventories.",
        ),
        record_count=len(items),
        data=items,
    )


@router.get("/taxonomy", response_model=LandslideEnvelope)
async def landslide_taxonomy() -> LandslideEnvelope:
    catalog = get_landslide_taxonomy()
    return LandslideEnvelope(
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.AVAILABLE,
        generated_at=_now(),
        limitations=(
            "Raw provider terminology must be preserved alongside normalized taxonomy codes.",
            "No movement type, material class, activity state, or trigger may be assigned without provenance evidence.",
        ),
        record_count=(
            len(catalog.movement_types)
            + len(catalog.material_classes)
            + len(catalog.activity_states)
            + len(catalog.trigger_types)
        ),
        data=catalog,
    )


@router.get("/scientific-readiness", response_model=LandslideEnvelope)
async def landslide_scientific_readiness() -> LandslideEnvelope:
    report = get_scientific_readiness()
    return LandslideEnvelope(
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=len(report.dimensions),
        data=report,
    )


@router.get("/geography/overview", response_model=LandslideEnvelope)
async def landslide_geography_overview() -> LandslideEnvelope:
    overview = get_national_geography_overview()
    return LandslideEnvelope(
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.METADATA_FOUNDATION,
        capability_state=CapabilityState.RESEARCH_ONLY,
        generated_at=_now(),
        limitations=(
            "National geographic scope (81 provinces) is NOT equivalent to nationally validated model coverage.",
            "All pilot regions, spatial units, and geographic holdout proposals remain CANDIDATE_PENDING_USER_APPROVAL.",
            "Muğla 5 km / 10 km wildfire grids and single-zone EPSG:32635 are NOT valid for national landslide susceptibility modeling.",
        ),
        record_count=len(overview.pilot_region_candidates),
        data=overview,
    )


@router.get("/model-status", response_model=LandslideEnvelope)
async def landslide_model_status() -> LandslideEnvelope:
    status = get_landslide_model_status()
    return LandslideEnvelope(
        data_origin=DataOrigin.DERIVED,
        concept_class=LandslideConceptClass.LANDSLIDE_SUSCEPTIBILITY,
        capability_state=CapabilityState.MODEL_NOT_TRAINED,
        generated_at=_now(),
        limitations=SCIENTIFIC_BOUNDARIES,
        record_count=0,
        data=status,
    )
