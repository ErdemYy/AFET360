# AFET360 — DROUGHT-3 Ulusal SPEI-1/3/6/9/12/24 Sonuçlar Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Birincil Baseline:** `ERA5_LAND_MONTHLY_SPEI_FAO56_APPROX_1991_2020_V1` (`spei_loglogistic_unbiased_pwm_v1.0`)  
**Dönemler:** Warm-up `1989–1990` (24 ay) · Referans `1991–2020` (360 ay) · Değerlendirme `2021–2025` (60 ay, `OUT_OF_REFERENCE_APPLICATION`)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Pencere Bazında Ulusal SPEI İstatistikleri ve Kuyruk / Destek Muhasebesi

| Pencere | Uygun Hücre | Dışlanan Hücre | Başarılı Fit | Başarısız Fit | Geçerli Ref. Değer (`1991–2020`) | Geçerli Eval. Değer (`2021–2025`) | Alt Kuyruk Kırpma | Üst Kuyruk Kırpma | Destek Dışı (`out_of_support`, `NaN`) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **SPEI-1** | 8.258 | 355 | 99.096 | 0 | 2.972.772 | 494.211 | 151 | 21 | 1.377 |
| **SPEI-3** | 8.258 | 355 | 99.096 | 0 | 2.972.869 | 494.842 | 149 | 53 | 649 |
| **SPEI-6** | 8.258 | 355 | 99.096 | 0 | 2.972.877 | 494.982 | 206 | 34 | 501 |
| **SPEI-9** | 8.258 | 355 | 99.096 | 0 | 2.972.880 | 495.396 | 29 | 8 | 84 |
| **SPEI-12** | 8.258 | 355 | 99.096 | 0 | 2.972.880 | 495.422 | 21 | 14 | 58 |
| **SPEI-24** | 8.258 | 355 | 99.096 | 0 | 2.972.880 | 495.454 | 24 | 0 | 26 |

---

## 2. Keşifsel Thornthwaite SPEI-12 Özeti (Ayrı Baseline)

- **Baseline ID:** `ERA5_LAND_MONTHLY_SPEI_THORNTHWAITE_1991_2020_V1`
- **Başarılı / Başarısız Fit:** `99.096 / 0`
- **Destek Dışı (`out_of_support_count`):** `47`
- **Ayrım:** Thornthwaite SPEI-12 yalnızca keşifsel karşılaştırma içindir; birincil FAO-56 aylık yaklaşık SPEI sonuçlarıyla karıştırılmaz.

---

## 3. Bilimsel Değerlendirme Notları

- **Destek Dışı Gözlemler (`out_of_support_count`):** Kısa pencerelerde (özellikle SPEI-1: `1.377`, tüm 3,47 milyon gözlemin `%0,04`'ü) 2021–2025 aşırı sıcak/kuru uç değerleri 1991–2020 GLO/Log-Lojistik alt destek sınırının ($x \le \gamma$) altına düşmüştür. Bu gözlemler **sessizce kırpılmamış**, bilimsel dürüstlük gereği açıkça `NaN` olarak alıkonmuştur.
- **Kuyruk Belirsizliği:** 30 yıllık (1991–2020) referans örneklemi $\text{SPEI} \le -2,0$ uç kuyruk tahminlerinde doğal örnekleme belirsizliği taşır.
- **Resmî İlan Sınırı:** Bu sonuçlar araştırma göstergesidir; `official_drought_declaration = false`, `operational_drought_declaration = false`.
