"""EQ-BE3 Controlled ESHM20 Numerical Seismic Hazard Acquisition & COG Processing CLI.

Strict rules:
- Strict TLS ONLY (certifi CA bundle, verify=True, hostname check enabled).
- Official allowlisted ETH Zurich / EFEHR REST API ONLY (https://efehr-services.ethz.ch/hazard/api/v1).
- Transfer budget cap: 1 GiB default (records OK + failed/partial bytes).
- Checkpoint/resume support: never re-downloads already verified artifacts.
- Raw outputs & COGs are written strictly under .local/research/earthquake/hazard/eshm20-v2021/
  (never committed to Git).
"""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT / "apps" / "api") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

import httpx  # noqa: E402

from afet360_api.earthquake.contracts import AEGEAN_BBOX  # noqa: E402
from afet360_api.earthquake.eshm20 import (  # noqa: E402
    DEFAULT_GLOBAL_TRANSFER_CAP_BYTES,
    ESHM20_ATTRIBUTION,
    ESHM20_DATASET_KEY,
    ESHM20_DOI_MAIN,
    ESHM20_DOI_OUTPUT,
    ESHM20_DOI_REPORT,
    ESHM20_LICENSE_SPDX,
    ESHM20_LICENSE_URL,
    ESHM20_MODEL_ID,
    ESHM20_MODEL_NAME,
    ESHM20_REFERENCE_SOIL_TYPE,
    ESHM20_REFERENCE_VS30_M_S,
    ESHM20_SOURCE_REVISION,
    REFERENCE_HAZARD_LOCATIONS,
    SPATIAL_INTERPRETATION_DISCLAIMER,
    TARGET_IMTS,
    TARGET_RETURN_PERIODS,
    SourceAccessError,
    TransferLedger,
    build_efehr_curves_url,
    build_efehr_maps_area_url,
    build_native_hazard_cog,
    build_strict_ssl_context,
    fetch_eshm20_json,
    interpolate_iml_at_poe50,
    validate_and_build_hazard_curve,
)

DEFAULT_OUT_DIR = REPO_ROOT / ".local" / "research" / "earthquake" / "hazard" / "eshm20-v2021"


def _atomic_write_bytes(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def _atomic_write_json(path: Path, obj: Any) -> None:
    raw = json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False).encode("utf-8")
    _atomic_write_bytes(path, raw)


def _load_checkpoint(path: Path) -> dict[str, Any]:
    if path.is_file():
        return json.loads(path.read_text(encoding="utf-8"))
    return {
        "schema_version": "eq_be3.eshm20_acquisition_checkpoint.v1",
        "dataset_key": ESHM20_DATASET_KEY,
        "curves_completed": {},
        "maps_completed": {},
        "maps_failed": {},
        "transfer_ledger": {
            "bytes_downloaded_ok": 0,
            "bytes_downloaded_failed_or_partial": 0,
            "requests_ok": 0,
            "requests_failed": 0,
        },
    }


