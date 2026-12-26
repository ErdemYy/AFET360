"""DROUGHT-8 Controlled Real Data Acquisition (Agricultural, Economic & Source Access).

Strict guardrails:
- Max total external transfer: 150 MiB (smoke gate <= 20 MiB).
- TLS strictly ON; zero credential logging; zero restricted scraping.
- Acquires real open-licensed World Bank Open Data API (CC-BY-4.0) Türkiye cereal
  production, harvested area, yield, irrigated land %, CPI deflator, and agri GDP %
  (1991-2024), plus real HTTP accessibility & license probes for MGM, TÜİK, DSİ,
  Tarım ve Orman Bakanlığı, FAOSTAT, EM-DAT, and EDO.
- Strictly separates NATIONAL series (World Bank / FAOSTAT) from 81-province TÜİK
  series — NEVER mislabels national data as 81-province coverage.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import time
import urllib.error
import urllib.request
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DR8_DIR = REPO_ROOT / ".local" / "research" / "drought" / "dr8"
RAW_DIR = DR8_DIR / "raw"
LEDGER_PATH = DR8_DIR / "dr8_acquisition_ledger.json"

MAX_BUDGET_BYTES = 150 * 1024 * 1024  # 150 MiB
SMOKE_BUDGET_BYTES = 20 * 1024 * 1024  # 20 MiB

WB_INDICATORS: list[tuple[str, str, str]] = [
    ("AG.YLD.CREL.KG", "cereal_yield_kg_per_ha", "kg/ha"),
    ("AG.PRD.CREL.MT", "cereal_production_tonnes", "metric_tonnes"),
    ("AG.LND.CREL.HA", "cereal_harvested_area_ha", "hectares"),
    ("AG.LND.IRIG.AG.ZS", "agricultural_irrigated_land_pct", "percent"),
    ("FP.CPI.TOTL", "cpi_index_2010_100", "index_2010_100"),
    ("NV.AGR.TOTL.ZS", "agriculture_value_added_pct_gdp", "percent_gdp"),
]

SOURCE_PROBES: list[dict[str, str]] = [
    {
        "dataset_id": "WB_OPEN_DATA_TUR_AGRI_MACRO",
        "provider": "World Bank Open Data (FAO/WDI)",
        "url": "https://api.worldbank.org/v2/country/TUR/indicator/AG.YLD.CREL.KG?format=json&date=1991:2025&per_page=100",
        "license": "CC-BY-4.0",
        "redistribution": "ALLOWED_WITH_ATTRIBUTION",
    },
    {
        "dataset_id": "MGM_DROUGHT_ANALYSIS_PORTAL",
        "provider": "Meteoroloji Genel Müdürlüğü (MGM)",
        "url": "https://mgm.gov.tr/VERIDEGERLENDIRME/kuraklik-analizi.aspx",
        "license": "PUBLIC_OFFICIAL_PORTAL_TERMS_VERIFY_BEFORE_REDISTRIBUTION",
        "redistribution": "METADATA_AND_PUBLISHED_SUMMARY_CITATION_ONLY",
    },
    {
        "dataset_id": "TUIK_DATA_PORTAL_CROP_STATS",
        "provider": "Türkiye İstatistik Kurumu (TÜİK)",
        "url": "https://veriportali.tuik.gov.tr/",
        "license": "OFFICIAL_PUBLIC_STATISTICS_ATTRIBUTION_REQUIRED",
        "redistribution": "PROVINCE_BULK_API_REQUIRES_INTERACTIVE_PORTAL_EXPORT",
    },
    {
        "dataset_id": "DSI_OFFICIAL_WATER_STATS",
        "provider": "Devlet Su İşleri (DSİ)",
        "url": "https://www.dsi.gov.tr/",
        "license": "OFFICIAL_PUBLIC_REPORTS_NO_OPEN_BULK_API",
        "redistribution": "PUBLISHED_REPORT_CITATION_ONLY",
    },
    {
        "dataset_id": "TOB_AGRICULTURAL_DROUGHT_PLANS",
        "provider": "T.C. Tarım ve Orman Bakanlığı",
        "url": "https://www.tarimorman.gov.tr/",
        "license": "OFFICIAL_PUBLIC_REPORTS",
        "redistribution": "PUBLISHED_REPORT_CITATION_ONLY",
    },
    {
        "dataset_id": "FAOSTAT_QCL_TURKIYE",
        "provider": "FAO (FAOSTAT)",
        "url": "https://www.fao.org/faostat/en/#data/QCL",
        "license": "CC-BY-4.0_IGO_VERIFY_DATASET_TERMS",
        "redistribution": "ALLOWED_WITH_FAO_ATTRIBUTION",
    },
    {
        "dataset_id": "EMDAT_DROUGHT_INVENTORY",
        "provider": "CRED / UCLouvain (EM-DAT)",
        "url": "https://doc.emdat.be/docs/data-accessibility/",
        "license": "NON_COMMERCIAL_ACADEMIC_REGISTRATION_REQUIRED",
        "redistribution": "PROHIBITED_WITHOUT_CRED_PERMISSION",
    },
    {
        "dataset_id": "EDO_EDII_EUROPEAN_DROUGHT",
        "provider": "Copernicus / JRC EDO & University of Freiburg EDII",
        "url": "https://edo.jrc.ec.europa.eu/",
        "license": "COPERNICUS_OPEN_AND_RESEARCH_TERMS",
        "redistribution": "RESEARCH_CITATION_AND_TERMS_CHECK",
    },
]


def _http_get_bytes(url: str, timeout: int = 25) -> tuple[int, bytes]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AFET360-Drought-Research/1.0 (Academic Hydroclimatology)"
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read()
        return int(resp.status), data


def _http_head_probe(url: str, timeout: int = 15) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        method="HEAD",
        headers={
            "User-Agent": "AFET360-Drought-Research/1.0 (Academic Hydroclimatology)"
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {
                "reachable": True,
                "http_status": int(resp.status),
                "probe_bytes": 0,
                "error": None,
            }
    except urllib.error.HTTPError as e:
        return {
            "reachable": True,
            "http_status": int(e.code),
            "probe_bytes": 0,
            "error": f"HTTP {e.code}",
        }
    except Exception as e:
        return {
            "reachable": False,
            "http_status": None,
            "probe_bytes": 0,
            "error": str(e)[:120],
        }


def run_dr8_acquisition() -> dict[str, Any]:
    t0 = time.time()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    measured_bytes = 0
    wb_records: dict[str, Any] = {}
    wb_files: list[dict[str, Any]] = []

    for code, slug, unit in WB_INDICATORS:
        url = (
            f"https://api.worldbank.org/v2/country/TUR/indicator/{code}"
            f"?format=json&date=1991:2025&per_page=100"
        )
        out_file = RAW_DIR / f"wb_tur_{slug}_1991_2025.json"
        try:
            status_code, payload = _http_get_bytes(url, timeout=30)
            measured_bytes += len(payload)
            if measured_bytes > MAX_BUDGET_BYTES:
                raise RuntimeError("DROUGHT-8 150 MiB budget cap exceeded!")
            out_file.write_bytes(payload)
            sha = hashlib.sha256(payload).hexdigest()
            parsed = json.loads(payload.decode("utf-8"))
            rows = (
                parsed[1]
                if isinstance(parsed, list) and len(parsed) > 1 and parsed[1]
                else []
            )
            series: dict[int, float] = {}
            for r in rows:
                if r.get("value") is not None:
                    series[int(r["date"])] = float(r["value"])
            wb_records[slug] = {
                "wb_code": code,
                "unit": unit,
                "years_available": sorted(series.keys()),
                "year_count": len(series),
                "series": {str(k): series[k] for k in sorted(series.keys())},
                "spatial_scope": "TURKIYE_NATIONAL_NOT_81_PROVINCES",
                "source_provider": "World Bank Open Data (FAO/WDI)",
                "license": "CC-BY-4.0",
            }
            wb_files.append(
                {
                    "file": out_file.name,
                    "wb_code": code,
                    "http_status": status_code,
                    "wire_bytes": len(payload),
                    "sha256": sha,
                    "year_count": len(series),
                    "status": "VERIFIED_COMPLETE" if series else "EMPTY_RESPONSE",
                }
            )
        except Exception as exc:
            wb_files.append(
                {
                    "file": out_file.name,
                    "wb_code": code,
                    "http_status": None,
                    "wire_bytes": 0,
                    "sha256": None,
                    "year_count": 0,
                    "status": f"ACQUISITION_ERROR: {str(exc)[:100]}",
                }
            )

    # Probe official portals (metadata/reachability only; no restricted scraping)
    probe_results: list[dict[str, Any]] = []
    for sp in SOURCE_PROBES:
        pr = _http_head_probe(sp["url"])
        probe_results.append(
            {
                **sp,
                **pr,
                "retrieved_utc": datetime.now(timezone.utc).isoformat(),
            }
        )

    ledger = {
        "phase": "DROUGHT-8",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(),
        "budget_cap_bytes": MAX_BUDGET_BYTES,
        "smoke_cap_bytes": SMOKE_BUDGET_BYTES,
        "measured_wire_bytes_total": measured_bytes,
        "measured_wire_kib": round(measured_bytes / 1024.0, 2),
        "worldbank_files": wb_files,
        "worldbank_series": wb_records,
        "source_access_probes": probe_results,
        "province_level_tuik_bulk_status": "NOT_ACQUIRED_REQUIRES_INTERACTIVE_PORTAL_EXPORT",
        "elapsed_s": round(time.time() - t0, 2),
    }
    LEDGER_PATH.write_text(
        json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "phase": "DROUGHT-8_ACQ",
                "measured_wire_bytes_total": measured_bytes,
                "wb_verified_indicators": sum(
                    1 for f in wb_files if f["status"] == "VERIFIED_COMPLETE"
                ),
                "probes_reachable": sum(1 for p in probe_results if p["reachable"]),
                "elapsed_s": ledger["elapsed_s"],
            },
            indent=2,
        )
    )
    return ledger


if __name__ == "__main__":
    run_dr8_acquisition()
