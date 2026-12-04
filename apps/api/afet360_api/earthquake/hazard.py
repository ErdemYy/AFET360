"""EQ-6 Probabilistic Seismic Hazard Metadata & Ground-Motion Scenario Research Engine.

Strict scientific boundaries:
- Strictly separates earthquake occurrence probability, ground-motion exceedance probability,
  seismic hazard, exposure, vulnerability, and seismic risk.
- NEVER fabricates a national PSHA hazard map from catalogue/fault proximity alone.
- NEVER substitutes epicentral distance for Joyner-Boore distance (R_JB) or rupture distance (R_rup).
- Reference rock scenarios (Vs30=800 m/s) are NOT measured PGA and NOT building/parcel safety ratings.
- Strict TLS preserved; hazard.efehr.org remains BLOCKED_TLS_CHAIN; ESHM20 verified via official DataCite DOI.
"""

from __future__ import annotations

import hashlib
import math
from typing import Literal
from uuid import UUID, uuid5

from pydantic import Field, StrictBool, StrictStr

from afet360_api.science.common import Contract, ScientificNumber

_EQ6_HAZARD_NS = UUID("36000000-0000-4000-8000-00000000006a")

EQ6_GMM_VERSION = "eq6.gmm.akkar_sandikkaya_bommer_2014_rjb.v1"
EQ6_HAZARD_VERSION = "eq6.hazard.eshm20_metadata.v1"

# Akkar, Sandikkaya & Bommer (2014), Bull. Earthquake Eng. 12:359-387, Table 4 (PGA, R_JB, units: g)
# Published functional form:
#   ln(Y_ref) = a1 + a2*(M - c1) + a3*(8.5 - M)^2 + [a4 + a5*(M - c1)] * ln(sqrt(R_JB^2 + a6^2))
#               + a8 * F_N + a9 * F_R   (for M <= c1; for M > c1, a2 -> a7)
# Applicability: 4.0 <= Mw <= 7.6, 0 <= R_JB <= 200 km, 150 <= Vs30 <= 1200 m/s.
_ASB14_PGA_RJB = {
    "a1": 3.26685,
    "a2": 0.00290,
    "a3": -0.04846,
    "a4": -1.47904,
    "a5": 0.25290,
    "a6": 7.50000,
    "a7": -0.50960,
    "a8": -0.10910,  # Normal faulting
    "a9": 0.09370,   # Reverse faulting
    "c1": 6.75,
    "v_ref": 750.0,
    "b1": -0.4200,   # Linear site amplification coefficient for Vs30 <= v_con
    "v_con": 750.0,
    "tau": 0.3264,   # Between-event (inter-event) std dev in ln units
    "phi": 0.5940,   # Within-event (intra-event) std dev in ln units
}


# ---------------------------------------------------------------------------
# EQ-6 Hazard & Ground-Motion Domain Contracts (Sections 27-33)
# ---------------------------------------------------------------------------


class SeismicHazardDataset(Contract):
    dataset_id: UUID
    dataset_key: StrictStr
    title: StrictStr
    doi: StrictStr
    publisher: StrictStr
    release_year: int
    license_spdx: StrictStr
    license_url: StrictStr
    attribution: StrictStr
    source_url: StrictStr
    access_verification_status: Literal[
        "METADATA_VERIFIED_STRICT_TLS", "BLOCKED_TLS_CHAIN", "BLOCKED_RIGHTS"
    ]
    spatial_coverage: StrictStr
    intensity_measure_types: tuple[StrictStr, ...]
    reference_site_condition: StrictStr
    return_periods_years: tuple[int, ...]
    exceedance_probabilities_50yr: tuple[ScientificNumber, ...]
    unit: StrictStr
    raster_downloaded: StrictBool = False
    limitations: StrictStr
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