def run_acquisition(
    out_dir: Path,
    *,
    max_retries: int = 3,
    timeout_s: float = 90.0,
    offline_only: bool = False,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_curves_dir = out_dir / "raw" / "curves"
    raw_maps_dir = out_dir / "raw" / "maps"
    cog_dir = out_dir / "cogs"
    ckpt_path = out_dir / "checkpoint.json"

    ckpt = _load_checkpoint(ckpt_path)
    ledger = TransferLedger(
        global_cap_bytes=DEFAULT_GLOBAL_TRANSFER_CAP_BYTES,
        bytes_downloaded_ok=int(ckpt["transfer_ledger"]["bytes_downloaded_ok"]),
        bytes_downloaded_failed_or_partial=int(
            ckpt["transfer_ledger"]["bytes_downloaded_failed_or_partial"]
        ),
        requests_ok=int(ckpt["transfer_ledger"]["requests_ok"]),
        requests_failed=int(ckpt["transfer_ledger"]["requests_failed"]),
    )

    def save_ckpt() -> None:
        ckpt["updated_at"] = datetime.now(UTC).isoformat()
        ckpt["transfer_ledger"] = {
            "global_cap_bytes": ledger.global_cap_bytes,
            "bytes_downloaded_ok": ledger.bytes_downloaded_ok,
            "bytes_downloaded_failed_or_partial": ledger.bytes_downloaded_failed_or_partial,
            "total_transfer_bytes": ledger.total_transfer_bytes,
            "requests_ok": ledger.requests_ok,
            "requests_failed": ledger.requests_failed,
        }
        _atomic_write_json(ckpt_path, ckpt)

    ctx = build_strict_ssl_context()
    validated_curves: list[dict[str, Any]] = []
    mean_curve_lookup: dict[tuple[str, str], Any] = {}
    raster_records: list[dict[str, Any]] = []
    product_matrix: list[dict[str, Any]] = []
    cross_checks: list[dict[str, Any]] = []

    with httpx.Client(
        verify=ctx,
        timeout=httpx.Timeout(connect=15.0, read=timeout_s, write=15.0, pool=15.0),
        follow_redirects=False,
        headers={
            "User-Agent": "AFET360-Earthquake-EQBE3/1.0 (academic; strict-tls; bounded)",
            "Accept": "application/json",
        },
    ) as client:
        # ------------------------------------------------------------------
        # Stage 1: Numerical Hazard Curves (12 ref locations x 3 IMTs x 6 agg)
        # ------------------------------------------------------------------
        print(f"[EQ-BE3] Stage 1: Acquiring ESHM20 numerical hazard curves ({len(REFERENCE_HAZARD_LOCATIONS)} locations x {len(TARGET_IMTS)} IMTs)...")
        for loc in REFERENCE_HAZARD_LOCATIONS:
            for imt_norm, api_imt, _period in TARGET_IMTS:
                key = f"{loc['label']}__{imt_norm}"
                raw_path = raw_curves_dir / f"{key}.json"
                url = build_efehr_curves_url(lat=loc["lat"], lon=loc["lon"], api_imt=api_imt)

                if key in ckpt["curves_completed"] and raw_path.is_file():
                    raw_bytes = raw_path.read_bytes()
                    raw_sha = sha256(raw_bytes).hexdigest()
                    if raw_sha == ckpt["curves_completed"][key]["raw_sha256"]:
                        payload = json.loads(raw_bytes.decode("utf-8"))
                        acquired_at = datetime.fromisoformat(ckpt["curves_completed"][key]["acquired_at"])
                    else:
                        payload, raw_bytes, raw_sha = fetch_eshm20_json(
                            url, ledger=ledger, timeout_s=timeout_s, max_retries=max_retries, client=client
                        )
                        _atomic_write_bytes(raw_path, raw_bytes)
                        acquired_at = datetime.now(UTC)
                        ckpt["curves_completed"][key] = {
                            "raw_sha256": raw_sha,
                            "bytes": len(raw_bytes),
                            "url": url,
                            "acquired_at": acquired_at.isoformat(),
                        }
                        save_ckpt()
                else:
                    payload, raw_bytes, raw_sha = fetch_eshm20_json(
                        url, ledger=ledger, timeout_s=timeout_s, max_retries=max_retries, client=client
                    )
                    _atomic_write_bytes(raw_path, raw_bytes)
                    acquired_at = datetime.now(UTC)
                    ckpt["curves_completed"][key] = {
                        "raw_sha256": raw_sha,
                        "bytes": len(raw_bytes),
                        "url": url,
                        "acquired_at": acquired_at.isoformat(),
                    }
                    save_ckpt()
                    time.sleep(0.25)

                for raw_cv in payload.get("curves", []):
                    v_cv = validate_and_build_hazard_curve(
                        raw_cv,
                        aoi_code=loc["aoi_code"],
                        location_label=loc["label"],
                        requested_lat=loc["lat"],
                        requested_lon=loc["lon"],
                        source_url=url,
                        source_sha256=raw_sha,
                        acquired_at=acquired_at,
                    )
                    validated_curves.append(v_cv.model_dump(mode="json"))
                    if v_cv.aggregation_type == "arithmetic":
                        mean_curve_lookup[(loc["label"], imt_norm)] = v_cv

        print(f"[EQ-BE3] Stage 1 complete: {len(validated_curves)} validated numerical hazard curves.")

        # ------------------------------------------------------------------
        # Stage 2: Gridded Numerical Hazard Maps (3 IMTs x 2 Return Periods)
        # ------------------------------------------------------------------
        print("[EQ-BE3] Stage 2: Acquiring ESHM20 gridded hazard maps for Aegean & Mugla AOIs...")
        for imt_norm, api_imt, period_s in TARGET_IMTS:
            for rp in TARGET_RETURN_PERIODS:
                prod_key = f"eshm20_{imt_norm.lower()}_{rp['code']}_rock800_mean"
                raw_path = raw_maps_dir / f"{prod_key}.json"
                url = build_efehr_maps_area_url(
                    west=AEGEAN_BBOX.west,
                    south=AEGEAN_BBOX.south,
                    east=AEGEAN_BBOX.east,
                    north=AEGEAN_BBOX.north,
                    api_imt=api_imt,
                    api_poe=rp["api_poe"],
                    api_timespan=rp["api_timespan_years"],
                )

                payload = None
                raw_sha = ""
                acquired_at = datetime.now(UTC)
                status = "VERIFIED_AVAILABLE"
                failure_reason: str | None = None

                if prod_key in ckpt["maps_completed"] and raw_path.is_file():
                    raw_bytes = raw_path.read_bytes()
                    raw_sha = sha256(raw_bytes).hexdigest()
                    if raw_sha == ckpt["maps_completed"][prod_key]["raw_sha256"]:
                        payload = json.loads(raw_bytes.decode("utf-8"))
                        acquired_at = datetime.fromisoformat(
                            ckpt["maps_completed"][prod_key]["acquired_at"]
                        )

                if payload is None and offline_only:
                    status = "BLOCKED"
                    failure_reason = (
                        ckpt["maps_failed"].get(prod_key, {}).get("error")
                        or "Not present in local verified cache (offline-only mode)"
                    )
                elif payload is None:
                    try:
                        print(f"  Fetching {prod_key} ({api_imt}, poe={rp['api_poe']})...")
                        try:
                            payload, raw_bytes, raw_sha = fetch_eshm20_json(
                                url, ledger=ledger, timeout_s=timeout_s, max_retries=2, client=client
                            )
                        except SourceAccessError:
                            # Fallback to 2x2 bounded quadrants inside AEGEAN_BBOX to avoid upstream query timeout
                            print(f"  Retrying {prod_key} via 2x2 bounded Aegean quadrants...")
                            mid_lon = round((AEGEAN_BBOX.west + AEGEAN_BBOX.east) / 2.0, 4)
                            mid_lat = round((AEGEAN_BBOX.south + AEGEAN_BBOX.north) / 2.0, 4)
                            quads = [
                                (AEGEAN_BBOX.west, AEGEAN_BBOX.south, mid_lon, mid_lat),
                                (mid_lon, AEGEAN_BBOX.south, AEGEAN_BBOX.east, mid_lat),
                                (AEGEAN_BBOX.west, mid_lat, mid_lon, AEGEAN_BBOX.north),
                                (mid_lon, mid_lat, AEGEAN_BBOX.east, AEGEAN_BBOX.north),
                            ]
                            merged_pts: dict[tuple[float, float], dict[str, Any]] = {}
                            last_meta: dict[str, Any] | None = None
                            for qw, qs, qe, qn in quads:
                                q_url = build_efehr_maps_area_url(
                                    west=qw,
                                    south=qs,
                                    east=qe,
                                    north=qn,
                                    api_imt=api_imt,
                                    api_poe=rp["api_poe"],
                                    api_timespan=rp["api_timespan_years"],
                                )
                                q_payload, _, _ = fetch_eshm20_json(
                                    q_url,
                                    ledger=ledger,
                                    timeout_s=timeout_s,
                                    max_retries=max_retries,
                                    client=client,
                                )
                                if q_payload.get("metadata"):
                                    last_meta = q_payload["metadata"]
                                for pt in q_payload.get("points", []):
                                    k = (round(float(pt["lat"]), 6), round(float(pt["lon"]), 6))
                                    merged_pts[k] = pt
                                time.sleep(0.3)
                            payload = {
                                "metadata": last_meta,
                                "points": [merged_pts[k] for k in sorted(merged_pts)],
                                "acquisition_mode": "2x2_bounded_aegean_quadrants",
                            }
                            raw_bytes = json.dumps(
                                payload, sort_keys=True, separators=(",", ":")
                            ).encode("utf-8")
                            raw_sha = sha256(raw_bytes).hexdigest()

                        _atomic_write_bytes(raw_path, raw_bytes)
                        acquired_at = datetime.now(UTC)
                        ckpt["maps_completed"][prod_key] = {
                            "raw_sha256": raw_sha,
                            "bytes": len(raw_bytes),
                            "url": url,
                            "point_count": len(payload.get("points", [])),
                            "acquired_at": acquired_at.isoformat(),
                        }
                        ckpt["maps_failed"].pop(prod_key, None)
                        save_ckpt()
                        time.sleep(0.5)
                    except SourceAccessError as exc:
                        status = "BLOCKED"
                        failure_reason = str(exc)
                        ckpt["maps_failed"][prod_key] = {
                            "url": url,
                            "error": failure_reason,
                            "failed_at": datetime.now(UTC).isoformat(),
                        }
                        save_ckpt()
                        print(f"  [WARN] {prod_key} failed: {failure_reason}")

                pts = payload.get("points", []) if isinstance(payload, dict) else []
                if status == "VERIFIED_AVAILABLE" and not pts:
                    status = "NOT_AVAILABLE"
                    failure_reason = "EFEHR API returned zero grid points for requested AOI/product."

                product_matrix.append(
                    {
                        "product_key": prod_key,
                        "intensity_measure_type": imt_norm,
                        "api_imt": api_imt,
                        "oscillator_period_s": period_s,
                        "unit": "g",
                        "return_period_years_nominal": rp["nominal_return_period_years"],
                        "return_period_years_exact": rp["exact_return_period_years"],
                        "annual_exceedance_probability": rp["api_poe"],
                        "exceedance_probability_50yr": rp["exceedance_probability_50yr"],
                        "reference_site_condition": ESHM20_REFERENCE_SOIL_TYPE,
                        "reference_vs30_m_s": ESHM20_REFERENCE_VS30_M_S,
                        "availability_status": status,
                        "point_count_aegean": len(pts),
                        "source_license": ESHM20_LICENSE_SPDX,
                        "failure_reason": failure_reason,
                    }
                )

                if status != "VERIFIED_AVAILABLE":
                    continue

                # Build native-grid COGs for BOTH Aegean AOI and Mugla Offshore AOI
                pt_by_node = {(round(float(p["lat"]), 5), round(float(p["lon"]), 5)): float(p["value"]) for p in pts}

                for aoi_code in ("eq-aoi-aegean-v1", "eq-aoi-mugla-offshore-v1"):
                    aoi_short = "aegean" if aoi_code == "eq-aoi-aegean-v1" else "mugla_offshore"
                    cog_filename = f"{prod_key}__{aoi_short}.cog.tif"
                    cog_path = cog_dir / cog_filename
                    cog_meta = build_native_hazard_cog(pts, aoi_code=aoi_code, output_path=cog_path)
                    raster_records.append(
                        {
                            "dataset_key": ESHM20_DATASET_KEY,
                            "source_model_id": ESHM20_MODEL_ID,
                            "source_revision": ESHM20_SOURCE_REVISION,
                            "aoi_code": aoi_code,
                            "product_key": f"{prod_key}__{aoi_short}",
                            "intensity_measure_type": imt_norm,
                            "oscillator_period_s": period_s,
                            "unit": "g",
                            "return_period_years_nominal": rp["nominal_return_period_years"],
                            "return_period_years_exact": rp["exact_return_period_years"],
                            "annual_exceedance_probability": rp["api_poe"],
                            "exceedance_probability_50yr": rp["exceedance_probability_50yr"],
                            "reference_site_condition": ESHM20_REFERENCE_SOIL_TYPE,
                            "reference_vs30_m_s": ESHM20_REFERENCE_VS30_M_S,
                            "aggregation_type": "arithmetic",
                            "aggregation_level": 0.5,
                            **cog_meta,
                            "object_ref": f"cogs/{cog_filename}",
                            "raw_sha256": raw_sha,
                            "source_url": url,
                            "source_license": ESHM20_LICENSE_SPDX,
                            "attribution": ESHM20_ATTRIBUTION,
                            "rights_status": "OPEN_CC_BY_4_0",
                            "availability_status": "VERIFIED_AVAILABLE",
                            "acquired_at": acquired_at.isoformat(),
                            "legend_metadata": {
                                "title": f"ESHM20 {api_imt} ({rp['nominal_return_period_years']} yr, Vs30=800 m/s)",
                                "unit": "g",
                                "min_g": cog_meta["min_value"],
                                "max_g": cog_meta["max_value"],
                                "nodata_label": "NoData (NOT zero hazard)",
                                "palette_suggestion": "sequential_viridis_or_magma_scientific",
                            },
                            "limitations": SPATIAL_INTERPRETATION_DISCLAIMER,
                        }
                    )

                # Cross-check acquired mean hazard curves against map grid nodes at exact (lat, lon)
                for loc in REFERENCE_HAZARD_LOCATIONS:
                    cv = mean_curve_lookup.get((loc["label"], imt_norm))
                    if cv is None:
                        continue
                    node_key = (round(float(cv.grid_node_latitude), 5), round(float(cv.grid_node_longitude), 5))
                    map_val = pt_by_node.get(node_key)
                    if map_val is None or map_val <= 0.0:
                        continue
                    interp_val = interpolate_iml_at_poe50(cv, rp["exceedance_probability_50yr"])
                    if interp_val is not None:
                        rel_diff = abs(interp_val - map_val) / map_val
                        cross_checks.append(
                            {
                                "location_label": loc["label"],
                                "imt": imt_norm,
                                "return_period_code": rp["code"],
                                "grid_node": list(node_key),
                                "map_value_g": round(map_val, 6),
                                "curve_interp_g": round(interp_val, 6),
                                "relative_diff": round(rel_diff, 6),
                            }
                        )

    # Write final consolidated verified bundle & manifest (atomic)
    manifest = {
        "schema_version": "eq_be3.eshm20_numerical_bundle.v1",
        "generated_at": datetime.now(UTC).isoformat(),
        "dataset_key": ESHM20_DATASET_KEY,
        "model_id": ESHM20_MODEL_ID,
        "model_name": ESHM20_MODEL_NAME,
        "source_revision": ESHM20_SOURCE_REVISION,
        "dois": {
            "main_datasets": ESHM20_DOI_MAIN,
            "output_datasets": ESHM20_DOI_OUTPUT,
            "technical_report": ESHM20_DOI_REPORT,
        },
        "license_spdx": ESHM20_LICENSE_SPDX,
        "license_url": ESHM20_LICENSE_URL,
        "attribution": ESHM20_ATTRIBUTION,
        "reference_site_condition": ESHM20_REFERENCE_SOIL_TYPE,
        "reference_vs30_m_s": ESHM20_REFERENCE_VS30_M_S,
        "transfer_ledger": {
            "global_cap_bytes": ledger.global_cap_bytes,
            "bytes_downloaded_ok": ledger.bytes_downloaded_ok,
            "bytes_downloaded_failed_or_partial": ledger.bytes_downloaded_failed_or_partial,
            "total_transfer_bytes": ledger.total_transfer_bytes,
            "requests_ok": ledger.requests_ok,
            "requests_failed": ledger.requests_failed,
        },
        "summary": {
            "validated_curve_count": len(validated_curves),
            "raster_asset_count": len(raster_records),
            "products_verified_available": sum(
                1 for p in product_matrix if p["availability_status"] == "VERIFIED_AVAILABLE"
            ),
            "products_total": len(product_matrix),
            "cross_check_count": len(cross_checks),
            "cross_check_max_rel_diff": round(
                max((c["relative_diff"] for c in cross_checks), default=0.0), 6
            ),
        },
        "product_matrix": product_matrix,
        "cross_checks": cross_checks,
        "curves": validated_curves,
        "rasters": raster_records,
    }
    _atomic_write_json(out_dir / "eshm20_numerical_bundle.json", manifest)
    print(f"[EQ-BE3] Acquisition complete! Summary: {json.dumps(manifest['summary'])}")
    print(f"[EQ-BE3] Transfer ledger: {json.dumps(manifest['transfer_ledger'])}")
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description="EQ-BE3 Controlled ESHM20 Acquisition CLI")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--timeout", type=float, default=90.0)
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--offline-only", action="store_true")
    args = parser.parse_args()
    run_acquisition(
        args.out_dir,
        max_retries=args.max_retries,
        timeout_s=args.timeout,
        offline_only=args.offline_only,
    )


if __name__ == "__main__":
    main()
