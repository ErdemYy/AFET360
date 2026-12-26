"""AVALANCHE-2: Controlled, TLS-Verified DOI/License Verification & Open-Access Source Acquisition.

Enforces:
- TLS verification strictly enabled (NEVER disabled).
- Smoke gate <= 10 MiB; total AV-2 external transfer <= 50 MiB (including retries/failures).
- Gentle single-threaded requests (no hammering).
- Explicit separation of bibliographic metadata vs acquired full-text event evidence.
- AFAD TABB and MGM remain BLOCKED_PERMISSION_REQUIRED (zero bulk scraping).
- Only sources with explicitly verified open CC-BY licenses are fetched in full text.
"""

from __future__ import annotations

from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import time
from typing import Any
import urllib.error
import urllib.request

REPO_ROOT = Path(__file__).resolve().parents[1]
AV2_DIR = REPO_ROOT / ".local" / "research" / "avalanche" / "av2"
RAW_DIR = AV2_DIR / "raw"

SMOKE_GATE_BUDGET_BYTES: int = 10 * 1024 * 1024
TOTAL_AV2_BUDGET_BYTES: int = 50 * 1024 * 1024
USER_AGENT: str = "AFET360-Avalanche-Research/AV2 (academic non-commercial; contact: research@afet360.local)"

CANDIDATE_DOIS: list[dict[str, str]] = [
    {
        "source_key": "aydin_2014_nhess",
        "doi": "10.5194/nhess-14-1145-2014",
        "expected_topic": "Avalanche situation in Turkey and back-calculation of selected events (Uzengili/Bayburt, Yaylaonu, national overview)",
        "direct_xml_url": "https://nhess.copernicus.org/articles/14/1145/2014/nhess-14-1145-2014.xml",
        "direct_pdf_url": "https://nhess.copernicus.org/articles/14/1145/2014/nhess-14-1145-2014.pdf",
    },
    {
        "source_key": "yildiz_selek_2025_tdfd",
        "doi": "10.46810/tdfd.1720942",
        "expected_topic": "Snow Avalanche Hazard and Risk Management in Bitlis, Van (Bahcesaray), and Antalya",
        "direct_xml_url": "",
    },
    {
        "source_key": "aydin_2023_bitlisfen",
        "doi": "10.17798/bitlisfen.1195607",
        "expected_topic": "Snow Avalanche Risk Assessment using GIS-Based AHP for Bitlis Province",
        "direct_xml_url": "",
    },
    {
        "source_key": "aydin_eker_2022_forestist",
        "doi": "10.5152/forestist.2021.20060",
        "expected_topic": "Avalanche Hazard Indication Map and Protection Forests in Caykara-Trabzon",
        "direct_xml_url": "",
    },
    {
        "source_key": "gurer_2022_hydrosphere",
        "doi": "10.34753/HS.2022.4.4.310",
        "expected_topic": "Review of Avalanche Disasters in Turkey (historical national review)",
        "direct_xml_url": "",
    },
    {
        "source_key": "ejm_2021_van_trauma",
        "doi": "10.5505/ejm.2021.86244",
        "expected_topic": "Van-Bahcesaray Feb 2020 avalanche trauma evaluation",
        "direct_xml_url": "",
    },
    {
        "source_key": "kurhan_van_ptsd",
        "doi": "10.5080/u27191",
        "expected_topic": "Van-Bahcesaray Feb 2020 avalanche survivors/rescuers follow-up",
        "direct_xml_url": "",
    },
]