class HazardCurveMetadata(Contract):
    curve_id: UUID
    dataset_key: StrictStr
    aoi_code: StrictStr
    intensity_measure_type: Literal["PGA", "PGV", "SA_0_2S", "SA_1_0S"]
    unit: Literal["g", "cm/s"]
    reference_vs30_m_s: ScientificNumber
    return_period_years: int = Field(gt=0)
    exceedance_probability_50yr: ScientificNumber = Field(gt=0.0, le=1.0)
    data_status: Literal["METADATA_CONTRACT_ONLY_NO_FABRICATED_PSHA"] = (
        "METADATA_CONTRACT_ONLY_NO_FABRICATED_PSHA"
    )
    concept_separation_note: StrictStr = (
        "Ground-motion exceedance probability (seismic hazard) is strictly distinct from "
        "earthquake occurrence probability, exposure, vulnerability, and seismic risk."
    )
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


class GroundMotionEstimate(Contract):
    site_label: StrictStr
    distance_km: ScientificNumber = Field(ge=0.0)
    distance_metric: Literal["R_JB_KM", "R_RUP_KM", "R_EPI_KM"]
    vs30_m_s: ScientificNumber = Field(gt=0.0)
    site_condition_label: StrictStr
    median_pga_g: ScientificNumber | None = None
    p16_pga_g: ScientificNumber | None = None
    p84_pga_g: ScientificNumber | None = None
    tau_ln: ScientificNumber | None = None
    phi_ln: ScientificNumber | None = None
    sigma_total_ln: ScientificNumber | None = None
    unit: Literal["g"] = "g"
    applicability_status: Literal[
        "APPLICABLE",
        "INSUFFICIENT_GROUND_MOTION_INPUTS",
        "OUT_OF_APPLICABILITY_RANGE",
    ]
    note: StrictStr


class GroundMotionScenario(Contract):
    scenario_id: UUID
    scenario_key: StrictStr
    reference_event_label: StrictStr
    source_provenance: StrictStr
    gmm_version: StrictStr = EQ6_GMM_VERSION
    moment_magnitude_mw: ScientificNumber
    style_of_faulting: Literal["NORMAL", "REVERSE", "STRIKE_SLIP"]
    rupture_geometry_verified: StrictBool
    is_illustrative_parametric_distances: StrictBool = False
    distance_metric_required: Literal["R_JB_KM"] = "R_JB_KM"
    reference_vs30_m_s: ScientificNumber
    estimates: tuple[GroundMotionEstimate, ...]
    scientific_status: Literal[
        "REFERENCE_ROCK_SCENARIO",
        "ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO",
        "INSUFFICIENT_GROUND_MOTION_INPUTS",
        "OUT_OF_APPLICABILITY_RANGE",
    ]
    input_checksum: StrictStr
    disclaimer: StrictStr = (
        "Reference-rock GMM scenario estimate only; NOT measured instrumental PGA, NOT building damage, "
        "and NOT a forecast of a future earthquake."
    )
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


class HazardResearchReadiness(Contract):
    module: Literal["earthquake_seismic_hazard_research"] = (
        "earthquake_seismic_hazard_research"
    )
    phase: Literal["EQ-6"] = "EQ-6"
    automatic_collection_enabled: Literal[False] = False
    psha_status: Literal["METADATA_AND_FEASIBILITY_ONLY"] = "METADATA_AND_FEASIBILITY_ONLY"
    gmm_version: StrictStr = EQ6_GMM_VERSION
    source_gates: dict[str, str] = Field(
        default_factory=lambda: {
            "afad": "BLOCKED_RIGHTS_UNKNOWN",
            "koeri": "BLOCKED_NO_HTTPS",
            "mta": "BLOCKED_REDISTRIBUTION_RESTRICTED",
            "efehr_portal_hazard_efehr_org": "BLOCKED_TLS_CHAIN",
            "efehr_services_ethz_rest": "VERIFIED_STRICT_TLS_CC_BY_4_0",
            "eshm20_datacite_doi_10_12686": "METADATA_VERIFIED_CC_BY_4_0",
            "gem_gaf_db": "OPEN_CC_BY_SA_4_0",
            "emsc": "OPEN_CC_BY_4_0",
            "usgs_neic": "PUBLIC_DOMAIN_USGS_AUTHORED",
            "isc": "ACADEMIC_CITATION_REQUIRED",
        }
    )
    concept_boundaries: dict[str, str] = Field(
        default_factory=lambda: {
            "earthquake_occurrence_probability": "Temporal/spatiotemporal event rate (e.g. Poisson/ETAS).",
            "ground_motion_exceedance_probability": "Probability that PGA/SA exceeds threshold y in T years (PSHA).",
            "seismic_hazard": "Physical ground-shaking potential at a reference site condition.",
            "exposure": "Inventory of population, buildings, and infrastructure (NOT in EQ-6).",
            "vulnerability": "Structural fragility curves linking shaking to damage (NOT in EQ-6).",
            "seismic_risk": "Convolution of hazard x exposure x vulnerability (NOT in EQ-6).",
        }
    )
    research_only: Literal[True] = True
    official_warning: Literal[False] = False
    official_early_warning: Literal[False] = False
    as_of_eligible: Literal[False] = False
    deterministic_earthquake_prediction: Literal[False] = False


