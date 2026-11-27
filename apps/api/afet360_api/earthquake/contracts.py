"""EQ-1 earthquake domain contracts, versioned research AOIs, and provider readiness."""

from datetime import UTC, datetime
from enum import StrEnum
from hashlib import sha256
from typing import Annotated, Any, Literal
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import Field, StrictBool, StrictInt, StrictStr, model_validator
from pyproj import Geod

from afet360_api.science.common import Contract, ScientificNumber, UtcTime
from afet360_api.science.spatial import BoundingBox, GeoPoint, GeoPolygon

EarthquakeProvider = Literal["usgs", "emsc", "isc", "afad"]

WGS84_GEOD = Geod(ellps="WGS84")

# Deterministic dataset UUIDs (preserving Phase 2D USGS UUIDs untouched).
USGS_SOURCE_ID = UUID("9b44d11e-eb0f-4995-96db-1b1d9710bb45")
USGS_DATASET_ID = UUID("baa4535d-3182-45c3-b228-fd3acd1c0a66")
EMSC_SOURCE_ID = UUID("c7e4f821-8b14-5c3a-9d12-4a8e9f2c1b01")
EMSC_DATASET_ID = UUID("c7e4f821-8b14-5c3a-9d12-4a8e9f2c1b02")
ISC_SOURCE_ID = UUID("d9a2b614-3e71-5f4c-8a23-7b5c1d9e2a01")
ISC_DATASET_ID = UUID("d9a2b614-3e71-5f4c-8a23-7b5c1d9e2a02")

USGS_LICENSE_URL = (
    "https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits"
)
EMSC_LICENSE_URL = "https://creativecommons.org/licenses/by/4.0/"
ISC_LICENSE_URL = "https://www.isc.ac.uk/iscbulletin/citing/"


class ReviewStatus(StrEnum):
    AUTOMATIC = "AUTOMATIC"
    REVIEWED = "REVIEWED"
    PRELIMINARY = "PRELIMINARY"
    FINAL = "FINAL"
    DELETED = "DELETED"
    UNKNOWN = "UNKNOWN"


class RightsStatus(StrEnum):
    PUBLIC_DOMAIN_USGS_AUTHORED = "PUBLIC_DOMAIN_USGS_AUTHORED"
    OPEN_CC_BY_4_0 = "OPEN_CC_BY_4_0"
    ACADEMIC_CITATION_REQUIRED = "ACADEMIC_CITATION_REQUIRED"
    CONTRIBUTOR_RIGHTS_UNVERIFIED = "CONTRIBUTOR_RIGHTS_UNVERIFIED"
    BLOCKED_RIGHTS_UNKNOWN = "BLOCKED_RIGHTS_UNKNOWN"
    BLOCKED_NO_HTTPS = "BLOCKED_NO_HTTPS"
    BLOCKED_REDISTRIBUTION_RESTRICTED = "BLOCKED_REDISTRIBUTION_RESTRICTED"
    BLOCKED_TLS_CHAIN = "BLOCKED_TLS_CHAIN"
    DEFERRED_EQ3 = "DEFERRED_EQ3"


