# AFET360 — DROUGHT-3 Mekânsal Aggregation (81 İl & 115 HydroBASINS EU L6) Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Mekânsal Katmanlar:** 81 İl (`81_PROVINCES_REUSED`) + 115 HydroBASINS EU L6 Araştırma Alt Havzası (`not_official_25_sygm_basins = true`)  
**Aggregation Yöntemleri (DROUGHT-3R'de ayrıştırıldı):** `CELL_SPEI_AREA_WEIGHTED_SUMMARY` ve `AGGREGATED_WATER_BALANCE_SPEI` (her ikisi ayrı ayrı hesaplanır; aşağıdaki tablo V1 `AGGREGATED_WATER_BALANCE_SPEI` özetidir, V2 ikili kıyası `DROUGHT_3R_SCIENTIFIC_CONTRACT_QA_REPORT.md` içindedir)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Kapsam ve Çift Payda Koruması

- **81 İl:** 81/81 ilin tamamı için 444 aylık SPEI-12 alan ağırlıklı özetleri hesaplandı (`province_count = 81`).
- **115 HydroBASINS EU L6 Alt Havzası:** 115/115 araştırma alt havzası için 444 aylık SPEI-12 özetleri hesaplandı (`basin_count = 115`). Resmî 25 SYGM havza geometrisi kamuya açık doğrulanmış poligon olarak mevcut olmadığından sahte resmî katman üretilmemiştir.
- **Yöntem Ayrımı:** Hücre bazlı alan ağırlıklı SPEI ortalaması (`CELL_SPEI_AREA_WEIGHTED_SUMMARY`) ile önce yağış/ET0'ı toplayıp sonra SPEI hesaplama (`AGGREGATED_WATER_BALANCE_SPEI`) farklı bilimsel niceliklerdir ve API/veritabanı katmanında karıştırılmaz.

---

## 2. İl Bazlı Örneklem Çıktıları (Aralık 2025 SPEI-12 ve 2021–2025 Minimum SPEI-12)

| İl Kodu | İl Adı | Aralık 2025 SPEI-12 | 2021–2025 Min SPEI-12 |
|---|---|---:|---:|
| `TR-01` | Adana | `-2,3395` | `-2,3395` |
| `TR-02` | Adıyaman | `-2,2396` | `-2,2396` |
| `TR-03` | Afyonkarahisar | `-1,8370` | `-1,9671` |
| `TR-04` | Ağrı | `-1,7092` | `-2,3196` |
| `TR-05` | Amasya | `-1,7007` | `-2,1946` |
| `TR-07` | Antalya | `-2,1332` | `-2,1332` |
| `TR-08` | Artvin | `-0,8706` | `-3,3465` |
| `TR-09` | Aydın | `-1,7258` | `-2,5743` |

---

## 3. HydroBASINS EU L6 Alt Havza Örneklem Çıktıları (Aralık 2025 SPEI-12)

| HYBAS ID | Aralık 2025 SPEI-12 | Not |
|---|---:|---|
| `2060000360` | `-2,2044` | Araştırma alt havzası (`HYDROBASINS_EU_L6`) |
| `2060001220` | `-2,6408` | Araştırma alt havzası (`HYDROBASINS_EU_L6`) |
| `2060001230` | `-2,4514` | Araştırma alt havzası (`HYDROBASINS_EU_L6`) |
| `2060001320` | `-2,1095` | Araştırma alt havzası (`HYDROBASINS_EU_L6`) |
| `2060001360` | `-2,3985` | Araştırma alt havzası (`HYDROBASINS_EU_L6`) |
| `2060001370` | `-2,4587` | Araştırma alt havzası (`HYDROBASINS_EU_L6`) |
| `2060001450` | `-2,2871` | Araştırma alt havzası (`HYDROBASINS_EU_L6`) |
| `2060001460` | `-1,9844` | Araştırma alt havzası (`HYDROBASINS_EU_L6`) |
