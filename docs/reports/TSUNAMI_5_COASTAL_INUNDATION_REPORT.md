# AFET360 — TSUNAMI-5 Kıyı Taşkını Araştırması ve Hidrolik Bağlantılı Tarama Raporu (`TSUNAMI_5_COASTAL_INUNDATION_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Faz:** `TSUNAMI-5` · **Fiziksel Taşkın Modeli Statüsü:** **`INUNDATION_MODEL_BLOCKED_INPUTS`**
**Bilimsel Statü:** `MODEL_NOT_TRAINED` · `validated_inundation_prediction=false` · `official_tsunami_hazard_zone=false` · `official_evacuation_zone=false`

## 1. Fiziksel Kıyı Taşkını Yeterlilik Kapıları (4/4 Engel — Fail-Closed)

1. `verified_vertical_datum_transformation`: **ENGEL** — GEBCO (MSL), EMODnet (LAT) ve Copernicus GLO-30 (EGM2008) arasında doğrulanmış dönüşüm artifact'ı yoktur; birleşik topo-batimetri **üretilmemiştir**.
2. `bare_earth_coastal_lidar_dtm`: **ENGEL** — Copernicus GLO-30 bir 30 m **DSM**'dir (bina ve ağaç yüksekliği içerir), çıplak arazi LiDAR DTM değildir.
3. `high_resolution_nearshore_harbor_bathymetry`: **ENGEL** — Dar liman ve boğazlarda `INSUFFICIENT_NEARSHORE_OR_STRAIT_RESOLUTION`.
4. `nonlinear_wetting_drying_solver`: **ENGEL** — `DYNAMIC_SOLVER_NOT_RUN` (TSUNAMI-4 motoru lineer SWE'dir).

**Sonuç:** Fiziksel kıyı taşkını modellemesi dürüstçe **`INUNDATION_MODEL_BLOCKED_INPUTS`** olarak kaydedilmiştir.

## 2. Hidrolik Bağlantılı Kıyı Düşük Kot Taraması (Ayrı Ürün Sınıfı)

Ürün sınıfı: **`CONNECTED_LOW_ELEVATION_COASTAL_SCREENING_NOT_HYDRODYNAMIC_INUNDATION`** (`is_hydrodynamic_inundation_model=false`, `is_official_hazard_zone=false`, `is_official_evacuation_zone=false`, `dsm_bias_disclosed=true`).

Gerçek Copernicus DEM GLO-30 paftaları üzerinde 3 öncelikli pilotta 4 eşik (`+1/+2/+3/+5 m` EGM2008 DSM) için denizle 8-komşuluklu hidrolik bağlantı zorunlu kılınmış, denizle bağlantısı olmayan iç çukurlar kesin olarak **dışlanmıştır**:

| Pilot Kıyı | İl | +5 m Bağlantılı Düşük Kot (km²) | Dışlanan Bağlantısız İç Çukur (km²) | Akış Hızı |
| --- | --- | ---: | ---: | --- |
| `sigacik_seferihisar_izmir` | TR-35 | 5,7781 | 0,0323 | `NULL` (statik taramadan türetilmez) |
| `bodrum_peninsula_mugla` | TR-48 | 1,5053 | 0,0838 | `NULL` |
| `istanbul_marmara_yenikapi` | TR-34 | 1,7044 | 0,0959 | `NULL` |

## 3. Altyapı ve Bütçe

- **Ek Dış Transfer:** **`0 B`** · **Peak OS RSS:** **`90,59 MiB`** · **Süre:** `3,55 s` · **Master SHA-256:** `49ae95d73572567fb761d83554e57b716c9f85967418930cefbad9a22d1b5888`
- **Migration:** `ts_0007_ts5_coastal_inundation` (`44` tablo, `0 BYTEA`, SELECT-only) · **API:** **`48`** GET (`+4`) · **Frontend (`apps/web/`):** `0`.
