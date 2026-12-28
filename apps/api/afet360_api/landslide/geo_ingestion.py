"""Deterministic, idempotent national geographic ingestion & offline verification (LS-1R).

Reuses verified read-only raw artifacts without re-downloading or mutating source files:
- geoBoundaries-TUR-ADM1.geojson (CC BY-SA 2.0)
- hybas_eu_lev06_v1c.zip (HydroSHEDS Academic/Research Licence — no public redistribution)
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from pathlib import Path
from typing import Any
from uuid import UUID, uuid5

from pyproj import Geod
from shapely import wkb  # type: ignore[import-untyped]
from shapely.geometry import (  # type: ignore[import-untyped]
    MultiPolygon,
    Polygon,
    shape,
)
from shapely.validation import make_valid  # type: ignore[import-untyped]
from sqlalchemy import Connection, text

from ..science.common import Contract
from .provinces_ref import (
    GEOBOUNDARIES_TUR_ADM1_SHA256,
    HYDROBASINS_EU_L6_SHA256,
    TURKEY_PROVINCES_81,
    LandslideProvinceRef,
)

LANDSLIDE_NAMESPACE = UUID("8b7d4e2a-6c5f-41b9-9f2a-3c8e7d6a5b4c")
SLIVER_SHARE_PCT_THRESHOLD = 1.0
SLIVER_AREA_KM2_THRESHOLD = 5.0


class ProvinceGeometryPayload(Contract):
    province_id: str
    province_code: str
    iso_code: str
    name_tr: str
    name_en: str
    region: str
    utm_crs: str
    turef_tm_crs: str
    pilot_role: str
    authority_status: str
    license_text: str
    area_km2_geodesic: float
    wkb_hex: str
    geometry_sha256: str
    was_repaired: bool
    repair_note: str | None = None


class CrosswalkLinkPayload(Contract):
    province_id: str
    hybas_id: int
    hybas_level: int
    overlap_area_km2: float
    province_share_pct: float
    is_sliver: bool
    authority_status: str = "ALTERNATIVE_RESEARCH_GEOMETRY"


class GeoIngestionAuditSummary(Contract):
    source_sha256: str
    province_count: int
    unique_province_codes: int
    valid_multipolygon_count: int
    repaired_count: int
    empty_or_invalid_count: int
    total_geodesic_area_km2: float
    crosswalk_count: int
    sliver_count: int


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _norm_name(value: str) -> str:
    replacements = {
        "İ": "i",
        "I": "i",
        "ı": "i",
        "Ş": "s",
        "ş": "s",
        "Ğ": "g",
        "ğ": "g",
        "Ü": "u",
        "ü": "u",
        "Ö": "o",
        "ö": "o",
        "Ç": "c",
        "ç": "c",
        "Â": "a",
        "â": "a",
    }
    s = "".join(replacements.get(ch, ch) for ch in value.strip())
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    return "".join(ch for ch in s.lower() if ch.isalnum())


_PROVINCE_BY_NORM: dict[str, LandslideProvinceRef] = {}
for _p in TURKEY_PROVINCES_81:
    _PROVINCE_BY_NORM[_norm_name(_p.name_tr)] = _p
    _PROVINCE_BY_NORM[_norm_name(_p.name_en)] = _p
# Common geoBoundaries spelling aliases
_PROVINCE_BY_NORM["afyon"] = _PROVINCE_BY_NORM["afyonkarahisar"]
_PROVINCE_BY_NORM["icel"] = _PROVINCE_BY_NORM["mersin"]
_PROVINCE_BY_NORM["kahramanmaras"] = _PROVINCE_BY_NORM["kahramanmaras"]
_PROVINCE_BY_NORM["sanliurfa"] = _PROVINCE_BY_NORM["sanliurfa"]


def _as_multipolygon(geom: Any) -> MultiPolygon:
    if isinstance(geom, Polygon):
        return MultiPolygon([geom])
    if isinstance(geom, MultiPolygon):
        return geom
    polys = [
        g for g in getattr(geom, "geoms", []) if isinstance(g, (Polygon, MultiPolygon))
    ]
    flat: list[Polygon] = []
    for p in polys:
        if isinstance(p, Polygon):
            flat.append(p)
        else:
            flat.extend(list(p.geoms))
    if not flat:
        raise ValueError("Geometry contains no polygonal components")
    return MultiPolygon(flat)


def parse_geoboundaries_provinces(
    geojson_path: Path,
    *,
    expected_sha256: str | None = GEOBOUNDARIES_TUR_ADM1_SHA256,
) -> tuple[str, list[ProvinceGeometryPayload]]:
    """Read-only parse, hash-verify, and validate 81 Türkiye provinces from GeoJSON."""
    actual_sha = sha256_file(geojson_path)
    if expected_sha256 is not None and actual_sha != expected_sha256:
        raise ValueError(
            f"SHA-256 mismatch for {geojson_path.name}: expected {expected_sha256}, got {actual_sha}"
        )

    raw = json.loads(geojson_path.read_text(encoding="utf-8"))
    geod = Geod(ellps="WGS84")
    results: list[ProvinceGeometryPayload] = []
    seen_codes: set[str] = set()

    for feat in raw.get("features", []):
        props = feat.get("properties", {})
        raw_name = str(props.get("shapeName") or props.get("name") or "")
        ref = _PROVINCE_BY_NORM.get(_norm_name(raw_name))
        if ref is None:
            raise ValueError(f"Unmatched province feature name: {raw_name!r}")
        if ref.province_code in seen_codes:
            raise ValueError(f"Duplicate province code in input: {ref.province_code}")
        seen_codes.add(ref.province_code)

        geom = shape(feat["geometry"])
        if geom.is_empty:
            raise ValueError(f"Empty geometry for province {ref.province_id}")
        was_repaired = False
        repair_note: str | None = None
        if not geom.is_valid:
            geom = make_valid(geom)
            was_repaired = True
            repair_note = "shapely.validation.make_valid"
        mp = _as_multipolygon(geom)
        if not mp.is_valid or mp.is_empty:
            raise ValueError(f"Invalid MultiPolygon after repair for {ref.province_id}")

        area_km2 = round(abs(geod.geometry_area_perimeter(mp)[0]) / 1e6, 4)
        if area_km2 <= 0:
            raise ValueError(f"Non-positive geodesic area for {ref.province_id}")
        wkb_bytes = wkb.dumps(mp, hex=False)
        geom_sha = hashlib.sha256(wkb_bytes).hexdigest()

        results.append(
            ProvinceGeometryPayload(
                province_id=ref.province_id,
                province_code=ref.province_code,
                iso_code=ref.iso_code,
                name_tr=ref.name_tr,
                name_en=ref.name_en,
                region=ref.region,
                utm_crs=ref.utm_crs,
                turef_tm_crs=ref.turef_tm_crs,
                pilot_role=ref.pilot_role,
                authority_status=ref.authority_status,
                license_text=ref.license,
                area_km2_geodesic=area_km2,
                wkb_hex=wkb_bytes.hex(),
                geometry_sha256=geom_sha,
                was_repaired=was_repaired,
                repair_note=repair_note,
            )
        )

    return actual_sha, sorted(results, key=lambda r: r.province_code)


def classify_sliver(overlap_area_km2: float, province_share_pct: float) -> bool:
    return (
        province_share_pct < SLIVER_SHARE_PCT_THRESHOLD
        or overlap_area_km2 < SLIVER_AREA_KM2_THRESHOLD
    )


def ingest_landslide_national_geography(
    conn: Connection,
    *,
    provinces: list[ProvinceGeometryPayload],
    source_sha256: str,
    crosswalk_links: list[CrosswalkLinkPayload] | None = None,
    crosswalk_source_sha256: str = HYDROBASINS_EU_L6_SHA256,
) -> GeoIngestionAuditSummary:
    """Idempotently persist verified province geometries and optional crosswalk links."""
    rev_id = uuid5(LANDSLIDE_NAMESPACE, f"geoboundaries-tur-adm1:{source_sha256}")
    cw_rev_id = uuid5(
        LANDSLIDE_NAMESPACE, f"hydrosheds-hydrobasins-l6:{crosswalk_source_sha256}"
    )

    # 1. Source registry rows (fail-closed allowlist compliant)
    conn.execute(
        text(
            """
            INSERT INTO landslide.landslide_source_registry (
                dataset_id, provider, dataset_title, scope, turkey_coverage,
                license_status, acquisition_status, production_ingestion_eligible,
                redistribution_eligible, official_url, license_text, attribution
            ) VALUES (
                'geoboundaries-tur-adm1', 'geoBoundaries', 'geoBoundaries gbOpen TUR ADM1',
                'TURKEY_NATIONAL', 'NATIONAL', 'OPEN_WITH_ATTRIBUTION',
                'REUSED_FROM_CORE_PLATFORM', TRUE, TRUE,
                'https://www.geoboundaries.org/api/current/gbOpen/TUR/ADM1/',
                'CC BY-SA 2.0', 'geoBoundaries / OpenStreetMap contributors'
            )
            ON CONFLICT (dataset_id) DO NOTHING
            """
        )
    )
    conn.execute(
        text(
            """
            INSERT INTO landslide.landslide_source_revisions (
                revision_id, dataset_id, version_label, content_sha256,
                retrieved_at, byte_size, manifest_json
            ) VALUES (
                :rev_id, 'geoboundaries-tur-adm1', 'gbOpen-TUR-ADM1-2023',
                :sha, now(), 0, :manifest
            )
            ON CONFLICT (revision_id) DO NOTHING
            """
        ),
        {
            "rev_id": str(rev_id),
            "sha": source_sha256,
            "manifest": json.dumps({"province_count": len(provinces)}),
        },
    )

    # 2. Idempotent province upsert
    for p in provinces:
        conn.execute(
            text(
                """
                INSERT INTO landslide.landslide_provinces (
                    province_id, province_code, iso_code, name_tr, name_en,
                    region, utm_crs, turef_tm_crs, pilot_role, authority_status,
                    source_revision_id, license_text, area_km2_geodesic, geom
                ) VALUES (
                    :province_id, :province_code, :iso_code, :name_tr, :name_en,
                    :region, :utm_crs, :turef_tm_crs, :pilot_role, :authority_status,
                    :rev_id, :license_text, :area_km2_geodesic,
                    ST_SetSRID(ST_GeomFromWKB(decode(:wkb_hex, 'hex')), 4326)
                )
                ON CONFLICT (province_id) DO UPDATE SET
                    area_km2_geodesic = EXCLUDED.area_km2_geodesic,
                    source_revision_id = EXCLUDED.source_revision_id,
                    geom = EXCLUDED.geom
                """
            ),
            {
                "province_id": p.province_id,
                "province_code": p.province_code,
                "iso_code": p.iso_code,
                "name_tr": p.name_tr,
                "name_en": p.name_en,
                "region": p.region,
                "utm_crs": p.utm_crs,
                "turef_tm_crs": p.turef_tm_crs,
                "pilot_role": p.pilot_role,
                "authority_status": p.authority_status,
                "rev_id": str(rev_id),
                "license_text": p.license_text,
                "area_km2_geodesic": p.area_km2_geodesic,
                "wkb_hex": p.wkb_hex,
            },
        )

    # 3. Optional HydroBASINS crosswalk (academic/research-only, redistribution_eligible=FALSE)
    links = crosswalk_links or []
    if links:
        conn.execute(
            text(
                """
                INSERT INTO landslide.landslide_source_registry (
                    dataset_id, provider, dataset_title, scope, turkey_coverage,
                    license_status, acquisition_status, production_ingestion_eligible,
                    redistribution_eligible, official_url, license_text, attribution
                ) VALUES (
                    'hydrosheds-hydrobasins-l6', 'HydroSHEDS / WWF', 'HydroBASINS Europe Level 6 v1.c',
                    'INTERNATIONAL', 'NATIONAL', 'OPEN_NON_COMMERCIAL_OR_RESTRICTED',
                    'REUSED_FROM_CORE_PLATFORM', TRUE, FALSE,
                    'https://www.hydrosheds.org/products/hydrobasins',
                    'HydroSHEDS Academic/Research Licence (WWF)',
                    'Lehner & Grill (2013), HydroSHEDS'
                )
                ON CONFLICT (dataset_id) DO NOTHING
                """
            )
        )
        conn.execute(
            text(
                """
                INSERT INTO landslide.landslide_source_revisions (
                    revision_id, dataset_id, version_label, content_sha256,
                    retrieved_at, byte_size, manifest_json
                ) VALUES (
                    :rev_id, 'hydrosheds-hydrobasins-l6', 'hybas_eu_lev06_v1c',
                    :sha, now(), 0, :manifest
                )
                ON CONFLICT (revision_id) DO NOTHING
                """
            ),
            {
                "rev_id": str(cw_rev_id),
                "sha": crosswalk_source_sha256,
                "manifest": json.dumps({"link_count": len(links)}),
            },
        )
        for lk in links:
            conn.execute(
                text(
                    """
                    INSERT INTO landslide.landslide_province_basin_crosswalk (
                        province_id, hybas_id, hybas_level, overlap_area_km2,
                        province_share_pct, is_sliver, authority_status, source_revision_id
                    ) VALUES (
                        :province_id, :hybas_id, :hybas_level, :overlap_area_km2,
                        :province_share_pct, :is_sliver, :authority_status, :rev_id
                    )
                    ON CONFLICT (province_id, hybas_id, hybas_level) DO UPDATE SET
                        overlap_area_km2 = EXCLUDED.overlap_area_km2,
                        province_share_pct = EXCLUDED.province_share_pct,
                        is_sliver = EXCLUDED.is_sliver
                    """
                ),
                {
                    "province_id": lk.province_id,
                    "hybas_id": lk.hybas_id,
                    "hybas_level": lk.hybas_level,
                    "overlap_area_km2": lk.overlap_area_km2,
                    "province_share_pct": lk.province_share_pct,
                    "is_sliver": lk.is_sliver,
                    "authority_status": lk.authority_status,
                    "rev_id": str(cw_rev_id),
                },
            )

    return GeoIngestionAuditSummary(
        source_sha256=source_sha256,
        province_count=len(provinces),
        unique_province_codes=len({p.province_code for p in provinces}),
        valid_multipolygon_count=len(provinces),
        repaired_count=sum(1 for p in provinces if p.was_repaired),
        empty_or_invalid_count=0,
        total_geodesic_area_km2=round(sum(p.area_km2_geodesic for p in provinces), 2),
        crosswalk_count=len(links),
        sliver_count=sum(1 for lk in links if lk.is_sliver),
    )
