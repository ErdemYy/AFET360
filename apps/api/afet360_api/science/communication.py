from typing import Literal
from uuid import UUID

from .common import Contract, EvidenceClassification, HazardType, Reference, Text, TimeWindow, UtcTime
from .research import PredictionStatus
from .spatial import SpatialCoverage


class Scenario(Contract):
    id: UUID
    hazard_type: HazardType
    spatial_domain: SpatialCoverage
    assumptions: tuple[Text, ...]
    input_refs: tuple[UUID, ...]


class SimulationRun(Contract):
    id: UUID
    scenario_id: UUID
    created_at: UtcTime
    output_ref: Reference | None = None
    evidence: Literal[EvidenceClassification.SIMULATION_OUTPUT] = EvidenceClassification.SIMULATION_OUTPUT


class HazardForecast(TimeWindow):
    id: UUID
    hazard_type: HazardType
    prediction_id: UUID
    status: PredictionStatus


class RiskAssessment(Contract):
    id: UUID
    hazard_forecast_id: UUID
    exposure_ref: Reference | None = None
    vulnerability_ref: Reference | None = None
    status: PredictionStatus


class OfficialAlert(TimeWindow):
    id: UUID
    authority: Text
    original_id: Text
    origin_url: Reference
    original_text: Reference
    evidence: Literal[EvidenceClassification.OFFICIAL_ALERT] = EvidenceClassification.OFFICIAL_ALERT


class ResearchAdvisory(TimeWindow):
    id: UUID
    prediction_id: UUID
    summary: Reference
    evidence: Literal[EvidenceClassification.RESEARCH_ADVISORY] = EvidenceClassification.RESEARCH_ADVISORY
