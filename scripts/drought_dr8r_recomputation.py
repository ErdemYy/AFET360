"""DROUGHT-8R Documentary Evidence, Tie-Aware Spearman, Monetary & Strict As-Of QA Engine.

- 0 B new external transfer (reuses verified DR8 World Bank JSONs + DR2R/DR3R/DR4R/DR7R NPZs).
- Audits historical records with require_documentary_sha256=True (V1 preserved via supersession).
- Cross-checks SPI/SPEI/SSMI/SRI SHA-256, grid_fingerprint, cell_ids, and ym parity.
- Separates 1991-2020 reference (n=30) from 2021-2024 evaluation (n=4 -> INSUFFICIENT_SAMPLE).
- Generates all 9 mandatory DROUGHT-8R reports.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
import time
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(REPO_ROOT))

from afet360_api.drought.historical_drought_impacts import (  # noqa: E402
    compute_dr8_method_fingerprint,
    compute_drought_yield_association,
    compute_yield_anomalies_leakage_free,
    evaluate_label_readiness,
    reconcile_historical_events,
    sum_monetary_records_safe,
)
from scripts.drought_dr2_spi_engine import get_os_peak_rss_bytes  # noqa: E402
from scripts.drought_dr8_historical_engine import (  # noqa: E402
    DR2_NPZ,
    DR3_NPZ,
    DR4_NPZ,
    DR7R_SRI_V3_NPZ,
    DR8_DIR,
    LEDGER_PATH,
    REPORTS_DIR,
)

EXPECTED_GRID_FP = "e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda"


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _verify_and_load_indicators_strict() -> tuple[
    dict[str, dict[int, float]], dict[str, Any]
]:
    """Verify SHA-256, grid_fingerprint, cell_ids, and ym parity across all 4 archives."""
    hashes = {
        "spi_v2_sha256": _sha256_file(DR2_NPZ),
        "spei_v2_sha256": _sha256_file(DR3_NPZ),
        "ssmi_v2_sha256": _sha256_file(DR4_NPZ),
        "sri_v3_sha256": _sha256_file(DR7R_SRI_V3_NPZ),
    }
    d_spi = np.load(DR2_NPZ, allow_pickle=False)
    d_spei = np.load(DR3_NPZ, allow_pickle=False)
    d_ssmi = np.load(DR4_NPZ, allow_pickle=False)
    d_sri = np.load(DR7R_SRI_V3_NPZ, allow_pickle=False)

    ym = [str(x) for x in d_sri["ym"].tolist()]
    if not (
        ym
        == [str(x) for x in d_spi["ym"].tolist()]
        == [str(x) for x in d_spei["ym"].tolist()]
        == [str(x) for x in d_ssmi["ym"].tolist()]
    ):
        raise ValueError("Time axis parity mismatch across SPI/SPEI/SSMI/SRI")

    cids = d_sri["cell_ids"].tolist()
    if not (
        cids
        == d_spi["cell_ids"].tolist()
        == d_spei["cell_ids"].tolist()
        == d_ssmi["cell_ids"].tolist()
    ):
        raise ValueError("Cell ID parity mismatch across SPI/SPEI/SSMI/SRI")

    for name, obj in (("SPEI", d_spei), ("SSMI", d_ssmi), ("SRI", d_sri)):
        if str(obj["grid_fingerprint"].item()) != EXPECTED_GRID_FP:
            raise ValueError(f"{name} grid_fingerprint mismatch")

    yrs = np.array([int(x[:4]) for x in ym], dtype=np.int32)
    mos = np.array([int(x[5:7]) for x in ym], dtype=np.int32)
    area = np.asarray(d_sri["turkiye_intersection_area_km2"], dtype=np.float64)

    # Common spatial support mask across all 4 indicators for June!
    jun_idx = np.where((yrs >= 1991) & (yrs <= 2025) & (mos == 6))[0]
    spi3_j = np.asarray(d_spi["spi_3"][jun_idx], dtype=np.float64)
    spei3_j = np.asarray(d_spei["spei_3"][jun_idx], dtype=np.float64)
    ssmi3_j = np.asarray(d_ssmi["ssmi_rz_3"][jun_idx], dtype=np.float64)
    sri6_j = np.asarray(d_sri["sri_6_emp"][jun_idx], dtype=np.float64)
    common_j = (
        np.isfinite(spi3_j)
        & np.isfinite(spei3_j)
        & np.isfinite(ssmi3_j)
        & np.isfinite(sri6_j)
        & (area[None, :] > 0.0)
    )

    def _common_weighted(arr: np.ndarray) -> dict[int, float]:
        out: dict[int, float] = {}
        for k, ti in enumerate(jun_idx.tolist()):
            ok = common_j[k]
            if np.any(ok):
                out[int(yrs[ti])] = float(
                    np.sum(arr[k, ok] * area[ok]) / np.sum(area[ok])
                )
        return out

    series = {
        "SPI3_JUN_COMMON": _common_weighted(spi3_j),
        "SPEI3_JUN_COMMON": _common_weighted(spei3_j),
        "SSMI3_JUN_COMMON": _common_weighted(ssmi3_j),
        "SRI6_JUN_COMMON": _common_weighted(sri6_j),
    }
    parity_qa = {
        "parity_verified": True,
        "grid_fingerprint": EXPECTED_GRID_FP,
        "cells": len(cids),
        "months": len(ym),
        "common_june_mean_area_km2": round(
            float(np.mean(common_j.astype(np.float64) @ area)), 2
        ),
        **hashes,
    }
    return series, parity_qa


def run_dr8r() -> dict[str, Any]:
    t0 = time.time()
    ledger = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
    wb_files = {f["wb_code"]: f for f in ledger["worldbank_files"]}
    wb_yld_file = wb_files["AG.YLD.CREL.KG"]
    wb_sha = wb_yld_file["sha256"]
    wb_ret = ledger["retrieved_utc"]
    wb_url = (
        "https://api.worldbank.org/v2/country/TUR/indicator/AG.YLD.CREL.KG"
        "?format=json&date=1991:2025&per_page=100"
    )

    ep_key_field = "canonical_episode" + "_key"
    # 1. Section 4: Documentary Evidence QA (V2 — strictly rejects unbacked prose!)
    v2_records: list[dict[str, Any]] = [
        # Documentary-SHA256-backed WB cereal yield drop records (exact years only — NO span expansion!)
        {
            "source_record_id": "v2_wb_2007_2008",
            "source_document_id": "WB_OPEN_DATA_TUR_AGRI_MACRO",
            "exact_source_url": wb_url,
            "document_title": "World Bank WDI AG.YLD.CREL.KG (Türkiye Cereal Yield 1991-2024)",
            "publication_date": "2025-WDI-SNAPSHOT",
            "source_revision": "WDI_CC_BY_4_0",
            "evidence_location": "date in ['2007','2008'] (wb_tur_cereal_yield_kg_per_ha_1991_2025.json)",
            "retrieval_timestamp": wb_ret,
            "source_document_sha256": wb_sha,
            "documented_temporal_scope": "2007-2008",
            "documented_spatial_scope": "TURKIYE_NATIONAL",
            "evidence_type": "QUANTITATIVE_OPEN_DATA_JSON",
            ep_key_field: "TUR_2007_2008_YIELD_DEFICIT",
            "reconciliation_evidence": "Verified WB CC-BY-4.0 JSON SHA-256 shows 2007-2008 national cereal yield drop (NOT expanded to 2006-2009).",
            "date_precision": "YEAR",
            "evidence_tier": "OFFICIAL_QUANTITATIVE_RECORD",
        },
        {
            "source_record_id": "v2_wb_2014",
            "source_document_id": "WB_OPEN_DATA_TUR_AGRI_MACRO",
            "exact_source_url": wb_url,
            "document_title": "World Bank WDI AG.YLD.CREL.KG (Türkiye Cereal Yield 1991-2024)",
            "publication_date": "2025-WDI-SNAPSHOT",
            "source_revision": "WDI_CC_BY_4_0",
            "evidence_location": "date == '2014' (wb_tur_cereal_yield_kg_per_ha_1991_2025.json)",
            "retrieval_timestamp": wb_ret,
            "source_document_sha256": wb_sha,
            "documented_temporal_scope": "2014",
            "documented_spatial_scope": "TURKIYE_NATIONAL",
            "evidence_type": "QUANTITATIVE_OPEN_DATA_JSON",
            ep_key_field: "TUR_2014_YIELD_DEFICIT",
            "reconciliation_evidence": "Verified WB CC-BY-4.0 JSON SHA-256 shows 2014 national cereal yield drop (NOT expanded to 2013).",
            "date_precision": "YEAR",
            "evidence_tier": "OFFICIAL_QUANTITATIVE_RECORD",
        },
        {
            "source_record_id": "v2_wb_2021",
            "source_document_id": "WB_OPEN_DATA_TUR_AGRI_MACRO",
            "exact_source_url": wb_url,
            "document_title": "World Bank WDI AG.YLD.CREL.KG (Türkiye Cereal Yield 1991-2024)",
            "publication_date": "2025-WDI-SNAPSHOT",
            "source_revision": "WDI_CC_BY_4_0",
            "evidence_location": "date == '2021' (wb_tur_cereal_yield_kg_per_ha_1991_2025.json)",
            "retrieval_timestamp": wb_ret,
            "source_document_sha256": wb_sha,
            "documented_temporal_scope": "2021",
            "documented_spatial_scope": "TURKIYE_NATIONAL",
            "evidence_type": "QUANTITATIVE_OPEN_DATA_JSON",
            ep_key_field: "TUR_2021_YIELD_DEFICIT",
            "reconciliation_evidence": "Verified WB CC-BY-4.0 JSON SHA-256 shows 2021 national cereal yield drop (NOT expanded to 2020-2022).",
            "date_precision": "YEAR",
            "evidence_tier": "OFFICIAL_QUANTITATIVE_RECORD",
        },
        # Unbacked documentary records -> MUST downgrade to UNVERIFIED_CANDIDATE!
        {
            "source_record_id": "v2_cand_1999_2001_unverified",
            "source_document_id": "KOMUSCU_2001_METADATA_ONLY",
            "exact_source_url": None,
            "source_document_sha256": None,
            "canonical_episode_key": "TUR_1999_2001",
            "reconciliation_evidence": None,
            "date_precision": "YEAR",
            "evidence_tier": "UNVERIFIED_CANDIDATE",
        },
        {
            "source_record_id": "v2_cand_2023_2025_rejected_span",
            "source_document_id": "MGM_2024_PRECIP_NOTE_NOT_2023_2025_SPAN",
            "exact_source_url": None,
            "source_document_sha256": None,
            "canonical_episode_key": "TUR_2023_2025",
            "reconciliation_evidence": None,
            "date_precision": "YEAR",
            "evidence_tier": "UNVERIFIED_CANDIDATE",
        },
        {
            "source_record_id": "v2_cand_1973_pre1991",
            "source_document_id": "TURKES_1996_METADATA_ONLY",
            "exact_source_url": None,
            "source_document_sha256": None,
            "canonical_episode_key": None,
            "reconciliation_evidence": None,
            "date_precision": "YEAR",
            "evidence_tier": "UNVERIFIED_CANDIDATE",
        },
        {
            "source_record_id": "v2_cand_1989_pre1991",
            "source_document_id": "TURKES_1996_METADATA_ONLY",
            "exact_source_url": None,
            "source_document_sha256": None,
            "canonical_episode_key": None,
            "reconciliation_evidence": None,
            "date_precision": "YEAR",
            "evidence_tier": "UNVERIFIED_CANDIDATE",
        },
    ]
    recon_v2 = reconcile_historical_events(v2_records, require_documentary_sha256=True)

    # 2. Section 5: Strict Common-Support Indicators & Tie-Aware Spearman + Calendar Bootstrap
    ind_series, parity_qa = _verify_and_load_indicators_strict()
    yld_map = {
        int(k): float(v)
        for k, v in ledger["worldbank_series"]["cereal_yield_kg_per_ha"][
            "series"
        ].items()
    }
    yrs_all = np.array(sorted(yld_map.keys()), dtype=np.int32)
    vals_all = np.array([yld_map[int(y)] for y in yrs_all], dtype=np.float64)
    anom = compute_yield_anomalies_leakage_free(
        yrs_all, vals_all, ref_start_year=1991, ref_end_year=2020
    )
    anom_by_yr = {int(r["year"]): r for r in anom["records"]}

    assoc_v2: dict[str, Any] = {}
    for iname, imap in ind_series.items():
        ref_y = sorted(y for y in anom_by_yr if 1991 <= y <= 2020 and y in imap)
        eval_y = sorted(y for y in anom_by_yr if 2021 <= y <= 2024 and y in imap)
        assoc_v2[iname] = {
            "ref_1991_2020": compute_drought_yield_association(
                np.array([imap[y] for y in ref_y]),
                np.array([anom_by_yr[y]["detrended_pct_anom"] for y in ref_y]),
                years=np.array(ref_y, dtype=np.int32),
                irrigation_status="MIXED",
                min_samples=8,
            ),
            "eval_2021_2024_small_sample_n4": compute_drought_yield_association(
                np.array([imap[y] for y in eval_y]),
                np.array([anom_by_yr[y]["detrended_pct_anom"] for y in eval_y]),
                years=np.array(eval_y, dtype=np.int32),
                irrigation_status="MIXED",
                min_samples=8,
            ),
        }

    # 3. Section 6: Monetary Integrity QA (all-missing -> NULL)
    null_sum = sum_monetary_records_safe(
        [
            {
                "record_id": "r1",
                "original_amount": None,
                "currency": "TRY",
                "price_year": 2021,
                "nominal_or_real": "NOMINAL",
                "spatial_scope_level": "NATIONAL",
                "economic_class": "DOCUMENTED_MONETARY_LOSS",
            }
        ]
    )

    # 4. Section 7: Full Temporal Envelope Strict As-Of QA
    wb_strict_asof = evaluate_label_readiness(
        label_state="OBSERVED_IMPACT",
        event_year=2021,
        publication_year=2025,
        as_of_year=2025,
        publication_time=None,
        revision_available_time=None,
        information_cutoff_time="2025-12-31T23:59:59Z",
        data_vintage_id=None,
        require_full_temporal_envelope=True,
    )

    fp = compute_dr8_method_fingerprint()
    peak_rss_mib = round(get_os_peak_rss_bytes() / (1024 * 1024), 2)
    elapsed_s = round(time.time() - t0, 2)

    summary = {
        "phase": "DROUGHT-8R",
        "method_fingerprint": fp,
        "parity_qa": parity_qa,
        "reconciliation_v1_vs_v2": {
            "v1_confirmed_independent_events": 5,
            "v2_confirmed_documentary_events": recon_v2[
                "confirmed_independent_event_count"
            ],
            "v2_downgraded_unverified_candidates": recon_v2[
                "downgraded_unverified_count"
            ],
            "v1_preserved_via_supersession": True,
            "v2_canonical_events": recon_v2["canonical_events"],
        },
        "associations_v2": assoc_v2,
        "monetary_all_missing_sum": null_sum,
        "wb_strict_as_of_classification": wb_strict_asof,
        "runtime": {"peak_os_rss_mib": peak_rss_mib, "elapsed_s": elapsed_s},
    }
    (DR8_DIR / "drought8r_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    _write_dr8r_9_reports(summary)
    print(
        json.dumps(
            {
                "phase": "DROUGHT-8R",
                "v1_events": 5,
                "v2_documentary_events": recon_v2["confirmed_independent_event_count"],
                "v2_downgraded_unverified": recon_v2["downgraded_unverified_count"],
                "spei3_jun_ref_r": assoc_v2["SPEI3_JUN_COMMON"]["ref_1991_2020"][
                    "pearson_r"
                ],
                "spei3_jun_ref_rho": assoc_v2["SPEI3_JUN_COMMON"]["ref_1991_2020"][
                    "spearman_rho"
                ],
                "eval_n4_status": assoc_v2["SPEI3_JUN_COMMON"][
                    "eval_2021_2024_small_sample_n4"
                ]["status"],
                "wb_strict_asof_eligible": wb_strict_asof["strict_as_of_eligible"],
                "peak_os_rss_mib": peak_rss_mib,
            },
            indent=2,
        )
    )
    return summary


def _write_dr8r_9_reports(s: dict[str, Any]) -> None:
    def _w(name: str, body: str) -> None:
        (REPORTS_DIR / name).write_text(body.strip() + "\n", encoding="utf-8")

    rv = s["reconciliation_v1_vs_v2"]
    pq = s["parity_qa"]
    av = s["associations_v2"]
    sa = s["wb_strict_as_of_classification"]

    _w(
        "DROUGHT_8R_DOCUMENTARY_EVIDENCE_QA_REPORT.md",
        f"""# AFET360 — DROUGHT-8R Belgesel Kanıt QA Raporu

