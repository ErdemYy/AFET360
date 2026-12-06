"""NASA AppEEARS VNP13A1.002 authenticated server-side subsetting, parity check, and production runner.

Security & scientific guarantees:
- Never logs or prints passwords or AppEEARS bearer tokens.
- Never modifies existing EARTHDATA_TOKEN in .env or interferes with Colab VIIRS / CDS / GFS.
- Requests native Sinusoidal projection (zero resampling) over Muğla AOI v1 polygon.
- Enforces VNP13A1 v002 official QA rank keys ({0,1,2}), dual fill values (-15000, -13000),
  scale factor 0.0001, and strict parity verification before production ingestion.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
import gzip
import json
from pathlib import Path
import re
import time
from typing import Any

import httpx
import numpy as np
from pyproj import Transformer
import rasterio
from rasterio.features import rasterize
from shapely.geometry import mapping as shapely_mapping  # type: ignore[import-untyped]
from shapely.ops import transform as shapely_transform  # type: ignore[import-untyped]

from .grid import MuglaSpatialContext
from .manifests import (
    deterministic_provenance_id,
    deterministic_revision_id,
    file_sha256,
    write_atomic_bytes,
    write_atomic_json,
)
from .vegetation_aoi import (
    APPEEARS_API_BASE,
    APPEEARS_VNP13A1_PRODUCT,
    APPEEARS_VNP13A1_REQUIRED_LAYERS,
    MODIS_SINUSOIDAL_PROJ,
    VNP13A1_FILL_VALUES,
    VNP13A1_HIGH_QUALITY_RANKS,
    VNP13A1_PIXEL_RELIABILITY_MAP,
    VNP13A1_SCALE_FACTOR,
    check_appeears_auth_status,
    decode_vnp13a1_vi_quality_bits,
    evaluate_appeears_scientific_parity,
)

DEFAULT_APPEEARS_TOKEN_PATH = Path(".local/secrets/appeears_token.json")
DEFAULT_APPEEARS_MAX_BYTES = 512 * 1024 * 1024  # 512 MiB cap


def appeears_login_with_basic(
    *,
    username: str,
    password: str,
    token_path: Path = DEFAULT_APPEEARS_TOKEN_PATH,
) -> dict[str, Any]:
    """Authenticate to NASA AppEEARS via HTTP Basic Auth and store ONLY the session token locally."""
    if not username.strip() or not password:
        raise ValueError("Earthdata username and password are required for AppEEARS login")

    with httpx.Client(timeout=30.0, verify=True) as client:
        resp = client.post(
            f"{APPEEARS_API_BASE}/login",
            auth=(username.strip(), password),
        )
    if resp.status_code != 200:
        raise RuntimeError(
            f"AppEEARS login failed (HTTP {resp.status_code}). Check Earthdata credentials."
        )
    data = resp.json()
    token = str(data.get("token") or "").strip()
    if not token:
        raise RuntimeError("AppEEARS login response did not contain a session token")

    token_path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "token": token,
        "token_type": str(data.get("token_type") or "Bearer"),
        "expiration": data.get("expiration"),
        "obtained_at_utc": datetime.now(UTC).isoformat(),
    }
    write_atomic_json(token_path, record)

    # Verify live access with the newly issued token (redacted)
    verify = check_appeears_auth_status(token)
    return {
        "authenticated": bool(verify.get("authenticated")),
        "http_status": verify.get("http_status"),
        "expiration": data.get("expiration"),
        "token_path": str(token_path).replace("\\", "/"),
    }


def load_appeears_token(token_path: Path = DEFAULT_APPEEARS_TOKEN_PATH) -> str:
    """Load saved AppEEARS session token from local secrets without logging it."""
    if not token_path.is_file():
        return ""
    data = json.loads(token_path.read_text(encoding="utf-8"))
    return str(data.get("token") or "").strip()


def build_mugla_appeears_area_task_payload(
    *,
    task_name: str,
    start_date_mmddyyyy: str,
    end_date_mmddyyyy: str,
    ctx: MuglaSpatialContext,
) -> dict[str, Any]:
    """Build official AppEEARS Area task JSON for Muğla AOI v1 in native Sinusoidal projection."""
    geom = shapely_mapping(ctx.aoi_wgs84)
    return {
        "task_type": "area",
        "task_name": task_name,
        "params": {
            "dates": [
                {
                    "startDate": start_date_mmddyyyy,
                    "endDate": end_date_mmddyyyy,
                }
            ],
            "layers": [
                {"product": APPEEARS_VNP13A1_PRODUCT, "layer": layer_name}
                for layer_name in APPEEARS_VNP13A1_REQUIRED_LAYERS
            ],
            "output": {
                "format": {"type": "geotiff"},
                "projection": "native",
            },
            "geo": {
                "type": "FeatureCollection",
                "fileName": "mugla_research_aoi_v1",
                "features": [
                    {
                        "type": "Feature",
                        "properties": {"id": "mugla-research:v1"},
                        "geometry": geom,
                    }
                ],
            },
        },
    }


def submit_appeears_task(token: str, payload: dict[str, Any]) -> str:
    """Submit an AppEEARS Area task and return its persistent task_id."""
    with httpx.Client(timeout=30.0, verify=True) as client:
        resp = client.post(
            f"{APPEEARS_API_BASE}/task",
            headers={"Authorization": f"Bearer {token}"},
            json=payload,
        )
    if resp.status_code not in {200, 202}:
        raise RuntimeError(
            f"AppEEARS task submission failed (HTTP {resp.status_code}): {resp.text[:240]}"
        )
    task_id = str(resp.json().get("task_id") or "").strip()
    if not task_id:
        raise RuntimeError("AppEEARS task submission did not return task_id")
    return task_id


def poll_appeears_task(
    *,
    token: str,
    task_id: str,
    timeout_seconds: float = 1200.0,
    poll_interval_seconds: float = 15.0,
) -> dict[str, Any]:
    """Bounded polling for an AppEEARS task until status=='done'."""
    t0 = time.perf_counter()
    with httpx.Client(timeout=30.0, verify=True) as client:
        while True:
            resp = client.get(
                f"{APPEEARS_API_BASE}/task/{task_id}",
                headers={"Authorization": f"Bearer {token}"},
            )
            if resp.status_code != 200:
                raise RuntimeError(f"AppEEARS poll failed (HTTP {resp.status_code})")
            info: dict[str, Any] = resp.json()
            st = str(info.get("status") or "").lower()
            if st == "done":
                return info
            if st in {"error", "expired", "deleted"}:
                raise RuntimeError(f"AppEEARS task {task_id} failed with status={st}")
            if (time.perf_counter() - t0) >= timeout_seconds:
                return {"task_id": task_id, "status": st, "timed_out": True}
            time.sleep(poll_interval_seconds)


def _match_layer_key(file_name: str) -> str | None:
    low = file_name.lower()
    if not low.endswith(".tif"):
        return None
    if "pixel_reliability" in low:
        return "pixel_reliability"
    if "vi_quality" in low:
        return "vi_quality"
    if "days_evi2" in low or "_evi2_" in low:
        return None
    if "days_evi" in low or "_evi_" in low:
        return "evi"
    if "days_ndvi" in low or "_ndvi_" in low:
        return "ndvi"
    return None


def _extract_doy_tag(file_name: str) -> str | None:
    m = re.search(r"doy(\d{7})", file_name, flags=re.IGNORECASE)
    return m.group(1) if m else None


def download_appeears_bundle(
    *,
    token: str,
    task_id: str,
    dest_dir: Path,
    max_bytes: int = DEFAULT_APPEEARS_MAX_BYTES,
) -> dict[str, Any]:
    """Download required VNP13A1 GeoTIFF layers from an AppEEARS task bundle under a hard byte cap."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    with httpx.Client(timeout=60.0, follow_redirects=True, verify=True) as client:
        rb = client.get(
            f"{APPEEARS_API_BASE}/bundle/{task_id}",
            headers={"Authorization": f"Bearer {token}"},
        )
        if rb.status_code != 200:
            raise RuntimeError(f"AppEEARS bundle query failed (HTTP {rb.status_code})")
        files = rb.json().get("files", [])

        downloaded_bytes = 0
        by_doy: dict[str, dict[str, Path]] = {}
        for fmeta in files:
            fname = Path(str(fmeta.get("file_name") or "")).name
            fid = str(fmeta.get("file_id") or "")
            lkey = _match_layer_key(fname)
            doy = _extract_doy_tag(fname)
            if not lkey or not doy or not fid:
                continue
            target = dest_dir / fname
            if not (target.is_file() and target.stat().st_size > 0):
                if downloaded_bytes >= max_bytes:
                    raise RuntimeError(f"AppEEARS transfer cap exceeded ({max_bytes} bytes)")
                rf = client.get(
                    f"{APPEEARS_API_BASE}/bundle/{task_id}/{fid}",
                    headers={"Authorization": f"Bearer {token}"},
                )
                if rf.status_code != 200:
                    raise RuntimeError(f"AppEEARS file download failed ({fname}, HTTP {rf.status_code})")
                downloaded_bytes += len(rf.content)
                write_atomic_bytes(target, rf.content)
            by_doy.setdefault(doy, {})[lkey] = target

    return {
        "task_id": task_id,
        "downloaded_bytes": downloaded_bytes,
        "composites_found": len(by_doy),
        "by_doy": by_doy,
    }


