"""Build the compact, pickle-free EQ-P1/P2 earthquake catalog package for Kaggle MODEL-02R.

Reads verified local earthquake archives strictly read-only, reconciles eq2-aegean-v1 via
afet360_api.earthquake.reconciliation (19,582 provider records -> 11,026 canonical events),
reads eq4-mugla-offshore-lowmag-v2 canonical_events.ndjson (48,934 canonical events),
extracts the 6 verified EQ-6 / EQ-BE1 aftershock sequence cohorts using WGS84 Haversine
distances, and writes a compact allow_pickle=False NPZ + JSON manifest + SHA-256 files
under .local/model02_packages/.
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
API_ROOT = REPO_ROOT / "apps" / "api"
if str(API_ROOT) not in sys.path:
    sys.path.insert(0, str(API_ROOT))

from afet360_api.earthquake.contracts import EarthquakeProviderRecord  # type: ignore[import-untyped]  # noqa: E402
from afet360_api.earthquake.reconciliation import reconcile_catalog  # type: ignore[import-untyped]  # noqa: E402
from afet360_api.earthquake.seismicity import normalize_magnitude_family  # type: ignore[import-untyped]  # noqa: E402

DEFAULT_ARCHIVE_ROOT = Path(
    r"C:\Users\Erdem\Documents\AFET360-Earthquake\.local\research\earthquake"
)
DEFAULT_OUT_DIR = REPO_ROOT / ".local" / "model02_packages"

MAG_FAMILY_LABELS: tuple[str, ...] = (
    "UNKNOWN",
    "MW_FAMILY",
    "ML_FAMILY",
    "MB_FAMILY",
    "MS_FAMILY",
    "MD_FAMILY",
    "OTHER",
)
MAG_FAMILY_TO_CODE: dict[str, int] = {name: idx for idx, name in enumerate(MAG_FAMILY_LABELS)}

PROVIDER_LABELS: tuple[str, ...] = ("unknown", "usgs", "emsc", "isc", "afad")
PROVIDER_TO_CODE: dict[str, int] = {name: idx for idx, name in enumerate(PROVIDER_LABELS)}

# Verified EQ-6 & EQ-BE1 aftershock sequence definitions (4 physical mainshocks, 6 cohorts)
VERIFIED_SEQUENCES: tuple[dict[str, Any], ...] = (
    {
        "sequence_name": "2017_Bodrum_Kos_M2.0",
        "snapshot": "eq4-mugla-offshore-lowmag-v2",
        "aoi": "eq-aoi-mugla-offshore-v1",
        "origin_time": "2017-07-20T22:31:11.642000Z",
        "lat": 36.9674,
        "lon": 27.4232,
        "mag": 6.64,
        "mag_type": "MW",
        "radius_km": 60.0,
        "window_days": 90.0,
        "mc": 2.0,
    },
    {
        "sequence_name": "2017_Bodrum_Kos_M3.0",
        "snapshot": "eq4-mugla-offshore-lowmag-v2",
        "aoi": "eq-aoi-mugla-offshore-v1",
        "origin_time": "2017-07-20T22:31:11.642000Z",
        "lat": 36.9674,
        "lon": 27.4232,
        "mag": 6.64,
        "mag_type": "MW",
        "radius_km": 60.0,
        "window_days": 90.0,
        "mc": 3.0,
    },
    {
        "sequence_name": "2020_Samos_Izmir_M3.5_R60km",
        "snapshot": "eq2-aegean-v1",
        "aoi": "eq-aoi-aegean-v1",
        "origin_time": "2020-10-30T11:51:27.322000Z",
        "lat": 37.9051,
        "lon": 26.7559,
        "mag": 6.99,
        "mag_type": "MW",
        "radius_km": 60.0,
        "window_days": 90.0,
        "mc": 3.5,
    },
    {
        "sequence_name": "2020_Samos_Izmir_M3.5_R70km_v2",
        "snapshot": "eq2-aegean-v1",
        "aoi": "eq-aoi-aegean-v1",
        "origin_time": "2020-10-30T11:51:27.322000Z",
        "lat": 37.9051,
        "lon": 26.7559,
        "mag": 6.99,
        "mag_type": "MW",
        "radius_km": 70.0,
        "window_days": 90.0,
        "mc": 3.5,
    },
    {
        "sequence_name": "2017_Lesvos_Midilli_M3.5",
        "snapshot": "eq2-aegean-v1",
        "aoi": "eq-aoi-aegean-v1",
        "origin_time": "2017-06-12T12:28:38.669000Z",
        "lat": 38.8846,
        "lon": 26.3440,
        "mag": 6.36,
        "mag_type": "MW",
        "radius_km": 60.0,
        "window_days": 90.0,
        "mc": 3.5,
    },
    {
        "sequence_name": "2019_Denizli_Bozkurt_M3.5",
        "snapshot": "eq2-aegean-v1",
        "aoi": "eq-aoi-aegean-v1",
        "origin_time": "2019-08-08T11:25:30.502000Z",
        "lat": 37.8642,
        "lon": 29.6617,
        "mag": 5.88,
        "mag_type": "MW",
        "radius_km": 60.0,
        "window_days": 90.0,
        "mc": 3.5,
    },
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _parse_iso_epoch(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone(timezone.utc).timestamp()


def _mag_family_code(raw_type: str | None) -> int:
    fam = normalize_magnitude_family(raw_type)
    if fam in MAG_FAMILY_TO_CODE:
        return MAG_FAMILY_TO_CODE[fam]
    return MAG_FAMILY_TO_CODE["OTHER"]


def _provider_code(raw_provider: str | None) -> int:
    if not raw_provider:
        return 0
    return PROVIDER_TO_CODE.get(raw_provider.strip().lower(), 0)


def _haversine_km_vec(
    lat0: float, lon0: float, lats: np.ndarray[Any, Any], lons: np.ndarray[Any, Any]
) -> np.ndarray[Any, Any]:
    r_earth = 6371.0088
    lat0_r = math.radians(lat0)
    lon0_r = math.radians(lon0)
    lats_r = np.radians(lats)
    lons_r = np.radians(lons)
    dlat = lats_r - lat0_r
    dlon = lons_r - lon0_r
    a = np.sin(dlat / 2.0) ** 2 + math.cos(lat0_r) * np.cos(lats_r) * (np.sin(dlon / 2.0) ** 2)
    return np.asarray(2.0 * r_earth * np.arcsin(np.sqrt(np.clip(a, 0.0, 1.0))), dtype=np.float64)


def _load_aegean_canonical(ndjson_path: Path) -> dict[str, np.ndarray[Any, Any]]:
    records: list[EarthquakeProviderRecord] = []
    with ndjson_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            s = line.strip()
            if not s:
                continue
            records.append(EarthquakeProviderRecord.model_validate_json(s))
    result = reconcile_catalog(records, snapshot_label="eq2-aegean-v1")
    ambiguous_ids: set[str] = set()
    for pair in result.ambiguous_queue:
        ambiguous_ids.add(f"{pair.record_a_provider}:{pair.record_a_event_id}")
        ambiguous_ids.add(f"{pair.record_b_provider}:{pair.record_b_event_id}")

    events = sorted(result.canonical_events, key=lambda e: e.origin_time)
    n = len(events)
    epoch_s = np.empty(n, dtype=np.float64)
    lat = np.empty(n, dtype=np.float64)
    lon = np.empty(n, dtype=np.float64)
    depth_km = np.full(n, np.nan, dtype=np.float64)
    mag = np.full(n, np.nan, dtype=np.float64)
    mag_fam = np.zeros(n, dtype=np.int8)
    prov = np.zeros(n, dtype=np.int8)
    is_amb = np.zeros(n, dtype=np.uint8)

    for i, ev in enumerate(events):
        epoch_s[i] = ev.origin_time.astimezone(timezone.utc).timestamp()
        lat[i] = float(ev.latitude)
        lon[i] = float(ev.longitude)
        if ev.depth_km is not None:
            depth_km[i] = float(ev.depth_km)
        if ev.magnitude is not None:
            mag[i] = float(ev.magnitude)
        mag_fam[i] = _mag_family_code(ev.magnitude_type)
        prov[i] = _provider_code(ev.preferred_provider)
        if any(mid in ambiguous_ids for mid in ev.member_identities):
            is_amb[i] = 1

    return {
        "aegean_epoch_s": epoch_s,
        "aegean_lat": lat,
        "aegean_lon": lon,
        "aegean_depth_km": depth_km,
        "aegean_mag": mag,
        "aegean_mag_family_code": mag_fam,
        "aegean_provider_code": prov,
        "aegean_is_ambiguous": is_amb,
    }


def _load_mugla_v2_canonical(ndjson_path: Path) -> dict[str, np.ndarray[Any, Any]]:
    rows: list[dict[str, Any]] = []
    with ndjson_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            s = line.strip()
            if not s:
                continue
            rows.append(json.loads(s))
    rows.sort(key=lambda r: _parse_iso_epoch(str(r["origin_time"])))
    n = len(rows)
    epoch_s = np.empty(n, dtype=np.float64)
    lat = np.empty(n, dtype=np.float64)
    lon = np.empty(n, dtype=np.float64)
    depth_km = np.full(n, np.nan, dtype=np.float64)
    mag = np.full(n, np.nan, dtype=np.float64)
    mag_fam = np.zeros(n, dtype=np.int8)
    prov = np.zeros(n, dtype=np.int8)
    is_amb = np.zeros(n, dtype=np.uint8)

    for i, r in enumerate(rows):
        epoch_s[i] = _parse_iso_epoch(str(r["origin_time"]))
        lat[i] = float(r["latitude"])
        lon[i] = float(r["longitude"])
        if r.get("depth_km") is not None:
            depth_km[i] = float(r["depth_km"])
        if r.get("magnitude") is not None:
            mag[i] = float(r["magnitude"])
        mag_fam[i] = _mag_family_code(r.get("magnitude_type"))
        prov[i] = _provider_code(r.get("preferred_provider"))
        if r.get("is_ambiguous_member"):
            is_amb[i] = 1

    return {
        "mugla_epoch_s": epoch_s,
        "mugla_lat": lat,
        "mugla_lon": lon,
        "mugla_depth_km": depth_km,
        "mugla_mag": mag,
        "mugla_mag_family_code": mag_fam,
        "mugla_provider_code": prov,
        "mugla_is_ambiguous": is_amb,
    }


def build_eq_compact_package(
    archive_root: Path = DEFAULT_ARCHIVE_ROOT,
    out_dir: Path = DEFAULT_OUT_DIR,
) -> dict[str, Any]:
    """Verify source archives, build compact allow_pickle=False NPZ + manifest + SHA-256."""
    eq2_prov = archive_root / "eq2-aegean-v1" / "provider_records.ndjson"
    eq4_v1_prov = archive_root / "eq4-mugla-offshore-lowmag-v1" / "provider_records.ndjson"
    eq4_v2_prov = archive_root / "eq4-mugla-offshore-lowmag-v2" / "provider_records.ndjson"
    eq4_v2_canon = archive_root / "eq4-mugla-offshore-lowmag-v2" / "canonical_events.ndjson"
    eq6_summary = archive_root / "eq6_scientific_studies_summary.json"

    for req in (eq2_prov, eq4_v1_prov, eq4_v2_prov, eq4_v2_canon, eq6_summary):
        if not req.is_file():
            raise FileNotFoundError(f"Required verified earthquake archive missing: {req}")

    source_hashes = {
        "eq2_aegean_v1_provider_records_ndjson": {
            "size_bytes": eq2_prov.stat().st_size,
            "sha256": sha256_file(eq2_prov),
        },
        "eq4_mugla_v1_provider_records_ndjson": {
            "size_bytes": eq4_v1_prov.stat().st_size,
            "sha256": sha256_file(eq4_v1_prov),
        },
        "eq4_mugla_v2_provider_records_ndjson": {
            "size_bytes": eq4_v2_prov.stat().st_size,
            "sha256": sha256_file(eq4_v2_prov),
        },
        "eq4_mugla_v2_canonical_events_ndjson": {
            "size_bytes": eq4_v2_canon.stat().st_size,
            "sha256": sha256_file(eq4_v2_canon),
        },
        "eq6_scientific_studies_summary_json": {
            "size_bytes": eq6_summary.stat().st_size,
            "sha256": sha256_file(eq6_summary),
        },
    }

    aegean_arrays = _load_aegean_canonical(eq2_prov)
    mugla_arrays = _load_mugla_v2_canonical(eq4_v2_canon)

    n_aegean = int(len(aegean_arrays["aegean_epoch_s"]))
    n_mugla_v2 = int(len(mugla_arrays["mugla_epoch_s"]))

    # Extract verified aftershock sequences (strictly post-mainshock dt > 0, <= window_days, dist <= radius_km, mag >= mc)
    seq_keys: list[str] = []
    seq_snapshots: list[str] = []
    seq_aois: list[str] = []
    seq_ms_epoch: list[float] = []
    seq_ms_lat: list[float] = []
    seq_ms_lon: list[float] = []
    seq_ms_mag: list[float] = []
    seq_radius: list[float] = []
    seq_window: list[float] = []
    seq_mc: list[float] = []
    seq_offsets: list[int] = [0]

    all_dt_days: list[np.ndarray[Any, Any]] = []
    all_mags: list[np.ndarray[Any, Any]] = []
    all_dists: list[np.ndarray[Any, Any]] = []
    all_mfam: list[np.ndarray[Any, Any]] = []
    seq_summary: list[dict[str, Any]] = []

    for spec in VERIFIED_SEQUENCES:
        if spec["snapshot"] == "eq2-aegean-v1":
            ep = aegean_arrays["aegean_epoch_s"]
            la = aegean_arrays["aegean_lat"]
            lo = aegean_arrays["aegean_lon"]
            mg = aegean_arrays["aegean_mag"]
            mf = aegean_arrays["aegean_mag_family_code"]
        else:
            ep = mugla_arrays["mugla_epoch_s"]
            la = mugla_arrays["mugla_lat"]
            lo = mugla_arrays["mugla_lon"]
            mg = mugla_arrays["mugla_mag"]
            mf = mugla_arrays["mugla_mag_family_code"]

        ms_ep = _parse_iso_epoch(str(spec["origin_time"]))
        dt_days = (ep - ms_ep) / 86400.0
        dists = _haversine_km_vec(float(spec["lat"]), float(spec["lon"]), la, lo)

        mask = (
            (dt_days > 0.0)
            & (dt_days <= float(spec["window_days"]))
            & (dists <= float(spec["radius_km"]))
            & np.isfinite(mg)
            & (mg >= float(spec["mc"]))
        )
        sel_dt = dt_days[mask]
        sel_mg = mg[mask]
        sel_dist = dists[mask]
        sel_mf = mf[mask]
        order = np.argsort(sel_dt)
        sel_dt = sel_dt[order]
        sel_mg = sel_mg[order]
        sel_dist = sel_dist[order]
        sel_mf = sel_mf[order]

        seq_keys.append(str(spec["sequence_name"]))
        seq_snapshots.append(str(spec["snapshot"]))
        seq_aois.append(str(spec["aoi"]))
        seq_ms_epoch.append(ms_ep)
        seq_ms_lat.append(float(spec["lat"]))
        seq_ms_lon.append(float(spec["lon"]))
        seq_ms_mag.append(float(spec["mag"]))
        seq_radius.append(float(spec["radius_km"]))
        seq_window.append(float(spec["window_days"]))
        seq_mc.append(float(spec["mc"]))
        seq_offsets.append(seq_offsets[-1] + int(len(sel_dt)))

        all_dt_days.append(sel_dt)
        all_mags.append(sel_mg)
        all_dists.append(sel_dist)
        all_mfam.append(sel_mf)
        seq_summary.append(
            {
                "key": spec["sequence_name"],
                "snapshot": spec["snapshot"],
                "aoi": spec["aoi"],
                "mainshock_mag": spec["mag"],
                "mc_threshold": spec["mc"],
                "radius_km": spec["radius_km"],
                "window_days": spec["window_days"],
                "eligible_aftershocks": int(len(sel_dt)),
            }
        )

    provenance_payload = {
        "package_version": "eq_p1_p2_compact_catalog_v1",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "snapshot_membership_accounting": {
            "eq2_aegean_v1_canonical": n_aegean,
            "eq4_mugla_v1_canonical_archived": 43872,
            "eq4_mugla_v2_canonical": n_mugla_v2,
            "sum_snapshot_memberships": n_aegean + 43872 + n_mugla_v2,
            "note": (
                "Previously reported 103,832 is the sum of 3 overlapping snapshot-level canonical tables "
                "(11,026 + 43,872 + 48,934), NOT 103,832 deduplicated national events. "
                "This package keeps eq2-aegean-v1 (11,026) and eq4-mugla-offshore-lowmag-v2 (48,934) "
                "as separate non-double-counted research cohorts."
            ),
        },
        "rights_and_boundaries": {
            "isc_policy": "LOCAL_RESEARCH_ONLY_NO_PUBLIC_SERVING",
            "as_of_eligible": False,
            "forecast_active": False,
            "official_warning": False,
            "deterministic_earthquake_prediction": False,
            "geographic_scope": "Aegean Research AOI (eq-aoi-aegean-v1) & Mugla Offshore Sub-Region (eq-aoi-mugla-offshore-v1); NOT national 81-province Turkey.",
        },
        "source_archives": source_hashes,
        "sequences": seq_summary,
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    npz_path = out_dir / "eq_p1_p2_compact_catalog_v1.npz"
    manifest_path = out_dir / "eq_p1_p2_compact_catalog_v1_manifest.json"

    arrays: dict[str, np.ndarray[Any, Any]] = {
        **aegean_arrays,
        **mugla_arrays,
        "seq_keys": np.array(seq_keys, dtype="U64"),
        "seq_snapshots": np.array(seq_snapshots, dtype="U64"),
        "seq_aoi_codes": np.array(seq_aois, dtype="U64"),
        "seq_mainshock_epoch_s": np.array(seq_ms_epoch, dtype=np.float64),
        "seq_mainshock_lat": np.array(seq_ms_lat, dtype=np.float64),
        "seq_mainshock_lon": np.array(seq_ms_lon, dtype=np.float64),
        "seq_mainshock_mag": np.array(seq_ms_mag, dtype=np.float64),
        "seq_radius_km": np.array(seq_radius, dtype=np.float64),
        "seq_window_days": np.array(seq_window, dtype=np.float64),
        "seq_mc_threshold": np.array(seq_mc, dtype=np.float64),
        "seq_offsets": np.array(seq_offsets, dtype=np.int64),
        "seq_aftershock_dt_days": (
            np.concatenate(all_dt_days) if all_dt_days else np.empty(0, dtype=np.float64)
        ),
        "seq_aftershock_mag": (
            np.concatenate(all_mags) if all_mags else np.empty(0, dtype=np.float64)
        ),
        "seq_aftershock_dist_km": (
            np.concatenate(all_dists) if all_dists else np.empty(0, dtype=np.float64)
        ),
        "seq_aftershock_mag_family_code": (
            np.concatenate(all_mfam) if all_mfam else np.empty(0, dtype=np.int8)
        ),
        "mag_family_labels": np.array(MAG_FAMILY_LABELS, dtype="U32"),
        "provider_labels": np.array(PROVIDER_LABELS, dtype="U16"),
        "package_version": np.array(["eq_p1_p2_compact_catalog_v1"], dtype="U64"),
        "provenance_json": np.array(
            [json.dumps(provenance_payload, sort_keys=True, ensure_ascii=False)],
            dtype=f"U{len(json.dumps(provenance_payload, sort_keys=True, ensure_ascii=False)) + 16}",
        ),
    }

    save_fn: Any = np.savez_compressed
    save_fn(str(npz_path), **arrays)

    # Verify allow_pickle=False round-trip immediately
    with np.load(str(npz_path), allow_pickle=False) as check:
        assert int(len(check["aegean_epoch_s"])) == n_aegean
        assert int(len(check["mugla_epoch_s"])) == n_mugla_v2
        assert int(len(check["seq_keys"])) == len(VERIFIED_SEQUENCES)

    npz_sha = sha256_file(npz_path)
    npz_size = npz_path.stat().st_size
    (out_dir / f"{npz_path.name}.sha256").write_text(
        f"{npz_sha}  {npz_path.name}\n", encoding="utf-8"
    )

    manifest = {
        "package_filename": npz_path.name,
        "package_size_bytes": npz_size,
        "package_sha256": npz_sha,
        "target_drive_path": (
            f"AFET360_Cloud_Outputs/model_training/v1/shared_data/earthquake/{npz_path.name}"
        ),
        "allow_pickle": False,
        "aegean_canonical_count": n_aegean,
        "mugla_v2_canonical_count": n_mugla_v2,
        "sequence_count": len(VERIFIED_SEQUENCES),
        "sequences": seq_summary,
        "provenance": provenance_payload,
    }
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    manifest_sha = sha256_file(manifest_path)
    (out_dir / f"{manifest_path.name}.sha256").write_text(
        f"{manifest_sha}  {manifest_path.name}\n", encoding="utf-8"
    )
    return manifest


if __name__ == "__main__":
    result = build_eq_compact_package()
    print(
        json.dumps(
            {
                "package_filename": result["package_filename"],
                "package_size_bytes": result["package_size_bytes"],
                "package_sha256": result["package_sha256"],
                "target_drive_path": result["target_drive_path"],
                "aegean_canonical_count": result["aegean_canonical_count"],
                "mugla_v2_canonical_count": result["mugla_v2_canonical_count"],
                "sequences": result["sequences"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )
