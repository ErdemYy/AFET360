"""Fixed NASA FIRMS VIIRS 375m catalog and Muğla pilot request bounding box."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Literal
from uuid import UUID

PROVIDER = "nasa_firms"
PARSER_VERSION = "nasa-firms.viirs.v1"
DOCUMENTATION = "https://firms.modaps.eosdis.nasa.gov/content/academy/data_api/firms_api_use.html"
DOCUMENTATION_REVIEWED = "2026-11-24"
LICENSE = "https://science.nasa.gov/researchers/science-information-policy/"
ATTRIBUTION = (
    "Active fire / thermal anomaly data by NASA LANCE FIRMS (EOSDIS), "
    "VIIRS 375m. Normalized by AFET360."
)
ATTRIBUTION_URL = "https://firms.modaps.eosdis.nasa.gov/"

SOURCE_UUID = UUID("2e62e60e-7b25-5e8b-a7cc-9988f8a4b211")
SCHEDULE_SECONDS = 10_800  # 3 hours: matches global VIIRS NRT ~3h latency
MIN_SCHEDULE_SECONDS = 3_600
STALE_AFTER = timedelta(hours=12)
MAX_CSV_BYTES = 2_097_152  # 2 MiB bounded pilot ceiling
MAX_BBOX_SPAN_DEG = 5.0

FirmsSourceId = Literal[
    "VIIRS_SNPP_NRT",
    "VIIRS_SNPP_SP",
    "VIIRS_NOAA20_NRT",
    "VIIRS_NOAA20_SP",
    "VIIRS_NOAA21_NRT",
    "VIIRS_NOAA21_SP",
]
ProductFamily = Literal["NRT", "STANDARD"]
ConfidenceClass = Literal["LOW", "NOMINAL", "HIGH"]
BboxId = Literal["mugla-pilot-bbox"]


@dataclass(frozen=True)
class PilotBbox:
    bbox_id: BboxId
    label: str
    west: float
    south: float
    east: float
    north: float
    srid: int = 4326
    classification: Literal["PILOT_REQUEST_BBOX"] = "PILOT_REQUEST_BBOX"

    def api_param(self) -> str:
        """FIRMS Area API order: west,south,east,north (lon_min,lat_min,lon_max,lat_max)."""
        return f"{self.west},{self.south},{self.east},{self.north}"

    def contains(self, longitude: float, latitude: float, eps: float = 1e-6) -> bool:
        return (
            self.west - eps <= longitude <= self.east + eps
            and self.south - eps <= latitude <= self.north + eps
        )

    def polygon_wkt(self) -> str:
        return (
            f"POLYGON(({self.west} {self.south}, {self.east} {self.south}, "
            f"{self.east} {self.north}, {self.west} {self.north}, "
            f"{self.west} {self.south}))"
        )


PILOT_BBOXES: dict[BboxId, PilotBbox] = {
    "mugla-pilot-bbox": PilotBbox(
        bbox_id="mugla-pilot-bbox",
        label="Muğla pilot FIRMS istek kutusu (resmî il sınırı veya gözlem maskesi değildir)",
        west=27.2,
        south=36.3,
        east=29.7,
        north=37.6,
    ),
}


@dataclass(frozen=True)
class FirmsSourceSpec:
    source_id: FirmsSourceId
    dataset_id: UUID
    provider_id: str
    product_id: str
    satellite: str
    instrument: str
    product_family: ProductFamily
    nominal_resolution_m: int
    latency_note: str
    confidence_scale: str
    confidence_semantics: str
    license_ref: str
    attribution: str
    data_format: str
    supported_fields: tuple[str, ...]
    pilot_default: bool


VIIRS_MANDATORY_FIELDS: tuple[str, ...] = (
    "latitude",
    "longitude",
    "bright_ti4",
    "scan",
    "track",
    "acq_date",
    "acq_time",
    "satellite",
    "instrument",
    "confidence",
    "version",
    "bright_ti5",
    "frp",
    "daynight",
)
VIIRS_SP_FIELDS: tuple[str, ...] = (*VIIRS_MANDATORY_FIELDS, "type")

VIIRS_SOURCES: dict[FirmsSourceId, FirmsSourceSpec] = {
    "VIIRS_SNPP_NRT": FirmsSourceSpec(
        source_id="VIIRS_SNPP_NRT",
        dataset_id=UUID("3a4d620a-1767-513f-8b3d-90910f3c6a01"),
        provider_id=PROVIDER,
        product_id="VIIRS_SNPP_NRT",
        satellite="Suomi-NPP",
        instrument="VIIRS",
        product_family="NRT",
        nominal_resolution_m=375,
        latency_note="NASA yeni Suomi-NPP gözlem teslimini 2 Kasım 2026'da sonlandırdı. Bu kart tarihsel ürünü temsil eder.",
        confidence_scale="VIIRS_375M_LNH",
        confidence_semantics="Kategorik (l/low, n/nominal, h/high); kalibre edilmiş yangın olasılığı değildir.",
        license_ref=LICENSE,
        attribution=ATTRIBUTION,
        data_format="text/csv",
        supported_fields=VIIRS_MANDATORY_FIELDS,
        pilot_default=False,
    ),
    "VIIRS_SNPP_SP": FirmsSourceSpec(
        source_id="VIIRS_SNPP_SP",
        dataset_id=UUID("3a4d620a-1767-513f-8b3d-90910f3c6a02"),
        provider_id=PROVIDER,
        product_id="VIIRS_SNPP_SP",
        satellite="Suomi-NPP",
        instrument="VIIRS",
        product_family="STANDARD",
        nominal_resolution_m=375,
        latency_note="Standart bilimsel arşiv ürünü (NRT sonrası işlenmiş, gecikmeli).",
        confidence_scale="VIIRS_375M_LNH",
        confidence_semantics="Kategorik (l/low, n/nominal, h/high); kalibre edilmiş yangın olasılığı değildir.",
        license_ref=LICENSE,
        attribution=ATTRIBUTION,
        data_format="text/csv",
        supported_fields=VIIRS_SP_FIELDS,
        pilot_default=False,
    ),
    "VIIRS_NOAA20_NRT": FirmsSourceSpec(
        source_id="VIIRS_NOAA20_NRT",
        dataset_id=UUID("3a4d620a-1767-513f-8b3d-90910f3c6a03"),
        provider_id=PROVIDER,
        product_id="VIIRS_NOAA20_NRT",
        satellite="NOAA-20",
        instrument="VIIRS",
        product_family="NRT",
        nominal_resolution_m=375,
        latency_note="Küresel NRT genellikle ~3 saat içinde; Türkiye için ABD/Kanada URT/RT gecikmesi varsayılmaz.",
        confidence_scale="VIIRS_375M_LNH",
        confidence_semantics="Kategorik (l/low, n/nominal, h/high); kalibre edilmiş yangın olasılığı değildir.",
        license_ref=LICENSE,
        attribution=ATTRIBUTION,
        data_format="text/csv",
        supported_fields=VIIRS_MANDATORY_FIELDS,
        pilot_default=True,
    ),
    "VIIRS_NOAA20_SP": FirmsSourceSpec(
        source_id="VIIRS_NOAA20_SP",
        dataset_id=UUID("3a4d620a-1767-513f-8b3d-90910f3c6a04"),
        provider_id=PROVIDER,
        product_id="VIIRS_NOAA20_SP",
        satellite="NOAA-20",
        instrument="VIIRS",
        product_family="STANDARD",
        nominal_resolution_m=375,
        latency_note="Standart bilimsel arşiv ürünü (NRT sonrası işlenmiş, gecikmeli).",
        confidence_scale="VIIRS_375M_LNH",
        confidence_semantics="Kategorik (l/low, n/nominal, h/high); kalibre edilmiş yangın olasılığı değildir.",
        license_ref=LICENSE,
        attribution=ATTRIBUTION,
        data_format="text/csv",
        supported_fields=VIIRS_SP_FIELDS,
        pilot_default=False,
    ),
    "VIIRS_NOAA21_NRT": FirmsSourceSpec(
        source_id="VIIRS_NOAA21_NRT",
        dataset_id=UUID("3a4d620a-1767-513f-8b3d-90910f3c6a05"),
        provider_id=PROVIDER,
        product_id="VIIRS_NOAA21_NRT",
        satellite="NOAA-21",
        instrument="VIIRS",
        product_family="NRT",
        nominal_resolution_m=375,
        latency_note="Küresel NRT genellikle ~3 saat içinde; Türkiye için ABD/Kanada URT/RT gecikmesi varsayılmaz.",
        confidence_scale="VIIRS_375M_LNH",
        confidence_semantics="Kategorik (l/low, n/nominal, h/high); kalibre edilmiş yangın olasılığı değildir.",
        license_ref=LICENSE,
        attribution=ATTRIBUTION,
        data_format="text/csv",
        supported_fields=VIIRS_MANDATORY_FIELDS,
        pilot_default=True,
    ),
    "VIIRS_NOAA21_SP": FirmsSourceSpec(
        source_id="VIIRS_NOAA21_SP",
        dataset_id=UUID("3a4d620a-1767-513f-8b3d-90910f3c6a06"),
        provider_id=PROVIDER,
        product_id="VIIRS_NOAA21_SP",
        satellite="NOAA-21",
        instrument="VIIRS",
        product_family="STANDARD",
        nominal_resolution_m=375,
        latency_note="Standart bilimsel arşiv ürünü (NRT sonrası işlenmiş, gecikmeli).",
        confidence_scale="VIIRS_375M_LNH",
        confidence_semantics="Kategorik (l/low, n/nominal, h/high); kalibre edilmiş yangın olasılığı değildir.",
        license_ref=LICENSE,
        attribution=ATTRIBUTION,
        data_format="text/csv",
        supported_fields=VIIRS_SP_FIELDS,
        pilot_default=False,
    ),
}

PILOT_NRT_SOURCES: tuple[FirmsSourceId, ...] = (
    "VIIRS_NOAA20_NRT",
    "VIIRS_NOAA21_NRT",
)
