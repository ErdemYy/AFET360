"""MET-0 Scientific Readiness Evaluator (fail-closed, transparent blockers)."""

from typing import Literal

from afet360_api.science.common import Contract, Text

from .source_registry import METEOROLOGY_SOURCES, evaluate_source_ingestion_gate


class ReadinessGateItem(Contract):
    gate_id: Text
    status: Literal[
        "READY_METADATA_ONLY",
        "NOT_STARTED",
        "BLOCKED",
        "INACTIVE",
        "NOT_AVAILABLE",
        "MODEL_NOT_TRAINED",
    ]
    rationale: str


class ScientificReadinessResponse(Contract):
    module: Literal["meteorology"] = "meteorology"
    phase: Literal["MET-0"] = "MET-0"
    overall_status: Literal["FOUNDATION_METADATA_ONLY_NOT_MODEL_READY"] = (
        "FOUNDATION_METADATA_ONLY_NOT_MODEL_READY"
    )
    model_status: Literal["MODEL_NOT_TRAINED"] = "MODEL_NOT_TRAINED"
    model_ready: Literal[False] = False
    national_geographic_scope: Literal["TUR_81_PROVINCES"] = "TUR_81_PROVINCES"
    validated_model_scope: Literal["NONE"] = "NONE"
    eligible_source_count: int
    blocked_source_count: int
    total_source_count: int
    gates: tuple[ReadinessGateItem, ...]
    scientific_invariants: tuple[str, ...]


def evaluate_meteorology_readiness() -> ScientificReadinessResponse:
    gate_results = [evaluate_source_ingestion_gate(s) for s in METEOROLOGY_SOURCES]
    eligible = sum(1 for g in gate_results if g["eligible"])
    blocked = len(gate_results) - eligible

    gates = (
        ReadinessGateItem(
            gate_id="MET0_TAXONOMY_AND_CONTRACTS",
            status="READY_METADATA_ONLY",
            rationale="19 hazard types, 13 concept separations, 26 variables, and 18 sources codified with strict fail-closed validation.",
        ),
        ReadinessGateItem(
            gate_id="MET1_NATIONAL_DATA_INFRASTRUCTURE",
            status="NOT_STARTED",
            rationale="No national bulk meteorological download performed in MET-0; awaits user approval of MET-1.",
        ),
        ReadinessGateItem(
            gate_id="MET2_HISTORICAL_SEVERE_WEATHER_INVENTORY",
            status="BLOCKED",
            rationale="MGM annual reports are aggregate summaries only; ESWD bulk (>25 reports) requires formal ESSL agreement; AFAD bulk rights UNVERIFIED.",
        ),
        ReadinessGateItem(
            gate_id="MET3_CLIMATOLOGY_1991_2020_BASELINE",
            status="NOT_STARTED",
            rationale="Candidate 1991-2020 WMO normal period and 16 ETCCDI/wind indices defined; baseline & thresholds remain unfrozen pending user approval.",
        ),
        ReadinessGateItem(
            gate_id="INDEPENDENT_STATION_VALIDATION_ARCHIVE",
            status="BLOCKED",
            rationale="MGM MEVBIS station archive is PURCHASE_REQUIRED; open NOAA GHCN-D/ISD station subset not yet ingested.",
        ),
        ReadinessGateItem(
            gate_id="STRICT_AS_OF_NWP_BACKTESTING",
            status="BLOCKED",
            rationale="ERA5 reanalysis is excluded from as-of forecast replay; multi-year archived NWP runs require verified per-cycle publication metadata.",
        ),
        ReadinessGateItem(
            gate_id="RADAR_LIGHTNING_TORNADO_HAIL_CAPABILITY",
            status="NOT_AVAILABLE",
            rationale="No authorized machine-accessible Turkish radar or lightning feed; CAPE/shear proxies cannot prove tornado/hail occurrence.",
        ),
        ReadinessGateItem(
            gate_id="OFFICIAL_WARNING_INTEGRATION",
            status="INACTIVE",
            rationale="MGM MeteoUYARI public web portal is not scraped; AFET360 never fabricates official warnings.",
        ),
        ReadinessGateItem(
            gate_id="STATISTICAL_EVT_AND_ML_MODELS",
            status="MODEL_NOT_TRAINED",
            rationale="No GEV/GPD return-level fit or ML training performed in MET-0; calibrated probabilities are NOT available.",
        ),
    )

    invariants = (
        "ERA5 and ERA5-Land are retrospective reanalyses, NOT station observations and NOT historical forecasts.",
        "Resampling coarse meteorological grids onto finer grids does not create new physical measurements.",
        "High CAPE or wind shear indicates convective environment only, NOT confirmed tornado or hail occurrence.",
        "Extreme precipitation is NOT observed flood water depth or deterministic landslide failure probability.",
        "Raw ensemble exceedance fraction is NOT automatically a calibrated probability.",
        "National 81-province geographic scope is strictly separated from scientifically validated model scope (NONE).",
    )

    return ScientificReadinessResponse(
        eligible_source_count=eligible,
        blocked_source_count=blocked,
        total_source_count=len(METEOROLOGY_SOURCES),
        gates=gates,
        scientific_invariants=invariants,
    )