def _doy_to_composite_dates(doy7: str) -> tuple[str, str]:
    yr = int(doy7[:4])
    day_of_yr = int(doy7[4:7])
    start_d = date(yr, 1, 1) + timedelta(days=day_of_yr - 1)
    end_d = start_d + timedelta(days=15)
    return f"{start_d.isoformat()}T00:00:00.000Z", f"{end_d.isoformat()}T23:59:59.000Z"


def summarize_appeears_geotiff_composite(
    *,
    doy7: str,
    layer_paths: dict[str, Path],
    ctx: MuglaSpatialContext,
    task_id: str,
) -> dict[str, Any]:
    """Compute Muğla AOI & 229-primary-cell VNP13A1 summary from native Sinusoidal AppEEARS GeoTIFFs."""
    with rasterio.open(layer_paths["ndvi"]) as src_n:
        ndvi_raw = np.asarray(src_n.read(1), dtype=np.int32)
        transform = src_n.transform
        h, w = ndvi_raw.shape
    with rasterio.open(layer_paths["evi"]) as src_e:
        evi_raw = np.asarray(src_e.read(1), dtype=np.int32)
    with rasterio.open(layer_paths["pixel_reliability"]) as src_r:
        rel = np.asarray(src_r.read(1), dtype=np.int16)
    vi_qa = None
    if "vi_quality" in layer_paths and layer_paths["vi_quality"].is_file():
        with rasterio.open(layer_paths["vi_quality"]) as src_q:
            vi_qa = np.asarray(src_q.read(1), dtype=np.uint16)

    to_sinu = Transformer.from_crs("EPSG:4326", MODIS_SINUSOIDAL_PROJ, always_xy=True)
    aoi_sinu = shapely_transform(to_sinu.transform, ctx.aoi_wgs84)
    aoi_mask = rasterize(
        [(aoi_sinu, 1)],
        out_shape=(h, w),
        transform=transform,
        fill=0,
        dtype=np.uint8,
        all_touched=False,
    ).astype(bool)

    from shapely.geometry import box as shapely_box

    primary_cell_list = list(ctx.primary_cells.values())
    to_sinu_from_utm = Transformer.from_crs("EPSG:32635", MODIS_SINUSOIDAL_PROJ, always_xy=True)
    cell_shapes = [
        (
            shapely_transform(
                to_sinu_from_utm.transform,
                shapely_box(
                    cell.col * 10000.0,
                    cell.row * 10000.0,
                    (cell.col + 1) * 10000.0,
                    (cell.row + 1) * 10000.0,
                ),
            ),
            idx,
        )
        for idx, cell in enumerate(primary_cell_list, start=1)
    ]
    cell_id_ras = rasterize(
        cell_shapes,
        out_shape=(h, w),
        transform=transform,
        fill=0,
        dtype=np.int32,
        all_touched=False,
    )

    sub_ndvi = ndvi_raw[aoi_mask]
    sub_evi = evi_raw[aoi_mask]
    sub_rel = rel[aoi_mask]
    r_vals, r_counts = np.unique(sub_rel, return_counts=True)
    rel_counts = {
        VNP13A1_PIXEL_RELIABILITY_MAP.get(int(v), f"code_{int(v)}"): int(c)
        for v, c in zip(r_vals, r_counts, strict=True)
    }
    not_fill_n = ~np.isin(sub_ndvi, list(VNP13A1_FILL_VALUES))
    not_fill_e = ~np.isin(sub_evi, list(VNP13A1_FILL_VALUES))
    hq_n_mask = (
        np.isin(sub_rel, list(VNP13A1_HIGH_QUALITY_RANKS))
        & (sub_ndvi >= -10000)
        & (sub_ndvi <= 10000)
        & not_fill_n
    )
    hq_e_mask = (
        np.isin(sub_rel, list(VNP13A1_HIGH_QUALITY_RANKS))
        & (sub_evi >= -10000)
        & (sub_evi <= 10000)
        & not_fill_e
    )
    ndvi_hq = sub_ndvi[hq_n_mask].astype(np.float64) * VNP13A1_SCALE_FACTOR
    evi_hq = sub_evi[hq_e_mask].astype(np.float64) * VNP13A1_SCALE_FACTOR

    valid_hq_2d = (
        aoi_mask
        & np.isin(rel, list(VNP13A1_HIGH_QUALITY_RANKS))
        & (ndvi_raw >= -10000)
        & (ndvi_raw <= 10000)
        & ~np.isin(ndvi_raw, list(VNP13A1_FILL_VALUES))
    )
    cell_rows: list[dict[str, Any]] = []
    for idx, cell in enumerate(primary_cell_list, start=1):
        c_mask = (cell_id_ras == idx) & aoi_mask
        total_c = int(np.sum(c_mask))
        if total_c == 0:
            continue
        c_hq = c_mask & valid_hq_2d
        hq_c = int(np.sum(c_hq))
        ndvi_c = ndvi_raw[c_hq].astype(np.float64) * VNP13A1_SCALE_FACTOR if hq_c else np.array([])
        evi_c = evi_raw[c_hq].astype(np.float64) * VNP13A1_SCALE_FACTOR if hq_c else np.array([])
        cell_rows.append(
            {
                "cell_key": cell.cell_key,
                "total_pixels": total_c,
                "hq_rank_0_2_pixels": hq_c,
                "hq_fraction": round(hq_c / total_c, 4),
                "ndvi_mean": round(float(np.mean(ndvi_c)), 4) if hq_c else None,
                "evi_mean": round(float(np.mean(evi_c)), 4) if hq_c else None,
            }
        )

    c_start, c_end = _doy_to_composite_dates(doy7)
    src_sha = file_sha256(layer_paths["ndvi"])
    rev_id = deterministic_revision_id("vnp13a1_appeears_subset", "VNP13A1.002", doy7, src_sha)
    prov_id = deterministic_provenance_id(rev_id, "vnp13a1-appeears-native-sinu.v1")
    return {
        "product": "VNP13A1",
        "collection": "002",
        "source_method": "NASA_APPEEARS_NATIVE_SINUSOIDAL_SUBSET",
        "appeears_task_id": task_id,
        "projection": "native",
        "resampling": "none",
        "granule_title": f"VNP13A1.A{doy7}.h20v05.002.appeears",
        "doy7": doy7,
        "tile_id": "h20v05",
        "composite_start_utc": c_start,
        "composite_end_utc": c_end,
        "publication_evidence": "UNKNOWN",
        "as_of_eligible": False,
        "retrieved_at_utc": datetime.now(UTC).isoformat(),
        "source_sha256": src_sha,
        "source_revision_id": str(rev_id),
        "provenance_record_id": str(prov_id),
        "qa_schema": "VNP13A1 v002 official HDF5 rank keys (0=Excellent, 1=Good, 2=Acceptable, 8=Snow/Ice, 9=Cloud)",
        "aoi_total_pixels": int(sub_ndvi.size),
        "aoi_pixel_reliability_counts": rel_counts,
        "aoi_vi_quality_bitfield": decode_vnp13a1_vi_quality_bits(vi_qa[aoi_mask]) if vi_qa is not None else None,
        "aoi_hq_ndvi_count": int(ndvi_hq.size),
        "aoi_hq_ndvi_mean": round(float(np.mean(ndvi_hq)), 4) if ndvi_hq.size else None,
        "aoi_hq_evi_mean": round(float(np.mean(evi_hq)), 4) if evi_hq.size else None,
        "primary_cells_covered": len(cell_rows),
        "primary_cell_summaries": cell_rows,
    }