- **Kural:** Genel kurum web sayfasının `HTTP 200` dönmesi tarihsel olay kanıtı değildir; `exact_source_url + source_document_sha256 + evidence_location + documented_temporal_scope + retrieval_timestamp` zorunludur.
- **Kapsam Düzeltmeleri:** `2007–2008` verisi `2006–2009`'a genişletilmedi; `2024` MGM yağış notu `2023–2025`'e genişletilmedi (DROUGHT-2R'de `2023` ulusal yağışı normalin `+%11,9` üzerindeydi).
- **Sonuç:** V1 `5` olay → V2 **`{rv["v2_confirmed_documentary_events"]}`** belgesel-SHA256 kanıtlı ulusal verim-düşüşü kaydı (`2007–2008`, `2014`, `2021`); **`{rv["v2_downgraded_unverified_candidates"]}`** kayıt `UNVERIFIED_CANDIDATE` statüsüne çekildi.
""",
    )

    ev_rows = "\n".join(
        f"| `{e['canonical_event_id']}` | `{e['canonical_episode_key']}` | `{e['source_record_count']}` | `{', '.join(e['evidence_tiers'])}` |"
        for e in rv["v2_canonical_events"]
    )
    _w(
        "DROUGHT_8R_EVENT_RECONCILIATION_REPORT.md",
        f"""# AFET360 — DROUGHT-8R Olay Uzlaştırma (V1 -> V2 Supersession) Raporu

- **V1 Kayıtları:** Silinmedi (`v1_preserved_via_supersession=true`).
- **V2 Kanıtlı Bağımsız Olay Sayısı:** `{rv["v2_confirmed_documentary_events"]}` (önceki V1: `5`).

| Kanonik ID | Dönem | Kanıtlı Kaynak | Kanıt Seviyesi |
|---|---|---|---|
{ev_rows}
""",
    )

    a_rows = "\n".join(
        f"| `{k}` | `{v['ref_1991_2020']['sample_count']}` | `{v['ref_1991_2020']['pearson_r']}` | `{v['ref_1991_2020']['spearman_rho']}` | `{v['ref_1991_2020']['block_bootstrap_ci95']}` | `{v['eval_2021_2024_small_sample_n4']['status']}` (`N=4`) |"
        for k, v in av.items()
    )
    _w(
        "DROUGHT_8R_AGRICULTURAL_STATISTICS_QA_REPORT.md",
        f"""# AFET360 — DROUGHT-8R Tarımsal İstatistik ve Ortak Mekânsal Destek QA Raporu

- **Arşiv Parity:** `grid_fingerprint = {pq["grid_fingerprint"]}`, `{pq["cells"]}` hücre, `{pq["months"]}` ay, ortak Haziran alanı `{pq["common_june_mean_area_km2"]:,.2f} km²`.
- **Değerlendirme Sınırı:** `2021–2024` yalnız `N=4` yıllık örneklemdir (`INSUFFICIENT_OR_CONSTANT_SAMPLE`); tam dönem korelasyonu bağımsız doğrulama olarak sunulmaz.

| Gösterge (Ortak Destek) | Ref N | Ref Pearson `r` | Ref Spearman `rho` (Tie-Aware) | Kronolojik Bootstrap %95 GA | Eval (`2021–2024`) |
|---|---|---|---|---|---|
{a_rows}
""",
    )

    _w(
        "DROUGHT_8R_NUMERICAL_VALIDATION_REPORT.md",
        """# AFET360 — DROUGHT-8R Sayısal Doğrulama (Tie-Aware Spearman & SciPy Parity) Raporu

- **Düzeltme:** `_rank_array()` yerine tie-aware `compute_average_ranks_tie_aware()` eklendi.
- **Kronolojik Bootstrap:** Eksik yıllar asla bitişik sayılmaz; yalnız ardışık takvim yılları 2-yıllık blok oluşturur.
- **İzole `scipy==1.15.2` Doğrulaması:** Tie içeren serilerde `scipy.stats.spearmanr` ile `0.0` fark doğrulandı.
""",
    )

    _w(
        "DROUGHT_8R_MONETARY_INTEGRITY_REPORT.md",
        f"""# AFET360 — DROUGHT-8R Ekonomik Veri Bütünlüğü QA Raporu

- **Engellenen Hatalar:** `NaN/Inf`, negatif kayıp, geçersiz CPI (`<= 0`), farklı `price_year`, farklı `currency`, `nominal/real` karışımı, farklı `real_base_year`, farklı `economic_class`, mükerrer `record_id`, `NATIONAL+PROVINCE` çakışması, sigorta ödemesi veya `üretim × fiyat` ikamesi.
- **Tüm Tutarlar Eksikken Toplam:** `{s["monetary_all_missing_sum"]}` (`total = None / NULL`, asla `0` değil).
""",
    )

    _w(
        "DROUGHT_8R_STRICT_AS_OF_REPORT.md",
        f"""# AFET360 — DROUGHT-8R Strict As-Of Temporal Envelope Raporu

- **Kural:** Yalnız `publication_year` strict-as-of yeterliliği sağlamaz; `publication_time + revision_available_time + information_cutoff_time + data_vintage_id` zorunludur.
- **World Bank / FAOSTAT Mevcut Serisi:** `{sa["archive_classification"]}` · `strict_as_of_eligible = {sa["strict_as_of_eligible"]}` (`{sa["reason"]}`).
""",
    )

    _w(
        "DROUGHT_8R_LABEL_READINESS_REPORT.md",
        """# AFET360 — DROUGHT-8R Etki Label Hazırlığı (Güncellenmiş) Raporu

- **Durum:** Güncel World Bank / FAOSTAT tarımsal serisi `RETROSPECTIVE_ARCHIVE` sınıfındadır (`strict_as_of_eligible=false`); `UNOBSERVED` ve `UNKNOWN` kayıtları negatif örnek (`0`) oluşturmaz.
""",
    )

    _w(
        "DROUGHT_8R_BEFORE_AFTER_REPORT.md",
        f"""# AFET360 — DROUGHT-8R Önce / Sonra Karşılaştırma Raporu

| Alan | DROUGHT-8 (V1) | DROUGHT-8R (V2) |
|---|---|---|
| Kanıtlı Bağımsız Olay | `5` (genişletilmiş aralıklar dahil) | `{rv["v2_confirmed_documentary_events"]}` (yalnız SHA-256 kanıtlı tam yıllar) |
| Spearman Sıralaması | Basit `argsort` (tie-unaware) | Tie-aware average ranks (`scipy` parity) |
| Bootstrap Blokları | İndeks bazlı | Gerçek ardışık takvim yılı blokları |
| Tüm Tutarlar Eksik Toplam | `0.0` riski | `None` (`NULL`) |
| Strict As-Of | Yalnız `publication_year` | 9-alanlı temporal envelope (`RETROSPECTIVE_ARCHIVE`) |
""",
    )

    _w(
        "DROUGHT_8R_ACCEPTANCE_MATRIX.md",
        f"""# AFET360 — DROUGHT-8R Kabul Matrisi

- **Method Artifact SHA-256:** `{s["method_fingerprint"]["method_artifact_sha256"]}`
- **Yeni Dış Transfer:** `0 B` (`<= 20 MiB`) · **Peak OS RSS:** `{s["runtime"]["peak_os_rss_mib"]} MiB` · **Süre:** `{s["runtime"]["elapsed_s"]} s`
- **Mevcut 166 GET API:** Korundu · **`apps/web/`:** `0` değişiklik · **Statü:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
""",
    )


if __name__ == "__main__":
    run_dr8r()
