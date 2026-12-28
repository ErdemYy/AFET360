"""Typed scientific contracts, uncertainty enums, and candidate source registry for Flood FL-2.

Defines the canonical data model for Türkiye's National Historical Flood Event Catalog.
Strictly separates observed historical events from forecasting/ML outputs and separates
synthetic test fixtures (`is_synthetic=True, is_production=False`) from real records.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SourceCategory(StrEnum):
    OFFICIAL_NATIONAL = "OFFICIAL_NATIONAL"
    OFFICIAL_INTERNATIONAL = "OFFICIAL_INTERNATIONAL"
    SCIENTIFIC_RESEARCH = "SCIENTIFIC_RESEARCH"
    SECONDARY_REFERENCE = "SECONDARY_REFERENCE"
    UNVERIFIED = "UNVERIFIED"


class SourceIngestionStatus(StrEnum):
    NOT_ACQUIRED = "NOT_ACQUIRED"
    METADATA_VERIFIED_ONLY = "METADATA_VERIFIED_ONLY"
    AUTH_REQUIRED = "AUTH_REQUIRED"
    RESTRICTED = "RESTRICTED"
    LICENSE_REVIEW_REQUIRED = "LICENSE_REVIEW_REQUIRED"
    UNAVAILABLE = "UNAVAILABLE"
    READY_FOR_APPROVED_INGESTION = "READY_FOR_APPROVED_INGESTION"


class FloodEventType(StrEnum):
    RIVERINE_FLOOD = "RIVERINE_FLOOD"
    FLASH_FLOOD = "FLASH_FLOOD"
    PLUVIAL_FLOOD = "PLUVIAL_FLOOD"
    COASTAL_FLOOD = "COASTAL_FLOOD"
    DAM_OR_RESERVOIR_RELATED = "DAM_OR_RESERVOIR_RELATED"
    UNKNOWN = "UNKNOWN"


class FloodEventStatus(StrEnum):
    ACTIVE_RECORD = "ACTIVE_RECORD"
    MERGED_INTO_CANONICAL = "MERGED_INTO_CANONICAL"
    SUPERSEDED = "SUPERSEDED"
    RETRACTED = "RETRACTED"


class TimePrecision(StrEnum):
    EXACT_TIMESTAMP = "EXACT_TIMESTAMP"
    HOUR = "HOUR"
    DAY = "DAY"
    MONTH = "MONTH"
    YEAR = "YEAR"
    DATE_RANGE = "DATE_RANGE"
    UNKNOWN = "UNKNOWN"


class SpatialPrecision(StrEnum):
    EXACT_POLYGON = "EXACT_POLYGON"
    EXACT_POINT = "EXACT_POINT"
    ADMIN_AREA = "ADMIN_AREA"
    BASIN_AREA = "BASIN_AREA"
    COARSE_REGION = "COARSE_REGION"
    APPROXIMATE_POINT = "APPROXIMATE_POINT"
    UNKNOWN = "UNKNOWN"


class GeometryRole(StrEnum):
    VERIFIED_FLOOD_FOOTPRINT = "VERIFIED_FLOOD_FOOTPRINT"
    PRODUCT_DELINEATION = "PRODUCT_DELINEATION"
    ACTIVATION_EXTENT = "ACTIVATION_EXTENT"
    ACTIVATION_AOI = "ACTIVATION_AOI"
    ACTIVATION_CENTROID = "ACTIVATION_CENTROID"
    COARSE_REGION_POLYGON = "COARSE_REGION_POLYGON"
    ADMIN_BOUNDARY = "ADMIN_BOUNDARY"
    POINT_ESTIMATE = "POINT_ESTIMATE"
    UNKNOWN = "UNKNOWN"


class DedupComparisonStatus(StrEnum):
    ASSESSED = "ASSESSED"
    NOT_RUN = "NOT_RUN"
    NOT_ASSESSED = "NOT_ASSESSED"


class CanonicalEventAmbiguityStatus(StrEnum):
    RESOLVED = "RESOLVED"
    UNRESOLVED_MANUAL_REVIEW = "UNRESOLVED_MANUAL_REVIEW"
    UNASSESSED = "UNASSESSED"


class VerificationStatus(StrEnum):
    UNVERIFIED = "UNVERIFIED"
    SOURCE_VERIFIED = "SOURCE_VERIFIED"
    CROSS_SOURCE_VERIFIED = "CROSS_SOURCE_VERIFIED"
    CONFLICTING = "CONFLICTING"
    REJECTED = "REJECTED"
    NEEDS_REVIEW = "NEEDS_REVIEW"


class DuplicateMatchDecision(StrEnum):
    CONFIRMED_DUPLICATE = "CONFIRMED_DUPLICATE"
    POSSIBLE_DUPLICATE = "POSSIBLE_DUPLICATE"
    DISTINCT_EVENT = "DISTINCT_EVENT"
    MANUAL_REVIEW = "MANUAL_REVIEW"


class ConflictAssessmentStatus(StrEnum):
    NOT_ASSESSED = "NOT_ASSESSED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    NO_CONFLICTS_FOUND = "NO_CONFLICTS_FOUND"
    CONFLICTS_FOUND = "CONFLICTS_FOUND"


BLOCKED_PRODUCTION_INGEST_STATUSES: frozenset[SourceIngestionStatus] = frozenset(
    {
        SourceIngestionStatus.NOT_ACQUIRED,
        SourceIngestionStatus.METADATA_VERIFIED_ONLY,
        SourceIngestionStatus.AUTH_REQUIRED,
        SourceIngestionStatus.RESTRICTED,
        SourceIngestionStatus.LICENSE_REVIEW_REQUIRED,
        SourceIngestionStatus.UNAVAILABLE,
    }
)

ALLOWED_PRODUCTION_INGEST_STATUSES: frozenset[SourceIngestionStatus] = frozenset(
    {
        SourceIngestionStatus.READY_FOR_APPROVED_INGESTION,
    }
)


class ImpactMetricType(StrEnum):
    AFFECTED_PEOPLE = "AFFECTED_PEOPLE"
    FATALITIES = "FATALITIES"
    INJURIES = "INJURIES"
    EVACUATED_PEOPLE = "EVACUATED_PEOPLE"
    AFFECTED_BUILDINGS = "AFFECTED_BUILDINGS"
    AFFECTED_INFRASTRUCTURE = "AFFECTED_INFRASTRUCTURE"
    ECONOMIC_LOSS = "ECONOMIC_LOSS"
    AFFECTED_AREA_KM2 = "AFFECTED_AREA_KM2"
    WATER_LEVEL_M = "WATER_LEVEL_M"
    PRECIPITATION_MM = "PRECIPITATION_MM"
    OTHER = "OTHER"


class HistoricalSourceSpec(BaseModel):
    model_config = ConfigDict(frozen=True)

    source_id: str
    organization: str
    dataset_name: str
    category: SourceCategory
    geographic_coverage: str
    temporal_coverage: str
    event_types: list[FloodEventType]
    spatial_precision: str
    temporal_precision: str
    access_method: str
    license: str
    redistribution: str
    reliability: str
    limitations: list[str]
    ingestion_status: SourceIngestionStatus
    reference_url: str | None = None
    production_ingest_allowed: bool = False
    concept_doi: str | None = None
    version_doi: str | None = None
    license_evidence: str | None = None


# Canonical candidate historical flood event sources for Türkiye (metadata & license verified;
# ZERO bulk external data acquisition performed in FL-2).
HISTORICAL_FLOOD_DATA_SOURCES: tuple[HistoricalSourceSpec, ...] = (
    HistoricalSourceSpec(
        source_id="tr_afad_tabb",
        organization="AFAD (Afet ve Acil Durum Yönetimi Başkanlığı)",
        dataset_name="TABB — Türkiye Afet Bilgi Bankası (Taşkın/Sel Kayıtları)",
        category=SourceCategory.OFFICIAL_NATIONAL,
        geographic_coverage="Türkiye (81 il, ilçe/mahalle düzeyinde)",
        temporal_coverage="1900–günümüz (kapsam dönemlere göre değişken)",
        event_types=[
            FloodEventType.RIVERINE_FLOOD,
            FloodEventType.FLASH_FLOOD,
            FloodEventType.PLUVIAL_FLOOD,
            FloodEventType.UNKNOWN,
        ],
        spatial_precision="ADMIN_AREA / APPROXIMATE_POINT (çoğunlukla il/ilçe)",
        temporal_precision="DAY / DATE_RANGE (bazı eski kayıtlar MONTH/YEAR)",
        access_method="Web portalı (açık belgelenmiş makine API yok; FL-0 probunda TLS issuer hatası)",
        license="Kamu kurumsal verisi — açık yeniden dağıtım lisansı doğrulanmadı",
        redistribution="PROHIBITED_WITHOUT_OFFICIAL_PERMISSION",
        reliability="HIGH (resmî ulusal afet kaydı; ancak bildirim yanlılığı ve eski dönem eksikliği içerir)",
        limitations=[
            "FL-0 TLS probunda yerel sertifika zinciri hatası (UNAVAILABLE)",
            "Kamuya açık standart REST/CSV indirme API'si yok",
            "Eksik kayıt taşkın yaşanmadığı anlamına gelmez",
        ],
        ingestion_status=SourceIngestionStatus.UNAVAILABLE,
        reference_url="https://tabb.afad.gov.tr/",
    ),
    HistoricalSourceSpec(
        source_id="tr_dsi_flood_records",
        organization="DSİ (Devlet Su İşleri Genel Müdürlüğü)",
        dataset_name="DSİ Taşkın Kayıtları ve Akım Gözlem Yıllıkları (AGİ)",
        category=SourceCategory.OFFICIAL_NATIONAL,
        geographic_coverage="Türkiye (25 nehir havzası ve akım istasyonları)",
        temporal_coverage="1950–günümüz (yıllık/rapor bazlı)",
        event_types=[
            FloodEventType.RIVERINE_FLOOD,
            FloodEventType.FLASH_FLOOD,
            FloodEventType.DAM_OR_RESERVOIR_RELATED,
        ],
        spatial_precision="EXACT_POINT (istasyon) / BASIN_AREA / ADMIN_AREA",
        temporal_precision="DAY / MONTH / YEAR",
        access_method="Kurumsal başvuru / PDF yıllıkları (açık API yok)",
        license="Kurumsal kısıtlı — resmî protokol gerektirir",
        redistribution="PROHIBITED_WITHOUT_OFFICIAL_PERMISSION",
        reliability="HIGH (birincil hidrolojik kurum verisi)",
        limitations=[
            "Makine-okunur açık API yok",
            "Kurumsal izin olmadan toplu çekim ve yeniden dağıtım yasaktır",
        ],
        ingestion_status=SourceIngestionStatus.RESTRICTED,
        reference_url="https://www.dsi.gov.tr/",
    ),
    HistoricalSourceSpec(
        source_id="tr_mgm_severe_events",
        organization="MGM (Meteoroloji Genel Müdürlüğü)",
        dataset_name="MGM Şiddetli Hava Olayları ve Taşkın/Aşırı Yağış Arşivi",
        category=SourceCategory.OFFICIAL_NATIONAL,
        geographic_coverage="Türkiye (istasyon ve il bazlı)",
        temporal_coverage="1960–günümüz (kurumsal arşiv)",
        event_types=[
            FloodEventType.FLASH_FLOOD,
            FloodEventType.PLUVIAL_FLOOD,
            FloodEventType.UNKNOWN,
        ],
        spatial_precision="EXACT_POINT (istasyon) / ADMIN_AREA",
        temporal_precision="HOUR / DAY",
        access_method="Kurumsal veri talebi (açık toplu arşiv API yok)",
        license="Kurumsal kısıtlı — MGM veri politikasına tabi",
        redistribution="PROHIBITED_WITHOUT_OFFICIAL_PERMISSION",
        reliability="HIGH (resmî meteoroloji gözlem arşivi)",
        limitations=[
            "Ücretli/protokollü kurumsal erişim gerektirir",
            "Aşırı yağış kaydı tek başına hidrolojik taşkın ispatı değildir",
        ],
        ingestion_status=SourceIngestionStatus.RESTRICTED,
        reference_url="https://www.mgm.gov.tr/",
    ),
    HistoricalSourceSpec(
        source_id="tr_sygm_basin_plans",
        organization="SYGM (Su Yönetimi Genel Müdürlüğü)",
        dataset_name="25 Nehir Havzası Taşkın Yönetim Planları (Tarihsel Olay Özetleri)",
        category=SourceCategory.OFFICIAL_NATIONAL,
        geographic_coverage="Türkiye (25 resmî nehir havzası)",
        temporal_coverage="Havza planı dönemine göre değişken (çoğunlukla 1955–2020)",
        event_types=[
            FloodEventType.RIVERINE_FLOOD,
            FloodEventType.FLASH_FLOOD,
            FloodEventType.PLUVIAL_FLOOD,
        ],
        spatial_precision="BASIN_AREA / ADMIN_AREA",
        temporal_precision="DAY / YEAR / DATE_RANGE",
        access_method="Kamu PDF raporları (insan doğrulamalı metadata çıkarımı gerektirir)",
        license="Kamu raporu — alıntı/metadata referansı; ham dijital CBS katmanları açık değil",
        redistribution="METADATA_AND_CITATIONS_ONLY",
        reliability="HIGH (resmî havza planlama belgeleri)",
        limitations=[
            "Resmî 25 havza dijital poligonları FL-1'de NOT_AVAILABLE",
            "PDF tablolarından otomatik değil, insan doğrulamalı çıkarım gerektirir",
        ],
        ingestion_status=SourceIngestionStatus.METADATA_VERIFIED_ONLY,
        reference_url="https://www.tarimorman.gov.tr/SYGM",
    ),
    HistoricalSourceSpec(
        source_id="cems_rapid_mapping",
        organization="Copernicus Emergency Management Service (EC JRC)",
        dataset_name="CEMS Rapid Mapping Flood Activations (EMSR)",
        category=SourceCategory.OFFICIAL_INTERNATIONAL,
        geographic_coverage="Küresel / Avrupa (Türkiye herkese açık afet aktivasyonları)",
        temporal_coverage="2012–günümüz",
        event_types=[
            FloodEventType.RIVERINE_FLOOD,
            FloodEventType.FLASH_FLOOD,
            FloodEventType.COASTAL_FLOOD,
        ],
        spatial_precision="ACTIVATION_CENTROID (APPROXIMATE_POINT) / ACTIVATION_AOI / PRODUCT_DELINEATION (footprint only when product metadata confirms flood extent)",
        temporal_precision="eventTime separated from activationTime and lastUpdate; missing eventTime remains NULL/UNKNOWN",
        access_method="CEMS Resmî Kamu API (/activations/api/activations/ & /backend/dashboard-api/public-activations-info/)",
        license="Copernicus EMS On-Demand Mapping Terms & Conditions (ücretsiz erişim/uyarlama/dağıtım, kaynak atfı zorunlu; kısıtlı aktivasyonlar hariç)",
        redistribution="ALLOWED_PUBLIC_ACTIVATIONS_WITH_COPERNICUS_ATTRIBUTION",
        reliability="HIGH (operasyonel uydu haritalaması; yalnız herkese açık aktive edilen büyük olaylar; birden çok ürün tek aktivasyona aittir)",
        limitations=[
            "Yalnızca herkese açık CEMS aktivasyonu açılan büyük afetleri içerir — ağır seçim yanlılığı",
            "Hassas veya kısıtlı aktivasyonlara (sensitive=true) erişilmez; aktivasyon olmaması taşkın yaşanmadığı anlamına gelmez",
            "Bir aktivasyonun birden fazla delineation/grading/reference ürünü ayrı bağımsız olay olarak sayılmaz",
            "eventTime eksikse activationTime olay başlangıcı olarak ikame edilmez; start_time=NULL ve time_precision=UNKNOWN kalır",
            "Aktivasyon centroid veya AOI tek başına doğrulanmış taşkın sınırı (flood footprint) değildir",
        ],
        ingestion_status=SourceIngestionStatus.READY_FOR_APPROVED_INGESTION,
        reference_url="https://mapping.emergency.copernicus.eu/terms-and-conditions/",
        production_ingest_allowed=True,
        license_evidence="Copernicus EMS On-Demand Mapping Terms & Conditions (public activations only; sensitive=true excluded)",
    ),
    HistoricalSourceSpec(
        source_id="copernicus_efas",
        organization="Copernicus Emergency Management Service (EFAS / ECMWF)",
        dataset_name="EFAS Flood Notifications & Historical Reanalysis/Reports",
        category=SourceCategory.OFFICIAL_INTERNATIONAL,
        geographic_coverage="Avrupa ve kısmi sınır aşan Türkiye havzaları (Meriç, Karadeniz vb.)",
        temporal_coverage="2012–günümüz (kapsam havzaya göre kısmi)",
        event_types=[FloodEventType.RIVERINE_FLOOD, FloodEventType.FLASH_FLOOD],
        spatial_precision="BASIN_AREA / APPROXIMATE_POINT (1 arcmin / istasyon)",
        temporal_precision="HOUR / DAY",
        access_method="EWDS / CDS API (hesap ve lisans onayı gerekir)",
        license="Copernicus Licence",
        redistribution="RESTRICTED_BY_EFAS_TERMS",
        reliability="MEDIUM_HIGH (model/bildirim tabanlı; Türkiye'nin tüm 25 havzasını kapsamaz)",
        limitations=[
            "Türkiye kapsamı kısmi (özellikle doğu/güney havzaları eksik)",
            "Bildirim/reanaliz çıktısı saha gözlemi yerine geçmez",
        ],
        ingestion_status=SourceIngestionStatus.AUTH_REQUIRED,
        reference_url="https://www.efas.eu/",
    ),
    HistoricalSourceSpec(
        source_id="gdacs_flood_alerts",
        organization="GDACS (UN OCHA & European Commission JRC)",
        dataset_name="GDACS Global Flood Event Alerts Archive",
        category=SourceCategory.OFFICIAL_INTERNATIONAL,
        geographic_coverage="Küresel (Türkiye dahil, yüksek etkili olaylar)",
        temporal_coverage="2004–günümüz",
        event_types=[
            FloodEventType.RIVERINE_FLOOD,
            FloodEventType.FLASH_FLOOD,
            FloodEventType.UNKNOWN,
        ],
        spatial_precision="APPROXIMATE_POINT / BASIN_AREA",
        temporal_precision="DAY / DATE_RANGE",
        access_method="GDACS REST/GeoJSON/RSS API",
        license="GDACS kullanım koşulları — yeniden dağıtım incelemesi gerekir",
        redistribution="LICENSE_REVIEW_REQUIRED",
        reliability="MEDIUM (otomatik erken uyarı/etki eşiği tabanlı; küçük/orta olayları kaçırır)",
        limitations=[
            "Yüksek etki eşiği nedeniyle yerel ani sellerin çoğu yoktur",
            "Konumlar genellikle kaba merkez noktası veya geniş etki kutusudur",
        ],
        ingestion_status=SourceIngestionStatus.LICENSE_REVIEW_REQUIRED,
        reference_url="https://www.gdacs.org/",
    ),
    HistoricalSourceSpec(
        source_id="dfo_global_flood_db",
        organization="Cloud to Street / Dartmouth Flood Observatory (Tellman et al., 2021)",
        dataset_name="Global Flood Database v1 (MODIS 250 m, 913 Events, 2000–2018)",
        category=SourceCategory.SCIENTIFIC_RESEARCH,
        geographic_coverage="Küresel (913 uydu tabanlı olay haritası; Türkiye kapsamı metadata üzerinden süzülür)",
        temporal_coverage="2000–2018",
        event_types=[
            FloodEventType.RIVERINE_FLOOD,
            FloodEventType.FLASH_FLOOD,
            FloodEventType.UNKNOWN,
        ],
        spatial_precision="EXACT_POLYGON (250 m MODIS uydu izi)",
        temporal_precision="DAY / DATE_RANGE",
        access_method="Google Earth Engine (GLOBAL_FLOOD_DB/MODIS_EVENTS/V1) / GCS metadata README_GFD.pdf",
        license="CC BY-NC 4.0 (Ticari olmayan bilimsel/araştırma kullanımı; atıf zorunlu: Tellman et al., 2021, Nature 596, 80-86)",
        redistribution="NON_COMMERCIAL_ATTRIBUTION_ONLY_CC_BY_NC_4_0",
        reliability="MEDIUM_HIGH (hakemli Nature 2021; 250 m MODIS bulut örtüsü ve kısa süreli dar vadi ani sellerinde eksik tespit taşır)",
        limitations=[
            "Lisans CC BY-NC 4.0'dır — ticari kullanım ve ticari yeniden dağıtım yasaktır",
            "250 m çözünürlük dar vadi ani sellerini (örn. Bozkurt tipi) ve kısa süreli taşkınları kaçırabilir",
            "Bulut örtüsü altında taşkın alanı eksik tespit edilir; yalnızca 2000–2018 dönemini (913 olay) kapsar",
        ],
        ingestion_status=SourceIngestionStatus.AUTH_REQUIRED,
        reference_url="https://developers.google.com/earth-engine/datasets/catalog/GLOBAL_FLOOD_DB_MODIS_EVENTS_V1",
        production_ingest_allowed=False,
        license_evidence="CC BY-NC 4.0 (Tellman et al., 2021, Nature 596, 80-86); Google Earth Engine catalog access requires authenticated account (AUTH_REQUIRED)",
    ),
    HistoricalSourceSpec(
        source_id="dfo_global_flood_records_2026",
        organization="Dartmouth Flood Observatory (DFO) — Global Flood Records",
        dataset_name="Global Flood Records v0.9.0 (Version DOI: 10.5281/zenodo.19288171, Concept DOI: 10.5281/zenodo.19288170, yayın: 28 Mart 2026)",
        category=SourceCategory.SCIENTIFIC_RESEARCH,
        geographic_coverage="Küresel (Türkiye ülke/geometri filtresi ve sınır aşan komşu ülke kayıtları ayrı tutulur)",
        temporal_coverage="1985-01 – 2023-12",
        event_types=[
            FloodEventType.UNKNOWN,
        ],
        spatial_precision="COARSE_REGION (geniş bölgesel çokgenler; doğrulanmış havza sınırı veya taşkın ayak izi değildir)",
        temporal_precision="DAY / DATE_RANGE",
        access_method="Zenodo açık kayıt (Global_Flood_Records.csv, Global_Flood_Records.gpkg, LICENSE.txt, CITATION.cff)",
        license="AMBIGUOUS — LICENSE_REVIEW_REQUIRED: Zenodo record metadata (10.5281/zenodo.19288171) lists CC BY 4.0 while bundled LICENSE.txt & CITATION.cff state CC0 1.0 Universal",
        redistribution="LICENSE_REVIEW_REQUIRED_FAIL_CLOSED",
        reliability="MEDIUM_HIGH (DFO küresel tarihsel arşiv v0.9.0; 5.503 küresel kayıt; dfo_global_flood_db'den ayrı kaynaktır; lisans çelişkisi çözülmeden üretim aktarımı kapalıdır)",
        limitations=[
            "Zenodo metadata (cc-by-4.0) ile paket içi LICENSE.txt / CITATION.cff (CC0 1.0 Universal) arasında çözülmemiş lisans çelişkisi vardır — fail-closed LICENSE_REVIEW_REQUIRED",
            "dfo_global_flood_db (MODIS 2000–2018) ile karıştırılmamalıdır; ayrı kaynak kimliğidir",
            "Geniş bölgesel çokgenler COARSE_REGION sınıfındadır; doğrulanmış havza veya taşkın ayak izi değildir",
            "MainCause alanı meteorolojik/hidrolojik tetikleyici nedendir; gözlenmiş taşkın alt türü yerine ikame edilmez",
            "Küresel kayıtlar Türkiye filtresi uygulanmadan aktarılamaz; 31 komşu ülke/sınır aşan kayıt ayrı sınıflandırılır",
        ],
        ingestion_status=SourceIngestionStatus.LICENSE_REVIEW_REQUIRED,
        reference_url="https://zenodo.org/records/19288171",
        production_ingest_allowed=False,
        concept_doi="10.5281/zenodo.19288170",
        version_doi="10.5281/zenodo.19288171",
        license_evidence="Zenodo record 19288171 metadata.license.id='cc-by-4.0' conflicts with bundled LICENSE.txt (CC0 1.0 Universal) and CITATION.cff (license: CC-0, date-released: 2025-03-28)",
    ),
    HistoricalSourceSpec(
        source_id="cred_emdat",
        organization="CRED — Université catholique de Louvain",
        dataset_name="EM-DAT International Disaster Database (Flood Subset)",
        category=SourceCategory.SCIENTIFIC_RESEARCH,
        geographic_coverage="Küresel (Türkiye ülke/il düzeyinde büyük afetler)",
        temporal_coverage="1900–günümüz",
        event_types=[
            FloodEventType.RIVERINE_FLOOD,
            FloodEventType.FLASH_FLOOD,
            FloodEventType.COASTAL_FLOOD,
            FloodEventType.UNKNOWN,
        ],
        spatial_precision="ADMIN_AREA (il/bölge metin listesi; poligon yok)",
        temporal_precision="DAY / MONTH / YEAR",
        access_method="Kayıtlı akademik hesap ile XLSX/CSV indirme (açık anonim API yok)",
        license="EM-DAT Non-Commercial Academic Licence — üçüncü tarafa yeniden dağıtım yasaktır",
        redistribution="PROHIBITED_NON_COMMERCIAL_ACADEMIC_ONLY",
        reliability="HIGH (standartlaştırılmış küresel afet kaydı; ancak yüksek giriş eşiği >=10 ölüm veya >=100 etkilenen)",
        limitations=[
            "Kayıt eşiği nedeniyle küçük ve orta ölçekli taşkınlar yer almaz",
            "Yeniden dağıtım yasaktır; yalnız izinli yerel analiz ve atıflı metadata saklanabilir",
        ],
        ingestion_status=SourceIngestionStatus.AUTH_REQUIRED,
        reference_url="https://www.emdat.be/",
    ),
    HistoricalSourceSpec(
        source_id="peer_reviewed_tr_flood_lit",
        organization="Hakemli Akademik Literatür (Koç & Thieken 2018; Haltas vd. 2020; Baycan & Boyraz 2025)",
        dataset_name="Türkiye Tarihsel Taşkın Envanteri ve Vaka Çalışmaları (Crossref Doğrulamalı)",
        category=SourceCategory.SCIENTIFIC_RESEARCH,
        geographic_coverage="Türkiye (ulusal istatistik + pilot havza vaka çalışmaları)",
        temporal_coverage="1960–2024 (yayın bazlı)",
        event_types=[
            FloodEventType.RIVERINE_FLOOD,
            FloodEventType.FLASH_FLOOD,
            FloodEventType.PLUVIAL_FLOOD,
        ],
        spatial_precision="ADMIN_AREA / BASIN_AREA / EXACT_POINT (vaka çalışmasına bağlı)",
        temporal_precision="DAY / MONTH / YEAR",
        access_method="DOI tabanlı insan doğrulamalı yapılandırılmış metadata",
        license="Yayıncı telif haklarına tabi — tam metin yeniden yayımlanmaz; yalnız bibliyografik olgu/metadata",
        redistribution="METADATA_AND_CITATIONS_ONLY",
        reliability="HIGH (hakemli bilimsel yayınlar; kapsam çalışmaya göre sınırlı)",
        limitations=[
            "Tam metin/ek tablolar telif izni olmadan yeniden dağıtılamaz",
            "Ulusal tam kapsam sağlamaz; doğrulama ve vaka çapraz kontrolü içindir",
        ],
        ingestion_status=SourceIngestionStatus.METADATA_VERIFIED_ONLY,
        reference_url="https://doi.org/10.5194/nhess-18-1799-2018",
    ),
)

HISTORICAL_SOURCE_BY_ID: dict[str, HistoricalSourceSpec] = {
    s.source_id: s for s in HISTORICAL_FLOOD_DATA_SOURCES
}


class RawEventImpact(BaseModel):
    """Source-reported impact metric with strict NULL vs explicit-zero semantics."""

    metric_type: ImpactMetricType
    metric_value: float | None = None
    explicit_zero_confirmed: bool = False
    unit: str
    source_id: str
    reported_period: str | None = None
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    uncertainty_note: str | None = None
    estimation_method: str | None = None

    @model_validator(mode="after")
    def _validate_zero_semantics(self) -> RawEventImpact:
        if self.metric_value is not None and self.metric_value < 0:
            raise ValueError("Impact metric_value cannot be negative")
        if self.metric_value == 0 and not self.explicit_zero_confirmed:
            raise ValueError(
                "Zero impact value requires explicit_zero_confirmed=True; use None (NULL) for unreported values."
            )
        return self


class RawHistoricalFloodRecord(BaseModel):
    """Adapter output contract before normalization, validation, and deduplication."""

    source_id: str
    source_event_id: str
    event_name: str
    event_type: FloodEventType = FloodEventType.UNKNOWN
    event_subtype: str | None = None
    description: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None
    activation_time: datetime | None = None
    source_last_updated_at: datetime | None = None
    time_precision: TimePrecision = TimePrecision.UNKNOWN
    time_zone: str = "UTC"
    time_confidence: str = "UNKNOWN"
    severity: str | None = None
    severity_source: str | None = None
    spatial_precision: SpatialPrecision = SpatialPrecision.UNKNOWN
    geometry_role: GeometryRole = GeometryRole.UNKNOWN
    geometry_source: str | None = None
    geometry_confidence: str = "UNKNOWN"
    trigger_cause_raw: str | None = None
    classification_basis: str = "UNCLASSIFIED"
    classification_confidence: str = "UNKNOWN"
    location_description: str | None = None
    location_uncertainty_m: float | None = Field(default=None, ge=0.0)
    geometry_geojson: dict[str, Any] | None = None
    province_codes: list[str] = Field(default_factory=list)
    official_basin_codes: list[str] = Field(default_factory=list)
    source_url_or_ref: str | None = None
    published_at: datetime | None = None
    accessed_at: datetime | None = None
    source_version: str = "unversioned"
    license: str | None = None
    raw_metadata: dict[str, Any] = Field(default_factory=dict)
    impacts: list[RawEventImpact] = Field(default_factory=list)
    evidence_items: list[dict[str, Any]] = Field(default_factory=list)
    is_sensitive: bool = False
    is_synthetic: bool = False
    is_production: bool = False

    @model_validator(mode="after")
    def _enforce_synthetic_isolation(self) -> RawHistoricalFloodRecord:
        if self.is_synthetic and self.is_production:
            raise ValueError("Synthetic test fixtures MUST set is_production=False.")
        return self