# ---------------------------------------------------------------------------
# Verified ESHM20 Metadata Registry & Readiness
# ---------------------------------------------------------------------------


def get_hazard_readiness() -> HazardResearchReadiness:
    return HazardResearchReadiness()


def get_verified_eshm20_dataset() -> SeismicHazardDataset:
    """Return strict-TLS DataCite-verified ESHM20 dataset metadata (no fabricated hazard raster)."""
    return SeismicHazardDataset(
        dataset_id=uuid5(_EQ6_HAZARD_NS, "eshm20:10.12686/eshm20-main-datasets"),
        dataset_key="eshm20-main-datasets-v2021",
        title="Main Datasets of the 2020 Update of the European Seismic Hazard Model (ESHM20)",
        doi="10.12686/eshm20-main-datasets",
        publisher="EFEHR European Facilities of Earthquake Hazard and Risk",
        release_year=2021,
        license_spdx="CC-BY-4.0",
        license_url="https://creativecommons.org/licenses/by/4.0/legalcode",
        attribution="Danciu et al. (2021), EFEHR ESHM20, https://doi.org/10.12686/eshm20-main-datasets (CC BY 4.0)",
        source_url="https://gitlab.seismo.ethz.ch/efehr/eshm20/-/tree/master/input_shapefiles?ref_type=heads",
        access_verification_status="METADATA_VERIFIED_STRICT_TLS",
        spatial_coverage="Pan-European including Aegean & Western Anatolia",
        intensity_measure_types=("PGA", "SA_0_2S", "SA_1_0S"),
        reference_site_condition="Reference rock Vs30 = 800 m/s (EC8 Site Class A)",
        return_periods_years=(475, 2475),
        exceedance_probabilities_50yr=(0.10, 0.02),
        unit="g",
        raster_downloaded=False,
        limitations=(
            "hazard.efehr.org web portal remains BLOCKED_TLS_CHAIN under strict Python TLS verification; "
            "DOI metadata verified via official DataCite API (strict TLS). Full PSHA logic-tree computation "
            "is NOT fabricated from catalogue/fault proximity alone."
        ),
    )


def get_default_hazard_curve_metadata() -> tuple[HazardCurveMetadata, ...]:
    return (
        HazardCurveMetadata(
            curve_id=uuid5(_EQ6_HAZARD_NS, "curve:eshm20:aegean:pga:475"),
            dataset_key="eshm20-main-datasets-v2021",
            aoi_code="eq-aoi-aegean-v1",
            intensity_measure_type="PGA",
            unit="g",
            reference_vs30_m_s=800.0,
            return_period_years=475,
            exceedance_probability_50yr=0.10,
        ),
        HazardCurveMetadata(
            curve_id=uuid5(_EQ6_HAZARD_NS, "curve:eshm20:aegean:pga:2475"),
            dataset_key="eshm20-main-datasets-v2021",
            aoi_code="eq-aoi-aegean-v1",
            intensity_measure_type="PGA",
            unit="g",
            reference_vs30_m_s=800.0,
            return_period_years=2475,
            exceedance_probability_50yr=0.02,
        ),
    )


