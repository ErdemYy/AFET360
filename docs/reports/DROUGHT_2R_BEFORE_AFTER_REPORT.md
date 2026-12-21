# DROUGHT-2R — Onarım Öncesi (V1) ve Sonrası (V2) Karşılaştırma Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **V1 Statüsü:** `SUPERSEDED_BY_DATA_REPAIR` (tarihsel kayıt olarak korundu, üzerine yazılmadı)
- **V2 Statüsü:** Aktif yeniden doğrulanmış araştırma revizyonu (`ERA5_LAND_MONTHLY_PRCP_1991_2020_V2`)

## 1. Yıllık Ulusal Yağış (V1 vs V2)
- **1991–2020 Normal:** `702,52 mm` → `702,52 mm` (`0,00 mm`, etkilenmedi).
- **2022:** `560,26 mm` → **`633,30 mm`** (`+73,04 mm`; normale göre `−9,85%`, MGM `−12,1%`).
- **2023:** `416,29 mm` (`−40,7%` yapay çöküş) → **`800,64 mm`** (`+384,35 mm`; normale göre **`+13,97%`**, MGM **`+11,9%`**).
- **2024:** `614,67 mm` → **`686,83 mm`** (`+72,16 mm`; normale göre `−2,23%`, MGM `−6,3%`).
- **2025:** `547,74 mm` → `547,74 mm` (`0,00 mm`, etkilenmedi; gerçek kurak yıl `−22,03%`).

## 2. Kuyruk Kırpma Sayıları (V1 vs V2)

| Pencere | V1 Toplam Kırpma | V2 Toplam Kırpma | V2 Alt Kuyruk | V2 Üst Kuyruk |
| --- | ---: | ---: | ---: | ---: |
| SPI-1 | 195 | **115** | 115 | 0 |
| SPI-3 | 277 | **25** | 20 | 5 |
| SPI-6 | 6.801 | **16** | 16 | 0 |
| SPI-9 | 7.834 | **36** | 0 | 36 |
| SPI-12 | 11.629 | **0** | 0 | 0 |
| SPI-24 | 17.912 | **27** | 22 | 5 |

## 3. Ulusal SPI-12 Epizot Karşılaştırması (V1 vs V2)
- **V1 (Hatalı, `SUPERSEDED_BY_DATA_REPAIR`):** `2022-08 .. 2025-12` (41 ay, min SPI `−4,7534`, 9 kırpılan ay, 29/81 il sınırda).
- **V2 (Onarılmış):** İki ayrı gerçek epizoda ayrılmıştır:
  1. `2022-08 .. 2023-10` (15 ay, min SPI `−2,0733`, `0` kırpılan ay, `recovery_confirmed = true` — 2023 yağışlarıyla toparlanma doğrulandı).
  2. `2024-11 .. 2025-12` (14 ay, min SPI `−2,6998`, `0` kırpılan ay, `right_censored = true` — gerçek kurak 2025 dönemi).
- **81 İl Kırpma Sınırı (`<= -4.75`):** `29/81` → **`0/81`**.
