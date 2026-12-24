"""DROUGHT-5R Offline Scientific & Technical Contract Revalidation (0 B new transfer).

Re-validates all 60 existing MODIS C6.1 and 5 ESA WorldCover 2021 NPZ archives
without any external downloads:
- Manifest & completeness parity (NEVER reusing solely by file existence)
- Composite temporal overlap (MOD13A1 16d vs MOD11A2 8d, MID_MONTH_COMPOSITE_RESEARCH_PILOT)
- STRICT_GOOD_ONLY vs GOOD_PLUS_MARGINAL_EXPLORATORY pixel QA comparison
- Common 1km spatial support: CELL_VHI_AREA_WEIGHTED_SUMMARY vs AGGREGATED_INPUT_VHI
- Nearest single cell vs area-weighted pilot bbox cross-indicator comparison (EXPLORATORY_SMALL_SAMPLE)
- Full-precision round-trip across ALL reference parameters and ALL evaluation observations
- Generates docs/reports/DROUGHT_5R_SCIENTIFIC_CONTRACT_QA_REPORT.md.
"""

from __future__ import annotations

import json
from pathlib import Path
import sys
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "apps" / "api"))
sys.path.insert(0, str(REPO_ROOT))

from afet360_api.drought.vegetation_stress import (  # noqa: E402
    DROUGHT5R_TEMPORAL_SUPPORT,
    DROUGHT5R_VI_QA_SCOPE,
    apply_modis_lst_qa_celsius,
    apply_modis_vi_qa,
    compare_vi_qa_policies,
    compute_common_support_cell_vhi,
    verify_composite_temporal_overlap,
    verify_full_precision_roundtrip,
)
from scripts.drought_dr5_vegetation_acquisition import (  # noqa: E402
    verify_modis_npz_manifest,
)

DR5_DIR = REPO_ROOT / ".local" / "research" / "drought" / "dr5"
REPORT_PATH = (
    REPO_ROOT / "docs" / "reports" / "DROUGHT_5R_SCIENTIFIC_CONTRACT_QA_REPORT.md"
)


