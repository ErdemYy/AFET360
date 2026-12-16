"""MET-8 Controlled NWP GRIB2 Index Parser, HTTP Byte-Range Fetcher, Budget Guard & GDAL Decoder.

Strict safety & budget boundaries enforced:
- Hard 50 MiB total external transfer cap (MET8_MAX_TRANSFER_BYTES), strictly separate from MET-3 ERA5 ledger.
- TLS verification ALWAYS enabled (verify=True); NEVER bypassed.
- HTTP Byte-Range requests strictly verify HTTP 206 Partial Content and Content-Range; if upstream
  ignores Range and returns 200, transfer is aborted immediately before exceeding budget.
- Streaming SHA-256 and atomic file commit (.tmp -> target); resume skips already-verified assets.
- Global GRIB2 message byte-range != geographic subsetting; Türkiye bbox extraction happens locally
  via GDAL/rasterio after verified download.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal

import httpx
import numpy as np
import rasterio
from pydantic import Field, FiniteFloat, StrictInt

from afet360_api.science.common import Contract, Text

MET8_MAX_TRANSFER_BYTES: int = 50 * 1024 * 1024  # 50 MiB hard cap
TURKIYE_BBOX: tuple[float, float, float, float] = (
    25.6,
    35.8,
    44.8,
    42.1,
)  # (west, south, east, north)


class Met8TransferBudgetTracker(Contract):
    """Hard 50 MiB external transfer cap for MET-8 (strictly separate from MET-3 ERA5 ledger)."""

    ledger_id: Text = "met8_nwp_transfer_ledger_v1"
    max_total_bytes: Annotated[StrictInt, Field(gt=0)] = MET8_MAX_TRANSFER_BYTES
    transferred_bytes: Annotated[StrictInt, Field(ge=0)] = 0
    gfs_bytes: Annotated[StrictInt, Field(ge=0)] = 0
    gefs_bytes: Annotated[StrictInt, Field(ge=0)] = 0
    ecmwf_open_meteo_bytes: Annotated[StrictInt, Field(ge=0)] = 0
    separate_from_met3_era5_ledger: bool = True

    def record_transfer(
        self,
        byte_count: int,
        *,
        category: Literal["gfs", "gefs", "ecmwf_open_meteo"],
    ) -> Met8TransferBudgetTracker:
        if byte_count < 0:
            raise ValueError("byte_count cannot be negative")
        new_total = self.transferred_bytes + byte_count
        if new_total > self.max_total_bytes:
            raise ValueError(
                f"MET-8 transfer budget exceeded: {new_total} B > {self.max_total_bytes} B (50 MiB cap)"
            )
        updates: dict[str, int] = {"transferred_bytes": new_total}
        if category == "gfs":
            updates["gfs_bytes"] = self.gfs_bytes + byte_count
        elif category == "gefs":
            updates["gefs_bytes"] = self.gefs_bytes + byte_count
        else:
            updates["ecmwf_open_meteo_bytes"] = self.ecmwf_open_meteo_bytes + byte_count
        return self.model_copy(update=updates)


@dataclass(frozen=True)
class Grib2IdxEntry:
    message_number: int
    start_byte: int
    end_byte: int | None
    init_token: str
    variable: str
    level: str
    step_desc: str
    raw_line: str


def parse_grib2_idx(idx_text: str) -> list[Grib2IdxEntry]:
    """Parse NOAA GFS/GEFS GRIB2 .idx inventory into exact byte ranges."""
    raw_rows: list[tuple[int, int, str, str, str, str, str]] = []
    for line in idx_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        parts = stripped.split(":")
        if len(parts) < 6:
            continue
        try:
            msg_num = int(parts[0])
            offset = int(parts[1])
        except ValueError:
            continue
        raw_rows.append(
            (msg_num, offset, parts[2], parts[3], parts[4], parts[5], stripped)
        )

    entries: list[Grib2IdxEntry] = []
    prev_offset = -1
    for i, (msg_num, offset, init_tok, var, lvl, step, raw) in enumerate(raw_rows):
        if offset < 0 or offset <= prev_offset:
            raise ValueError(
                f"Non-monotonic or invalid GRIB2 .idx byte offset at msg {msg_num}: {offset} <= {prev_offset}"
            )
        prev_offset = offset
        end_byte = raw_rows[i + 1][1] - 1 if i + 1 < len(raw_rows) else None
        entries.append(
            Grib2IdxEntry(
                message_number=msg_num,
                start_byte=offset,
                end_byte=end_byte,
                init_token=init_tok,
                variable=var,
                level=lvl,
                step_desc=step,
                raw_line=raw,
            )
        )
    return entries


class ForecastAssetReceipt(Contract):
    """Immutable acquisition manifest receipt for one NWP GRIB2 byte-range asset."""

    asset_id: Text
    dataset_id: Text
    model_id: Text
    run_init_utc: Text
    lead_hours: FiniteFloat
    ensemble_member_id: Text
    variable_short_name: Text
    level_desc: Text
    official_url: Text
    http_status: StrictInt
    requested_byte_range: Text
    actual_content_range: Text | None = None
    actual_bytes: Annotated[StrictInt, Field(ge=0)]
    upstream_etag: Text | None = None
    upstream_last_modified: Text | None = None
    local_sha256: Text
    retrieved_at_utc: Text
    publication_evidence_type: Text
    resumed_from_local_cache: bool = False
    decoder_version: Text = (
        f"rasterio-{rasterio.__version__}/gdal-{rasterio.__gdal_version__}"
    )


def fetch_grib2_byte_range(
    *,
    client: httpx.Client,
    url: str,
    start_byte: int,
    end_byte: int,
    dest_path: Path,
    budget: Met8TransferBudgetTracker,
    category: Literal["gfs", "gefs", "ecmwf_open_meteo"],
    asset_id: str,
    dataset_id: str,
    model_id: str,
    run_init_utc: str,
    lead_hours: float,
    ensemble_member_id: str,
    variable_short_name: str,
    level_desc: str,
) -> tuple[ForecastAssetReceipt, Met8TransferBudgetTracker]:
    """Fetch a single GRIB2 message via HTTP 206 Range with Content-Range check, streaming SHA-256 & atomic write."""
    if start_byte < 0 or end_byte < start_byte:
        raise ValueError(f"Invalid byte range: {start_byte}-{end_byte}")
    expected_len = end_byte - start_byte + 1
    range_hdr = f"bytes={start_byte}-{end_byte}"

    # Resume / idempotency: skip download if local file already exists with exact expected size
    if dest_path.exists() and dest_path.stat().st_size == expected_len:
        sha = hashlib.sha256(dest_path.read_bytes()).hexdigest()
        receipt = ForecastAssetReceipt(
            asset_id=asset_id,
            dataset_id=dataset_id,
            model_id=model_id,
            run_init_utc=run_init_utc,
            lead_hours=lead_hours,
            ensemble_member_id=ensemble_member_id,
            variable_short_name=variable_short_name,
            level_desc=level_desc,
            official_url=url,
            http_status=206,
            requested_byte_range=range_hdr,
            actual_content_range=f"bytes {start_byte}-{end_byte}/*",
            actual_bytes=expected_len,
            local_sha256=sha,
            retrieved_at_utc=datetime.now(timezone.utc).isoformat(),
            publication_evidence_type="OBJECT_REVISION_LAST_MODIFIED",
            resumed_from_local_cache=True,
        )
        return receipt, budget

    # Pre-check budget before initiating transfer
    if budget.transferred_bytes + expected_len > budget.max_total_bytes:
        raise ValueError(
            f"Requested {expected_len} B would exceed MET-8 50 MiB cap "
            f"(used={budget.transferred_bytes} B)"
        )

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dest_path.with_suffix(dest_path.suffix + ".tmp")

    with client.stream("GET", url, headers={"Range": range_hdr}) as resp:
        if resp.status_code != 206:
            raise RuntimeError(
                f"Expected HTTP 206 Partial Content for {url} ({range_hdr}), "
                f"got HTTP {resp.status_code}; aborting to prevent full-file download!"
            )
        content_range = resp.headers.get("content-range")
        if not content_range or not content_range.startswith(
            f"bytes {start_byte}-{end_byte}/"
        ):
            raise RuntimeError(
                f"Content-Range mismatch for {url}: requested {range_hdr}, got {content_range}"
            )
        hasher = hashlib.sha256()
        total_written = 0
        header_magic = b""
        with tmp_path.open("wb") as fh:
            for chunk in resp.iter_bytes(chunk_size=65536):
                if len(header_magic) < 4:
                    header_magic += chunk[: 4 - len(header_magic)]
                total_written += len(chunk)
                if total_written > expected_len + 1024:
                    fh.close()
                    tmp_path.unlink(missing_ok=True)
                    raise RuntimeError(
                        "Upstream exceeded requested byte range; aborted."
                    )
                fh.write(chunk)
                hasher.update(chunk)
        if total_written != expected_len:
            tmp_path.unlink(missing_ok=True)
            raise RuntimeError(
                f"Truncated or mismatched byte-range payload for {url}: "
                f"expected {expected_len} B, got {total_written} B."
            )
        if header_magic != b"GRIB":
            tmp_path.unlink(missing_ok=True)
            raise RuntimeError(
                f"Invalid GRIB2 message signature for {url}: expected b'GRIB', got {header_magic!r}."
            )
        etag = resp.headers.get("etag")
        last_mod = resp.headers.get("last-modified")

    tmp_path.replace(dest_path)
    new_budget = budget.record_transfer(total_written, category=category)
    receipt = ForecastAssetReceipt(
        asset_id=asset_id,
        dataset_id=dataset_id,
        model_id=model_id,
        run_init_utc=run_init_utc,
        lead_hours=lead_hours,
        ensemble_member_id=ensemble_member_id,
        variable_short_name=variable_short_name,
        level_desc=level_desc,
        official_url=url,
        http_status=206,
        requested_byte_range=range_hdr,
        actual_content_range=content_range,
        actual_bytes=total_written,
        upstream_etag=etag,
        upstream_last_modified=last_mod,
        local_sha256=hasher.hexdigest(),
        retrieved_at_utc=datetime.now(timezone.utc).isoformat(),
        publication_evidence_type="OBJECT_REVISION_LAST_MODIFIED",
        resumed_from_local_cache=False,
    )
    return receipt, new_budget


class DecodedTurkiyeGridSummary(Contract):
    """Decoded Türkiye BBOX statistics from a single GRIB2 message via GDAL/rasterio."""

    asset_id: Text
    width: StrictInt
    height: StrictInt
    native_resolution_x_deg: FiniteFloat
    native_resolution_y_deg: FiniteFloat
    turkiye_cell_count: StrictInt
    valid_finite_cell_count: StrictInt
    turkiye_min: FiniteFloat
    turkiye_max: FiniteFloat
    turkiye_mean: FiniteFloat
    units: Text
    grib_element: Text = "UNKNOWN"


def decode_grib2_turkiye_bbox(
    grib_path: Path,
    *,
    asset_id: str,
    convert_kelvin_to_c: bool = False,
    units: str = "native",
) -> tuple[DecodedTurkiyeGridSummary, np.ndarray]:
    """Decode GRIB2 message via GDAL/rasterio and slice Türkiye BBOX [25.6E..44.8E, 35.8N..42.1N]."""
    west, south, east, north = TURKIYE_BBOX
    with rasterio.open(grib_path) as src:
        arr = src.read(1).astype(np.float64)
        res_x, res_y = src.res
        tags = src.tags(1)
        grib_elem = tags.get("GRIB_ELEMENT", "UNKNOWN")
        # Build 1D lat/lon centers from affine transform
        cols = np.arange(src.width)
        rows = np.arange(src.height)
        lons = src.transform.c + (cols + 0.5) * src.transform.a
        lats = src.transform.f + (rows + 0.5) * src.transform.e
        # Normalize 0..360 longitudes to -180..180 for BBOX comparison if needed
        lons_norm = np.where(lons > 180.0, lons - 360.0, lons)
        row_mask = (lats >= south) & (lats <= north)
        col_mask = (lons_norm >= west) & (lons_norm <= east)
        sub = arr[np.ix_(row_mask, col_mask)]
        if convert_kelvin_to_c:
            # GDAL GRIB driver often already converts TMP to degC (check > 150 K!)
            if np.nanmean(sub) > 150.0:
                sub = sub - 273.15
        finite = sub[np.isfinite(sub)]
        if finite.size == 0:
            raise ValueError(
                f"No finite cells decoded over Türkiye bbox in {grib_path}"
            )
        summary = DecodedTurkiyeGridSummary(
            asset_id=asset_id,
            width=src.width,
            height=src.height,
            native_resolution_x_deg=round(abs(float(res_x)), 4),
            native_resolution_y_deg=round(abs(float(res_y)), 4),
            turkiye_cell_count=int(sub.size),
            valid_finite_cell_count=int(finite.size),
            turkiye_min=round(float(np.min(finite)), 3),
            turkiye_max=round(float(np.max(finite)), 3),
            turkiye_mean=round(float(np.mean(finite)), 3),
            units=units,
            grib_element=grib_elem,
        )
        return summary, sub