BLOCKED_INSTITUTIONAL_SOURCES: list[dict[str, Any]] = [
    {
        "source_key": "afad_tabb_avalanche_inventory",
        "provider": "AFAD (Afet ve Acil Durum Yönetimi Başkanlığı) — TABB",
        "exact_source_url": "https://tabb.afad.gov.tr/",
        "doi": None,
        "publication_date": None,
        "retrieval_time_utc": None,
        "license": "Institutional public portal; bulk extraction & redistribution not openly licensed",
        "access_permission": "PORTAL_INSPECTION_ONLY",
        "extraction_permission": "BLOCKED_PERMISSION_REQUIRED",
        "redistribution_permission": "REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION",
        "acquisition_status": "BLOCKED_PERMISSION_REQUIRED",
        "source_sha256": None,
        "transfer_bytes": 0,
    },
    {
        "source_key": "mgm_avalanche_bulletins_and_stations",
        "provider": "Meteoroloji Genel Müdürlüğü (MGM)",
        "exact_source_url": "https://www.mgm.gov.tr/",
        "doi": None,
        "publication_date": None,
        "retrieval_time_utc": None,
        "license": "Institutional national meteorological archive; protocol/purchase required",
        "access_permission": "PUBLIC_BULLETIN_VIEW_ONLY",
        "extraction_permission": "BLOCKED_PERMISSION_REQUIRED",
        "redistribution_permission": "REDISTRIBUTION_PROHIBITED_WITHOUT_WRITTEN_PERMISSION",
        "acquisition_status": "BLOCKED_PERMISSION_REQUIRED",
        "source_sha256": None,
        "transfer_bytes": 0,
    },
]


