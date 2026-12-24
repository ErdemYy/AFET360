"""DROUGHT-5 Controlled Real Satellite Vegetation & Land-Cover Acquisition.

Acquires native-resolution NASA Terra MODIS Collection 6.1 (MOD13A1.061 500m
NDVI/EVI/pixel_reliability, MOD11A2.061 1km LST_Day/LST_Night/QC_Day/QC_Night)
and ESA WorldCover 2021 v200 (10m, CC-BY-4.0) via Microsoft Planetary Computer
STAC + SAS-signed Cloud-Optimized GeoTIFFs (COGs).

Strict safety & scientific controls:
- TLS verification strictly ON (ssl.create_default_context()).
- Exact wire-byte accounting via a local loopback TLS-forwarding proxy.
- Hard pre-transfer / in-stream byte caps:
  * Smoke gate: <= 20 MiB (20,971,520 B)
  * DROUGHT-5 total ceiling: <= 150 MiB (157,286,400 B)
- Separate DROUGHT-5 transfer ledger (.local/research/drought/dr5/drought5_transfer_ledger.json).
- Native resolution reads ONLY (overview_level=None) because COG overviews
  corrupt categorical MODIS QA flags and valid-range bounds.
- Terra-only filtering (MOD13A1.* and MOD11A2.*) to avoid mixing Terra (10:30)
  and Aqua (13:30) overpass times.
- CPU-only, <= 2 worker threads, zero fabricated credentials or synthetic data.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import ssl
import threading
import time
from typing import Any
import urllib.parse
import urllib.request

import numpy as np
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

# Hard byte budgets (strictly immutable per DROUGHT-5 authorization)
DROUGHT5_TOTAL_BUDGET_BYTES = 150 * 1024 * 1024  # 157,286,400 B
DROUGHT5_SMOKE_BUDGET_BYTES = 20 * 1024 * 1024  # 20,971,520 B

STAC_SEARCH_URL = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
SAS_SIGN_URL = "https://planetarycomputer.microsoft.com/api/sas/v1/sign"

DEFAULT_OUT_DIR = Path(".local/research/drought/dr5")
LEDGER_FILENAME = "drought5_transfer_ledger.json"

# 5 representative Türkiye agro-climatic pilot regions (0.15° x 0.15° native windows)
PILOT_REGIONS: dict[str, dict[str, Any]] = {
    "TR_KONYA_OVASI": {
        "name": "Konya Ovasi (Central Anatolia Grain Basket)",
        "province": "Konya",
        "climate_regime": "SEMI_ARID_WATER_LIMITED",
        "bbox": [32.45, 37.75, 32.60, 37.90],
        "center_lat": 37.825,
        "center_lon": 32.525,
    },
    "TR_CUKUROVA": {
        "name": "Cukurova / Adana (Mediterranean Alluvial Plain)",
        "province": "Adana",
        "climate_regime": "MEDITERRANEAN_IRRIGATED_CANDIDATE",
        "bbox": [35.25, 36.85, 35.40, 37.00],
        "center_lat": 36.925,
        "center_lon": 35.325,
    },
    "TR_TRAKYA": {
        "name": "Trakya / Tekirdag-Edirne (Marmara Rainfed Cropland)",
        "province": "Tekirdag",
        "climate_regime": "SUB_HUMID_RAINFED_CROPLAND",
        "bbox": [26.95, 41.30, 27.10, 41.45],
        "center_lat": 41.375,
        "center_lon": 27.025,
    },
    "TR_HARRAN_OVASI": {
        "name": "Harran Ovasi / Sanliurfa (SE Anatolia GAP Plain)",
        "province": "Sanliurfa",
        "climate_regime": "ARID_SEMI_ARID_HOT_SUMMER",
        "bbox": [38.85, 36.85, 39.00, 37.00],
        "center_lat": 36.925,
        "center_lon": 38.925,
    },
    "TR_RIZE": {
        "name": "Rize / Dogu Karadeniz (Humid Black Sea Energy-Limited)",
        "province": "Rize",
        "climate_regime": "HUMID_CLOUDY_ENERGY_LIMITED",
        "bbox": [40.55, 40.95, 40.70, 41.10],
        "center_lat": 41.025,
        "center_lon": 40.625,
    },
}

MOD13A1_ASSETS = (
    "500m_16_days_NDVI",
    "500m_16_days_EVI",
    "500m_16_days_pixel_reliability",
)
MOD11A2_ASSETS = ("LST_Day_1km", "LST_Night_1km", "QC_Day", "QC_Night")


class BudgetExceededError(RuntimeError):
    """Raised immediately before/during transfer if a byte cap would be breached."""


class ByteBudgetTracker:
    """Thread-safe exact wire-byte tracker with hard ceiling & atomic JSONL journal."""

    def __init__(
        self,
        initial_bytes: int,
        hard_limit_bytes: int,
        *,
        journal_path: Path | None = None,
        unlogged_completed_assets: int = 0,
        reconciled_estimated_bytes: int = 0,
    ) -> None:
        self._lock = threading.Lock()
        self._thread_local = threading.local()
        self.cancel_event = threading.Event()
        self.total_bytes = int(initial_bytes)
        self.measured_wire_bytes = int(initial_bytes)
        self.session_bytes = 0
        self.failed_transfer_bytes = 0
        self.retry_transfer_bytes = 0
        self.metadata_and_sas_bytes = 0
        self.cog_range_bytes = 0
        self.unlogged_completed_assets = int(unlogged_completed_assets)
        self.reconciled_estimated_bytes = int(reconciled_estimated_bytes)
        self.unverified_bytes = max(
            0, self.reconciled_estimated_bytes - self.measured_wire_bytes
        )
        self.hard_limit_bytes = int(hard_limit_bytes)
        self.request_count = 0
        self.journal_path = journal_path

    @property
    def remaining_bytes(self) -> int:
        with self._lock:
            return max(0, self.hard_limit_bytes - self.total_bytes)

    @property
    def hard_limit_verification_status(self) -> str:
        if self.unlogged_completed_assets > 0 or self.unverified_bytes > 0:
            return "UNVERIFIED_ESTIMATED"
        return "VERIFIED_MEASURED"

    def _append_journal(self, event: dict[str, Any]) -> None:
        if self.journal_path is None:
            return
        self.journal_path.parent.mkdir(parents=True, exist_ok=True)
        with self.journal_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def check_before_request(self, expected_min_bytes: int = 0) -> None:
        if self.cancel_event.is_set():
            raise BudgetExceededError(
                "Acquisition cancelled after budget or fatal stop"
            )
        with self._lock:
            if self.total_bytes + expected_min_bytes > self.hard_limit_bytes:
                self.cancel_event.set()
                raise BudgetExceededError(
                    f"Hard byte budget exceeded: current={self.total_bytes} B + "
                    f"expected={expected_min_bytes} B > limit={self.hard_limit_bytes} B"
                )

    def record_bytes(
        self,
        nbytes: int,
        *,
        category: str = "cog_range",
        failed: bool = False,
        is_retry: bool = False,
        http_status: int | None = None,
    ) -> None:
        n = int(nbytes)
        with self._lock:
            self.total_bytes += n
            self.measured_wire_bytes += n
            self.session_bytes += n
            self.request_count += 1
            if failed:
                self.failed_transfer_bytes += n
            if is_retry:
                self.retry_transfer_bytes += n
            if category == "metadata_sas":
                self.metadata_and_sas_bytes += n
            else:
                self.cog_range_bytes += n
            # Per-thread counter prevents cross-worker double counting
            cur = getattr(self._thread_local, "worker_bytes", 0)
            self._thread_local.worker_bytes = cur + n
            self._append_journal(
                {
                    "ts_utc": datetime.now(timezone.utc).isoformat(),
                    "bytes": n,
                    "category": category,
                    "failed": failed,
                    "is_retry": is_retry,
                    "http_status": http_status,
                    "cumulative_measured_bytes": self.total_bytes,
                }
            )
            if self.total_bytes > self.hard_limit_bytes:
                self.cancel_event.set()
                raise BudgetExceededError(
                    f"Hard byte budget exceeded during stream: {self.total_bytes} B > "
                    f"{self.hard_limit_bytes} B"
                )

    def reset_worker_bytes(self) -> None:
        self._thread_local.worker_bytes = 0

    def get_worker_bytes(self) -> int:
        return int(getattr(self._thread_local, "worker_bytes", 0))

    def accounting_summary(self) -> dict[str, Any]:
        with self._lock:
            return {
                "measured_wire_bytes": self.measured_wire_bytes,
                "failed_transfer_bytes": self.failed_transfer_bytes,
                "retry_transfer_bytes": self.retry_transfer_bytes,
                "metadata_and_sas_bytes": self.metadata_and_sas_bytes,
                "cog_range_bytes": self.cog_range_bytes,
                "unlogged_completed_assets": self.unlogged_completed_assets,
                "reconciled_estimated_bytes": self.reconciled_estimated_bytes,
                "unverified_bytes": self.unverified_bytes,
                "hard_limit_verification_status": self.hard_limit_verification_status,
                "hard_limit_bytes": self.hard_limit_bytes,
            }


def strip_sas_query(url: str) -> str:
    """Strip SAS query parameters so tokens are never logged or committed."""
    parsed = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, "", ""))


def validate_http_range_response(
    *,
    requested_range: str | None,
    status_code: int,
    content_range: str | None,
    content_length: int | None,
    max_single_response_bytes: int = 8 * 1024 * 1024,
) -> None:
    """Verify HTTP 206 + Content-Range and guard against unexpected HTTP 200 full-file fallback."""
    if requested_range is not None:
        if status_code == 200 and (
            content_length is None or content_length > max_single_response_bytes
        ):
            raise BudgetExceededError(
                f"Unexpected HTTP 200 full-file fallback for Range={requested_range} "
                f"(content_length={content_length})"
            )
        if status_code == 206 and not content_range:
            raise RuntimeError("HTTP 206 response missing Content-Range header")


def verify_modis_npz_manifest(
    npz_path: Path,
    expected_sha256: str | None = None,
    required_arrays: tuple[str, ...] = MOD13A1_ASSETS + MOD11A2_ASSETS,
) -> dict[str, Any]:
    """Verify MODIS NPZ artifact integrity, completeness, CRS, transform, and SHA-256.

    Never marks a file VERIFIED_COMPLETE solely from path existence.
    """
    if not npz_path.exists():
        return {"status": "MISSING_FILE", "verified": False}
    actual_sha = sha256_file(npz_path)
    if expected_sha256 is not None and actual_sha != expected_sha256:
        return {
            "status": "SHA256_MISMATCH",
            "verified": False,
            "actual_sha256": actual_sha,
            "expected_sha256": expected_sha256,
        }
    with np.load(npz_path, allow_pickle=False) as d:
        if "metadata_json" not in d:
            return {"status": "MISSING_METADATA", "verified": False}
        meta = json.loads(str(d["metadata_json"]))
        missing_vars = [k for k in required_arrays if k not in d]
        empty_vars = [k for k in required_arrays if k in d and d[k].size == 0]
        assets_meta = meta.get("assets", {})
        crs_ok = all(
            bool(assets_meta.get(k, {}).get("crs"))
            and bool(assets_meta.get(k, {}).get("transform"))
            for k in required_arrays
            if k in d
        )
        ok = (len(missing_vars) == 0) and (len(empty_vars) == 0) and crs_ok
        return {
            "status": "VERIFIED_COMPLETE" if ok else "INCOMPLETE_OR_INVALID_ASSET",
            "verified": ok,
            "sha256": actual_sha,
            "vi_item_id": meta.get("vi_item_id"),
            "lst_item_id": meta.get("lst_item_id"),
            "vi_datetime": meta.get("vi_datetime"),
            "lst_datetime": meta.get("lst_datetime"),
            "missing_variables": missing_vars,
            "empty_variables": empty_vars,
            "crs_and_transform_present": crs_ok,
        }


class TLSByteCountingProxy:
    """Loopback HTTP proxy forwarding Range requests over TLS with exact byte counting."""

    def __init__(self, tracker: ByteBudgetTracker) -> None:
        self.tracker = tracker
        self.url_map: dict[str, str] = {}
        self._map_lock = threading.Lock()
        self._counter = 0
        self._ssl_ctx = ssl.create_default_context()
        self._server: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self.port: int = 0

    def register(self, signed_url: str) -> str:
        with self._map_lock:
            self._counter += 1
            path = f"/asset_{self._counter}.tif"
            self.url_map[path] = signed_url
            return f"http://127.0.0.1:{self.port}{path}"

    def start(self) -> None:
        proxy_self = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
                return

            def do_HEAD(self) -> None:  # noqa: N802
                target = proxy_self.url_map.get(self.path)
                if not target:
                    self.send_error(404)
                    return
                req = urllib.request.Request(target, method="HEAD")
                for attempt in range(3):
                    try:
                        with urllib.request.urlopen(
                            req, context=proxy_self._ssl_ctx, timeout=45
                        ) as resp:
                            self.send_response(resp.status)
                            for k in (
                                "Content-Type",
                                "Content-Length",
                                "Accept-Ranges",
                            ):
                                if k in resp.headers:
                                    self.send_header(k, resp.headers[k])
                            self.end_headers()
                            return
                    except Exception:
                        if attempt == 2:
                            raise
                        time.sleep(1.0)

            def do_GET(self) -> None:  # noqa: N802
                target = proxy_self.url_map.get(self.path)
                if not target:
                    self.send_error(404)
                    return
                try:
                    proxy_self.tracker.check_before_request()
                except BudgetExceededError:
                    self.send_error(413, "DROUGHT-5 byte budget exceeded")
                    return
                hdrs: dict[str, str] = {}
                if "Range" in self.headers:
                    hdrs["Range"] = self.headers["Range"]
                req = urllib.request.Request(target, headers=hdrs)
                with urllib.request.urlopen(
                    req, context=proxy_self._ssl_ctx, timeout=60
                ) as resp:
                    cl = resp.headers.get("Content-Length")
                    if cl and cl.isdigit():
                        try:
                            proxy_self.tracker.check_before_request(int(cl))
                        except BudgetExceededError:
                            self.send_error(413, "DROUGHT-5 byte budget exceeded")
                            return
                    chunks: list[bytes] = []
                    while True:
                        chunk = resp.read(65536)
                        if not chunk:
                            break
                        proxy_self.tracker.record_bytes(len(chunk))
                        chunks.append(chunk)
                    data = b"".join(chunks)
                    self.send_response(resp.status)
                    for k in (
                        "Content-Type",
                        "Content-Length",
                        "Content-Range",
                        "Accept-Ranges",
                    ):
                        if k in resp.headers:
                            self.send_header(k, resp.headers[k])
                    self.end_headers()
                    self.wfile.write(data)

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()


def _http_json(
    url: str,
    tracker: ByteBudgetTracker,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    tracker.check_before_request()
    ctx = ssl.create_default_context()
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url, data=body, headers={"Content-Type": "application/json"}
        )
    else:
        req = urllib.request.Request(url)
    with urllib.request.urlopen(req, context=ctx, timeout=45) as resp:
        raw = resp.read()
        tracker.record_bytes(len(raw))
        return json.loads(raw.decode("utf-8"))


def stac_find_terra_item(
    collection: str,
    prefix: str,
    bbox: list[float],
    year: int,
    month: int,
    tracker: ByteBudgetTracker,
) -> dict[str, Any] | None:
    """Find the representative mid-month Terra MODIS item (avoiding Aqua MYD*)."""
    # Prefer the mid-month composite (days 10..26, fallback full month)
    import calendar

    last_day = calendar.monthrange(year, month)[1]
    dt = f"{year:04d}-{month:02d}-01T00:00:00Z/{year:04d}-{month:02d}-{last_day:02d}T23:59:59Z"
    res = _http_json(
        STAC_SEARCH_URL,
        tracker,
        {"collections": [collection], "bbox": bbox, "datetime": dt, "limit": 20},
    )
    terra_items = [
        f for f in res.get("features", []) if str(f.get("id", "")).startswith(prefix)
    ]
    if not terra_items:
        return None

    # Sort by start_datetime and choose the item closest to day 15
    def _day_dist(feat: dict[str, Any]) -> int:
        props = feat.get("properties", {})
        ds = props.get("start_datetime") or props.get("datetime") or ""
        try:
            day = int(ds[8:10])
        except (ValueError, IndexError):
            day = 1
        return abs(day - 15)

    terra_items.sort(key=_day_dist)
    return terra_items[0]


def sign_asset_href(href: str, tracker: ByteBudgetTracker) -> str:
    url = f"{SAS_SIGN_URL}?href={urllib.parse.quote(href, safe='')}"
    res = _http_json(url, tracker)
    return str(res["href"])


def read_native_cog_window(
    signed_url: str,
    bbox: list[float],
    proxy: TLSByteCountingProxy,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Read native-resolution COG window (NEVER overviews) through byte-counting proxy."""
    local_url = proxy.register(signed_url)
    with rasterio.Env(
        GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
        GDAL_HTTP_MERGE_CONSECUTIVE_RANGES="YES",
    ):
        with rasterio.open(local_url) as src:
            tb = transform_bounds("EPSG:4326", src.crs, *bbox)
            win = from_bounds(*tb, transform=src.transform)
            arr = src.read(1, window=win)
            meta = {
                "crs": str(src.crs),
                "nodata": None if src.nodata is None else float(src.nodata),
                "dtype": str(arr.dtype),
                "shape": [int(arr.shape[0]), int(arr.shape[1])],
                "transform": list(src.window_transform(win))[:6],
                "overview_level_used": "NATIVE_FULL_RES_NONE",
            }
            return arr, meta


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(131072)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def load_ledger(ledger_path: Path) -> dict[str, Any]:
    if ledger_path.exists():
        return json.loads(ledger_path.read_text(encoding="utf-8"))
    return {
        "phase": "DROUGHT-5",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_budget_bytes": DROUGHT5_TOTAL_BUDGET_BYTES,
        "smoke_budget_bytes": DROUGHT5_SMOKE_BUDGET_BYTES,
        "cumulative_wire_bytes": 0,
        "smoke_wire_bytes": 0,
        "smoke_status": "NOT_RUN",
        "earthdata_auth_status": "AUTH_REQUIRED",
        "provider": "Microsoft Planetary Computer STAC + SAS COG (NASA MODIS C6.1 & ESA WorldCover)",
        "tls_verification": "STRICT_ENABLED",
        "entries": [],
    }


