# AFET360 — MODEL-03D: Gerçek Sel/Taşkın Veri Edinimi Raporu

- **Tarih:** 1 Ocak 2027
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74 · checkpoint `5e37b45b96ae60e7387d5195be76a1c35afad49d` sonrası)
- **Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `validated_inundation_prediction=false` · `lightgbm_blocked=true`
- **Paralel Çalışma İzolasyonu:** Aktif PowerShell ERA5 `run-loop` (lease/checkpoint/defter) ve aktif Kaggle `WF-P1R` (notebook/source bundle/Drive/model çıktıları) ile önceki 8 afet araştırma çıktısı ve `DR-P2` değiştirilmeden korunmuştur.

---

## 1. Yeniden Kullanılan Mevcut Arşivler (`0 B` Tekrar İndirme)

`FL-0..FL-3R` ve `MODEL-02R-FL` salt okunur arşivleri yeniden kullanılmıştır:
- **HydroSHEDS Hidrografya (`FL-1`):** `81` il (`780.043,46 km²`), `239` HydroBASINS L6, `2.416` HydroBASINS L8, `49.900` HydroRIVERS akarsu kolu (`226.429,07 km`), `4` FL-1 pilot havzası, `28` türetilmiş 30 m DSM arazi katmanı (HAND/TWI/akış birikimi).
- **Ortak Ulusal Veri Katmanları:** `114/118` doğrulanmış Copernicus DEM GLO-30 paftası, `DR-2R..DR-7R` aylık ERA5-Land yağış/toprak nemi/SPI/SPEI/SSMI, `MET-3` mevcut doğrulanmış günlük ERA5 (`1991` + `1992 Tmax`).
- **Yeni ham VIIRS / DEM / GFS indirmesi:** **`0 B`**.

---

## 2. Gerçek Yeni Veri Edinimi Özeti (`24,0952 MiB <= 50 MiB` Bütçe)

| Kaynak | Erişim / Lisans | Transfer | Durum | Kalıcı Çıktı / SHA-256 |
| --- | --- | ---: | --- | --- |
| **Copernicus EWDS (`cems-glofas-historical`)** | `DOI: 10.24381/cds.a4fdd6b9` · `CEMS Floods Licence` | `17.919 B` (katalog + form + auth probu) | **`HTTP 403 POLICY_ACCEPTANCE_REQUIRED`** | Kullanıcı onayı gerekli: `https://ewds.climate.copernicus.eu/licences/terms-of-use-cems` |
| **GloFAS v4 Pilot Smoke (Open-Meteo Flood API)** | `CC-BY-4.0` · Copernicus CEMS GloFAS v4 (`0,05°` LISFLOOD) | `1.835.505 B` (`1,7505 MiB`) | **`VERIFIED_COMPLETE`** (`4/4` pilot, `1997–2025`, `10.592` geçerli gün/pilot) | `glofas_v4_pilot_smoke.npz` (`132.586 B`) · SHA-256 `194950af531271655c20a39b0359922d27629c2469296abdd2b7459c81620324` |
| **Copernicus EMS Rapid Mapping Tam Tarama** | `Copernicus EMS Open Data` | `798.287 B` (`1.075` aktivasyon + `4` detay) | **`VERIFIED_COMPLETE`** (`4` Türkiye/sınır aşan taşkın aktivasyonu) | `cems_turkey_flood_inventory_v2.json` |
| **CEMS `EMSR868` `AOI01` (Orestiada / Meriç)** | `Copernicus EMS Open Data` | `9.617.391 B` (`9,1719 MiB`) | **`VERIFIED_DOWNLOAD`** (`46` dosya, `175` taşkın poligonu, `891,1874 km²` AOI) | SHA-256 `68fb9b9f5da7b64ea1e6f2df9ec10c15da1412278f4fa6cd452315988a69b406` |
| **CEMS `EMSR868` `AOI02` (Feres / Meriç)** | `Copernicus EMS Open Data` | `12.996.526 B` (`12,3944 MiB`) | **`VERIFIED_DOWNLOAD`** (`46` dosya, `608` taşkın poligonu, `746,5415 km²` AOI) | SHA-256 `17d16ed74443501dcfaf25730bcebaf2ee505bb333110858428ddfce92bff321` |
| **Toplam MODEL-03D Transferi** | `28` HTTP isteği | **`25.265.628 B` (`24,0952 MiB`)** | **Bütçe İçinde** (`<= 50 MiB`; ilk smoke `1,7676 MiB <= 10 MiB`) | Manifest: `.local/research/model02/flood_model03d/model03d_manifest.json` |

---

## 3. Bilimsel ve Hukuki Sınırlar

- **Kısıtlı Kurumsal Kaynaklar:** DSİ Akım Gözlem İstasyonları (AGİ), AFAD resmî taşkın arşivi ve MGM istasyon verileri için erişim/izin kapıları korunmuştur; yetkisiz çekim yapılmamıştır.
- **DFO Lisans ve Geometri Engeli:** Önceki `61` DFO kaydının (`CC-BY-4.0` vs `CC0-1.0` lisans belirsizliği ve `COARSE_REGION_POLYGON` geometrisi) engeli korunmuştur.
- **GloFAS Reanaliz ≠ DSİ İstasyon Gözlemi:** GloFAS v4 çıktıları `HYDROLOGICAL_MODEL_REANALYSIS_NOT_GAUGE_OBSERVATION` sınıfındadır; bağımsız yer gözlemi veya gerçek taşkın etiketi olarak kullanılamaz.
