"""Typed scientific contracts, canonical registries, and capability states for Flood FL-1."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CapabilityState(StrEnum):
    AVAILABLE = "AVAILABLE"
    PARTIAL = "PARTIAL"
    NOT_AVAILABLE = "NOT_AVAILABLE"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    LICENSE_REVIEW_REQUIRED = "LICENSE_REVIEW_REQUIRED"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    RESEARCH_ONLY = "RESEARCH_ONLY"
    NOT_VALIDATED = "NOT_VALIDATED"


class AuthorityStatus(StrEnum):
    OFFICIAL_GEOMETRY_AVAILABLE = "OFFICIAL_GEOMETRY_AVAILABLE"
    OFFICIAL_METADATA_ONLY = "OFFICIAL_METADATA_ONLY"
    ALTERNATIVE_GEOMETRY_AVAILABLE = "ALTERNATIVE_GEOMETRY_AVAILABLE"
    APPROXIMATE_CROSSWALK = "APPROXIMATE_CROSSWALK"
    NON_AUTHORITATIVE_OPEN = "NON_AUTHORITATIVE_OPEN"
    UNRESOLVED = "UNRESOLVED"


class DataOrigin(StrEnum):
    OBSERVED = "OBSERVED"
    REANALYSIS = "REANALYSIS"
    FORECAST = "FORECAST"
    DERIVED_TERRAIN = "DERIVED_TERRAIN"
    SIMULATED = "SIMULATED"
    METADATA_ONLY = "METADATA_ONLY"
    SYNTHETIC_TEST_FIXTURE = "SYNTHETIC_TEST_FIXTURE"


class OutputClass(StrEnum):
    GEOGRAPHIC_FOUNDATION = "GEOGRAPHIC_FOUNDATION"
    HYDROLOGICAL_TERRAIN_INDICATOR = "HYDROLOGICAL_TERRAIN_INDICATOR"
    HISTORICAL_OBSERVATION = "HISTORICAL_OBSERVATION"
    SUSCEPTIBILITY = "SUSCEPTIBILITY"
    RETROSPECTIVE_REANALYSIS = "RETROSPECTIVE_REANALYSIS"
    PROBABILISTIC_FORECAST = "PROBABILISTIC_FORECAST"
    HYPOTHETICAL_SIMULATION = "HYPOTHETICAL_SIMULATION"


class QualityStatus(StrEnum):
    VALID = "VALID"
    REPAIRED = "REPAIRED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"
    UNVERIFIED = "UNVERIFIED"


class OfficialBasinRecord(BaseModel):
    model_config = ConfigDict(frozen=True)

    basin_id: str
    official_basin_code: str
    basin_name_tr: str
    basin_name_en: str
    transboundary_status: str
    upstream_dependencies: list[str]
    downstream_dependencies: list[str]
    regulated_basin: bool
    authority_status: AuthorityStatus = AuthorityStatus.OFFICIAL_METADATA_ONLY
    source: str = "SYGM (Tarım ve Orman Bakanlığı Su Yönetimi Genel Müdürlüğü)"
    source_version: str = "25-Basin-National-Classification"
    approx_centroid_wgs84: tuple[float, float]


# Canonical SYGM 25 River Basins of Türkiye (verified metadata registry; official digital polygons not openly downloadable).
OFFICIAL_TURKEY_BASINS: tuple[OfficialBasinRecord, ...] = (
    OfficialBasinRecord(
        basin_id="tr-basin-01",
        official_basin_code="01",
        basin_name_tr="Meriç–Ergene Havzası",
        basin_name_en="Meric-Ergene Basin",
        transboundary_status="TRANSBOUNDARY_UPSTREAM_EXTERNAL",
        upstream_dependencies=["Bulgaria (Maritsa/Tundzha/Arda)"],
        downstream_dependencies=["Greece (Evros delta)", "Aegean Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(27.10, 41.35),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-02",
        official_basin_code="02",
        basin_name_tr="Marmara Havzası",
        basin_name_en="Marmara Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Sea of Marmara", "Black Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(29.10, 40.85),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-03",
        official_basin_code="03",
        basin_name_tr="Susurluk Havzası",
        basin_name_en="Susurluk Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Sea of Marmara"],
        regulated_basin=True,
        approx_centroid_wgs84=(28.45, 39.85),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-04",
        official_basin_code="04",
        basin_name_tr="Kuzey Ege Havzası",
        basin_name_en="North Aegean Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Aegean Sea"],
        regulated_basin=False,
        approx_centroid_wgs84=(27.15, 39.15),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-05",
        official_basin_code="05",
        basin_name_tr="Gediz Havzası",
        basin_name_en="Gediz Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Aegean Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(28.30, 38.65),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-06",
        official_basin_code="06",
        basin_name_tr="Küçük Menderes Havzası",
        basin_name_en="Kucuk Menderes Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Aegean Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(27.70, 38.15),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-07",
        official_basin_code="07",
        basin_name_tr="Büyük Menderes Havzası",
        basin_name_en="Buyuk Menderes Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Aegean Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(28.80, 37.85),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-08",
        official_basin_code="08",
        basin_name_tr="Batı Akdeniz Havzası",
        basin_name_en="Western Mediterranean Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Mediterranean Sea", "Aegean Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(29.10, 36.95),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-09",
        official_basin_code="09",
        basin_name_tr="Antalya Havzası",
        basin_name_en="Antalya Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Mediterranean Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(31.10, 37.15),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-10",
        official_basin_code="10",
        basin_name_tr="Burdur Havzası",
        basin_name_en="Burdur Closed Basin",
        transboundary_status="ENDORHEIC_CLOSED",
        upstream_dependencies=[],
        downstream_dependencies=[],
        regulated_basin=False,
        approx_centroid_wgs84=(30.15, 37.65),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-11",
        official_basin_code="11",
        basin_name_tr="Akarçay Havzası",
        basin_name_en="Akarcay Closed Basin",
        transboundary_status="ENDORHEIC_CLOSED",
        upstream_dependencies=[],
        downstream_dependencies=[],
        regulated_basin=False,
        approx_centroid_wgs84=(30.85, 38.65),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-12",
        official_basin_code="12",
        basin_name_tr="Sakarya Havzası",
        basin_name_en="Sakarya Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Black Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(31.30, 39.85),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-13",
        official_basin_code="13",
        basin_name_tr="Batı Karadeniz Havzası",
        basin_name_en="Western Black Sea Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Black Sea"],
        regulated_basin=False,
        approx_centroid_wgs84=(33.40, 41.45),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-14",
        official_basin_code="14",
        basin_name_tr="Yeşilırmak Havzası",
        basin_name_en="Yesilirmak Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Black Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(36.45, 40.55),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-15",
        official_basin_code="15",
        basin_name_tr="Kızılırmak Havzası",
        basin_name_en="Kizilirmak Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Black Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(34.80, 39.75),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-16",
        official_basin_code="16",
        basin_name_tr="Konya Kapalı Havzası",
        basin_name_en="Konya Closed Basin",
        transboundary_status="ENDORHEIC_CLOSED",
        upstream_dependencies=[],
        downstream_dependencies=[],
        regulated_basin=True,
        approx_centroid_wgs84=(33.30, 38.10),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-17",
        official_basin_code="17",
        basin_name_tr="Doğu Akdeniz Havzası",
        basin_name_en="Eastern Mediterranean Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Mediterranean Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(33.80, 36.65),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-18",
        official_basin_code="18",
        basin_name_tr="Seyhan Havzası",
        basin_name_en="Seyhan Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Mediterranean Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(35.40, 37.50),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-19",
        official_basin_code="19",
        basin_name_tr="Asi Havzası",
        basin_name_en="Orontes (Asi) Basin",
        transboundary_status="TRANSBOUNDARY_UPSTREAM_EXTERNAL",
        upstream_dependencies=["Lebanon", "Syria"],
        downstream_dependencies=["Mediterranean Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(36.25, 36.35),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-20",
        official_basin_code="20",
        basin_name_tr="Ceyhan Havzası",
        basin_name_en="Ceyhan Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Mediterranean Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(36.45, 37.60),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-21",
        official_basin_code="21",
        basin_name_tr="Fırat–Dicle Havzası",
        basin_name_en="Euphrates-Tigris Basin",
        transboundary_status="TRANSBOUNDARY_DOWNSTREAM_EXTERNAL",
        upstream_dependencies=[],
        downstream_dependencies=["Syria", "Iraq", "Persian Gulf"],
        regulated_basin=True,
        approx_centroid_wgs84=(39.90, 38.40),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-22",
        official_basin_code="22",
        basin_name_tr="Doğu Karadeniz Havzası",
        basin_name_en="Eastern Black Sea Basin",
        transboundary_status="DOMESTIC",
        upstream_dependencies=[],
        downstream_dependencies=["Black Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(39.70, 40.80),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-23",
        official_basin_code="23",
        basin_name_tr="Çoruh Havzası",
        basin_name_en="Coruh Basin",
        transboundary_status="TRANSBOUNDARY_DOWNSTREAM_EXTERNAL",
        upstream_dependencies=[],
        downstream_dependencies=["Georgia", "Black Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(41.40, 40.75),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-24",
        official_basin_code="24",
        basin_name_tr="Aras Havzası",
        basin_name_en="Aras Basin",
        transboundary_status="TRANSBOUNDARY_SHARED",
        upstream_dependencies=["Armenia (tributaries)"],
        downstream_dependencies=["Armenia", "Azerbaijan", "Iran", "Caspian Sea"],
        regulated_basin=True,
        approx_centroid_wgs84=(43.10, 40.25),
    ),
    OfficialBasinRecord(
        basin_id="tr-basin-25",
        official_basin_code="25",
        basin_name_tr="Van Gölü Havzası",
        basin_name_en="Lake Van Closed Basin",
        transboundary_status="ENDORHEIC_CLOSED",
        upstream_dependencies=[],
        downstream_dependencies=[],
        regulated_basin=False,
        approx_centroid_wgs84=(43.00, 38.65),
    ),
)


class PilotAreaSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    pilot_id: str
    name_tr: str
    name_en: str
    official_basin_codes: list[str]
    provinces_tr: list[str]
    research_role: str
    flood_regime: str
    utm_epsg: str
    # Processing window (min_lon, min_lat, max_lon, max_lat) in WGS84 for bounded 30 m terrain derivation
    processing_bbox_wgs84: tuple[float, float, float, float]
    dem_tiles: list[str]
    selection_rationale: str
    holdout_protected: bool = False


PILOT_BASINS: tuple[PilotAreaSpec, ...] = (
    PilotAreaSpec(
        pilot_id="pilot-01-western-black-sea",
        name_tr="Batı Karadeniz — Ezine Çayı (Bozkurt) ve Bartın Alt Havzaları",
        name_en="Western Black Sea — Ezine Stream (Bozkurt) & Bartin Catchments",
        official_basin_codes=["13"],
        provinces_tr=["Kastamonu", "Bartın", "Sinop"],
        research_role="PRIMARY_FLASH_FLOOD_PILOT",
        flood_regime="Steep coastal flash flood & orographic precipitation",
        utm_epsg="EPSG:32636",
        processing_bbox_wgs84=(33.85, 41.78, 34.18, 42.02),
        dem_tiles=["Copernicus_DSM_COG_10_N41_00_E034_00_DEM"],
        selection_rationale=(
            "11 Ağustos 2021 Bozkurt (Ezine Çayı) afeti için hakemli literatür (Baycan & Boyraz 2025; "
            "Avcı & Ünsal 2023; Halis vd. 2022), aşırı dik topografya ve ani sel tepki testi."
        ),
        holdout_protected=False,
    ),
    PilotAreaSpec(
        pilot_id="pilot-02-meric-ergene",
        name_tr="Meriç–Ergene — Edirne Taşkın Ovası ve Sınır Aşan Koridor",
        name_en="Meric-Ergene — Edirne Floodplain & Transboundary Corridor",
        official_basin_codes=["01"],
        provinces_tr=["Edirne", "Tekirdağ", "Kırklareli"],
        research_role="PRIMARY_FLUVIAL_TRANSBOUNDARY_PILOT",
        flood_regime="Wide alluvial riverine floodplain with transboundary upstream dependency",
        utm_epsg="EPSG:32635",
        processing_bbox_wgs84=(26.38, 41.52, 26.72, 41.78),
        dem_tiles=["Copernicus_DSM_COG_10_N41_00_E026_00_DEM"],
        selection_rationale=(
            "Düz ve geniş taşkın ovası sayesinde SAR/fluvial doğrulama için yüksek sinyal-gürültü oranı; "
            "Bulgaristan memba sınır aşan hidrolojik süreklilik testi."
        ),
        holdout_protected=False,
    ),
    PilotAreaSpec(
        pilot_id="pilot-03-western-mediterranean",
        name_tr="Batı Akdeniz / Antalya — Aksu ve Muğla Kıyı Alt Havzaları",
        name_en="Western Mediterranean / Antalya — Aksu & Mugla Coastal Sub-basins",
        official_basin_codes=["08", "09"],
        provinces_tr=["Antalya", "Muğla"],
        research_role="MEDITERRANEAN_REUSE_AND_URBAN_INTERFACE_PILOT",
        flood_regime="Mediterranean convective precipitation, coastal & urban interface",
        utm_epsg="EPSG:32636",
        processing_bbox_wgs84=(30.65, 36.82, 30.98, 37.10),
        dem_tiles=[
            "Copernicus_DSM_COG_10_N36_00_E030_00_DEM",
            "Copernicus_DSM_COG_10_N37_00_E030_00_DEM",
        ],
        selection_rationale=(
            "Akdeniz konvektif yağış rejimi, kentsel-nehir etkileşimi ve mevcut doğrulanmış Muğla "
            "Copernicus DEM GLO-30 varlıklarıyla bölgesel yeniden kullanım doğrulaması."
        ),
        holdout_protected=False,
    ),
    PilotAreaSpec(
        pilot_id="pilot-04-lower-seyhan",
        name_tr="Seyhan Aşağı Havzası — Çukurova Taşkın Ovası (Bağımsız Bölgesel Holdout)",
        name_en="Lower Seyhan Basin — Cukurova Floodplain (Independent Regional Holdout)",
        official_basin_codes=["18"],
        provinces_tr=["Adana", "Mersin"],
        research_role="INDEPENDENT_UNSEEN_BASIN_HOLDOUT",
        flood_regime="Large regulated snowmelt+rainfall river basin & delta floodplain",
        utm_epsg="EPSG:32636",
        processing_bbox_wgs84=(35.15, 36.75, 35.50, 37.05),
        dem_tiles=[
            "Copernicus_DSM_COG_10_N36_00_E035_00_DEM",
            "Copernicus_DSM_COG_10_N37_00_E035_00_DEM",
        ],
        selection_rationale=(
            "Doğu Karadeniz (P1 ile benzer dik kıyı ani sel rejimi) yerine seçildi: büyük baraj-regüle "
            "kar erimesi + yağış rejimi ve geniş Çukurova delta ovası ile en yüksek bilimsel tamamlayıcılık "
            "ve model eğitimi öncesi dondurulmuş bağımsız mekânsal holdout (unseen-basin) uygunluğu."
        ),
        holdout_protected=True,
    ),
)


class FloodCapabilityItem(BaseModel):
    capability: str
    state: CapabilityState
    authority_status: AuthorityStatus | None = None
    native_resolution: str | None = None
    effective_scientific_resolution: str | None = None
    limitations: list[str] = Field(default_factory=list)


class FloodEnvelope(BaseModel):
    module: str = "flood"
    api_version: str = "1.0"
    phase: str = "FL-1"
    capability_state: CapabilityState
    output_class: OutputClass
    data_origin: DataOrigin
    is_official_warning: bool = False
    generated_at: datetime
    provenance: dict[str, Any] = Field(default_factory=dict)
    limitations: list[str] = Field(default_factory=list)
    data: Any
