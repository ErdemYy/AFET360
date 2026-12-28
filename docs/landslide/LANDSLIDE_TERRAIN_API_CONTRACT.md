# AFET360 — LS-3 Arazi ve Hazırlayıcı Faktör API Sözleşmesi

**Tarih:** 2026-12-16  
**Ön ek:** `/api/v1/landslide`  
**Rol:** Salt okunur (`afet360_app`), metadata-only (sahte karo/değer yok; mutlak yerel dosya yolu ifşa edilmez)

## 1. LS-3 Yeni Uç Noktalar (9 Adet; Mevcut 25 LS-0..LS-2 Uç Noktası Korunur)

| Yöntem | Yol | DB Bağımlılığı | Açıklama |
|---|---|---|---|
| `GET` | `/api/v1/landslide/terrain/overview` | Hayır | Pilot kapsamı (`rize_ebs_pilot_v1`), DSM/DTM sınırı, CRS (`EPSG:32637`), `MODEL_NOT_TRAINED`, `negative_label_count=0` |
| `GET` | `/api/v1/landslide/terrain/factors` | Hayır | 15 statik arazi/hidroloji/toprak faktörünün matematiksel tanımı, işaret konvansiyonu, birim ve bilimsel sınırlamaları |
| `GET` | `/api/v1/landslide/terrain/assets` | Evet (503) | İzinli kaynaklara ait COG/GeoJSON/Manifest metadata kayıtları (`logical_artifact_name`, `sha256_digest`, `parent_hashes_json`, `limit<=100`) |
| `GET` | `/api/v1/landslide/terrain/assets/{asset_id}` | Evet (503/404) | Tekil arazi artefaktı provenance ve CRS/çözünürlük detayı |
| `GET` | `/api/v1/landslide/terrain/coverage` | Evet (503) | İşleme çalıştırmaları ve pilot DEM kapsamı (`national_90m_executed=false`) |
| `GET` | `/api/v1/landslide/terrain/quality` | Evet (503) | Sentetik yüzey ve gerçek pilot kalite kapı sonuçları (`PASS`, `CONFLICTS_FOUND`, `NOT_VALIDATED`) |
| `GET` | `/api/v1/landslide/terrain/slope-units` | Evet (503) | Sayfalamalı (`limit<=100`) ve `bbox` filtreli yamaç birimleri (`WATERSHED_DIVIDE_VALLEY_SIDE_HALF_BASIN`) |
| `GET` | `/api/v1/landslide/terrain/slope-units/{unit_id}` | Evet (503/404) | Tekil yamaç birimi geometrisi, eğim/bakı istatistikleri ve provenance |
| `GET` | `/api/v1/landslide/inventory/{record_id}/terrain` | Evet (503/404) | Tekil heyelan envanter kaydının arazi + native 250 m SoilGrids zenginleştirme öznitelikleri (`insufficient_pixel_support` dahil) |

## 2. Güvenlik ve Bilimsel Değişmezler

- Tüm yanıtlar `LandslideEnvelope(phase="LS-3", forecast_active=False, official_warning=False)` zarfı içindedir.
- `data_origin = 'SYNTHETIC'` ve `redistribution_eligible = FALSE` kaynaklar tüm sorgulardan dışlanır.
- Raster tile servisi şu aşamada **metadata-only** (`METADATA_ONLY_NO_LIVE_LANDSLIDE_TILE_SERVER`) olarak sunulur; sahte PNG karo üretilmez.
