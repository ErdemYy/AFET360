# AFET360 — DROUGHT-3 SPEI Parametre Artifact ve Provenance Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Birincil SPEI Baseline:** `ERA5_LAND_MONTHLY_SPEI_FAO56_APPROX_1991_2020_V1`  
**Keşifsel SPEI Baseline:** `ERA5_LAND_MONTHLY_SPEI_THORNTHWAITE_1991_2020_V1`  
**Genel Sistem Baseline Freeze:** `global_system_baseline_frozen = false`  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Beş Ayrı Hash ile Sızıntısız Provenance Zinciri

| Artifact / Girdi Bileşeni | SHA-256 Hash | Kapsam ve Sızıntısızlık Koruması |
|---|---|---|
| `reference_input_manifest_sha256` | `a495091ec632c82aaaea12b7a86a218a0723f5b043aeec0019dbc82f997f0b6e` | Yalnızca 1989–2020 (warm-up + 1991–2020 referans) girdi paketleri |
| `et0_method_artifact_sha256` | `751794d0072ad92485f4aee867c1a463e7877939de5eb61d321e0b9a338340fb` | `fao56_pm_monthly_approx_era5l_v1.0` yöntem ve girdi metaverisi |
| `fitted_spei_parameter_artifact_sha256` | `ddfd76805e65e8c2e4d6eae6f51e99e7dd0492327daf681098deb1fda4aec0d8` | **Yalnızca 1991–2020 fit edilmiş `(kappa, alpha, xi, gamma_origin, fit_ok)` parametreleri** (2021–2025 verisi bu hash'e kesinlikle girmez) |
| `evaluation_input_manifest_sha256` | `fbc4951fe3e558de66102c9ada79edcf9585db8489eaf5072039113030e22d9d` | 2021–2025 değerlendirme dönemi girdi paketleri (18 ay `00:00` UTC temiz akılar dâhil) |
| `evaluation_result_artifact_sha256` | `7cc2e616eb22d250a89a79568d45adcd29f876d8ffb628011d1ca025570319ff` | Üretilen 444 aylık ulusal SPEI-1/3/6/9/12/24 sonuç dizileri |

---

## 2. Parametre Fit Kapsamı ve Uygunluk Muhasebesi

- **Aday Hücreler:** `8.613` Türkiye ile kesişen ERA5-Land `0,10°` hücresi.
- **Uygun Kara Hücreleri:** `8.258` (11 değişkenin tamamında 444 ay eksiksiz ve sonlu).
- **Dışlanan Hücreler:** `355` (kıyı/deniz ve eksik kara maskeli hücreler; parametre artifact'ına dâhil edilmez).
- **Toplam Takvim Ayı × Hücre Fit Sayısı (6 pencere):** `8.258 × 12 × 6 = 594.576` fit.
- **Başarılı Fit / Başarısız Fit:** `594.576 / 0` (`%100,0` yakınsama; her bir pencerede `99.096 / 99.096`).
- **Keşifsel Thornthwaite SPEI-12 Fitleri:** `99.096 / 99.096` başarılı, `0` başarısız, `47` `out_of_support_count`.
- **Yerel Artifact Saklama:** `.local/research/drought/dr3/` altında Git ve Graphify dışında saklanır; PostgreSQL `drought` şemasında ham `BYTEA` raster saklanmaz.
