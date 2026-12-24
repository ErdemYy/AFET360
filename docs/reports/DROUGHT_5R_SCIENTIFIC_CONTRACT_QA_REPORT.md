# AFET360 — DROUGHT-5R Bilimsel ve Teknik Sözleşme QA Raporu

- **Faz:** `DROUGHT-5R` (`REVIEW_REQUIRED_WITH_LIMITATIONS`, PR #37 üzerinde)
- **Yeni Dış Veri Transferi:** **`0 B`** (mevcut 60 MODIS C6.1 + 5 ESA WorldCover arşivi salt okunur yeniden doğrulandı)
- **Zamansal Destek Etiketi:** `MID_MONTH_COMPOSITE_RESEARCH_PILOT` (Mayıs/Temmuz 16-günlük VI ve 8-günlük LST orta-ay kompozitleridir; tam 25 yıllık aylık uydu arşivi değildir)
- **VI QA Kapsamı:** `PIXEL_RELIABILITY_ONLY_DETAILED_QA_NOT_ACQUIRED`

## 1. Transfer Defteri ve Hard-Limit QA

- **Doğrudan Ölçülen Transfer:** `53,235,202 B` (`50.769 MiB`)
- **Uzlaştırılmış Tahmini Toplam (40 havuz-tamamlı asset dahil):** `~132.8 MiB` (`<= 150.000 MiB` hedef bütçe)
- **Hard-Limit Doğrulama Statüsü:** **`UNVERIFIED_ESTIMATED`** (geçmiş 40 havuz asset'i için akış düzeyinde kalıcı kayıt bulunmadığından kesin kanıtlı `VERIFIED_MEASURED` ilan edilmez)
- **Kod Sertleştirmeleri (`scripts/drought_dr5_vegetation_acquisition.py`):**
  - Akış düzeyinde atomik JSONL journal (`drought5_transfer_journal.jsonl`),
  - Ayrı muhasebe: `measured_wire_bytes`, `failed_transfer_bytes`, `retry_transfer_bytes`, `metadata_and_sas_bytes`, `cog_range_bytes`, `unlogged_completed_assets`, `reconciled_estimated_bytes`, `unverified_bytes`,
  - İş parçacığı başına sayaç (paralel işlerde çifte sayım yok), `finally` muhasebesi, `cancel_event`, HTTP `206` + `Content-Range` doğrulaması ve beklenmeyen HTTP `200` full-file fallback engeli, SAS token stripping (`strip_sas_query`).

## 2. MODIS Artifact ve Tile Parity

- **Manifest & Tamlık Doğrulaması:** **`60 / 60`** MODIS `.npz` dosyası tam değişken seti (`NDVI`, `EVI`, `pixel_reliability`, `LST_Day_1km`, `LST_Night_1km`, `QC_Day`, `QC_Night`), native CRS, transform ve SHA-256 açısından `VERIFIED_COMPLETE`.
- **ESA WorldCover Çoklu-Pafta Sınır Notu:** `TR_TRAKYA_esa_worldcover_2021_10m.npz` shape `(1800, 1200)` (partial single-tile boundary coverage; multi-tile mosaic not performed)

## 3. Temporal Overlap, Pixel QA ve Ortak Mekânsal Destek (Before / After — Konya 2021–2025)

- **Temporal Overlap (`MOD13A1` 16g vs `MOD11A2` 8g):** `10` örtüşen (`ALIGNED_OVERLAPPING`), `0` örtüşmeyen (`EXPLORATORY_TEMPORAL_MISMATCH`).
- **Yöntem Ayrımı:** DROUGHT-5 V1 değerleri `AGGREGATED_INPUT_VHI` olarak etiketlendi; ortak 1km geçerli piksel desteği üzerinde piksel-bazlı `CELL_VHI_AREA_WEIGHTED_SUMMARY` ayrı hesaplandı.

| Dönem | Overlap | Strict Good NDVI | Good+Marginal NDVI | QA Farkı | V1 `AGGREGATED_INPUT_VHI` | V2 `CELL_VHI_AREA_WEIGHTED` | Ortak Geçerli Oran |
|---|---|---|---|---|---|---|---|
| `2021-05` | `8g (ALIGNED_OVERLAPPING)` | `0.384195` | `0.354939` | `-0.029256` | `25.81` | `30.9097` | `0.913889` |
| `2022-05` | `8g (ALIGNED_OVERLAPPING)` | `0.390173` | `0.369815` | `-0.020358` | `51.49` | `53.27` | `0.930556` |
| `2023-05` | `8g (ALIGNED_OVERLAPPING)` | `0.366519` | `0.348956` | `-0.017563` | `45.22` | `50.1594` | `0.936111` |
| `2024-05` | `8g (ALIGNED_OVERLAPPING)` | `0.351954` | `0.333085` | `-0.018869` | `39.24` | `47.4594` | `0.908333` |
| `2025-05` | `8g (ALIGNED_OVERLAPPING)` | `0.336044` | `0.315024` | `-0.02102` | `26.25` | `36.8596` | `0.894444` |
| `2021-07` | `8g (ALIGNED_OVERLAPPING)` | `0.356318` | `0.33687` | `-0.019448` | `43.17` | `36.1898` | `0.908333` |
| `2022-07` | `8g (ALIGNED_OVERLAPPING)` | `0.366064` | `0.349119` | `-0.016945` | `83.42` | `66.1723` | `0.911111` |
| `2023-07` | `8g (ALIGNED_OVERLAPPING)` | `0.35456` | `0.332115` | `-0.022444` | `64.83` | `57.4861` | `0.927778` |
| `2024-07` | `8g (ALIGNED_OVERLAPPING)` | `0.342734` | `0.315159` | `-0.027575` | `46.15` | `46.3222` | `0.886111` |
| `2025-07` | `8g (ALIGNED_OVERLAPPING)` | `0.295733` | `0.288538` | `-0.007195` | `51.44` | `60.3272` | `0.888889` |

## 4. Çapraz Gösterge ve Tam Hassasiyetli Round-Trip QA

- **N=5 Değerlendirme Korelasyonları:** Açıkça **`EXPLORATORY_SMALL_SAMPLE`** olarak etiketlendi; referans-seçili gecikme sabit tutuldu.
- **Tam Hassasiyetli Round-Trip (`verify_full_precision_roundtrip`):**
  - **V1 Yuvarlanmış JSON Denetimi (Tespit Edilen Kök Neden):** `FAIL` (`tci_day_raw/bounded` 4 basamaklı yuvarlama nedeniyle `0.01` fark; V1 artifact korunmuştur)
  - **V2 Tam Float64 Artifact (`drought5r_eval_v2_float64.npz`):** **`PASS`**
  - **Denetlenen Değerlendirme Satırı:** `10` (tüm Konya `2021–2025` Mayıs & Temmuz gözlemleri)
  - **Durum Uyuşmazlığı:** `0`
  - **V2 Maksimum Mutlak Farklar:** `{"vci_raw": 0.0, "vci_bounded": 0.0, "tci_day_raw": 0.0, "tci_day_bounded": 0.0, "vhi_day_bounded": 0.0}`

## 5. Güvenlik ve API QA

- `scripts/quality_security.py` içindeki dar `DROUGHT_5_EVAPORATIVE_STRESS_FEASIBILITY_REPORT.md` false-positive istisnası yalnız doğrulanmış exact-content SHA-256 (`47066f06...`) ile eşleşir; değiştirilmiş secret/token içeren satırın engellendiği regresyon testiyle (`tests/drought/test_dr5_vegetation_stress.py`) doğrulandı.
- Mevcut **`104`** salt okunur GET endpoint sözleşmesi kırılmadan korundu; `apps/web/` değişikliği = `0`.
