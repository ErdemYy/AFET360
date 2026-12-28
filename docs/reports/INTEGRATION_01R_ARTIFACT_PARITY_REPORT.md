# AFET360 — INTEGRATION-01R Gerçek Arşiv Keşfi ve 742-Endpoint API Parity Raporu

**Tarih:** 28 Aralık 2026  
**Uygulama:** Tekil FastAPI (`apps/api/afet360_api/main.py`) · **`742` GET endpoint** (`0` çakışma, `0` mutasyon endpoint'i)  
**Çalışma Zamanı Rolü:** En az yetkili salt okunur `afet360_app` (`SELECT`-only) → `127.0.0.1:55492/afet360_test_int01r`.

---

## 1. Genişletilmiş Gerçek Arşiv Envanteri (Salt Okunur Keşif)

Yedi afet çalışma ağacında (Wildfire Kaggle/Drive hariç) `.local/research/` ve `AFET360/.local/landslide/` altında toplam **1.444+ gerçek bilimsel dosya (~6,29 GiB)** salt okunur keşfedilmiştir:

| Dosya Formatı | Dosya Sayısı | Toplam Boyut (MiB) | Artifact Sınıfı | PostGIS Aktarım Politikası |
| --- | ---: | ---: | --- | --- |
| `.tif` (COG / DEM / WorldCover / WorldPop / ESHM20 / SoilGrids) | 386 | 4.357,36 | `RASTER` | Yalnız metadata/URI/SHA-256 (0 BYTEA) |
| `.npz` (SPI/SPEI/SSMI/SRI/MODIS parametre ve grid serileri) | 92 | 547,74 | `FITTED_PARAMETER` / `SCIENTIFIC_RESULT` | Özet + referans (ham 3B grid BYTEA yasak) |
| `.nc` (ERA5-Land aylık/saatlik NetCDF) | 58 | 489,75 | `OBSERVATION` | Özet/istasyon eşleşmesi (ham NetCDF diskte) |
| `.grib2` (NOAA GFS / 31-üyeli GEFS) | 464 | 221,92 | `OBSERVATION` | MET-9R doğrulama özeti (ham GRIB2 diskte) |
| `.ndjson` (Earthquake tarihsel kataloglar) | 4 | 203,78 | `OBSERVATION` | Tam aktarım (`339.019` satır `science.*`) |
| `.geojson` / `.shp` / `.gpkg` | 75 | 135,96 | `GEOMETRY` | Aktif lisanslı geometriler (`GEM GAF`, `HydroBASINS`, `TS-1R`) |
| `.csv` (GHCN-Daily / ISD / DFO*) | 75 | 119,76 | `OBSERVATION` | GHCN/ISD açık; DFO lisans karantinasında |
| `.json` (Manifest, özet, katalog, doğrulama) | 255 | 81,22 | `METADATA` / `SCIENTIFIC_RESULT` | Sözleşme doğrulamalı tablo aktarımı |

### Kritik "Eksik" İki Artifact'ın Gerçek Konum Denetimi
1. **`earthquake_eshm20_hazard_manifest`:** INTEGRATION-01'de aranan `AFET360-Earthquake/.local/research/earthquake/eshm20/manifest.json` yolu mevcut değildir; gerçek ESHM20 sayısal arşivi **`AFET360-Earthquake/.local/research/earthquake/hazard/eshm20-v2021/eshm20_numerical_bundle.json`** (`2.792.357 B`) + `8` COG + `4` ham harita + `30` tehlike eğrisi JSON dosyası olarak keşfedilmiş, kayıt defterine eklenmiş ve `science.earthquake_hazard_research_records` tablosuna aktarılmıştır.
2. **`landslide_ls3_terrain_summary`:** `AFET360-Landslide-LS3/.local/research/landslide/ls3/ls3r_terrain_summary.json` dosyası hiçbir Landslide worktree'sinde yoktur ve **uydurulmamıştır** (`ARTIFACT_NOT_FOUND` olarak kayıtlıdır). Buna karşılık gerçek LS-3 ve LS-4 arşivleri **`AFET360/.local/landslide/`** altında keşfedilmiştir: `terrain/manifests/rize_pilot_pipeline_manifest.json` (`29.770 B`), `terrain/processed/rize_ebs_pilot_v1/rize_pilot_footprint_enrichment_v1.json` (`2.300.847 B`), `rize_pilot_slope_units_v1.geojson` (`28.360.467 B`) ve `triggers/manifests/ls4_meteorological_manifest.json` (`21.581 B`) — tümü kayıt defterine eklenmiş ve `landslide.*` şemasına aktarılmıştır.

---

## 2. 742-Endpoint Canlı API Doluluk ve Parity Doğrulaması (`afet360_app`)

Salt `HTTP 200` dönmesi veri doluluğu sayılmamıştır; her yanıt gerçek DB verisi (`POPULATED`), boş DB (`EMPTY`) ve statik sözleşme/sicil (`METADATA_ONLY`) olarak ayrıştırılmıştır (`scripts/integration01r_api_parity_audit.py`, `11,67 s`):

| Modül | Toplam GET | Statik GET | Parametreli `{id}` | Gerçek Dolu (`POPULATED`) | Gerçek Boş (`EMPTY`) | `METADATA_ONLY` | `404` | `422` | `503` | `500` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Tsunami** | 60 | 60 | 0 | **36** | 24 | 0 | 0 | 0 | **0** | **0** |
| **Earthquake** | 82 | 57 | 25 | **20** | 5 | 32 | **0** *(önce 7)* | 0 | **0** | **0** |
| **Drought** | 190 | 182 | 8 | **18** | 164 | 0 | 0 | 0 | **0** | **0** |
| **Avalanche** | 138 | 131 | 7 | **11** | 120 | 0 | 0 | 0 | **0** | **0** |
| **Meteorology** | 140 | 121 | 19 | **11** | 96 | 14 | 0 | 0 | **0** | **0** |
| **Core Platform** | 50 | 34 | 16 | **6** | 11 | 10 | 1 | 6 | **0** | **0** |
| **Integration** | 5 | 5 | 0 | **2** | 0 | 3 | 0 | 0 | **0** | **0** |
| **Flood** | 32 | 20 | 12 | 0* | 1 | 19 | 0 | 0 | **0** | **0** |
| **Landslide** | 45 | 32 | 13 | 0* | 0 | 32 | 0 | 0 | **0** | **0** |
| **TOPLAM** | **742** | **642** | **100** | **104** | **421** | **110** | **1** | **6** | **0** | **0** |

*\*Not: Flood (`241` DB satırı) ve Landslide (`1.236` DB satırı) statik endpoint'leri manifest/sicil sözleşmesi biçiminde yanıt döndüğü için otomatik sınıflandırıcıda `METADATA_ONLY` altında sayılmıştır; veritabanında gerçek satırlar mevcuttur ve parametreli Landslide `/api/v1/landslide/episodes/{episode_id}` (`6/9` HTTP 200) ile Earthquake `/api/v1/earthquakes/aftershocks/sequences/{sequence_id}` (`4/10` HTTP 200) gerçek DB kayıtlarıyla doğrulanmıştır.*

### Parametreli Endpoint Örnek Testleri (Gerçek DB Kayıtlarıyla)
- **Earthquake:** `10` örnek yol test edildi — `4` HTTP `200` (`/sequences/{id}`, `/members`), `6` dürüst `404` (ilgili alt-seri tablosu boş olanlar), `0` `5xx`.
- **Landslide:** `9` örnek yol test edildi — `6` HTTP `200` (`/episodes/{episode_id}`, `/antecedent-factors`, `/temporal-evidence`, `/weather`), `0` `5xx`.
- **Avalanche:** `5` örnek yol test edildi — `5` HTTP `200`, `0` `5xx`.
- **Meteorology:** `10` örnek yol test edildi — `6` HTTP `200`, `4` dürüst `404`, `0` `5xx`.
- **Drought / Flood:** Örnek `{basin_id}` / `{event_id}` yollarında boş alt-tablolar dürüst `404` veya `EMPTY` (`200`) döndü; `0` `5xx`.
- **Kapalı DB Gerçek 503 Koruması:** `test_integration_endpoints_metadata_and_genuine_503` kapalı portta gerçek `HTTP 503` döndürmeye devam eder.
