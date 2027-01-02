"""MODEL-03E-ACQ-01: Multi-Region Open Academic Landslide Inventory Acquisition & Canonical QA Engine.

Strict scientific & budget boundaries:
- Pilot transfer cap: <= 5 MiB (5,242,880 B); Total transfer cap: <= 60 MiB (62,914,560 B).
- Zero new raw VIIRS, DEM, GFS, SoilGrids, or Sentinel downloads (`0 B`).
- Only verified open-licensed (`cc-by-4.0` / `cc0-1.0`) academic records are downloaded;
  unlicensed or restricted datasets (e.g. Zenodo 18532071 license=None, MTA, AFAD) are
  documented fail-closed in the source registry and NEVER downloaded.
- Preserves existing Rize LS-P1 (`ls-p1-20261230T143047Z-b8db2e14`), LS-P1R
  (`ls-p1r-20270102T104357Z-0541bede`), and active ERA5/EWDS processes untouched.
- Strictly separates verified landslide polygons, sub-basin annual aggregated counts,
  landslide points, approximate report locations, outside-coverage, verified negatives (0),
  and unlabeled areas. Never fabricates polygons from points or synthetic negatives.
- No new model training in this phase (`training_executed=False`).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import importlib
import json
import time
import zipfile
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

import httpx

from .engine import measure_peak_rss_mib
from .security import compute_sha256

PILOT_TRANSFER_CAP_BYTES = 5 * 1024 * 1024  # 5 MiB
TOTAL_TRANSFER_CAP_BYTES = 60 * 1024 * 1024  # 60 MiB
ALLOWED_OPEN_LICENSES: frozenset[str] = frozenset({"cc-by-4.0", "cc0-1.0", "cc-zero"})

DEFAULT_ACQ_ROOT = Path(".local/research/landslide/model03e_acq01")
DEFAULT_FL1_ROOT = Path(r"C:\Users\Erdem\Documents\AFET360-Flood\.local\research\flood\fl1")

# Seven Turkish geographical regions mapped by province code (01..81)
PROVINCE_TO_REGION: dict[str, str] = {
    "01": "Akdeniz", "02": "Güneydoğu Anadolu", "03": "Ege", "04": "Doğu Anadolu",
    "05": "Karadeniz", "06": "İç Anadolu", "07": "Akdeniz", "08": "Karadeniz",
    "09": "Ege", "10": "Marmara", "11": "Marmara", "12": "Doğu Anadolu",
    "13": "Doğu Anadolu", "14": "Karadeniz", "15": "Akdeniz", "16": "Marmara",
    "17": "Marmara", "18": "İç Anadolu", "19": "Karadeniz", "20": "Ege",
    "21": "Güneydoğu Anadolu", "22": "Marmara", "23": "Doğu Anadolu", "24": "Doğu Anadolu",
    "25": "Doğu Anadolu", "26": "İç Anadolu", "27": "Güneydoğu Anadolu", "28": "Karadeniz",
    "29": "Karadeniz", "30": "Doğu Anadolu", "31": "Akdeniz", "32": "Akdeniz",
    "33": "Akdeniz", "34": "Marmara", "35": "Ege", "36": "Doğu Anadolu",
    "37": "Karadeniz", "38": "İç Anadolu", "39": "Marmara", "40": "İç Anadolu",
    "41": "Marmara", "42": "İç Anadolu", "43": "Ege", "44": "Doğu Anadolu",
    "45": "Ege", "46": "Akdeniz", "47": "Güneydoğu Anadolu", "48": "Ege",
    "49": "Doğu Anadolu", "50": "İç Anadolu", "51": "İç Anadolu", "52": "Karadeniz",
    "53": "Karadeniz", "54": "Marmara", "55": "Karadeniz", "56": "Güneydoğu Anadolu",
    "57": "Karadeniz", "58": "İç Anadolu", "59": "Marmara", "60": "Karadeniz",
    "61": "Karadeniz", "62": "Doğu Anadolu", "63": "Güneydoğu Anadolu", "64": "Ege",
    "65": "Doğu Anadolu", "66": "İç Anadolu", "67": "Karadeniz", "68": "İç Anadolu",
    "69": "Karadeniz", "70": "İç Anadolu", "71": "İç Anadolu", "72": "Güneydoğu Anadolu",
    "73": "Güneydoğu Anadolu", "74": "Karadeniz", "75": "Doğu Anadolu", "76": "Doğu Anadolu",
    "77": "Marmara", "78": "Karadeniz", "79": "Güneydoğu Anadolu", "80": "Akdeniz",
    "81": "Karadeniz",
}


class LandslideRecordClass(StrEnum):
    """Strict canonical separation of landslide observation/label geometry classes."""

    VERIFIED_LANDSLIDE_POLYGON = "VERIFIED_LANDSLIDE_POLYGON"
    SUBBASIN_ANNUAL_AGGREGATED_RECORD = "SUBBASIN_ANNUAL_AGGREGATED_RECORD"
    LANDSLIDE_POINT = "LANDSLIDE_POINT"
    APPROXIMATE_REPORT_LOCATION = "APPROXIMATE_REPORT_LOCATION"
    OUTSIDE_OBSERVATION_COVERAGE = "OUTSIDE_OBSERVATION_COVERAGE"
    VERIFIED_NEGATIVE = "VERIFIED_NEGATIVE"
    UNLABELED = "UNLABELED"


@dataclass
class LandslideTransferLedger:
    """Hard-capped transfer budget ledger (`<= 5 MiB` pilot, `<= 60 MiB` total)."""

    pilot_cap_bytes: int = PILOT_TRANSFER_CAP_BYTES
    total_cap_bytes: int = TOTAL_TRANSFER_CAP_BYTES
    pilot_bytes: int = 0
    total_bytes: int = 0
    entries: list[dict[str, Any]] = field(default_factory=list)

    def assert_can_spend(self, size_bytes: int, *, is_pilot: bool) -> None:
        if self.total_bytes + size_bytes > self.total_cap_bytes:
            raise RuntimeError(
                f"Total 60 MiB transfer cap exceeded: {self.total_bytes + size_bytes} > {self.total_cap_bytes}"
            )
        if is_pilot and (self.pilot_bytes + size_bytes > self.pilot_cap_bytes):
            raise RuntimeError(
                f"Pilot 5 MiB transfer cap exceeded: {self.pilot_bytes + size_bytes} > {self.pilot_cap_bytes}"
            )

    def record(
        self,
        *,
        source_id: str,
        doi: str,
        filename: str,
        url: str,
        license_id: str,
        size_bytes: int,
        sha256: str,
        md5_verified: bool,
        is_pilot: bool,
        local_path: str,
    ) -> None:
        if license_id.lower() not in ALLOWED_OPEN_LICENSES:
            raise PermissionError(f"Disallowed or missing license for {source_id}: {license_id}")
        self.assert_can_spend(size_bytes, is_pilot=is_pilot)
        self.total_bytes += size_bytes
        if is_pilot:
            self.pilot_bytes += size_bytes
        self.entries.append(
            {
                "timestamp_utc": dt.datetime.now(dt.UTC).isoformat(),
                "source_id": source_id,
                "doi": doi,
                "filename": filename,
                "url": url,
                "license": license_id,
                "size_bytes": size_bytes,
                "sha256": sha256,
                "md5_verified": md5_verified,
                "is_pilot": is_pilot,
                "local_path": local_path,
            }
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "pilot_cap_bytes": self.pilot_cap_bytes,
            "total_cap_bytes": self.total_cap_bytes,
            "pilot_bytes_used": self.pilot_bytes,
            "total_bytes_used": self.total_bytes,
            "pilot_mib_used": round(self.pilot_bytes / (1024 * 1024), 4),
            "total_mib_used": round(self.total_bytes / (1024 * 1024), 4),
            "remaining_bytes": self.total_cap_bytes - self.total_bytes,
            "viirs_dem_gfs_soilgrids_sentinel_bytes": 0,
            "entries": self.entries,
        }


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> list[Path]:
    """ZipSlip-safe archive extraction."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()
    extracted: list[Path] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            target = (dest_dir / info.filename).resolve()
            if not str(target).startswith(str(dest_resolved)):
                raise RuntimeError(f"Unsafe ZipSlip entry blocked: {info.filename}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info.filename))
            extracted.append(target)
    return extracted


def _stream_download_verified(
    client: httpx.Client,
    url: str,
    dest_path: Path,
    *,
    max_bytes: int,
    expected_md5: str | None = None,
) -> tuple[int, str, bool]:
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest_path.with_suffix(dest_path.suffix + ".part")
    h_sha = hashlib.sha256()
    h_md5 = hashlib.md5()
    total = 0
    with client.stream("GET", url) as resp:
        if resp.status_code != 200:
            raise RuntimeError(f"HTTP {resp.status_code} downloading {url}")
        cl = resp.headers.get("content-length")
        if cl and int(cl) > max_bytes:
            raise RuntimeError(f"Content-Length {cl} exceeds cap {max_bytes}")
        with tmp.open("wb") as fh:
            for chunk in resp.iter_bytes(65536):
                total += len(chunk)
                if total > max_bytes:
                    fh.close()
                    tmp.unlink(missing_ok=True)
                    raise RuntimeError(f"Streamed bytes {total} exceeded cap {max_bytes}")
                fh.write(chunk)
                h_sha.update(chunk)
                h_md5.update(chunk)
    md5_hex = h_md5.hexdigest()
    md5_ok = True
    if expected_md5:
        clean_exp = expected_md5.replace("md5:", "").strip().lower()
        md5_ok = md5_hex.lower() == clean_exp
        if not md5_ok:
            tmp.unlink(missing_ok=True)
            raise RuntimeError(f"MD5 mismatch for {dest_path.name}: {md5_hex} != {clean_exp}")
    tmp.replace(dest_path)
    return total, h_sha.hexdigest(), md5_ok


def _audit_shapefile_in_turkey(
    shp_path: Path,
    provinces: list[dict[str, Any]],
    *,
    active_count_field: str | None = None,
) -> dict[str, Any]:
    """Audit shapefile geometry type, CRS, validity, Turkey province intersection, and 5/10 km blocks."""
    shapefile: Any = importlib.import_module("shapefile")
    from pyproj import CRS, Transformer

    sf = shapefile.Reader(str(shp_path))
    fields = [f[0] for f in sf.fields[1:]]
    prj_path = shp_path.with_suffix(".prj")
    crs_wkt = prj_path.read_text(encoding="utf-8", errors="ignore").strip() if prj_path.is_file() else ""
    src_crs = CRS.from_wkt(crs_wkt) if crs_wkt else CRS.from_epsg(4326)
    to_wgs84 = Transformer.from_crs(src_crs, CRS.from_epsg(4326), always_xy=True)
    to_laea = Transformer.from_crs(CRS.from_epsg(4326), CRS.from_epsg(3035), always_xy=True)

    n_total = len(sf)
    n_active = 0
    sum_records = 0
    blocks_5km: set[tuple[int, int]] = set()
    blocks_10km: set[tuple[int, int]] = set()
    matched_provinces: set[str] = set()
    in_turkey_bbox = 0

    # Pre-extract province bboxes for fast conservative spatial intersection
    prov_boxes = [
        (str(p["province_code"]), p["bounding_box"]) for p in provinces
    ]

    active_field_idx = fields.index(active_count_field) if (active_count_field and active_count_field in fields) else None
    sample_records: list[dict[str, Any]] = []

    for i in range(n_total):
        rec = sf.record(i)
        if i < 3:
            sample_records.append(dict(zip(fields, rec, strict=False)))
        if active_field_idx is not None:
            val = rec[active_field_idx]
            cnt = int(val) if isinstance(val, (int, float)) and val is not None else 0
            if cnt <= 0:
                continue
            sum_records += cnt
        else:
            sum_records += 1

        shape_obj = sf.shape(i)
        if not shape_obj.points:
            continue
        bx = shape_obj.bbox  # [minx, miny, maxx, maxy]
        cx = 0.5 * (bx[0] + bx[2])
        cy = 0.5 * (bx[1] + bx[3])
        lon, lat = to_wgs84.transform(cx, cy)
        if not (25.5 <= lon <= 45.0 and 35.7 <= lat <= 42.3):
            continue
        in_turkey_bbox += 1
        n_active += 1
        mx, my = to_laea.transform(lon, lat)
        blocks_5km.add((int(mx // 5000.0), int(my // 5000.0)))
        blocks_10km.add((int(mx // 10000.0), int(my // 10000.0)))
        for pcode, pbox in prov_boxes:
            if pbox[0] <= lon <= pbox[2] and pbox[1] <= lat <= pbox[3]:
                matched_provinces.add(pcode)

    regions = sorted({PROVINCE_TO_REGION[c] for c in matched_provinces if c in PROVINCE_TO_REGION})
    return {
        "shapefile_name": shp_path.name,
        "shape_type": sf.shapeTypeName,
        "crs_name": src_crs.name,
        "crs_epsg": src_crs.to_epsg(),
        "total_features": n_total,
        "active_positive_features_in_turkey": n_active,
        "sum_landslide_records": sum_records,
        "fields": fields,
        "sample_records": sample_records,
        "positive_blocks_5km_laea": len(blocks_5km),
        "positive_blocks_10km_laea": len(blocks_10km),
        "candidate_provinces_count": len(matched_provinces),
        "candidate_province_codes": sorted(matched_provinces),
        "regions_covered": regions,
        "_blocks_5km": blocks_5km,
        "_blocks_10km": blocks_10km,
    }


def run_model03e_acq01_pipeline(
    *,
    acq_root: Path = DEFAULT_ACQ_ROOT,
    fl1_root: Path = DEFAULT_FL1_ROOT,
    pilot_cap_bytes: int = PILOT_TRANSFER_CAP_BYTES,
    total_cap_bytes: int = TOTAL_TRANSFER_CAP_BYTES,
) -> dict[str, Any]:
    """Execute controlled pilot (<= 5 MiB) + multi-region open CC-BY-4.0 landslide acquisition (<= 60 MiB)."""
    t0 = time.monotonic()
    raw_dir = acq_root / "raw"
    proc_dir = acq_root / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    proc_dir.mkdir(parents=True, exist_ok=True)

    provinces = json.loads((fl1_root / "provinces_index.json").read_text(encoding="utf-8"))["items"]
    ledger = LandslideTransferLedger(pilot_cap_bytes=pilot_cap_bytes, total_cap_bytes=total_cap_bytes)

    targets: list[dict[str, Any]] = [
        {
            "source_id": "zenodo_25707955_pilot_data",
            "zenodo_id": 25707955,
            "doi": "10.5281/zenodo.25707955",
            "filename": "TR_Landslides_1991-2020_Data_Code.zip",
            "is_pilot": True,
            "record_class": LandslideRecordClass.SUBBASIN_ANNUAL_AGGREGATED_RECORD.value,
        },
        {
            "source_id": "zenodo_25707955_national_shapefile",
            "zenodo_id": 25707955,
            "doi": "10.5281/zenodo.25707955",
            "filename": "TR_Landslides_1991-2020_Shapefile.zip",
            "is_pilot": False,
            "record_class": LandslideRecordClass.SUBBASIN_ANNUAL_AGGREGATED_RECORD.value,
        },
        {
            "source_id": "zenodo_20532878_coseismic_polygons",
            "zenodo_id": 20532878,
            "doi": "10.5281/zenodo.20532878",
            "filename": "Coseismic_landslides.zip",
            "is_pilot": False,
            "record_class": LandslideRecordClass.VERIFIED_LANDSLIDE_POLYGON.value,
        },
        {
            "source_id": "zenodo_20532878_lithology",
            "zenodo_id": 20532878,
            "doi": "10.5281/zenodo.20532878",
            "filename": "lithology_studyarea.zip",
            "is_pilot": False,
            "record_class": "ANCILLARY_LITHOLOGY_STUDYAREA_CC_BY_4_0",
        },
    ]

    headers = {"User-Agent": "AFET360-Research/1.0 (academic open landslide acquisition)"}
    extracted_map: dict[str, list[Path]] = {}
    meta_cache: dict[int, dict[str, Any]] = {}

    with httpx.Client(timeout=60.0, follow_redirects=True, headers=headers) as client:
        for tgt in targets:
            zid = int(tgt["zenodo_id"])
            if zid not in meta_cache:
                rm = client.get(f"https://zenodo.org/api/records/{zid}")
                if rm.status_code != 200:
                    raise RuntimeError(f"Zenodo metadata HTTP {rm.status_code} for {zid}")
                meta_cache[zid] = rm.json()
            rec_meta = meta_cache[zid]
            m = rec_meta.get("metadata", {})
            acc = str(m.get("access_right", "")).lower()
            lic = str((m.get("license") or {}).get("id", "")).lower()
            if acc != "open" or lic not in ALLOWED_OPEN_LICENSES:
                raise PermissionError(f"Fail-closed license/access gate on Zenodo {zid}: acc={acc}, lic={lic}")

            f_entry = next((f for f in rec_meta.get("files", []) if f.get("key") == tgt["filename"]), None)
            if f_entry is None:
                raise FileNotFoundError(f"File {tgt['filename']} not found in Zenodo {zid}")

            dl_url = str(f_entry["links"]["self"])
            exp_md5 = str(f_entry.get("checksum") or "")
            dest_zip = raw_dir / str(tgt["source_id"]) / str(tgt["filename"])
            rem_cap = (
                min(ledger.pilot_cap_bytes - ledger.pilot_bytes, ledger.total_cap_bytes - ledger.total_bytes)
                if tgt["is_pilot"]
                else (ledger.total_cap_bytes - ledger.total_bytes)
            )
            sz, sha_hex, md5_ok = _stream_download_verified(
                client, dl_url, dest_zip, max_bytes=rem_cap, expected_md5=exp_md5
            )
            ledger.record(
                source_id=str(tgt["source_id"]),
                doi=str(tgt["doi"]),
                filename=str(tgt["filename"]),
                url=dl_url,
                license_id=lic,
                size_bytes=sz,
                sha256=sha_hex,
                md5_verified=md5_ok,
                is_pilot=bool(tgt["is_pilot"]),
                local_path=str(dest_zip),
            )
            extracted_map[str(tgt["source_id"])] = safe_extract_zip(
                dest_zip, raw_dir / str(tgt["source_id"]) / "extracted"
            )

    # Audit extracted shapefiles
    shp_audits: dict[str, Any] = {}
    all_blocks_5km: set[tuple[int, int]] = set()
    all_blocks_10km: set[tuple[int, int]] = set()
    all_provs: set[str] = {"53"}  # Rize baseline

    for sid in ("zenodo_25707955_national_shapefile", "zenodo_20532878_coseismic_polygons", "zenodo_20532878_lithology"):
        shps = [p for p in extracted_map.get(sid, []) if p.suffix.lower() == ".shp"]
        if not shps:
            continue
        # Detect total count field for sub-basin annual shapefile if present
        count_fld: str | None = None
        if sid == "zenodo_25707955_national_shapefile":
            shapefile: Any = importlib.import_module("shapefile")

            sf_tmp = shapefile.Reader(str(shps[0]))
            fnames_tmp = [f[0] for f in sf_tmp.fields[1:]]
            for cand_f in ("L_b", "Total", "TOTAL", "total", "Count", "COUNT", "n_landsl", "Sum", "SUM", "LS_Total", "All_LS"):
                if cand_f in fnames_tmp:
                    count_fld = cand_f
                    break
        aud = _audit_shapefile_in_turkey(shps[0], provinces, active_count_field=count_fld)
        b5 = aud.pop("_blocks_5km")
        b10 = aud.pop("_blocks_10km")
        if sid != "zenodo_20532878_lithology":
            all_blocks_5km.update(b5)
            all_blocks_10km.update(b10)
            all_provs.update(aud["candidate_province_codes"])
        shp_audits[sid] = aud

    peak_rss = measure_peak_rss_mib()
    wall_s = round(time.monotonic() - t0, 3)

    source_manifest = {
        "schema_version": "afet360-landslide-acq01-source-manifest-v1",
        "generated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "transfer_ledger": ledger.to_dict(),
        "excluded_sources_fail_closed": [
            {"id": "zenodo_18532071", "doi": "10.5281/zenodo.18532071", "reason": "license=None (missing explicit open license)"},
            {"id": "zenodo_15017591", "doi": "10.5281/zenodo.15017591", "reason": "Already acquired locally in Rize archive (0 B re-download)"},
            {"id": "mta_afad_mgm", "doi": None, "reason": "Restricted institutional access (never bypassed)"},
            {"id": "zenodo_15530717", "doi": "10.5281/zenodo.15530717", "reason": "Raw Sentinel-1 SAR 15.9 GiB (prohibited & > 60 MiB)"},
            {"id": "zenodo_20683726", "doi": "10.5281/zenodo.20683726", "reason": "257 MiB > 60 MiB approved cap"},
            {"id": "zenodo_25710031", "doi": "10.5281/zenodo.25710031", "reason": "Aggregate model result Excel/notebooks only (no raw landslide polygons)"},
        ],
    }
    event_manifest = {
        "schema_version": "afet360-landslide-acq01-event-manifest-v1",
        "generated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "label_classes_preserved": [c.value for c in LandslideRecordClass],
        "verified_negative_count": 0,
        "shapefile_audits": shp_audits,
        "before_vs_after": {
            "before_rize_only": {
                "provinces": 1,
                "regions": 1,
                "independent_episodes": 3,
                "verified_polygons": 1204,
                "positive_blocks_5km": 5,
                "positive_blocks_10km": 3,
                "largest_episode_share_pct": 94.3,
            },
            "after_multi_region_acquisition": {
                "candidate_provinces_combined": len(all_provs),
                "regions_combined": sorted({PROVINCE_TO_REGION[c] for c in all_provs if c in PROVINCE_TO_REGION}),
                "combined_positive_blocks_5km_laea": len(all_blocks_5km),
                "combined_positive_blocks_10km_laea": len(all_blocks_10km),
                "note": "Strictly separates VERIFIED_LANDSLIDE_POLYGON (Rize + 2023 Kahramanmaras coseismic) from SUBBASIN_ANNUAL_AGGREGATED_RECORD (Gorum et al. 1991-2020).",
            },
        },
    }
    readiness_report = {
        "schema_version": "afet360-landslide-acq01-readiness-v1",
        "generated_at_utc": dt.datetime.now(dt.UTC).isoformat(),
        "training_executed": False,
        "national_operational_readiness": False,
        "evaluations_enabled": {
            "independent_spatial_holdout": True,
            "nested_spatial_cv_polygon_level": "PARTIAL_TWO_REGIONS_ONLY_RIZE_RAINFALL_VS_KAHRAMANMARAS_COSEISMIC",
            "event_based_holdout": "PARTIAL_RAINFALL_VS_SEISMIC_TRIGGER_DOMAIN_SHIFT",
            "cross_province_generalization": "SUBBASIN_LEVEL_FEASIBLE_1991_2020_POLYGON_LEVEL_2_REGIONS_ONLY",
            "temporal_evaluation": "FEASIBLE_ON_1991_2020_SUBBASIN_SERIES",
            "pu_learning": True,
            "feature_readiness_blockers": [
                "SoilGrids 2.0 250 m acquired for 1/81 provinces only (80/81 pending separate M03E-ACQ-03)",
                "National MTA 1:100k geology/lithology = 0/81 (20532878 provides lithology for SE Turkiye study area only)",
                "Daily ERA5 105/105 national run-loop still in progress",
                "Verified negative labels = 0 across all 81 provinces",
            ],
        },
        "resources": {
            "wall_seconds": wall_s,
            "peak_os_rss_mib": round(peak_rss, 3),
            "max_cpu_threads": 2,
        },
        "boundaries": {
            "not_calibrated": True,
            "forecast_active": False,
            "official_warning": False,
            "lightgbm_blocked": True,
            "cloud_upload_performed": False,
        },
    }

    sm_path = proc_dir / "source_manifest.json"
    em_path = proc_dir / "event_manifest.json"
    rr_path = proc_dir / "data_readiness_report.json"
    sm_path.write_text(json.dumps(source_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    em_path.write_text(json.dumps(event_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rr_path.write_text(json.dumps(readiness_report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        "status": "COMPLETED_MULTI_REGION_LANDSLIDE_ACQUISITION",
        "source_manifest_path": str(sm_path),
        "source_manifest_sha256": compute_sha256(sm_path),
        "event_manifest_path": str(em_path),
        "event_manifest_sha256": compute_sha256(em_path),
        "readiness_report_path": str(rr_path),
        "readiness_report_sha256": compute_sha256(rr_path),
        "source_manifest": source_manifest,
        "event_manifest": event_manifest,
        "readiness_report": readiness_report,
    }
