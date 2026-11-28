"""Fail-closed 13-gate scientific dataset readiness evaluator (WF-4B-PREP)."""

from __future__ import annotations

from dataclasses import dataclass

from afet360_api.science.common import DataOrigin

from .contracts import (
    DatasetReadinessReport,
    ExperimentClass,
    ReadinessGateCheck,
    ReadinessVerdict,
)


@dataclass(frozen=True)
class ArchiveReadinessInputs:
    """Explicit external readiness inputs; defaults reflect current Phase 4A IN_PROGRESS state."""

    acquisition_packages_complete: bool = False
    archive_completeness_verified: bool = False
    source_checksums_valid: bool = False
    meteorology_coverage_complete: bool = False
    vegetation_coverage_complete: bool = False
    thermal_detection_coverage_complete: bool = True  # VIIRS 2018-2025 ready
    observation_mask_coverage_complete: bool = False  # 1.268 TiB multi-year coverage pending
    temporal_semantics_verified: bool = False
    publication_evidence_verified: bool = False  # GFS strict_as_of_eligible = 0
    licence_eligibility_verified: bool = True
    feature_quality_verified: bool = False
    label_eligibility_verified: bool = False
    split_and_leakage_verified: bool = False
    phase_4a_accepted: bool = False
    phase_4b_user_approved: bool = False


def evaluate_dataset_readiness(
    *,
    data_origin: DataOrigin,
    experiment_class: ExperimentClass,
    inputs: ArchiveReadinessInputs | None = None,
) -> DatasetReadinessReport:
    """Evaluate all 13 scientific readiness gates plus Phase 4A/4B governance approvals.

    - For `DataOrigin.SYNTHETIC`: returns `READY_SYNTHETIC_ONLY` with
      `real_dataset_generation_allowed = False`.
    - For any real data origin: fail-closed `BLOCKED` / `INSUFFICIENT_PUBLICATION_EVIDENCE` /
      `NOT_READY` unless every gate AND Phase 4A acceptance AND user Phase 4B approval are True.
      Completing 31 packages alone is NEVER sufficient without ledger & integrity verification.
    """
    state = inputs or ArchiveReadinessInputs()

    if data_origin == DataOrigin.SYNTHETIC:
        gates = (
            ReadinessGateCheck(
                gate_id="SYNTHETIC_ISOLATION",
                status="PASS",
                reason="Data origin is explicitly SYNTHETIC; isolated from real scientific archive.",
            ),
            ReadinessGateCheck(
                gate_id="REAL_DATASET_EXPORT_GUARD",
                status="BLOCKED",
                reason="Real wildfire dataset export remains fail-closed during WF-4B-PREP.",
            ),
        )
        return DatasetReadinessReport(
            data_origin=data_origin,
            experiment_class=experiment_class,
            verdict=ReadinessVerdict.READY_SYNTHETIC_ONLY,
            real_dataset_generation_allowed=False,
            phase_4a_accepted=state.phase_4a_accepted,
            phase_4b_user_approved=state.phase_4b_user_approved,
            gates=gates,
            blockers=(
                "WF-4B-PREP permits synthetic fixture validation only; real Phase 4B is NOT_STARTED.",
            ),
        )

    gate_specs = (
        ("G01_ACQUISITION_PACKAGES", state.acquisition_packages_complete, "31-package acquisition not yet accepted/complete"),
        ("G02_ARCHIVE_COMPLETENESS", state.archive_completeness_verified, "Scientific archive completeness audit pending"),
        ("G03_SOURCE_CHECKSUMS", state.source_checksums_valid, "End-to-end source checksum verification pending"),
        ("G04_METEOROLOGY_COVERAGE", state.meteorology_coverage_complete, "Multi-year Open-Meteo ERA5 / CDS ERA5-Land incomplete"),
        ("G05_VEGETATION_COVERAGE", state.vegetation_coverage_complete, "VNP13A1 2021-2025 streaming incomplete"),
        ("G06_THERMAL_COVERAGE", state.thermal_detection_coverage_complete, "VIIRS thermal detection archive verified"),
        ("G07_OBSERVATION_MASK_COVERAGE", state.observation_mask_coverage_complete, "Multi-year VIIRS swath coverage ledger not acquired"),
        ("G08_TEMPORAL_SEMANTICS", state.temporal_semantics_verified, "Temporal semantics verification across full archive pending"),
        ("G09_LICENCE_ELIGIBILITY", state.licence_eligibility_verified, "Source licences verified"),
        ("G10_FEATURE_QUALITY", state.feature_quality_verified, "Real feature quality audit pending"),
        ("G11_LABEL_ELIGIBILITY", state.label_eligibility_verified, "Real label eligibility ledger pending (0 real negative labels)"),
        ("G12_SPLIT_AND_LEAKAGE", state.split_and_leakage_verified, "Real chronological/spatial split audit pending"),
        ("G13_GOVERNANCE_APPROVAL", state.phase_4a_accepted and state.phase_4b_user_approved, "Phase 4A acceptance and explicit user Phase 4B approval required"),
    )

    gates_list: list[ReadinessGateCheck] = []
    blockers: list[str] = []
    for gid, ok, desc in gate_specs:
        gates_list.append(
            ReadinessGateCheck(
                gate_id=gid,
                status="PASS" if ok else "BLOCKED",
                reason="Verified" if ok else desc,
            )
        )
        if not ok:
            blockers.append(f"{gid}: {desc}")

    if experiment_class == ExperimentClass.STRICT_AS_OF_FORECAST_RESEARCH and not state.publication_evidence_verified:
        gates_list.append(
            ReadinessGateCheck(
                gate_id="G14_STRICT_AS_OF_PUBLICATION_EVIDENCE",
                status="BLOCKED",
                reason="strict_as_of_eligible=false (GFS S3 Last-Modified is not cryptographic publication proof)",
            )
        )
        blockers.append("G14_STRICT_AS_OF_PUBLICATION_EVIDENCE: strict_as_of_eligible=false")
        return DatasetReadinessReport(
            data_origin=data_origin,
            experiment_class=experiment_class,
            verdict=ReadinessVerdict.INSUFFICIENT_PUBLICATION_EVIDENCE,
            real_dataset_generation_allowed=False,
            phase_4a_accepted=state.phase_4a_accepted,
            phase_4b_user_approved=state.phase_4b_user_approved,
            gates=tuple(gates_list),
            blockers=tuple(blockers),
        )

    if blockers:
        verdict = (
            ReadinessVerdict.BLOCKED
            if not (state.phase_4a_accepted and state.phase_4b_user_approved)
            else ReadinessVerdict.NOT_READY
        )
        return DatasetReadinessReport(
            data_origin=data_origin,
            experiment_class=experiment_class,
            verdict=verdict,
            real_dataset_generation_allowed=False,
            phase_4a_accepted=state.phase_4a_accepted,
            phase_4b_user_approved=state.phase_4b_user_approved,
            gates=tuple(gates_list),
            blockers=tuple(blockers),
        )

    return DatasetReadinessReport(
        data_origin=data_origin,
        experiment_class=experiment_class,
        verdict=ReadinessVerdict.READY_FOR_APPROVED_PHASE_4B,
        real_dataset_generation_allowed=True,
        phase_4a_accepted=True,
        phase_4b_user_approved=True,
        gates=tuple(gates_list),
        blockers=(),
    )
