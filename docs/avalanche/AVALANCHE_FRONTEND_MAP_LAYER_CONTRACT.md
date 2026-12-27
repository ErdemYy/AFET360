# AFET360 — Çığ Modülü Frontend Harita Katmanı Sözleşmesi (`AVALANCHE_FRONTEND_MAP_LAYER_CONTRACT`)

**Tarih:** 27 Aralık 2026 · **Kural:** Sahte risk haritası, uydurma poligon veya hardcoded çalışma verisi kesinlikle yasaktır. Gerçek geometri endpoint'i bulunmayan katmanlar açıkça `METADATA_ONLY` veya `NOT_AVAILABLE` olarak işaretlenir.

## 12 Harita Katmanı API Desteği Denetimi

| # | Harita Katmanı | API Desteği | Gerçek Endpoint | Geometri / CRS / Kapsam | Zorunlu Bilimsel Uyarı |
| --- | --- | --- | --- | --- | --- |
| 1 | **81 İl Sınırı** | `GEOMETRY_ENDPOINT_AVAILABLE` | `/api/v1/avalanche/geography/provinces` ve `/geography/provinces/{province_id}/geometry` | `GeoJSON` / `EPSG:4326` (`81` il, `780.043,46 km²`) | geoBoundaries CC-BY-4.0 araştırma çerçevesi |
| 2 | **Değerlendirilmiş Arazi Kapsamı** | `GEOMETRY_AND_TILE_CATALOG` | `/api/v1/avalanche/terrain/tiles`, `/api/v1/avalanche/terrain/province-summaries` | `19/118` DEM paftası (`%17,79` DEM, `%14,48` tam fiziksel destek) | Yalnız `TERRAIN_RESEARCH_CANDIDATE_ONLY` |
| 3 | **Eksik Arazi Kapsamı (`UNASSESSED`)** | `PROVINCE_STATUS_AVAILABLE` | `/api/v1/avalanche/terrain/province-summaries?assessment_status=DATA_INSUFFICIENT_UNASSESSED` | `%85,52` (`667.089,48 km²`) değerlendirilmemiş alan | **Nötr gri/tarama**; asla yeşil/güvenli değil |
| 4 | **Tarihsel Olay Geometrileri** | `POINT_CENTROID_ONLY` | `/api/v1/avalanche/events`, `/api/v1/avalanche/events/{event_id}/geometry` | `7` `SETTLEMENT_CENTROID`, `4` `ADMIN_PROVINCE_ONLY`, `0` başlangıç/yayılım poligonu | Kesin başlangıç noktası olarak çizilmez |
| 5 | **Konumsal Belirsizlik Halkası** | `METADATA_UNCERTAINTY_FIELD` | `/api/v1/avalanche/events/{event_id}` (`location_uncertainty_m`, `geometry_type`) | `7 LOCATION_UNCERTAIN`, `4 MISSING_LOCATION` | Belirsizlik yarıçapı/rozeti zorunlu |
| 6 | **Kar Örtüsü (ERA5 & Optik Pilotlar)** | `METADATA_ONLY` (raster karo servisi yok) | `/api/v1/avalanche/snow/satellite-scenes`, `/api/v1/avalanche/snow/era5-climatology` | `36` sahne + `444` ay ERA5-Land (`~9 km`); yerel GeoTIFF'ler DB `BYTEA` değil | `observed_snow_cover_is_avalanche_probability=false` |
| 7 | **Potansiyel Başlangıç Alanları (PRA)** | `GEOMETRY_ENDPOINT_AVAILABLE` | `/api/v1/avalanche/susceptibility/pra-candidates` (`bbox`, `pilot_id`) | `643` kesin raster-poligonize aday (`535` iç, `108` `BOUNDARY_CENSORED`, `2.602` iç delik) | `PRA_IS_RESEARCH_CANDIDATE_ONLY` |
| 8 | **Potansiyel Güzergâhlar (D8 DEM)** | `GEOMETRY_ENDPOINT_AVAILABLE` | `/api/v1/avalanche/runout/paths` (`pilot_id`, `bbox`) | `643` sıkı aşağı yönlü D8 güzergâhı (`632` β-noktası) | Tek tohum tüm PRA'yı temsil etmez (`single_seed=false`) |
| 9 | **Dört Ayrı Ulaşım Açısı Senaryosu** | `GEOMETRY_ENDPOINT_AVAILABLE` | `/api/v1/avalanche/runout/envelopes?scenario_id=...` | `ANGLE_28_RESEARCH`, `ANGLE_24_RESEARCH`, `ANGLE_20_RESEARCH`, `ANGLE_18_RESEARCH` (`%0,0886` pilot AOI) | 4 senaryo ayrı seçilebilir; `DYNAMIC_SOLVER_NOT_RUN`, `official_avalanche_hazard_zone=false` |
| 10 | **OSM Envanteri (6 Pilot)** | `GEOMETRY_ENDPOINT_AVAILABLE` | `/api/v1/avalanche/exposure/{buildings,roads,settlements,infrastructure}` (`bbox`) | `%0,1718` (`1.340,04 km²`) sorgu kapsamı, ODbL-1.0 | `QUERY_SUCCESS_NO_MAPPED_ASSETS` (Hakkâri `0` bina) uyarısı |
| 11 | **Maruziyet Kesişimleri** | `GEOMETRY_AND_SUMMARY_AVAILABLE` | `/api/v1/avalanche/exposure/{buildings,roads,settlements,infrastructure,scenario-comparison}` | Senaryo bazlı benzersiz varlık kesişimleri (`0–32` bina, `7,58–55,68 km` yüzey yolu) | `EXPOSURE_RESEARCH_OVERLAY_ONLY`; can kaybı/hasar tahmini değil |
| 12 | **Veri Kapsamı (3 Ayrı Payda)** | `COVERAGE_ENDPOINT_AVAILABLE` | `/api/v1/avalanche/exposure/coverage`, `/api/v1/avalanche/geography/coverage` | AV-4R `%14,48` vs AV-6R `%0,0886` vs AV-7 `%0,1718` | Üç payda kesinlikle ayrı lejandda gösterilir |
