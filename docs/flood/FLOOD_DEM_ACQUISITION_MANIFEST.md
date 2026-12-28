# AFET360 — Pilot DEM Edinim Manifesti (Copernicus DEM GLO-30)

**Tarih:** 14 Aralık 2026  
**Ürün:** `Copernicus DEM GLO-30 Public COG` (`2023_1`, AWS Open Data anonim HTTPS)  
**Yüzey Tipi:** **DSM (Digital Surface Model — çıplak yeryüzü DTM veya nehir batimetrisi değildir)**  
**Doğal Çözünürlük:** 1 yay-saniye (~30 m) · **Yatay Datum:** `EPSG:4326` → Pilot Metrik UTM (`EPSG:32635`/`32636`) · **Dikey Datum:** `EGM2008`  
**Lisans:** `Copernicus DEM Licence`

## Edinilen ve SHA-256 Doğrulanan 6 Ham GLO-30 Paftası (`.local/research/flood/fl1/raw/`, Git Dışı)

| Pafta ID | İlgili Pilot | Boyut (Bayt) | Boyut (MiB) | SHA-256 Durumu |
| --- | --- | --- | --- | --- |
| `Copernicus_DSM_COG_10_N41_00_E034_00_DEM.tif` | Pilot 1 — Batı Karadeniz (Bozkurt/Ezine) | `41.949.192` | `40,01` | Doğrulandı |
| `Copernicus_DSM_COG_10_N41_00_E026_00_DEM.tif` | Pilot 2 — Meriç–Ergene (Edirne) | `46.590.021` | `44,43` | Doğrulandı |
| `Copernicus_DSM_COG_10_N36_00_E030_00_DEM.tif` | Pilot 3 — Batı Akdeniz (Antalya Aksu) | `20.966.560` | `20,00` | Doğrulandı |
| `Copernicus_DSM_COG_10_N37_00_E030_00_DEM.tif` | Pilot 3 — Batı Akdeniz (Antalya memba) | `40.733.938` | `38,85` | Doğrulandı |
| `Copernicus_DSM_COG_10_N36_00_E035_00_DEM.tif` | Pilot 4 — Seyhan Aşağı (Çukurova Holdout) | `18.670.924` | `17,81` | Doğrulandı |
| `Copernicus_DSM_COG_10_N37_00_E035_00_DEM.tif` | Pilot 4 — Seyhan Aşağı (memba) | `44.305.648` | `42,25` | Doğrulandı |

> **Bölgesel Yeniden Kullanım:** Muğla'nın 6 doğrulanmış GLO-30 paftası (`N36E027..N37E029`, `175,1 MiB`) mevcut `AFET360/.local/terrain/raw/` arşivinde salt okunur olarak korunduğu için yeniden indirilmemiş ve kopyalanmamıştır. Ulusal tam 105 paftalık indirme FL-1 bütçesi gereği yapılmamıştır.
> **Türev Manifesti:** `28/28` türev GeoTIFF dosyası `.local/research/flood/fl1/terrain_assets_manifest.json` içinde SHA-256 ile doğrulanmıştır (`verify-manifests` PASS).