# ---------------------------------------------------------------------------
# Akkar, Sandikkaya & Bommer (2014) Regional GMM (R_JB, Fail-Closed!)
# ---------------------------------------------------------------------------


def evaluate_akkar2014_pga(
    *,
    mw: float,
    distance_km: float,
    distance_metric: Literal["R_JB_KM", "R_RUP_KM", "R_EPI_KM"],
    style_of_faulting: Literal["NORMAL", "REVERSE", "STRIKE_SLIP"],
    vs30_m_s: float = 800.0,
    site_label: str = "reference_rock",
) -> GroundMotionEstimate:
    """Evaluate Akkar, Sandikkaya & Bommer (2014) PGA (g) with strict applicability & distance guards.

    FAIL-CLOSED: Rejects epicentral distance (R_EPI_KM) substitution for Joyner-Boore distance (R_JB_KM).
    """
    if distance_metric != "R_JB_KM":
        return GroundMotionEstimate(
            site_label=site_label,
            distance_km=distance_km,
            distance_metric=distance_metric,
            vs30_m_s=vs30_m_s,
            site_condition_label=f"Vs30={vs30_m_s} m/s",
            applicability_status="INSUFFICIENT_GROUND_MOTION_INPUTS",
            note=(
                f"Akkar et al. (2014) R_JB model requires verified Joyner-Boore distance (R_JB_KM); "
                f"refusing to substitute {distance_metric} without finite-fault rupture geometry."
            ),
        )

    if not (4.0 <= mw <= 7.6 and 0.0 <= distance_km <= 200.0 and 150.0 <= vs30_m_s <= 1200.0):
        return GroundMotionEstimate(
            site_label=site_label,
            distance_km=distance_km,
            distance_metric=distance_metric,
            vs30_m_s=vs30_m_s,
            site_condition_label=f"Vs30={vs30_m_s} m/s",
            applicability_status="OUT_OF_APPLICABILITY_RANGE",
            note=(
                f"Outside Akkar et al. (2014) applicability: Mw in [4.0, 7.6], R_JB in [0, 200] km, "
                f"Vs30 in [150, 1200] m/s (got Mw={mw}, R_JB={distance_km}, Vs30={vs30_m_s})."
            ),
        )

    c = _ASB14_PGA_RJB
    f_n = 1.0 if style_of_faulting == "NORMAL" else 0.0
    f_r = 1.0 if style_of_faulting == "REVERSE" else 0.0
    mag_lin = c["a2"] * (mw - c["c1"]) if mw <= c["c1"] else c["a7"] * (mw - c["c1"])
    r_eff = math.sqrt(distance_km * distance_km + c["a6"] * c["a6"])
    ln_y_ref = (
        c["a1"]
        + mag_lin
        + c["a3"] * ((8.5 - mw) ** 2)
        + (c["a4"] + c["a5"] * (mw - c["c1"])) * math.log(r_eff)
        + c["a8"] * f_n
        + c["a9"] * f_r
    )
    # Linear site term relative to V_ref = 750 m/s (capped at v_con for rock sites)
    vs_eff = min(vs30_m_s, c["v_con"])
    ln_site = c["b1"] * math.log(vs_eff / c["v_ref"])
    ln_pga = ln_y_ref + ln_site
    tau = c["tau"]
    phi = c["phi"]
    sigma = math.sqrt(tau * tau + phi * phi)

    # Akkar, Sandikkaya & Bommer (2014) Table 4 PGA functional form is directly in units of g
    med_g = math.exp(ln_pga)
    p16_g = math.exp(ln_pga - sigma)
    p84_g = math.exp(ln_pga + sigma)

    return GroundMotionEstimate(
        site_label=site_label,
        distance_km=round(distance_km, 3),
        distance_metric="R_JB_KM",
        vs30_m_s=vs30_m_s,
        site_condition_label=f"Reference rock Vs30={vs30_m_s} m/s" if vs30_m_s >= 750.0 else f"Generic Vs30={vs30_m_s} m/s",
        median_pga_g=round(med_g, 5),
        p16_pga_g=round(p16_g, 5),
        p84_pga_g=round(p84_g, 5),
        tau_ln=round(tau, 4),
        phi_ln=round(phi, 4),
        sigma_total_ln=round(sigma, 4),
        applicability_status="APPLICABLE",
        note="Akkar, Sandikkaya & Bommer (2014) reference-site PGA scenario (median, 16th/84th percentiles).",
    )