def run_appeears_ndvi_pilot(
    *,
    ctx: MuglaSpatialContext,
    base_dir: Path = Path(".local/research/wildfire"),
    token_path: Path = DEFAULT_APPEEARS_TOKEN_PATH,
    timeout_seconds: float = 1200.0,
) -> dict[str, Any]:
    """Run real bounded AppEEARS pilot (2021-05-01..2021-06-25) and verify scientific parity vs HDF5."""
    token = load_appeears_token(token_path)
    auth = check_appeears_auth_status(token)
    if not auth.get("authenticated"):
        raise RuntimeError(f"AppEEARS authentication unavailable: {auth}")

    app_dir = base_dir / "processed/vegetation/vnp13a1_appeears"
    app_dir.mkdir(parents=True, exist_ok=True)
    state_path = app_dir / "appeears_state.json"
    state: dict[str, Any] = (
        json.loads(state_path.read_text(encoding="utf-8"))
        if state_path.is_file()
        else {"tasks": {}, "pilot_parity_passed": False}
    )

    pilot_key = "pilot_2021_05_06"
    task_id = state["tasks"].get(pilot_key, {}).get("task_id")
    if not task_id:
        payload = build_mugla_appeears_area_task_payload(
            task_name="AFET360_VNP13A1_Mugla_Pilot_2021",
            start_date_mmddyyyy="05-01-2021",
            end_date_mmddyyyy="06-25-2021",
            ctx=ctx,
        )
        task_id = submit_appeears_task(token, payload)
        state["tasks"][pilot_key] = {
            "task_id": task_id,
            "submitted_at_utc": datetime.now(UTC).isoformat(),
            "status": "SUBMITTED",
        }
        write_atomic_json(state_path, state)

    poll_info = poll_appeears_task(token=token, task_id=task_id, timeout_seconds=timeout_seconds)
    if poll_info.get("timed_out"):
        return {"status": "POLLING_TIMEOUT", "task_id": task_id, "poll_info": poll_info}

    bundle = download_appeears_bundle(
        token=token,
        task_id=task_id,
        dest_dir=app_dir / f"bundle_{pilot_key}",
        max_bytes=DEFAULT_APPEEARS_MAX_BYTES,
    )

    series_dir = base_dir / "processed/vegetation/vnp13a1_series"
    parity_comparisons: dict[str, Any] = {}
    new_composites: list[str] = []

    for doy7, lpaths in sorted(bundle["by_doy"].items()):
        if not {"ndvi", "evi", "pixel_reliability"}.issubset(lpaths.keys()):
            continue
        summary = summarize_appeears_geotiff_composite(
            doy7=doy7, layer_paths=lpaths, ctx=ctx, task_id=task_id
        )
        # Check if an existing full-granule HDF5 summary exists for this DOY
        ref_matches = list(series_dir.glob(f"VNP13A1.A{doy7}.*_mugla_summary.json.gz"))
        if ref_matches:
            ref_sum = json.loads(gzip.decompress(ref_matches[0].read_bytes()).decode("utf-8"))
            parity_comparisons[doy7] = evaluate_appeears_scientific_parity(
                reference_summary=ref_sum,
                candidate_summary=summary,
                mean_tolerance=1e-4,
                pixel_count_tolerance=0,
            )
        else:
            new_composites.append(doy7)

    parity_passed = bool(parity_comparisons) and all(
        c["parity_passed"] for c in parity_comparisons.values()
    )
    report = {
        "evaluated_at_utc": datetime.now(UTC).isoformat(),
        "task_id": task_id,
        "downloaded_bytes": bundle["downloaded_bytes"],
        "downloaded_mib": round(bundle["downloaded_bytes"] / (1024**2), 3),
        "composites_found": bundle["composites_found"],
        "parity_comparisons": parity_comparisons,
        "new_composites_validated": new_composites,
        "parity_passed": parity_passed,
    }
    write_atomic_json(app_dir / "pilot_parity_report.json", report)
    state["tasks"][pilot_key]["status"] = "COMPLETED"
    state["pilot_parity_passed"] = parity_passed
    state["updated_at_utc"] = datetime.now(UTC).isoformat()
    write_atomic_json(state_path, state)
    return report


