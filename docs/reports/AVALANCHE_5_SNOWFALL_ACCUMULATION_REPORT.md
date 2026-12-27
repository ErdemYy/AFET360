# AFET360 — AVALANCHE-5 Yeni Kar Yüklemesi (`SF_WE_6/12/24/48/72H`) ve HN Hazırlık Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. `SF_WE` (mm Su Eşdeğeri) ile `HN` (cm Yeni Kar Yüksekliği) Ayrımı

- Tüm pencereler (`SF_WE_6H`, `SF_WE_12H`, `SF_WE_24H`, `SF_WE_48H`, `SF_WE_72H`) yalnızca deaccumulate edilmiş saatlik kar yağışı su eşdeğerinden (`mm_water_equivalent`) katı tamlık kapısıyla (`strict completeness`; eksik saatte `NULL` + `MEASUREMENT_SUPPORT_INSUFFICIENT`) hesaplanmıştır.
- **`HN24`, `HN48`, `HN72` durumu:** `hn24_cm = NULL`, `hn_measurement_readiness = "NOT_AVAILABLE_NO_DIRECT_NEW_SNOW_DEPTH_MEASUREMENT"`, `fixed_10_to_1_slr_used = false`. Sabit `10:1` kar-sıvı oranı asla ulusal gerçek ölçüm olarak kullanılmamıştır.

## 2. 6 Pilot × 3 Epizot Gerçek Maksimum `SF_WE_24H` ve `SF_WE_72H` Sonuçları (mm WE)

| Pilot | `ep_2020_02_winter_storm` (24h / 72h) | `ep_2022_03_peak_snow_warming` (24h / 72h) | `ep_2024_02_winter_control` (24h / 72h) |
| --- | ---: | ---: | ---: |
| `van_bahcesaray` | **33,262 / 57,073** | 18,180 / 20,744 | 5,003 / 9,739 |
| `bayburt_uzengili` | 11,291 / 18,657 | 11,318 / 18,216 | 15,752 / 20,436 |
| `rize_kackar` | 24,964 / 46,398 | 16,569 / 33,309 | **58,603 / 77,218** |
| `erzurum_palandoken` | 14,285 / 23,519 | 11,433 / 22,051 | 3,480 / 6,790 |
| `hakkari_cilo` | **43,372 / 73,421** | 20,651 / 24,475 | 6,367 / 12,323 |
| `toroslar_aladaglar` | 24,923 / 42,236 | 3,433 / 6,470 | 0,869 / 0,871 |
