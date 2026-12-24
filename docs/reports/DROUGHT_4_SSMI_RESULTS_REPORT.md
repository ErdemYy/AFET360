# AFET360 — DROUGHT-4 Ulusal SSMI-1/3/6/12 Sonuçlar Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Baseline:** `ERA5_LAND_MONTHLY_SSMI_ROOTZONE_1991_2020_V1` (`ssmi_empirical_gringorten_normal_score_v1.0`)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Pencere Bazında Kök Bölgesi (`0–100 cm`) SSMI İstatistikleri

| Pencere | Uygun Hücre | Dışlanan Hücre | Başarılı Fit | Sabit Seri Reddi (`failed_fits`) | Geçerli Ref. Değer (`1991–2020`) | Geçerli Eval. Değer (`2021–2025`) | Ref. Min Altı (`below_ref_min_eval`) | Ref. Max Üstü (`above_ref_max_eval`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **SSMI-1** | 8.258 | 355 | 98.700 | 396 (33 hücre) | 2.961.000 | 493.500 | 35.564 (`%7,21`) | 9.996 (`%2,03`) |
| **SSMI-3** | 8.258 | 355 | 98.700 | 396 (33 hücre) | 2.961.000 | 493.500 | 37.972 (`%7,69`) | 10.234 (`%2,07`) |
| **SSMI-6** | 8.258 | 355 | 98.700 | 396 (33 hücre) | 2.961.000 | 493.500 | 41.175 (`%8,34`) | 8.179 (`%1,66`) |
| **SSMI-12** | 8.258 | 355 | 98.700 | 396 (33 hücre) | 2.961.000 | 493.500 | **45.205 (`%9,16`)** | 3.666 (`%0,74`) |

- 2021–2025 değerlendirme döneminde **SSMI-12** gözlemlerinin **`%9,16`'sı** (`45.205` hücre-ay) 1991–2020 tarihsel 30 yıllık minimumun altına inmişken, maksimumun üstüne çıkan oran yalnızca `%0,74`'tür (`3.666` hücre-ay).
- 33 sabit serili hücre (`396` hücre-ay) fail-closed olarak reddedilmiştir (`constant_rejected = 396`).
- Ampirik olarak desteklenmeyen aşırı dönüş süreleri üretilmemiştir.
