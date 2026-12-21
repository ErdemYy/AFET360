"""DROUGHT-2R: Reusable Provider Known-Issue Registry & Rolling Affected-Window Propagation.

Guards ERA5-Land accumulated variables (including future DROUGHT-3 Group B/C/D variables)
against known upstream data errors such as ECMWF DR2_ERA5L_ACCUMULATION_202209_202402.
Separates accumulated flux variables from instantaneous/state variables.
"""

from __future__ import annotations

from typing import Any, Literal, Sequence

from pydantic import BaseModel, ConfigDict, Field


class ProviderKnownIssue(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    issue_id: str = Field(..., min_length=3)
    provider: str
    dataset_id: str
    affected_product_type: str
    affected_variables: tuple[str, ...]
    unaffected_state_variables: tuple[str, ...] = ()
    affected_period_start: str  # YYYY-MM
    affected_period_end: str  # YYYY-MM
    geographic_scope: str
    published_notice_url: str
    documentation_url: str
    verification_date: str
    issue_status: Literal[
        "PROVIDER_KNOWN_ISSUE_REVALIDATION_REQUIRED",
        "REPAIRED_AND_REVALIDATED",
        "WITHHELD_PROVIDER_DATA_ISSUE",
    ]
    replacement_product: str
    replacement_time_utc: str | None = None
    affected_asset_ids: tuple[str, ...] = ()
    corrected_asset_ids: tuple[str, ...] = ()
    repair_method: str
    repair_qc: str
    source_revision: str


ERA5_LAND_KNOWN_ACCUMULATION_ISSUE = ProviderKnownIssue(
    issue_id="DR2_ERA5L_ACCUMULATION_202209_202402",
    provider="ECMWF / Copernicus Climate Change Service (C3S)",
    dataset_id="reanalysis-era5-land-monthly-means",
    affected_product_type="monthly_averaged_reanalysis",
    affected_variables=(
        "total_precipitation",
        "tp",
        "surface_solar_radiation_downwards",
        "ssrd",
        "surface_net_solar_radiation",
        "ssr",
        "surface_net_thermal_radiation",
        "str",
        "total_evaporation",
        "e",
        "potential_evaporation",
        "pev",
        "surface_runoff",
        "sro",
        "sub_surface_runoff",
        "ssro",
    ),
    unaffected_state_variables=(
        "2m_temperature",
        "t2m",
        "2m_dewpoint_temperature",
        "d2m",
        "surface_pressure",
        "sp",
        "10m_u_component_of_wind",
        "10m_v_component_of_wind",
        "volumetric_soil_water_layer_1",
        "volumetric_soil_water_layer_2",
        "volumetric_soil_water_layer_3",
        "volumetric_soil_water_layer_4",
        "snow_depth",
        "snow_depth_water_equivalent",
    ),
    affected_period_start="2022-09",
    affected_period_end="2024-02",
    geographic_scope="GLOBAL",
    published_notice_url=(
        "https://forum.ecmwf.int/t/"
        "issue-affecting-era5-land-monthly-averaged-reanalysis-"
        "for-the-period-september-2022-to-february-2024/2370"
    ),
    documentation_url=(
        "https://confluence.ecmwf.int/spaces/CKB/pages/140385202/"
        "ERA5-Land+data+documentation"
    ),
    verification_date="2026-12-21",
    issue_status="PROVIDER_KNOWN_ISSUE_REVALIDATION_REQUIRED",
    replacement_product="monthly_averaged_reanalysis_by_hour_of_day",
    replacement_time_utc="00:00",
    affected_asset_ids=("era5_land_group_a_meteorological_2021_2025_eval",),
    corrected_asset_ids=(
        "era5l_tp_00utc_repair_2022_09_12",
        "era5l_tp_00utc_repair_2023_01_12",
        "era5l_tp_00utc_repair_2024_01_02",
    ),
    repair_method=(
        "Replace 2022-09..2024-02 (18 calendar months) using "
        "monthly_averaged_reanalysis_by_hour_of_day at 00:00 UTC "
        "(24-hour accumulated mean) while preserving the remaining 426 months read-only."
    ),
    repair_qc="Smoke parity on unaffected 2022-08 + bug confirmation on 2023-01 + 18-month SHA-256 & grid fingerprint check",
    source_revision="cds_era5_land_monthly_v2_repaired_2026_12",
)

PROVIDER_KNOWN_ISSUES_REGISTRY: tuple[ProviderKnownIssue, ...] = (
    ERA5_LAND_KNOWN_ACCUMULATION_ISSUE,
)


def _ym_to_str(ym: tuple[int, int]) -> str:
    return f"{ym[0]:04d}-{ym[1]:02d}"


class RepairEvidenceRecord(BaseModel):
    """Verified repair evidence required to clear a known provider data issue."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: str = Field(..., min_length=2)
    dataset_id: str = Field(..., min_length=3)
    product_type: str = Field(..., min_length=3)
    variable_id: str = Field(..., min_length=1)
    ym: str = Field(..., pattern=r"^\d{4}-(0[1-9]|1[0-2])$")
    time_utc: str = Field(..., pattern=r"^\d{2}:\d{2}$")
    sha256_hex: str = Field(..., pattern=r"^[0-9a-f]{64}$")
    canonical_manifest_id: str = Field(..., min_length=3)
    grid_fingerprint: str = Field(..., pattern=r"^[0-9a-f]{64}$")
    qa_result: Literal["PASS", "FAIL"]
    source_revision: str = Field(..., min_length=3)


_KNOWN_PRODUCT_TYPES: frozenset[str] = frozenset(
    {
        "monthly_averaged_reanalysis",
        "monthly_averaged_reanalysis_by_hour_of_day",
    }
)

_VARIABLE_CANONICAL_ALIASES: dict[str, str] = {
    "tp": "total_precipitation",
    "total_precipitation": "total_precipitation",
    "prcp": "total_precipitation",
    "ssrd": "surface_solar_radiation_downwards",
    "surface_solar_radiation_downwards": "surface_solar_radiation_downwards",
    "ssr": "surface_net_solar_radiation",
    "surface_net_solar_radiation": "surface_net_solar_radiation",
    "str": "surface_net_thermal_radiation",
    "surface_net_thermal_radiation": "surface_net_thermal_radiation",
    "e": "total_evaporation",
    "total_evaporation": "total_evaporation",
    "pev": "potential_evaporation",
    "potential_evaporation": "potential_evaporation",
    "sro": "surface_runoff",
    "surface_runoff": "surface_runoff",
    "ssro": "sub_surface_runoff",
    "sub_surface_runoff": "sub_surface_runoff",
    "t2m": "2m_temperature",
    "2m_temperature": "2m_temperature",
    "d2m": "2m_dewpoint_temperature",
    "2m_dewpoint_temperature": "2m_dewpoint_temperature",
    "sp": "surface_pressure",
    "surface_pressure": "surface_pressure",
    "u10": "10m_u_component_of_wind",
    "10m_u_component_of_wind": "10m_u_component_of_wind",
    "v10": "10m_v_component_of_wind",
    "10m_v_component_of_wind": "10m_v_component_of_wind",
    "swvl1": "volumetric_soil_water_layer_1",
    "volumetric_soil_water_layer_1": "volumetric_soil_water_layer_1",
    "swvl2": "volumetric_soil_water_layer_2",
    "volumetric_soil_water_layer_2": "volumetric_soil_water_layer_2",
    "swvl3": "volumetric_soil_water_layer_3",
    "volumetric_soil_water_layer_3": "volumetric_soil_water_layer_3",
    "swvl4": "volumetric_soil_water_layer_4",
    "volumetric_soil_water_layer_4": "volumetric_soil_water_layer_4",
    "sd": "snow_depth_water_equivalent",
    "snow_depth_water_equivalent": "snow_depth_water_equivalent",
    "sde": "snow_depth",
    "snow_depth": "snow_depth",
}


def check_known_provider_issues(
    *,
    dataset_id: str,
    product_type: str,
    variable: str,
    ym_list: Sequence[tuple[int, int]],
    repaired_ym: set[tuple[int, int]] | None = None,
    repair_evidence: Sequence[RepairEvidenceRecord] | None = None,
    issues: Sequence[ProviderKnownIssue] = PROVIDER_KNOWN_ISSUES_REGISTRY,
) -> dict[str, Any]:
    """Evaluate whether a dataset/product/variable/time-range overlaps any known provider issue.

    Fail-closed on unknown product_type or unknown variable alias.
    A bare date in repaired_ym WITHOUT verified RepairEvidenceRecord does NOT clear an issue.
    """
    if product_type not in _KNOWN_PRODUCT_TYPES:
        return {
            "status": "UNKNOWN_PRODUCT_TYPE_BLOCKED",
            "matched_issue_ids": [],
            "affected_unrepaired_count": len(ym_list),
            "affected_repaired_count": 0,
            "affected_unrepaired_ym": [_ym_to_str(y) for y in ym_list],
            "affected_repaired_ym": [],
            "unverified_bare_repaired_ym": [],
            "eligible_for_spi_evaluation": False,
        }

    norm_var = _VARIABLE_CANONICAL_ALIASES.get(variable.strip().lower())
    if norm_var is None:
        return {
            "status": "UNKNOWN_VARIABLE_ALIAS_BLOCKED",
            "matched_issue_ids": [],
            "affected_unrepaired_count": len(ym_list),
            "affected_repaired_count": 0,
            "affected_unrepaired_ym": [_ym_to_str(y) for y in ym_list],
            "affected_repaired_ym": [],
            "unverified_bare_repaired_ym": [],
            "eligible_for_spi_evaluation": False,
        }

    evidence_by_ym: dict[str, RepairEvidenceRecord] = {}
    if repair_evidence is not None:
        for ev in repair_evidence:
            ev_var = _VARIABLE_CANONICAL_ALIASES.get(ev.variable_id.strip().lower())
            if ev_var != norm_var:
                continue
            if ev.ym in evidence_by_ym:
                raise ValueError(
                    f"Duplicate repair evidence month '{ev.ym}' for variable '{norm_var}'."
                )
            evidence_by_ym[ev.ym] = ev

    matched_issues: list[str] = []
    affected_unrepaired: list[tuple[int, int]] = []
    affected_repaired: list[tuple[int, int]] = []
    bare_unverified_ym: list[str] = []

    for issue in issues:
        if (
            issue.dataset_id != dataset_id
            or issue.affected_product_type != product_type
        ):
            continue
        if norm_var not in issue.affected_variables:
            continue
        for ym in ym_list:
            yms = _ym_to_str(ym)
            if issue.affected_period_start <= yms <= issue.affected_period_end:
                if issue.issue_id not in matched_issues:
                    matched_issues.append(issue.issue_id)
                ev_rec = evidence_by_ym.get(yms)
                ev_valid = (
                    ev_rec is not None
                    and ev_rec.dataset_id == issue.dataset_id
                    and ev_rec.product_type == issue.replacement_product
                    and (
                        issue.replacement_time_utc is None
                        or ev_rec.time_utc == issue.replacement_time_utc
                    )
                    and ev_rec.qa_result == "PASS"
                )
                if ev_valid:
                    affected_repaired.append(ym)
                else:
                    if repaired_ym is not None and ym in repaired_ym:
                        bare_unverified_ym.append(yms)
                    affected_unrepaired.append(ym)

    if affected_unrepaired:
        status = (
            "UNVERIFIED_REPAIR_EVIDENCE_BLOCKED"
            if bare_unverified_ym
            else "WITHHELD_PROVIDER_DATA_ISSUE"
        )
    elif affected_repaired:
        status = "REPAIRED_AND_ELIGIBLE"
    else:
        status = "UNAFFECTED_ELIGIBLE"

    return {
        "status": status,
        "matched_issue_ids": matched_issues,
        "affected_unrepaired_count": len(affected_unrepaired),
        "affected_repaired_count": len(affected_repaired),
        "affected_unrepaired_ym": [_ym_to_str(y) for y in affected_unrepaired],
        "affected_repaired_ym": [_ym_to_str(y) for y in affected_repaired],
        "unverified_bare_repaired_ym": bare_unverified_ym,
        "eligible_for_spi_evaluation": len(affected_unrepaired) == 0,
    }


def compute_rolling_affected_window_propagation(
    ym_list: Sequence[tuple[int, int]],
    affected_ym: set[tuple[int, int]],
    window_months: int,
) -> list[dict[str, Any]]:
    """Compute exact affected_input_month_count for each rolling window ending at ym_list[t]."""
    if window_months <= 0:
        raise ValueError("window_months must be positive.")
    out: list[dict[str, Any]] = []
    n = len(ym_list)
    for t in range(n):
        if t < window_months - 1:
            out.append(
                {
                    "ym": _ym_to_str(ym_list[t]),
                    "window_months": window_months,
                    "affected_input_month_count": 0,
                    "window_complete": False,
                    "withhold_if_unrepaired": False,
                }
            )
            continue
        win_yms = ym_list[t - window_months + 1 : t + 1]
        aff_cnt = sum(1 for y in win_yms if y in affected_ym)
        out.append(
            {
                "ym": _ym_to_str(ym_list[t]),
                "window_months": window_months,
                "affected_input_month_count": aff_cnt,
                "window_complete": True,
                "withhold_if_unrepaired": aff_cnt > 0,
            }
        )
    return out
