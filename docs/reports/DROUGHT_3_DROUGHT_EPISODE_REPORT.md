# AFET360 — DROUGHT-3 Ulusal SPEI-12 Kuraklık Epizotları Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Kategori:** `RESEARCH_INDICATOR_EPISODE` (`official_drought_declaration = false`)  
**Yöntem:** `mckee_1993_negative_run_reaching_neg1_v1.0` (`ERA5_LAND_MONTHLY_SPEI_FAO56_APPROX_1991_2020_V1`, `TR_NATIONAL_VALID_LAND`)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Tespit Edilen 9 Ulusal SPEI-12 Araştırma Epizotu (1991–2025)

| # | Başlangıç | Bitiş | Süre (Ay) | Min SPEI-12 | Zirve Şiddet | Kümülatif Büyüklük | Eşik Aşım Ayı ($\le -1$) | Sansürleme / Toparlanma |
|---:|---|---|---:|---:|---|---:|---:|---|
| 1 | `1991-01` | `1991-09` | 9 | `-1,1881` | `MODERATELY_DRY` | `4,6593` | 2 | `left_censored=true`, `recovery_confirmed=true` |
| 2 | `1993-12` | `1995-03` | 16 | `-1,6086` | `SEVERELY_DRY` | `12,1649` | 6 | `recovery_confirmed=true` |
| 3 | `2000-06` | `2001-11` | 18 | `-1,8679` | `SEVERELY_DRY` | `23,8159` | 13 | `recovery_confirmed=true` |
| 4 | `2004-12` | `2005-09` | 10 | `-1,1960` | `MODERATELY_DRY` | `6,0114` | 2 | `recovery_confirmed=true` |
| 5 | `2006-12` | `2009-04` | 29 | `-2,0757` | `EXTREMELY_DRY` | `36,9601` | 23 | `recovery_confirmed=true` |
| 6 | `2013-05` | `2014-11` | 19 | `-2,1117` | `EXTREMELY_DRY` | `21,2584` | 10 | `recovery_confirmed=true` |
| 7 | `2016-06` | `2018-11` | 30 | `-1,1690` | `MODERATELY_DRY` | `18,9795` | 6 | `recovery_confirmed=true` |
| 8 | `2019-12` | `2023-06` | 43 | `-2,1507` | `EXTREMELY_DRY` | `41,1997` | 18 | `recovery_confirmed=true` |
| 9 | **`2024-10`** | **`2025-12`** | **15** | **`-2,2263`** | **`EXTREMELY_DRY`** | **`22,1464`** | **11** | **`right_censored=true`**, **`recovery_confirmed=false`** |

---

## 2. Korumalar ve Sınırlamalar

- Hiçbir ulusal epizotta kuyruk kırpması (`tail_clipped_months = 0`, `min_spi_is_tail_clip_bound = false`) veya eksik veri kesintisi (`missing_data_interrupted = false`) oluşmamıştır.
- İlk epizot (`1991-01..1991-09`) değerlendirme başlangıcına denk geldiği için `left_censored = true`, son epizot (`2024-10..2025-12`) seri sonunda devam ettiği için **`right_censored = true`** ve **`recovery_confirmed = false`** olarak işaretlenmiştir.
- Epizotlar resmî kuraklık ilanı veya tarımsal afet kaydı değildir; tarihsel etki doğrulaması DROUGHT-8 kapsamındadır.