def build_historical_gmm_scenario(
    *,
    scenario_key: str,
    reference_event_label: str,
    source_provenance: str,
    mw: float,
    style_of_faulting: Literal["NORMAL", "REVERSE", "STRIKE_SLIP"],
    rupture_geometry_verified: bool,
    site_rjb_distances_km: list[tuple[str, float]],
    reference_vs30_m_s: float = 800.0,
    is_illustrative_parametric_distances: bool = False,
) -> GroundMotionScenario:
    """Build a fail-closed historical GMM reference-rock scenario."""
    in_chk = hashlib.sha256(
        f"{scenario_key}:{mw}:{style_of_faulting}:{rupture_geometry_verified}:{site_rjb_distances_km}:{reference_vs30_m_s}".encode()
    ).hexdigest()
    sid = uuid5(_EQ6_HAZARD_NS, f"gmm_scen:{scenario_key}:{in_chk}")

    if not rupture_geometry_verified:
        ests = tuple(
            evaluate_akkar2014_pga(
                mw=mw,
                distance_km=d,
                distance_metric="R_EPI_KM",
                style_of_faulting=style_of_faulting,
                vs30_m_s=reference_vs30_m_s,
                site_label=lbl,
            )
            for lbl, d in site_rjb_distances_km
        )
        return GroundMotionScenario(
            scenario_id=sid,
            scenario_key=scenario_key,
            reference_event_label=reference_event_label,
            source_provenance=source_provenance,
            moment_magnitude_mw=mw,
            style_of_faulting=style_of_faulting,
            rupture_geometry_verified=False,
            reference_vs30_m_s=reference_vs30_m_s,
            estimates=ests,
            scientific_status="INSUFFICIENT_GROUND_MOTION_INPUTS",
            input_checksum=in_chk,
        )

    ests = tuple(
        evaluate_akkar2014_pga(
            mw=mw,
            distance_km=d,
            distance_metric="R_JB_KM",
            style_of_faulting=style_of_faulting,
            vs30_m_s=reference_vs30_m_s,
            site_label=lbl,
        )
        for lbl, d in site_rjb_distances_km
    )
    all_ok = all(e.applicability_status == "APPLICABLE" for e in ests)
    scen_status: Literal[
        "REFERENCE_ROCK_SCENARIO",
        "ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO",
        "OUT_OF_APPLICABILITY_RANGE",
    ] = (
        ("ILLUSTRATIVE_REFERENCE_ROCK_SCENARIO" if is_illustrative_parametric_distances else "REFERENCE_ROCK_SCENARIO")
        if all_ok
        else "OUT_OF_APPLICABILITY_RANGE"
    )
    return GroundMotionScenario(
        scenario_id=sid,
        scenario_key=scenario_key,
        reference_event_label=reference_event_label,
        source_provenance=source_provenance,
        moment_magnitude_mw=mw,
        style_of_faulting=style_of_faulting,
        rupture_geometry_verified=True,
        is_illustrative_parametric_distances=is_illustrative_parametric_distances,
        reference_vs30_m_s=reference_vs30_m_s,
        estimates=ests,
        scientific_status=scen_status,
        input_checksum=in_chk,
    )