def _https_get(url: str, timeout: int = 25) -> tuple[int, bytes, str]:
    """Perform a single TLS-verified HTTPS GET request."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = resp.read()
            return int(resp.status), data, str(resp.geturl())
    except urllib.error.HTTPError as exc:
        body = exc.read() if exc.fp else b""
        return int(exc.code), body, url
    except Exception as exc:
        return 0, str(exc).encode("utf-8"), url


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    retry_failed_bytes = 0
    smoke_bytes = 0
    records: list[dict[str, Any]] = []

    # 1. Verify all candidate DOIs via Crossref REST API (TLS-verified, lightweight JSON)
    for item in CANDIDATE_DOIS:
        doi = item["doi"]
        key = item["source_key"]
        cr_url = f"https://api.crossref.org/works/{doi}"
        time.sleep(0.5)
        status, data, final_url = _https_get(cr_url)
        now_utc = datetime.now(timezone.utc).isoformat()
        total_bytes += len(data)
        smoke_bytes += len(data)
        assert smoke_bytes <= SMOKE_GATE_BUDGET_BYTES, "Smoke gate budget exceeded!"
        assert total_bytes <= TOTAL_AV2_BUDGET_BYTES, "Total AV-2 budget exceeded!"

        if status != 200:
            retry_failed_bytes += len(data)
            records.append(
                {
                    "source_key": key,
                    "provider": "Crossref Metadata Probe",
                    "exact_source_url": cr_url,
                    "doi": doi,
                    "publication_date": None,
                    "retrieval_time_utc": now_utc,
                    "license": "UNVERIFIED_DOI_LOOKUP_FAILED",
                    "access_permission": "UNVERIFIED",
                    "extraction_permission": "BLOCKED_UNVERIFIED_LICENSE",
                    "redistribution_permission": "BLOCKED_UNVERIFIED_LICENSE",
                    "acquisition_status": f"METADATA_LOOKUP_FAILED_HTTP_{status}",
                    "source_sha256": None,
                    "transfer_bytes": len(data),
                }
            )
            continue

        meta_path = RAW_DIR / f"{key}_crossref.json"
        meta_path.write_bytes(data)
        meta_sha = sha256(data).hexdigest()
        payload = json.loads(data.decode("utf-8"))["message"]
        title = (payload.get("title") or [""])[0]
        container = (payload.get("container-title") or [""])[0]
        publisher = payload.get("publisher", "")
        authors = [
            f"{a.get('family', '')} {a.get('given', '')}".strip()
            for a in payload.get("author", [])
        ]
        issued = payload.get("issued", {}).get("date-parts", [[None]])[0]
        pub_date = "-".join(str(x).zfill(2) for x in issued if x is not None)
        licenses = [lic.get("URL", "") for lic in payload.get("license", [])]
        license_str = "; ".join(licenses) if licenses else "NOT_DECLARED_IN_CROSSREF"
        is_cc_by = any(
            "creativecommons.org/licenses/by/" in lic.lower() for lic in licenses
        )
        is_cc_by_nc = any(
            "creativecommons.org/licenses/by-nc" in lic.lower() for lic in licenses
        )

        rec: dict[str, Any] = {
            "source_key": key,
            "provider": f"{publisher} ({container})",
            "title": title,
            "authors": authors,
            "exact_source_url": payload.get("URL", f"https://doi.org/{doi}"),
            "doi": doi,
            "publication_date": pub_date,
            "retrieval_time_utc": now_utc,
            "license": license_str,
            "license_verified_cc_by": is_cc_by,
            "license_verified_cc_by_nc": is_cc_by_nc,
            "access_permission": "OPEN_ACCESS_VERIFIED" if (is_cc_by or is_cc_by_nc) else "METADATA_ONLY_LICENSE_UNVERIFIED",
            "extraction_permission": (
                "PERMITTED_WITH_ATTRIBUTION_CC_BY"
                if is_cc_by
                else (
                    "NON_COMMERCIAL_RESEARCH_ONLY_CHECK_TABLES"
                    if is_cc_by_nc
                    else "BLOCKED_LICENSE_UNVERIFIED"
                )
            ),
            "redistribution_permission": (
                "PERMITTED_WITH_ATTRIBUTION_CC_BY"
                if is_cc_by
                else "DERIVED_FACTUAL_SUMMARY_ONLY_NO_RAW_TABLE_REDISTRIBUTION"
            ),
            "acquisition_status": "BIBLIOGRAPHIC_METADATA_VERIFIED",
            "metadata_sha256": meta_sha,
            "source_sha256": meta_sha,
            "transfer_bytes": len(data),
            "full_text_acquired": False,
            "full_text_path": None,
        }

        # 2. Fetch full-text XML & PDF ONLY if explicitly verified CC-BY and direct URL available
        xml_url = item.get("direct_xml_url", "")
        pdf_url = item.get("direct_pdf_url", "")
        if is_cc_by and xml_url:
            time.sleep(0.5)
            x_status, x_data, x_final = _https_get(xml_url)
            total_bytes += len(x_data)
            assert total_bytes <= TOTAL_AV2_BUDGET_BYTES, "Total AV-2 budget exceeded!"
            if x_status == 200 and len(x_data) > 5000:
                xml_path = RAW_DIR / f"{key}_frontmatter.xml"
                xml_path.write_bytes(x_data)
                xml_sha = sha256(x_data).hexdigest()
                rec["xml_sha256"] = xml_sha
                rec["transfer_bytes"] += len(x_data)
            else:
                retry_failed_bytes += len(x_data)

        if is_cc_by and pdf_url:
            time.sleep(0.5)
            p_status, p_data, p_final = _https_get(pdf_url)
            total_bytes += len(p_data)
            assert total_bytes <= TOTAL_AV2_BUDGET_BYTES, "Total AV-2 budget exceeded!"
            if p_status == 200 and p_data.startswith(b"%PDF"):
                pdf_path = RAW_DIR / f"{key}_fulltext.pdf"
                pdf_path.write_bytes(p_data)
                pdf_sha = sha256(p_data).hexdigest()
                rec["exact_source_url"] = p_final
                rec["acquisition_status"] = "FULL_TEXT_PDF_ACQUIRED_VERIFIED_CC_BY"
                rec["source_sha256"] = pdf_sha
                rec["transfer_bytes"] += len(p_data)
                rec["full_text_acquired"] = True
                rec["full_text_path"] = str(pdf_path)
            else:
                retry_failed_bytes += len(p_data)
                rec["acquisition_status"] = f"FULL_TEXT_PDF_FETCH_FAILED_HTTP_{p_status}"

        records.append(rec)

    # 3. Also check ReliefWeb public API (OCHA open humanitarian disaster archive, CC-BY)
    # for verified 2020 Van-Bahcesaray avalanche reports (lightweight JSON)
    rw_url = "https://api.reliefweb.int/v1/reports?appname=afet360-research&query[value]=Bahcesaray+avalanche+Turkey&limit=5"
    time.sleep(0.5)
    rw_status, rw_data, rw_final = _https_get(rw_url)
    total_bytes += len(rw_data)
    now_utc = datetime.now(timezone.utc).isoformat()
    if rw_status == 200:
        rw_path = RAW_DIR / "reliefweb_bahcesaray_2020.json"
        rw_path.write_bytes(rw_data)
        records.append(
            {
                "source_key": "reliefweb_ocha_bahcesaray_2020",
                "provider": "UN OCHA ReliefWeb Public API",
                "title": "ReliefWeb Disaster Reports Query: Bahcesaray Avalanche Turkey",
                "exact_source_url": rw_final,
                "doi": None,
                "publication_date": "2020-02",
                "retrieval_time_utc": now_utc,
                "license": "ReliefWeb Terms of Use / Public Humanitarian Reports (attribution required)",
                "license_verified_cc_by": False,
                "access_permission": "OPEN_PUBLIC_API",
                "extraction_permission": "FACTUAL_INCIDENT_METADATA_WITH_ATTRIBUTION",
                "redistribution_permission": "DERIVED_FACTUAL_SUMMARY_WITH_ATTRIBUTION",
                "acquisition_status": "PUBLIC_API_SUMMARY_ACQUIRED",
                "source_sha256": sha256(rw_data).hexdigest(),
                "transfer_bytes": len(rw_data),
                "full_text_acquired": False,
            }
        )
    else:
        retry_failed_bytes += len(rw_data)
        records.append(
            {
                "source_key": "reliefweb_ocha_bahcesaray_2020",
                "provider": "UN OCHA ReliefWeb Public API",
                "exact_source_url": rw_url,
                "doi": None,
                "publication_date": None,
                "retrieval_time_utc": now_utc,
                "license": "ReliefWeb Public API",
                "access_permission": "UNAVAILABLE_OR_BLOCKED",
                "extraction_permission": "BLOCKED_HTTP_ERROR",
                "redistribution_permission": "NOT_APPLICABLE",
                "acquisition_status": f"ACCESS_BLOCKED_HTTP_{rw_status}",
                "source_sha256": None,
                "transfer_bytes": len(rw_data),
                "full_text_acquired": False,
            }
        )

    all_sources = records + BLOCKED_INSTITUTIONAL_SOURCES
    ledger = {
        "phase": "AVALANCHE-2",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "tls_verification_enabled": True,
        "smoke_gate": {
            "budget_bytes": SMOKE_GATE_BUDGET_BYTES,
            "used_bytes": smoke_bytes,
            "passed": smoke_bytes <= SMOKE_GATE_BUDGET_BYTES,
        },
        "totals": {
            "budget_bytes": TOTAL_AV2_BUDGET_BYTES,
            "total_new_transfer_bytes": total_bytes,
            "total_new_transfer_mib": round(total_bytes / (1024 * 1024), 4),
            "retry_and_failed_bytes": retry_failed_bytes,
            "within_all_budgets": (
                total_bytes <= TOTAL_AV2_BUDGET_BYTES
                and smoke_bytes <= SMOKE_GATE_BUDGET_BYTES
            ),
        },
        "sources": all_sources,
    }

    ledger_path = AV2_DIR / "av2_acquisition_ledger.json"
    ledger_path.write_text(
        json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "ledger_path": str(ledger_path),
                "totals": ledger["totals"],
                "sources_summary": [
                    {
                        "key": s["source_key"],
                        "status": s["acquisition_status"],
                        "license": s.get("license", "")[:80],
                        "title": s.get("title", "")[:70],
                        "bytes": s["transfer_bytes"],
                    }
                    for s in all_sources
                ],
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