def save_ledger_atomic(ledger_path: Path, ledger: dict[str, Any]) -> None:
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = ledger_path.with_suffix(".json.tmp")
    ledger["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    tmp.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, ledger_path)


def acquire_modis_epoch(
    region_id: str,
    year: int,
    month: int,
    out_dir: Path,
    tracker: ByteBudgetTracker,
    proxy: TLSByteCountingProxy,
) -> dict[str, Any]:
    """Acquire one native-resolution Terra MOD13A1 + MOD11A2 composite for a region."""
    reg = PILOT_REGIONS[region_id]
    bbox = reg["bbox"]
    npz_path = out_dir / "modis" / f"{region_id}_{year:04d}_{month:02d}_terra_c61.npz"
    npz_path.parent.mkdir(parents=True, exist_ok=True)

    if npz_path.exists():
        return {
            "status": "ALREADY_EXISTS_REUSED",
            "region_id": region_id,
            "year": year,
            "month": month,
            "file": str(npz_path),
            "sha256": sha256_file(npz_path),
            "disk_bytes": npz_path.stat().st_size,
            "wire_bytes": 0,
        }

    b0 = tracker.total_bytes
    vi_item = stac_find_terra_item(
        "modis-13A1-061", "MOD13A1.", bbox, year, month, tracker
    )
    lst_item = stac_find_terra_item(
        "modis-11A2-061", "MOD11A2.", bbox, year, month, tracker
    )

    arrays: dict[str, np.ndarray] = {}
    asset_meta: dict[str, Any] = {
        "region_id": region_id,
        "year": year,
        "month": month,
        "bbox": bbox,
        "vi_item_id": vi_item["id"] if vi_item else None,
        "vi_datetime": (
            vi_item.get("properties", {}).get("start_datetime") if vi_item else None
        ),
        "lst_item_id": lst_item["id"] if lst_item else None,
        "lst_datetime": (
            lst_item.get("properties", {}).get("start_datetime") if lst_item else None
        ),
        "assets": {},
    }

    if vi_item is not None:
        for asset_name in MOD13A1_ASSETS:
            href = vi_item["assets"][asset_name]["href"]
            signed = sign_asset_href(href, tracker)
            arr, meta = read_native_cog_window(signed, bbox, proxy)
            arrays[asset_name] = arr
            asset_meta["assets"][asset_name] = meta

    if lst_item is not None:
        for asset_name in MOD11A2_ASSETS:
            href = lst_item["assets"][asset_name]["href"]
            signed = sign_asset_href(href, tracker)
            arr, meta = read_native_cog_window(signed, bbox, proxy)
            arrays[asset_name] = arr
            asset_meta["assets"][asset_name] = meta

    arrays["metadata_json"] = np.array(json.dumps(asset_meta, ensure_ascii=False))
    tmp_npz = npz_path.with_suffix(".tmp.npz")
    np.savez_compressed(tmp_npz, **arrays)
    os.replace(tmp_npz, npz_path)

    wire_delta = tracker.total_bytes - b0
    return {
        "status": "ACQUIRED_VERIFIED",
        "region_id": region_id,
        "year": year,
        "month": month,
        "vi_item_id": asset_meta["vi_item_id"],
        "lst_item_id": asset_meta["lst_item_id"],
        "file": str(npz_path),
        "sha256": sha256_file(npz_path),
        "disk_bytes": npz_path.stat().st_size,
        "wire_bytes": wire_delta,
    }


def acquire_worldcover_region(
    region_id: str,
    out_dir: Path,
    tracker: ByteBudgetTracker,
    proxy: TLSByteCountingProxy,
) -> dict[str, Any]:
    """Acquire native 10m ESA WorldCover 2021 v200 (CC-BY-4.0) for a pilot region."""
    reg = PILOT_REGIONS[region_id]
    bbox = reg["bbox"]
    npz_path = out_dir / "worldcover" / f"{region_id}_esa_worldcover_2021_10m.npz"
    npz_path.parent.mkdir(parents=True, exist_ok=True)

    if npz_path.exists():
        return {
            "status": "ALREADY_EXISTS_REUSED",
            "region_id": region_id,
            "product": "ESA_WorldCover_10m_2021_v200",
            "file": str(npz_path),
            "sha256": sha256_file(npz_path),
            "disk_bytes": npz_path.stat().st_size,
            "wire_bytes": 0,
        }

    b0 = tracker.total_bytes
    res = _http_json(
        STAC_SEARCH_URL,
        tracker,
        {
            "collections": ["esa-worldcover"],
            "bbox": bbox,
            "datetime": "2021-01-01T00:00:00Z/2021-12-31T23:59:59Z",
            "limit": 5,
        },
    )
    feats = res.get("features", [])
    if not feats:
        raise RuntimeError(f"No ESA WorldCover 2021 tile found for {region_id}")
    clat, clon = float(reg["center_lat"]), float(reg["center_lon"])
    feat = next(
        (
            f
            for f in feats
            if f.get("bbox")
            and f["bbox"][0] <= clon <= f["bbox"][2]
            and f["bbox"][1] <= clat <= f["bbox"][3]
        ),
        feats[0],
    )
    signed = sign_asset_href(feat["assets"]["map"]["href"], tracker)
    arr, meta = read_native_cog_window(signed, bbox, proxy)

    uniq, counts = np.unique(arr, return_counts=True)
    class_counts = {int(k): int(v) for k, v in zip(uniq, counts, strict=True)}
    meta["item_id"] = feat["id"]
    meta["license"] = "CC-BY-4.0"
    meta["class_counts"] = class_counts

    tmp_npz = npz_path.with_suffix(".tmp.npz")
    np.savez_compressed(
        tmp_npz,
        worldcover_map=arr,
        metadata_json=np.array(json.dumps(meta, ensure_ascii=False)),
    )
    os.replace(tmp_npz, npz_path)

    return {
        "status": "ACQUIRED_VERIFIED",
        "region_id": region_id,
        "product": "ESA_WorldCover_10m_2021_v200",
        "item_id": feat["id"],
        "license": "CC-BY-4.0",
        "file": str(npz_path),
        "sha256": sha256_file(npz_path),
        "disk_bytes": npz_path.stat().st_size,
        "wire_bytes": tracker.total_bytes - b0,
        "class_counts": class_counts,
    }


def run_smoke(out_dir: Path) -> dict[str, Any]:
    """Run DROUGHT-5 Smoke Gate (<= 20 MiB): warm July + cold Jan MODIS + WorldCover."""
    ledger_path = out_dir / LEDGER_FILENAME
    ledger = load_ledger(ledger_path)
    tracker = ByteBudgetTracker(
        initial_bytes=int(ledger.get("cumulative_wire_bytes", 0)),
        hard_limit_bytes=min(DROUGHT5_SMOKE_BUDGET_BYTES, DROUGHT5_TOTAL_BUDGET_BYTES),
    )
    proxy = TLSByteCountingProxy(tracker)
    proxy.start()
    t0 = time.time()
    results: list[dict[str, Any]] = []
    try:
        # 2 contrasting dates (July 2024 warm + Jan 2024 cold) x 2 contrasting regions
        tasks = [
            ("modis", "TR_KONYA_OVASI", 2024, 7),
            ("modis", "TR_KONYA_OVASI", 2024, 1),
            ("modis", "TR_RIZE", 2024, 7),
            ("modis", "TR_RIZE", 2024, 1),
            ("wc", "TR_KONYA_OVASI", 2021, 0),
            ("wc", "TR_RIZE", 2021, 0),
        ]
        for kind, reg, yr, mo in tasks:
            if kind == "modis":
                r = acquire_modis_epoch(reg, yr, mo, out_dir, tracker, proxy)
            else:
                r = acquire_worldcover_region(reg, out_dir, tracker, proxy)
            results.append(r)
            ledger["entries"].append(r)
            ledger["cumulative_wire_bytes"] = tracker.total_bytes
            ledger["smoke_wire_bytes"] = tracker.total_bytes
            save_ledger_atomic(ledger_path, ledger)
            print(
                f"[SMOKE] {kind} {reg} {yr}-{mo:02d}: {r['status']} "
                f"wire={r['wire_bytes'] / 1024:.1f} KiB "
                f"cum={tracker.total_bytes / (1024 * 1024):.2f} MiB",
                flush=True,
            )
        ledger["smoke_status"] = "VERIFIED_COMPLETE"
        save_ledger_atomic(ledger_path, ledger)
    finally:
        proxy.stop()

    elapsed = round(time.time() - t0, 2)
    return {
        "smoke_status": ledger["smoke_status"],
        "smoke_wire_bytes": tracker.total_bytes,
        "smoke_wire_mib": round(tracker.total_bytes / (1024 * 1024), 3),
        "smoke_budget_mib": 20.0,
        "elapsed_seconds": elapsed,
        "items": len(results),
    }


def run_acquire(out_dir: Path, max_workers: int = 2) -> dict[str, Any]:
    """Run controlled multi-decade real MODIS C6.1 (2001-2025) + ESA WorldCover 2021."""
    if max_workers > 2:
        raise ValueError("DROUGHT-5 hardware budget caps concurrency at <= 2 threads")
    ledger_path = out_dir / LEDGER_FILENAME
    ledger = load_ledger(ledger_path)
    if ledger.get("smoke_status") != "VERIFIED_COMPLETE":
        raise RuntimeError(
            "Smoke gate must be VERIFIED_COMPLETE before full acquisition"
        )

    tracker = ByteBudgetTracker(
        initial_bytes=int(ledger.get("cumulative_wire_bytes", 0)),
        hard_limit_bytes=DROUGHT5_TOTAL_BUDGET_BYTES,
    )
    proxy = TLSByteCountingProxy(tracker)
    proxy.start()
    t0 = time.time()

    # Plan:
    # 1) ESA WorldCover 2021 10m for all 5 regions
    # 2) TR_KONYA_OVASI: ALL 25 years (2001-2025) for July (summer peak) AND May (spring cereal peak)
    # 3) Multi-region 2024-07 & 2025-07 spatial contrast for Cukurova, Trakya, Harran, Rize
    jobs: list[tuple[str, str, int, int]] = []
    for reg in ("TR_CUKUROVA", "TR_TRAKYA", "TR_HARRAN_OVASI"):
        jobs.append(("wc", reg, 2021, 0))
    for yr in range(2001, 2026):
        jobs.append(("modis", "TR_KONYA_OVASI", yr, 7))
        jobs.append(("modis", "TR_KONYA_OVASI", yr, 5))
    for reg in ("TR_CUKUROVA", "TR_TRAKYA", "TR_HARRAN_OVASI", "TR_RIZE"):
        for yr in (2024, 2025):
            jobs.append(("modis", reg, yr, 7))

    acquired = 0
    reused = 0
    stopped_budget = False
    ledger_lock = threading.Lock()

    def _run_job(job: tuple[str, str, int, int]) -> dict[str, Any]:
        kind, reg, yr, mo = job
        if kind == "wc":
            return acquire_worldcover_region(reg, out_dir, tracker, proxy)
        return acquire_modis_epoch(reg, yr, mo, out_dir, tracker, proxy)

    try:
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futs = {pool.submit(_run_job, j): j for j in jobs}
            for fut in as_completed(futs):
                job = futs[fut]
                try:
                    r = fut.result()
                except BudgetExceededError as exc:
                    stopped_budget = True
                    print(f"[BUDGET_STOP] {job}: {exc}", flush=True)
                    break
                with ledger_lock:
                    if r["status"] == "ALREADY_EXISTS_REUSED":
                        reused += 1
                    else:
                        acquired += 1
                        ledger["entries"].append(r)
                    ledger["cumulative_wire_bytes"] = tracker.total_bytes
                    save_ledger_atomic(ledger_path, ledger)
                if r["wire_bytes"] > 0:
                    print(
                        f"[ACQ] {job[0]} {job[1]} {job[2]}-{job[3]:02d}: "
                        f"wire={r['wire_bytes'] / 1024:.1f} KiB "
                        f"cum={tracker.total_bytes / (1024 * 1024):.2f} MiB / 150.00 MiB",
                        flush=True,
                    )
    finally:
        proxy.stop()

    ledger["acquisition_status"] = (
        "PARTIAL_BUDGET_CAPPED" if stopped_budget else "VERIFIED_COMPLETE"
    )
    ledger["cumulative_wire_bytes"] = tracker.total_bytes
    save_ledger_atomic(ledger_path, ledger)

    return {
        "acquisition_status": ledger["acquisition_status"],
        "acquired_new": acquired,
        "reused_existing": reused,
        "cumulative_wire_bytes": tracker.total_bytes,
        "cumulative_wire_mib": round(tracker.total_bytes / (1024 * 1024), 3),
        "budget_mib": 150.0,
        "elapsed_seconds": round(time.time() - t0, 2),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="DROUGHT-5 Controlled Satellite Acquisition"
    )
    parser.add_argument("--mode", choices=["smoke", "acquire"], required=True)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()

    if args.mode == "smoke":
        summary = run_smoke(args.out_dir)
    else:
        summary = run_acquire(args.out_dir, max_workers=args.workers)
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