def run_appeears_ndvi_production(
    *,
    ctx: MuglaSpatialContext,
    base_dir: Path = Path(".local/research/wildfire"),
    token_path: Path = DEFAULT_APPEEARS_TOKEN_PATH,
    timeout_seconds_per_task: float = 1800.0,
) -> dict[str, Any]:
    """Complete remaining 2021-2025 VNP13A1 NDVI/EVI via yearly AppEEARS tasks after parity passes."""
    app_dir = base_dir / "processed/vegetation/vnp13a1_appeears"
    state_path = app_dir / "appeears_state.json"
    state: dict[str, Any] = (
        json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    )
    if not state.get("pilot_parity_passed"):
        raise RuntimeError(
            "AppEEARS pilot scientific parity has not passed yet. Run pilot first before production."
        )

    token = load_appeears_token(token_path)
    auth = check_appeears_auth_status(token)
    if not auth.get("authenticated"):
        raise RuntimeError(f"AppEEARS authentication unavailable: {auth}")

    yearly_windows = [
        ("prod_2021_rem", "05-25-2021", "12-31-2021"),
        ("prod_2022", "01-01-2022", "12-31-2022"),
        ("prod_2023", "01-01-2023", "12-31-2023"),
        ("prod_2024", "01-01-2024", "12-31-2024"),
        ("prod_2025", "01-01-2025", "12-31-2025"),
    ]

    series_dir = base_dir / "processed/vegetation/vnp13a1_series"
    cp_path = series_dir / "vnp13a1_streaming_checkpoint.json"
    cp_state: dict[str, Any] = (
        json.loads(cp_path.read_text(encoding="utf-8"))
        if cp_path.is_file()
        else {"granules": {}, "total_network_bytes": 0, "updated_at": None}
    )
    existing_doys = {
        m.group(1)
        for k in cp_state.get("granules", {})
        if (m := re.search(r"\.A(\d{7})\.", k))
    }

    total_new_bytes = 0
    added_composites = 0
    for tkey, s_mmddyyyy, e_mmddyyyy in yearly_windows:
        if state.get("tasks", {}).get(tkey, {}).get("status") == "COMPLETED":
            continue
        task_id = state.get("tasks", {}).get(tkey, {}).get("task_id")
        if not task_id:
            payload = build_mugla_appeears_area_task_payload(
                task_name=f"AFET360_VNP13A1_Mugla_{tkey}",
                start_date_mmddyyyy=s_mmddyyyy,
                end_date_mmddyyyy=e_mmddyyyy,
                ctx=ctx,
            )
            task_id = submit_appeears_task(token, payload)
            state.setdefault("tasks", {})[tkey] = {
                "task_id": task_id,
                "submitted_at_utc": datetime.now(UTC).isoformat(),
                "status": "SUBMITTED",
            }
            write_atomic_json(state_path, state)

        poll_info = poll_appeears_task(
            token=token, task_id=task_id, timeout_seconds=timeout_seconds_per_task
        )
        if poll_info.get("timed_out"):
            return {
                "status": "PARTIAL_POLL_TIMEOUT",
                "pending_task": tkey,
                "task_id": task_id,
                "added_composites": added_composites,
                "total_new_bytes": total_new_bytes,
            }

        bundle = download_appeears_bundle(
            token=token,
            task_id=task_id,
            dest_dir=app_dir / f"bundle_{tkey}",
            max_bytes=max(1, DEFAULT_APPEEARS_MAX_BYTES - total_new_bytes),
        )
        total_new_bytes += int(bundle["downloaded_bytes"])

        for doy7, lpaths in sorted(bundle["by_doy"].items()):
            if doy7 in existing_doys or not {"ndvi", "evi", "pixel_reliability"}.issubset(lpaths.keys()):
                continue
            summary = summarize_appeears_geotiff_composite(
                doy7=doy7, layer_paths=lpaths, ctx=ctx, task_id=task_id
            )
            title = summary["granule_title"]
            out_gz = series_dir / f"{title}_mugla_summary.json.gz"
            write_atomic_bytes(
                out_gz,
                gzip.compress(json.dumps(summary, separators=(",", ":")).encode("utf-8"), compresslevel=6),
            )
            derived_sha = file_sha256(out_gz)
            cp_state["granules"][title] = {
                "status": "COMPLETED",
                "tile_id": "h20v05",
                "source_method": "NASA_APPEEARS_NATIVE_SINUSOIDAL_SUBSET",
                "appeears_task_id": task_id,
                "composite_start_utc": summary["composite_start_utc"],
                "composite_end_utc": summary["composite_end_utc"],
                "network_bytes": sum(p.stat().st_size for p in lpaths.values()),
                "reused_existing_pilot": False,
                "source_sha256": summary["source_sha256"],
                "derived_gz_bytes": out_gz.stat().st_size,
                "derived_sha256": derived_sha,
                "aoi_hq_ndvi_mean": summary["aoi_hq_ndvi_mean"],
                "aoi_snow_ice_rank8_pixels": summary["aoi_pixel_reliability_counts"].get("snow_ice", 0),
                "aoi_cloud_rank9_pixels": summary["aoi_pixel_reliability_counts"].get("cloud", 0),
                "source_revision_id": summary["source_revision_id"],
                "provenance_record_id": summary["provenance_record_id"],
            }
            existing_doys.add(doy7)
            added_composites += 1

        cp_state["total_network_bytes"] = int(cp_state.get("total_network_bytes", 0)) + int(
            bundle["downloaded_bytes"]
        )
        cp_state["updated_at"] = datetime.now(UTC).isoformat()
        write_atomic_json(cp_path, cp_state)
        state["tasks"][tkey]["status"] = "COMPLETED"
        state["updated_at_utc"] = datetime.now(UTC).isoformat()
        write_atomic_json(state_path, state)

    return {
        "status": "COMPLETED",
        "added_composites": added_composites,
        "total_completed_granules": len(cp_state.get("granules", {})),
        "total_new_bytes": total_new_bytes,
        "total_new_mib": round(total_new_bytes / (1024**2), 3),
    }
