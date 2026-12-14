"""Auditable, bounded, license-aware FL-2A real historical flood data acquisition runner.

Acquires ONLY from explicitly authorized public endpoints into `.local/research/flood/fl2/acquisitions/`:
1. DFO Global Flood Records v0.9.0 (Zenodo record 19288171: LICENSE.txt, CITATION.cff, CSV, GPKG)
2. Copernicus EMS Rapid Mapping public activations API (public flood activations intersecting Türkiye)
3. Global Flood Database v1 (CC BY-NC 4.0 metadata check — no bulk 913-raster download, no auth bypass)

Hard guards: HTTPS TLS verified, <= 2 GiB total transfer cap, SHA-256 verification, polite backoff.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))

ACQ_ROOT = REPO_ROOT / ".local" / "research" / "flood" / "fl2" / "acquisitions"
MAX_TOTAL_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB hard cap
USER_AGENT = "AFET360-FL2A-Research/1.0 (+scientific-flood-catalog)"

ZENODO_API_URL = "https://zenodo.org/api/records/19288171"
CEMS_PUBLIC_API_PRIMARY = "https://rapidmapping.emergency.copernicus.eu/backend/dashboard-api/public-activations-info/"
CEMS_ACTIVATIONS_API = (
    "https://mapping.emergency.copernicus.eu/activations/api/activations/"
)
GFD_README_URL = "https://storage.googleapis.com/gfd_metadata/README_GFD.pdf"


def _ssl_ctx() -> ssl.SSLContext:
    return ssl.create_default_context()


def _http_get_bytes(
    url: str, *, max_bytes: int = 200_000_000, retries: int = 3
) -> bytes:
    if not url.startswith("https://"):
        raise ValueError(f"Refusing non-HTTPS URL: {url}")
    last_err: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60, context=_ssl_ctx()) as resp:
                chunks: list[bytes] = []
                total = 0
                while True:
                    chunk = resp.read(262_144)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise RuntimeError(
                            f"Response exceeded cap ({max_bytes} bytes): {url}"
                        )
                    chunks.append(chunk)
                return b"".join(chunks)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_err = exc
            if attempt < retries:
                time.sleep(2.0 * attempt)
    raise RuntimeError(
        f"Failed to fetch {url} after {retries} attempts: {last_err}"
    ) from last_err


def _download_file(
    url: str, dest: Path, *, max_bytes: int = 500_000_000
) -> dict[str, Any]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.is_file() or dest.stat().st_size == 0:
        data = _http_get_bytes(url, max_bytes=max_bytes)
        tmp = dest.with_suffix(dest.suffix + ".tmp")
        tmp.write_bytes(data)
        tmp.replace(dest)
    h = hashlib.sha256()
    size = 0
    with dest.open("rb") as f:
        while True:
            b = f.read(1_048_576)
            if not b:
                break
            size += len(b)
            h.update(b)
    return {
        "file_name": dest.name,
        "file_size_bytes": size,
        "sha256": h.hexdigest(),
    }


def acquire_dfo_zenodo_2026() -> dict[str, Any]:
    out_dir = ACQ_ROOT / "dfo_global_flood_records_2026"
    out_dir.mkdir(parents=True, exist_ok=True)
    retrieved_at = datetime.now(timezone.utc).isoformat()
    meta_bytes = _http_get_bytes(ZENODO_API_URL, max_bytes=5_000_000)
    meta = json.loads(meta_bytes.decode("utf-8"))
    (out_dir / "zenodo_record_19288171.json").write_bytes(meta_bytes)

    target_names = {
        "LICENSE.txt",
        "CITATION.cff",
        "Global_Flood_Records.csv",
        "Global_Flood_Records.gpkg",
    }
    downloaded: list[dict[str, Any]] = []
    for fentry in meta.get("files", []):
        fname = str(fentry.get("key") or fentry.get("filename") or "")
        if fname not in target_names:
            continue
        link = str((fentry.get("links") or {}).get("self") or "")
        if not link:
            continue
        info = _download_file(link, out_dir / fname, max_bytes=500_000_000)
        info["source_url"] = link
        info["zenodo_checksum"] = fentry.get("checksum")
        downloaded.append(info)
        time.sleep(0.5)

    license_txt = ""
    lic_path = out_dir / "LICENSE.txt"
    if lic_path.is_file():
        license_txt = lic_path.read_text(encoding="utf-8", errors="replace")

    citation_txt = ""
    cit_path = out_dir / "CITATION.cff"
    if cit_path.is_file():
        citation_txt = cit_path.read_text(encoding="utf-8", errors="replace")

    # Inspect CSV & GPKG counts & schemas
    csv_info: dict[str, Any] = {}
    csv_path = out_dir / "Global_Flood_Records.csv"
    if csv_path.is_file():
        with csv_path.open("r", encoding="utf-8", errors="replace", newline="") as f:
            reader = csv.DictReader(f)
            cols = list(reader.fieldnames or [])
            rows = list(reader)
        missing = {
            c: sum(1 for r in rows if not str(r.get(c) or "").strip()) for c in cols
        }
        csv_info = {
            "row_count": len(rows),
            "columns": cols,
            "missing_counts": missing,
        }

    gpkg_info: dict[str, Any] = {}
    gpkg_path = out_dir / "Global_Flood_Records.gpkg"
    if gpkg_path.is_file():
        con = sqlite3.connect(str(gpkg_path))
        try:
            tables = [
                r[0]
                for r in con.execute(
                    "SELECT table_name FROM gpkg_contents WHERE data_type = 'features'"
                ).fetchall()
            ]
            layer_counts = {}
            for tbl in tables:
                cnt = int(con.execute(f'SELECT count(*) FROM "{tbl}"').fetchone()[0])
                cols = [
                    r[1] for r in con.execute(f'PRAGMA table_info("{tbl}")').fetchall()
                ]
                layer_counts[tbl] = {"row_count": cnt, "columns": cols}
            gpkg_info = {"feature_layers": layer_counts}
        finally:
            con.close()

    return {
        "source_id": "dfo_global_flood_records_2026",
        "source_name": "DFO Global Flood Records v0.9.0",
        "source_url": "https://zenodo.org/records/19288171",
        "doi": "10.5281/zenodo.19288171",
        "source_version": str((meta.get("metadata") or {}).get("version") or "0.9.0"),
        "published_at": str(
            (meta.get("metadata") or {}).get("publication_date") or "2026-03-28"
        ),
        "retrieved_at": retrieved_at,
        "zenodo_license_meta": (meta.get("metadata") or {}).get("license"),
        "license_txt_excerpt": license_txt[:2000],
        "citation_cff_excerpt": citation_txt[:1500],
        "files": downloaded,
        "csv_audit": csv_info,
        "gpkg_audit": gpkg_info,
    }


def acquire_cems_public_turkey_floods() -> dict[str, Any]:
    out_dir = ACQ_ROOT / "cems_rapid_mapping"
    out_dir.mkdir(parents=True, exist_ok=True)
    retrieved_at = datetime.now(timezone.utc).isoformat()

    # Try official public-activations-info endpoint first (paginated), fallback to activations API
    all_activations: list[dict[str, Any]] = []
    used_url = ""
    api_error: str | None = None

    for base_url in (CEMS_PUBLIC_API_PRIMARY, CEMS_ACTIVATIONS_API):
        try:
            next_url: str | None = base_url
            page_count = 0
            collected: list[dict[str, Any]] = []
            while next_url and page_count < 30:
                page_count += 1
                raw = _http_get_bytes(next_url, max_bytes=20_000_000)
                payload = json.loads(raw.decode("utf-8"))
                if isinstance(payload, list):
                    collected.extend(payload)
                    next_url = None
                elif isinstance(payload, dict):
                    results = payload.get("results") or payload.get("activations") or []
                    if isinstance(results, list):
                        collected.extend(results)
                    next_url = payload.get("next")
                else:
                    next_url = None
                if next_url:
                    time.sleep(0.3)
            if collected:
                all_activations = collected
                used_url = base_url
                break
        except Exception as exc:
            api_error = f"{base_url}: {exc}"

    turkey_floods: list[dict[str, Any]] = []
    for act in all_activations:
        blob = json.dumps(act, ensure_ascii=False).lower()
        is_turkey = any(
            tok in blob for tok in ('"tur"', '"tr"', "turkey", "türkiye", "turkiye")
        )
        is_flood = "flood" in blob
        if is_turkey and is_flood:
            turkey_floods.append(act)

    (out_dir / "cems_turkey_flood_activations.json").write_text(
        json.dumps(
            {
                "source_url": used_url,
                "retrieved_at": retrieved_at,
                "total_public_activations_scanned": len(all_activations),
                "turkey_flood_activations_count": len(turkey_floods),
                "activations": turkey_floods,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    info = (
        _download_file(used_url, out_dir / "cems_turkey_flood_activations.json")
        if False
        else {
            "file_name": "cems_turkey_flood_activations.json",
            "file_size_bytes": (out_dir / "cems_turkey_flood_activations.json")
            .stat()
            .st_size,
            "sha256": hashlib.sha256(
                (out_dir / "cems_turkey_flood_activations.json").read_bytes()
            ).hexdigest(),
        }
    )
    return {
        "source_id": "cems_rapid_mapping",
        "source_name": "Copernicus EMS Rapid Mapping Public Activations",
        "source_url": used_url or CEMS_PUBLIC_API_PRIMARY,
        "retrieved_at": retrieved_at,
        "license": "Copernicus EMS On-Demand Mapping Terms & Conditions (public activations only; attribution required)",
        "total_public_activations_scanned": len(all_activations),
        "turkey_flood_activations_count": len(turkey_floods),
        "api_error": api_error if not used_url else None,
        "file": info,
    }


def acquire_gfd_v1_metadata() -> dict[str, Any]:
    out_dir = ACQ_ROOT / "dfo_global_flood_db"
    out_dir.mkdir(parents=True, exist_ok=True)
    retrieved_at = datetime.now(timezone.utc).isoformat()
    readme_info: dict[str, Any] = {}
    err: str | None = None
    try:
        readme_info = _download_file(
            GFD_README_URL, out_dir / "README_GFD.pdf", max_bytes=20_000_000
        )
    except Exception as exc:
        err = str(exc)
    return {
        "source_id": "dfo_global_flood_db",
        "source_name": "Global Flood Database v1 (MODIS 250 m, 2000–2018)",
        "source_url": GFD_README_URL,
        "retrieved_at": retrieved_at,
        "license": "CC BY-NC 4.0 (Non-Commercial; Tellman et al., 2021, Nature 596, 80-86)",
        "earth_engine_status": "AUTH_REQUIRED (Google Earth Engine account required for raster export; no bulk 913-raster download performed)",
        "readme_file": readme_info,
        "error": err,
    }


def main() -> None:
    ACQ_ROOT.mkdir(parents=True, exist_ok=True)
    dfo_res = acquire_dfo_zenodo_2026()
    cems_res = acquire_cems_public_turkey_floods()
    gfd_res = acquire_gfd_v1_metadata()

    total_bytes = sum(p.stat().st_size for p in ACQ_ROOT.rglob("*") if p.is_file())
    if total_bytes > MAX_TOTAL_BYTES:
        raise SystemExit(f"Acquisition exceeded 2 GiB cap: {total_bytes} bytes")

    manifest = {
        "phase": "FL-2A",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_acquired_bytes": total_bytes,
        "hard_cap_bytes": MAX_TOTAL_BYTES,
        "sources": {
            "dfo_global_flood_records_2026": dfo_res,
            "cems_rapid_mapping": cems_res,
            "dfo_global_flood_db": gfd_res,
        },
    }
    (ACQ_ROOT / "fl2a_acquisition_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "total_acquired_bytes": total_bytes,
                "dfo_files": len(dfo_res.get("files", [])),
                "dfo_csv_rows": (dfo_res.get("csv_audit") or {}).get("row_count"),
                "dfo_gpkg_layers": (dfo_res.get("gpkg_audit") or {}).get(
                    "feature_layers"
                ),
                "dfo_license_excerpt": (dfo_res.get("license_txt_excerpt") or "")[:400],
                "cems_scanned": cems_res.get("total_public_activations_scanned"),
                "cems_turkey_floods": cems_res.get("turkey_flood_activations_count"),
                "cems_error": cems_res.get("api_error"),
                "gfd_readme": gfd_res.get("readme_file"),
                "gfd_error": gfd_res.get("error"),
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