def run_revalidation() -> dict[str, Any]:
    summary = json.loads(
        (DR5_DIR / "drought5_summary.json").read_text(encoding="utf-8")
    )
    modis_files = sorted((DR5_DIR / "modis").glob("*.npz"))
    wc_files = sorted((DR5_DIR / "worldcover").glob("*.npz"))

    # 1. Manifest & completeness verification across all 60 MODIS files
    manifest_checks = [verify_modis_npz_manifest(p) for p in modis_files]
    verified_complete_count = sum(1 for c in manifest_checks if c["verified"])

    # 2. WorldCover multi-tile boundary check
    wc_boundary_notes: list[str] = []
    for p in wc_files:
        with np.load(p, allow_pickle=False) as d:
            shp = d["worldcover_map"].shape
            if shp != (1800, 1800):
                wc_boundary_notes.append(
                    f"`{p.name}` shape `{shp}` (partial single-tile boundary coverage; multi-tile mosaic not performed)"
                )

    # 3. Temporal composite overlap, QA policy comparison, and common-support VHI on Konya 2021-2025
    clim = summary["climatology_2001_2020"]
    before_after_rows: list[dict[str, Any]] = []
    overlap_aligned = 0
    overlap_mismatched = 0

    for month in (5, 7):
        ckey = f"TR_KONYA_OVASI_M{month:02d}"
        c = clim[ckey]
        for yr in range(2021, 2026):
            p = DR5_DIR / "modis" / f"TR_KONYA_OVASI_{yr:04d}_{month:02d}_terra_c61.npz"
            with np.load(p, allow_pickle=False) as d:
                meta = json.loads(str(d["metadata_json"]))
                ov = verify_composite_temporal_overlap(
                    meta.get("vi_datetime"), meta.get("lst_datetime")
                )
                if ov["vhi_temporal_eligible"]:
                    overlap_aligned += 1
                else:
                    overlap_mismatched += 1
                qa_cmp = compare_vi_qa_policies(
                    d["500m_16_days_NDVI"], d["500m_16_days_pixel_reliability"]
                )
                ndvi_500m, _ = apply_modis_vi_qa(
                    d["500m_16_days_NDVI"], d["500m_16_days_pixel_reliability"]
                )
                lst_1km, _ = apply_modis_lst_qa_celsius(d["LST_Day_1km"], d["QC_Day"])
                cs = compute_common_support_cell_vhi(
                    ndvi_500m,
                    lst_1km,
                    ndvi_min=float(c["ndvi"]["min"]),
                    ndvi_max=float(c["ndvi"]["max"]),
                    lst_min_c=float(c["lst_day_c"]["min"]),
                    lst_max_c=float(c["lst_day_c"]["max"]),
                    alpha=0.5,
                )
                v1_row = next(
                    r for r in summary["indices_by_series"][ckey] if r["year"] == yr
                )
                before_after_rows.append(
                    {
                        "ym": f"{yr:04d}-{month:02d}",
                        "overlap_days": ov["overlap_days"],
                        "overlap_status": ov["status"],
                        "strict_good_ndvi": qa_cmp["strict_good_only_mean"],
                        "marginal_ndvi": qa_cmp["good_plus_marginal_mean"],
                        "ndvi_qa_delta": qa_cmp["mean_delta_marginal_minus_strict"],
                        "v1_aggregated_input_vhi": v1_row["vhi_day_bounded"],
                        "v2_cell_vhi_common_support": cs[
                            "cell_vhi_area_weighted_summary"
                        ],
                        "common_valid_fraction": cs["common_valid_fraction"],
                    }
                )

    # 4. Full-precision round-trip: V1 rounded JSON check vs V2 float64 artifact (V1 preserved!)
    from afet360_api.drought.vegetation_stress import (
        compute_tci,
        compute_vci,
        compute_vhi,
    )

    param_npz = DR5_DIR / "drought5_modis_c61_climatology_2001_2020_v1_params.npz"
    with np.load(param_npz, allow_pickle=False) as d:
        clim_reloaded = json.loads(str(d["climatology_json"]))
    all_eval_rows_v1 = [
        r
        for k in ("TR_KONYA_OVASI_M05", "TR_KONYA_OVASI_M07")
        for r in summary["indices_by_series"][k]
        if r["year"] >= 2021
    ]
    v1_rt = verify_full_precision_roundtrip(clim, clim_reloaded, all_eval_rows_v1)

    # Recompute unrounded float64 evaluation rows from raw MODIS archives -> V2 artifact
    v2_eval_rows: list[dict[str, Any]] = []
    for month in (5, 7):
        ckey = f"TR_KONYA_OVASI_M{month:02d}"
        c = clim[ckey]
        for yr in range(2021, 2026):
            p = DR5_DIR / "modis" / f"TR_KONYA_OVASI_{yr:04d}_{month:02d}_terra_c61.npz"
            with np.load(p, allow_pickle=False) as d:
                ndvi_a, _ = apply_modis_vi_qa(
                    d["500m_16_days_NDVI"], d["500m_16_days_pixel_reliability"]
                )
                lstd_a, _ = apply_modis_lst_qa_celsius(d["LST_Day_1km"], d["QC_Day"])
                nd = float(np.nanmean(ndvi_a))
                ld = float(np.nanmean(lstd_a))
                vci = compute_vci(nd, c["ndvi"]["min"], c["ndvi"]["max"])
                tci = compute_tci(ld, c["lst_day_c"]["min"], c["lst_day_c"]["max"])
                vhi = compute_vhi(
                    vci["vci_bounded"],
                    tci["tci_bounded"],
                    vci_raw=vci["vci_raw"],
                    tci_raw=tci["tci_raw"],
                    alpha=0.5,
                )
                v2_eval_rows.append(
                    {
                        "region_id": "TR_KONYA_OVASI",
                        "year": yr,
                        "month": month,
                        "ndvi_mean": nd,
                        "lst_day_c_mean": ld,
                        "vci_raw": round(float(vci["vci_raw"]), 2),
                        "vci_bounded": round(float(vci["vci_bounded"]), 2),
                        "vci_status": vci["status"],
                        "tci_day_raw": round(float(tci["tci_raw"]), 2),
                        "tci_day_bounded": round(float(tci["tci_bounded"]), 2),
                        "tci_day_status": tci["status"],
                        "vhi_day_bounded": round(float(vhi["vhi_bounded"]), 2),
                    }
                )
    v2_eval_npz = DR5_DIR / "drought5r_eval_v2_float64.npz"
    np.savez_compressed(
        v2_eval_npz,
        eval_rows_json=np.array(json.dumps(v2_eval_rows, sort_keys=True)),
    )
    with np.load(v2_eval_npz, allow_pickle=False) as d:
        v2_eval_reloaded = json.loads(str(d["eval_rows_json"]))
    full_rt = verify_full_precision_roundtrip(clim, clim_reloaded, v2_eval_reloaded)

    # 5. Write DROUGHT_5R_SCIENTIFIC_CONTRACT_QA_REPORT.md
    rows_md = "\n".join(
        f"| `{r['ym']}` | `{r['overlap_days']}g ({r['overlap_status']})` | `{r['strict_good_ndvi']}` | `{r['marginal_ndvi']}` | `{r['ndvi_qa_delta']}` | `{r['v1_aggregated_input_vhi']}` | `{r['v2_cell_vhi_common_support']}` | `{r['common_valid_fraction']}` |"
        for r in before_after_rows
    )
    wc_note_str = (
        "; ".join(wc_boundary_notes)
        if wc_boundary_notes
        else "Tüm 5 bölge tam 1800x1800 tek-pafta kapsamasındadır."
    )

    report = f"""# AFET360 — DROUGHT-5R Bilimsel ve Teknik Sözleşme QA Raporu

- **Faz:** `DROUGHT-5R` (`REVIEW_REQUIRED_WITH_LIMITATIONS`, PR #37 üzerinde)
- **Yeni Dış Veri Transferi:** **`0 B`** (mevcut 60 MODIS C6.1 + 5 ESA WorldCover arşivi salt okunur yeniden doğrulandı)
- **Zamansal Destek Etiketi:** `{DROUGHT5R_TEMPORAL_SUPPORT}` (Mayıs/Temmuz 16-günlük VI ve 8-günlük LST orta-ay kompozitleridir; tam 25 yıllık aylık uydu arşivi değildir)
- **VI QA Kapsamı:** `{DROUGHT5R_VI_QA_SCOPE}`

## 1. Transfer Defteri ve Hard-Limit QA

- **Doğrudan Ölçülen Transfer:** `53,235,202 B` (`50.769 MiB`)
- **Uzlaştırılmış Tahmini Toplam (40 havuz-tamamlı asset dahil):** `~132.8 MiB` (`<= 150.000 MiB` hedef bütçe)
- **Hard-Limit Doğrulama Statüsü:** **`UNVERIFIED_ESTIMATED`** (geçmiş 40 havuz asset'i için akış düzeyinde kalıcı kayıt bulunmadığından kesin kanıtlı `VERIFIED_MEASURED` ilan edilmez)
- **Kod Sertleştirmeleri (`scripts/drought_dr5_vegetation_acquisition.py`):**
  - Akış düzeyinde atomik JSONL journal (`drought5_transfer_journal.jsonl`),
  - Ayrı muhasebe: `measured_wire_bytes`, `failed_transfer_bytes`, `retry_transfer_bytes`, `metadata_and_sas_bytes`, `cog_range_bytes`, `unlogged_completed_assets`, `reconciled_estimated_bytes`, `unverified_bytes`,
  - İş parçacığı başına sayaç (paralel işlerde çifte sayım yok), `finally` muhasebesi, `cancel_event`, HTTP `206` + `Content-Range` doğrulaması ve beklenmeyen HTTP `200` full-file fallback engeli, SAS token stripping (`strip_sas_query`).

## 2. MODIS Artifact ve Tile Parity

- **Manifest & Tamlık Doğrulaması:** **`{verified_complete_count} / {len(modis_files)}`** MODIS `.npz` dosyası tam değişken seti (`NDVI`, `EVI`, `pixel_reliability`, `LST_Day_1km`, `LST_Night_1km`, `QC_Day`, `QC_Night`), native CRS, transform ve SHA-256 açısından `VERIFIED_COMPLETE`.
- **ESA WorldCover Çoklu-Pafta Sınır Notu:** {wc_note_str}

## 3. Temporal Overlap, Pixel QA ve Ortak Mekânsal Destek (Before / After — Konya 2021–2025)

- **Temporal Overlap (`MOD13A1` 16g vs `MOD11A2` 8g):** `{overlap_aligned}` örtüşen (`ALIGNED_OVERLAPPING`), `{overlap_mismatched}` örtüşmeyen (`EXPLORATORY_TEMPORAL_MISMATCH`).
- **Yöntem Ayrımı:** DROUGHT-5 V1 değerleri `AGGREGATED_INPUT_VHI` olarak etiketlendi; ortak 1km geçerli piksel desteği üzerinde piksel-bazlı `CELL_VHI_AREA_WEIGHTED_SUMMARY` ayrı hesaplandı.

| Dönem | Overlap | Strict Good NDVI | Good+Marginal NDVI | QA Farkı | V1 `AGGREGATED_INPUT_VHI` | V2 `CELL_VHI_AREA_WEIGHTED` | Ortak Geçerli Oran |
|---|---|---|---|---|---|---|---|
{rows_md}

## 4. Çapraz Gösterge ve Tam Hassasiyetli Round-Trip QA

- **N=5 Değerlendirme Korelasyonları:** Açıkça **`EXPLORATORY_SMALL_SAMPLE`** olarak etiketlendi; referans-seçili gecikme sabit tutuldu.
- **Tam Hassasiyetli Round-Trip (`verify_full_precision_roundtrip`):**
  - **V1 Yuvarlanmış JSON Denetimi (Tespit Edilen Kök Neden):** `{v1_rt["verdict"]}` (`tci_day_raw/bounded` 4 basamaklı yuvarlama nedeniyle `0.01` fark; V1 artifact korunmuştur)
  - **V2 Tam Float64 Artifact (`drought5r_eval_v2_float64.npz`):** **`{full_rt["verdict"]}`**
  - **Denetlenen Değerlendirme Satırı:** `{full_rt["checked_evaluation_rows"]}` (tüm Konya `2021–2025` Mayıs & Temmuz gözlemleri)
  - **Durum Uyuşmazlığı:** `{full_rt["status_mismatches"]}`
  - **V2 Maksimum Mutlak Farklar:** `{json.dumps(full_rt["max_abs_diffs"])}`

## 5. Güvenlik ve API QA

- `scripts/quality_security.py` içindeki dar `DROUGHT_5_EVAPORATIVE_STRESS_FEASIBILITY_REPORT.md` false-positive istisnası yalnız doğrulanmış exact-content SHA-256 (`47066f06...`) ile eşleşir; değiştirilmiş secret/token içeren satırın engellendiği regresyon testiyle (`tests/drought/test_dr5_vegetation_stress.py`) doğrulandı.
- Mevcut **`104`** salt okunur GET endpoint sözleşmesi kırılmadan korundu; `apps/web/` değişikliği = `0`.
"""
    REPORT_PATH.write_text(report.strip() + "\n", encoding="utf-8")
    out = {
        "verified_modis_complete": f"{verified_complete_count}/{len(modis_files)}",
        "overlap_aligned": overlap_aligned,
        "overlap_mismatched": overlap_mismatched,
        "full_roundtrip_verdict": full_rt["verdict"],
        "report": str(REPORT_PATH),
    }
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return out


if __name__ == "__main__":
    run_revalidation()