def geodesic_distance_km(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Compute WGS84 ellipsoidal geodesic distance in kilometres.

    Avoids assuming a single UTM zone (e.g. EPSG:32635) across the full Aegean domain.
    """
    _, _, distance_m = WGS84_GEOD.inv(lon1, lat1, lon2, lat2)
    return float(distance_m) / 1000.0


def bbox_polygon(bbox: BoundingBox) -> GeoPolygon:
    return GeoPolygon(
        type="Polygon",
        coordinates=(
            (
                (bbox.west, bbox.south),
                (bbox.east, bbox.south),
                (bbox.east, bbox.north),
                (bbox.west, bbox.north),
                (bbox.west, bbox.south),
            ),
        ),
    )


class EarthquakeResearchAOI(Contract):
    aoi_id: UUID
    code: StrictStr = Field(min_length=3, max_length=64, pattern=r"^[a-z0-9-]+$")
    version: StrictStr = Field(min_length=1, max_length=24)
    name: StrictStr = Field(min_length=3, max_length=120)
    bounds_wgs84: BoundingBox
    geometry: GeoPolygon
    crs: Literal["EPSG:4326"] = "EPSG:4326"
    distance_method: Literal["WGS84_GEODESIC"] = "WGS84_GEODESIC"
    utm_zones_spanned: tuple[StrictStr, ...] = ("EPSG:32635", "EPSG:32636")
    valid_from: UtcTime
    valid_to: UtcTime | None = None
    parent_aoi_code: StrictStr | None = None
    research_purpose: StrictStr = Field(min_length=10, max_length=400)
    disclaimer: StrictStr = "Research domain boundary only; not an official administrative or tectonic boundary."
    provenance_ref: StrictStr = Field(min_length=3, max_length=128)


AEGEAN_BBOX = BoundingBox(west=25.0, south=35.0, east=31.5, north=40.5)
MUGLA_OFFSHORE_BBOX = BoundingBox(west=26.5, south=35.8, east=30.2, north=38.0)

APPROVED_EARTHQUAKE_AOIS: tuple[EarthquakeResearchAOI, ...] = (
    EarthquakeResearchAOI(
        aoi_id=uuid5(NAMESPACE_URL, "afet360:earthquake:aoi:eq-aoi-aegean-v1"),
        code="eq-aoi-aegean-v1",
        version="1.0.0",
        name="Aegean Region and Eastern Aegean Sea Research AOI v1",
        bounds_wgs84=AEGEAN_BBOX,
        geometry=bbox_polygon(AEGEAN_BBOX),
        utm_zones_spanned=("EPSG:32635", "EPSG:32636"),
        valid_from=datetime(2026, 11, 27, 0, 0, tzinfo=UTC),
        parent_aoi_code=None,
        research_purpose=(
            "Primary earthquake research domain covering Western Anatolian graben systems, "
            "Eastern Aegean Sea offshore faults, and eastern Hellenic Arc seismicity."
        ),
        provenance_ref="EQ-0-USER-APPROVAL-2026-11-27",
    ),
    EarthquakeResearchAOI(
        aoi_id=uuid5(NAMESPACE_URL, "afet360:earthquake:aoi:eq-aoi-mugla-offshore-v1"),
        code="eq-aoi-mugla-offshore-v1",
        version="1.0.0",
        name="Mugla and Offshore Seismic Focus Sub-Region v1",
        bounds_wgs84=MUGLA_OFFSHORE_BBOX,
        geometry=bbox_polygon(MUGLA_OFFSHORE_BBOX),
        utm_zones_spanned=("EPSG:32635", "EPSG:32636"),
        valid_from=datetime(2026, 11, 27, 0, 0, tzinfo=UTC),
        parent_aoi_code="eq-aoi-aegean-v1",
        research_purpose=(
            "Nested Mugla and adjacent offshore focus sub-region (Gulf of Gokova, Kos, "
            "Rhodes north, Fethiye-Burdur zone) independent of Wildfire Mugla AOI v1."
        ),
        provenance_ref="EQ-0-USER-APPROVAL-2026-11-27",
    ),
)

AOI_BY_KEY: dict[str, EarthquakeResearchAOI] = {
    aoi.code: aoi for aoi in APPROVED_EARTHQUAKE_AOIS
}


class MagnitudeMeasurement(Contract):
    """Single magnitude estimate preserving its original scale and author."""

    value: ScientificNumber
    magnitude_type: StrictStr | None = Field(default=None, max_length=32)
    uncertainty: Annotated[ScientificNumber, Field(ge=0)] | None = None
    agency: StrictStr | None = Field(default=None, max_length=64)
    is_preferred: StrictBool = False


class EarthquakeProviderRecord(Contract):
    """Normalized provider-level earthquake record keeping raw values separate.

    Missing values remain None; never fabricated as 0, False, or current timestamps.
    Different magnitude scales (Mw, ML, mb, Ms, mww, ...) are never equated.
    """

    provider: EarthquakeProvider
    product_id: StrictStr = Field(min_length=2, max_length=64)
    provider_event_id: StrictStr = Field(
        min_length=1, max_length=100, pattern=r"^[A-Za-z0-9_.:-]+$"
    )
    provider_revision_id: UUID | None = None
    origin_time: UtcTime
    latitude: Annotated[ScientificNumber, Field(ge=-90, le=90)]
    longitude: Annotated[ScientificNumber, Field(ge=-180, le=180)]
    depth_km: ScientificNumber | None = None
    depth_fixed: StrictBool | None = None
    magnitude: ScientificNumber | None = None
    magnitude_type: StrictStr | None = Field(default=None, max_length=32)
    magnitude_uncertainty: Annotated[ScientificNumber, Field(ge=0)] | None = None
    horizontal_uncertainty_km: Annotated[ScientificNumber, Field(ge=0)] | None = None
    vertical_uncertainty_km: Annotated[ScientificNumber, Field(ge=0)] | None = None
    origin_time_uncertainty_s: Annotated[ScientificNumber, Field(ge=0)] | None = None
    event_type: StrictStr | None = Field(default=None, max_length=48)
    review_status: ReviewStatus = ReviewStatus.UNKNOWN
    station_count: Annotated[StrictInt, Field(ge=0)] | None = None
    azimuthal_gap_deg: Annotated[ScientificNumber, Field(ge=0, le=360)] | None = None
    rms_residual_s: Annotated[ScientificNumber, Field(ge=0)] | None = None
    source_agency: StrictStr | None = Field(default=None, max_length=64)
    place: StrictStr | None = Field(default=None, max_length=250)
    published_at: UtcTime | None = None
    updated_at: UtcTime | None = None
    retrieved_at: UtcTime
    source_revision_id: UUID | None = None
    provenance_id: UUID | None = None
    alternative_origins_count: Annotated[StrictInt, Field(ge=0)] | None = None
    alternative_magnitudes: tuple[MagnitudeMeasurement, ...] = ()
    raw_payload: dict[str, Any] = Field(default_factory=dict)
    license_ref: StrictStr = Field(min_length=4, max_length=256)
    attribution: StrictStr = Field(min_length=2, max_length=256)
    rights_status: RightsStatus
    as_of_eligible: Literal[False] = False

    @model_validator(mode="after")
    def check_temporal_order(self) -> "EarthquakeProviderRecord":
        if self.updated_at is not None and self.updated_at < self.origin_time:
            raise ValueError("Provider updated_at cannot precede origin_time")
        if self.published_at is not None and self.published_at < self.origin_time:
            raise ValueError("Provider published_at cannot precede origin_time")
        return self

    @property
    def location(self) -> GeoPoint:
        return GeoPoint(type="Point", coordinates=(self.longitude, self.latitude))

    @property
    def content_checksum(self) -> str:
        """Deterministic SHA-256 of normalized scientific content (excluding retrieved_at)."""
        payload = self.model_dump(
            mode="json",
            exclude={
                "retrieved_at",
                "provider_revision_id",
                "source_revision_id",
                "provenance_id",
            },
        )
        return sha256(
            Contract.model_validate({}).model_dump_json().encode()
            if not payload
            else _canonical_json(payload).encode("utf-8")
        ).hexdigest()


def _canonical_json(value: Any) -> str:
    import json

    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


class CanonicalEarthquakeEvent(Contract):
    """Domain contract for a reconciled canonical earthquake event (populated in EQ-2).

    Kept strictly separate from EarthquakeProviderRecord; EQ-1 does NOT bulk-merge
    multi-source provider records into canonical events.
    """

    canonical_event_id: UUID
    preferred_provider: EarthquakeProvider
    preferred_provider_event_id: StrictStr
    preferred_provider_revision_id: UUID
    member_provider_revision_ids: Annotated[tuple[UUID, ...], Field(min_length=1)]
    reconciliation_protocol_version: StrictStr
    reconciliation_status: Literal[
        "SINGLE_SOURCE_UNRECONCILED", "MATCHED", "AMBIGUOUS_REVIEW_REQUIRED"
    ]
    created_at: UtcTime


class EarthquakeProviderReadinessItem(Contract):
    provider_id: StrictStr
    name: StrictStr
    product_id: StrictStr
    adapter_status: Literal["IMPLEMENTED", "METADATA_PROBE_ONLY", "BLOCKED", "DEFERRED"]
    ingestion_allowed: StrictBool
    automatic_collection_enabled: Literal[False] = False
    rights_status: RightsStatus
    license_ref: StrictStr | None = None
    attribution: StrictStr
    tls_status: Literal[
        "VERIFIED_STRICT", "HTTPS_TIMEOUT", "TLS_CHAIN_FAILED", "UNKNOWN"
    ]
    blocker_reason: StrictStr | None = None


PROVIDER_READINESS_CATALOG: tuple[EarthquakeProviderReadinessItem, ...] = (
    EarthquakeProviderReadinessItem(
        provider_id="usgs",
        name="USGS ANSS ComCat (NEIC USGS-authored subset)",
        product_id="usgs-neic-catalog",
        adapter_status="IMPLEMENTED",
        ingestion_allowed=True,
        rights_status=RightsStatus.PUBLIC_DOMAIN_USGS_AUTHORED,
        license_ref=USGS_LICENSE_URL,
        attribution="U.S. Geological Survey",
        tls_status="VERIFIED_STRICT",
        blocker_reason=(
            "Non-USGS ComCat contributor networks are not equated to USGS public domain "
            "and remain excluded from automated persistence unless rights are verified."
        ),
    ),
    EarthquakeProviderReadinessItem(
        provider_id="emsc",
        name="EMSC-CSEM SeismicPortal FDSN Event Service",
        product_id="emsc-seismicportal-fdsn-v1",
        adapter_status="IMPLEMENTED",
        ingestion_allowed=True,
        rights_status=RightsStatus.OPEN_CC_BY_4_0,
        license_ref=EMSC_LICENSE_URL,
        attribution="EMSC-CSEM (CC BY 4.0)",
        tls_status="VERIFIED_STRICT",
        blocker_reason="Bulk mirroring requires written EMSC permission; bounded queries only.",
    ),
    EarthquakeProviderReadinessItem(
        provider_id="isc",
        name="International Seismological Centre (ISC) FDSN Bulletin",
        product_id="isc-bulletin-fdsn-v1",
        adapter_status="IMPLEMENTED",
        ingestion_allowed=True,
        rights_status=RightsStatus.ACADEMIC_CITATION_REQUIRED,
        license_ref=ISC_LICENSE_URL,
        attribution="International Seismological Centre (ISC), https://doi.org/10.31905/D808B830",
        tls_status="VERIFIED_STRICT",
        blocker_reason=(
            "ISC Bulletin is distinct from ISC-GEM; reviewed bulletin has ~24 month delay; "
            "ISC-CEL remains sponsor-restricted and blocked."
        ),
    ),
    EarthquakeProviderReadinessItem(
        provider_id="afad",
        name="AFAD Deprem Dairesi Event Service v2",
        product_id="afad-event-apiv2",
        adapter_status="METADATA_PROBE_ONLY",
        ingestion_allowed=False,
        rights_status=RightsStatus.BLOCKED_RIGHTS_UNKNOWN,
        license_ref="https://deprem.afad.gov.tr/event-service",
        attribution="AFAD Deprem Dairesi",
        tls_status="VERIFIED_STRICT",
        blocker_reason=(
            "TLS probe succeeded, but permanent storage and redistribution license is "
            "unverified (BLOCKED_RIGHTS_UNKNOWN)."
        ),
    ),
    EarthquakeProviderReadinessItem(
        provider_id="koeri",
        name="B.U. Kandilli Observatory (KOERI-RETMC)",
        product_id="koeri-retmc-catalog",
        adapter_status="BLOCKED",
        ingestion_allowed=False,
        rights_status=RightsStatus.BLOCKED_NO_HTTPS,
        license_ref="http://www.koeri.boun.edu.tr/scripts/lst0.asp",
        attribution="B.U. KOERI-RETMC",
        tls_status="HTTPS_TIMEOUT",
        blocker_reason=(
            "HTTPS endpoint timed out (45s); plaintext HTTP ingestion and scraping are "
            "prohibited by AFET360 security policy."
        ),
    ),
    EarthquakeProviderReadinessItem(
        provider_id="mta",
        name="MTA Active Fault Map of Turkiye",
        product_id="mta-diri-fay-serisi-60",
        adapter_status="BLOCKED",
        ingestion_allowed=False,
        rights_status=RightsStatus.BLOCKED_REDISTRIBUTION_RESTRICTED,
        license_ref="https://www.mta.gov.tr/v3.0/hizmetler/yenilenmis-diri-fay-haritalari",
        attribution="MTA Genel Mudurlugu (All Rights Reserved)",
        tls_status="VERIFIED_STRICT",
        blocker_reason="All Rights Reserved copyright; no bulk download or redistribution without permission.",
    ),
    EarthquakeProviderReadinessItem(
        provider_id="efehr",
        name="EFEHR / ESHM20 European Seismic Hazard Platform",
        product_id="efehr-eshm20",
        adapter_status="BLOCKED",
        ingestion_allowed=False,
        rights_status=RightsStatus.BLOCKED_TLS_CHAIN,
        license_ref="https://doi.org/10.12686/a15",
        attribution="EFEHR / ETH Zurich",
        tls_status="TLS_CHAIN_FAILED",
        blocker_reason=(
            "hazard.efehr.org failed strict Python TLS verification; TLS verification is "
            "never disabled. Deferred to EQ-6 via verified DOI archive."
        ),
    ),
    EarthquakeProviderReadinessItem(
        provider_id="gem_gaf",
        name="GEM Global Active Faults Database",
        product_id="gem-gaf-db",
        adapter_status="DEFERRED",
        ingestion_allowed=False,
        rights_status=RightsStatus.DEFERRED_EQ3,
        license_ref="https://creativecommons.org/licenses/by-sa/4.0/",
        attribution="Global Earthquake Model Foundation (CC BY-SA 4.0)",
        tls_status="VERIFIED_STRICT",
        blocker_reason="Approved open license (CC BY-SA 4.0); bulk fault ingestion deferred to EQ-3.",
    ),
)
