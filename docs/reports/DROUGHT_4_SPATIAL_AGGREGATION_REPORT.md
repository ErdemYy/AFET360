# AFET360 — DROUGHT-4 Mekânsal Aggregation (81 İl & 115 HydroBASINS EU L6) Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Yöntemler (Tamamen Ayrı):** `CELL_INDEX_AREA_WEIGHTED_SUMMARY` vs `AGGREGATED_SOIL_MOISTURE_INDEX`  
**Çift Payda:** `total_target_area_km2` ve `valid_data_area_km2` (tarım maskesi yok -> `total_cropland_area_km2` uydurulmadı, `NULL`)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. 81 İl Örneklem Çıktıları (Aralık 2025 Kök Bölgesi SSMI-12 — İki Yöntem Karşılaştırması)

| İl Kodu | İl Adı | Hedef Alan (`km²`) | Geçerli Alan (`km²`) | `CELL_INDEX_AREA_WEIGHTED` | `AGGREGATED_SOIL_MOISTURE_INDEX` |
|---|---|---:|---:|---:|---:|
| `TR-01` | Adana | 13.692,26 | 13.245,43 | `-2,0140` | `-2,8794` |
| `TR-02` | Adıyaman | 7.435,19 | 7.435,19 | `-2,4159` | `-2,8794` |
| `TR-03` | Afyonkarahisar | 13.985,19 | 13.985,19 | `-1,2107` | `-1,1040` |
| `TR-04` | Ağrı | 11.331,94 | 11.331,94 | `-1,1545` | `-1,4879` |
| `TR-05` | Amasya | 5.631,77 | 5.631,77 | `-1,1454` | `-1,2725` |
| `TR-06` | Ankara | 25.647,89 | 25.647,89 | `-1,7056` | `-1,8094` |
| `TR-07` | Antalya | 20.328,26 | 19.513,60 | `-1,2937` | `-2,8794` |
| `TR-08` | Artvin | 7.368,66 | 7.337,94 | `-1,0037` | `-1,2725` |
| `TR-09` | Aydın | 8.090,08 | 7.894,27 | `-0,5900` | `-0,6201` |
| `TR-10` | Balıkesir | 14.571,59 | 14.031,58 | `-1,0668` | `-1,2725` |

---

## 2. 115 HydroBASINS EU L6 Araştırma Alt Havzası Örneklem Çıktıları (Aralık 2025 SSMI-12)

> `not_official_25_sygm_basins = true` (Resmî 25 SYGM havzası yerine geçmez)

| HYBAS ID | Hedef Alan (`km²`) | Geçerli Alan (`km²`) | `CELL_INDEX_AREA_WEIGHTED` | `AGGREGATED_SOIL_MOISTURE_INDEX` |
|---|---:|---:|---:|---:|
| `2060000360` | 269,50 | 265,14 | `-2,8794` | `-2,8794` |
| `2060001220` | 5.632,71 | 5.609,81 | `-2,8794` | `-2,8794` |
| `2060001230` | 1.575,88 | 1.328,47 | `-2,8794` | `-2,8794` |
| `2060001320` | 884,20 | 613,00 | `-2,4148` | `-2,8794` |
| `2060001360` | 21.258,06 | 21.167,73 | `-1,8852` | `-2,8794` |
| `2060001370` | 865,16 | 702,26 | `-1,2599` | `-1,2725` |
| `2060001450` | 20.755,64 | 20.729,39 | `-1,3499` | `-1,8094` |
| `2060001460` | 6.767,78 | 6.463,15 | `-1,5744` | `-1,8094` |
