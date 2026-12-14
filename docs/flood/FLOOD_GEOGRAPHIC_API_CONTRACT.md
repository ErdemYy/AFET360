# AFET360 — FL-1 Salt Okunur Coğrafi API Sözleşmesi (`/api/v1/flood/*`)

**Tarih:** 14 Aralık 2026  
**Uygulama:** `apps/api/afet360_api/flood/routes.py` (`apps/api/afet360_api/main.py` üzerinde kayıtlı)

## Uygulanan 14 Salt Okunur Uç Nokta (Tümü Canlı Smoke Testle Doğrulandı)

| # | Uç Nokta | Döndürdüğü Gerçek Veri / Yetenek | Sınır & Güvenlik |
| --- | --- | --- | --- |
| 1 | `GET /api/v1/flood/capabilities` | 8 bilimsel yeteneğin fail-closed statüsü (`PARTIAL` / `NOT_AVAILABLE`) | `is_official_warning: false` |
| 2 | `GET /api/v1/flood/geography/overview` | Ulusal FL-1 özet metrikleri (`81` il, `25` resmî havza, `239`/`2.416` HydroBASINS, `49.900` akarsu) | Mutlak yerel yol yok |
| 3 | `GET /api/v1/flood/geography/provinces` | 81 il metadata, `bbox`, geodezik & `EPSG:3035` alan | `limit<=200`, `bbox` alan sınırı |
| 4 | `GET /api/v1/flood/geography/provinces/{province_id}` | Tekil il detayı (`tr-prov-01`..`81`) | Bulunamazsa `404` |
| 5 | `GET /api/v1/flood/geography/basins` | 25 resmî SYGM havza metadata kaydı (`OFFICIAL_METADATA_ONLY`) | `limit<=200` |
| 6 | `GET /api/v1/flood/geography/basins/{basin_id}` | Tekil resmî havza metadata kaydı (`tr-basin-01`..`25`) | Bulunamazsa `404` |
| 7 | `GET /api/v1/flood/geography/subbasins` | 239 HydroBASINS L6 (veya `level=8`) havza kaydı | `bbox` + `official_basin_code` filtresi |
| 8 | `GET /api/v1/flood/geography/catchments` | 2.416 HydroBASINS L8 alt havza / su toplama kaydı | `limit<=200`, `bbox` |
| 9 | `GET /api/v1/flood/geography/river-reaches` | 12.425 ana akarsu kolu (`Strahler>=3`) | `min_strahler`, `bbox`, `limit<=200` |
| 10 | `GET /api/v1/flood/geography/crosswalk` | 438 `EPSG:3035` il–havza kesişim bağlantısı | `province_code`, `hybas_id`, `exclude_slivers` |
| 11 | `GET /api/v1/flood/geography/pilot-areas` | 4 dondurulmuş pilot havza (`pilot-04-lower-seyhan` `holdout_protected=true`) | Sabit sözleşme |
| 12 | `GET /api/v1/flood/terrain/assets` | 28 doğrulanmış pilot arazi GeoTIFF varlık kaydı | `pilot_id`, `asset_role`, sıfır mutlak yol |
| 13 | `GET /api/v1/flood/terrain/assets/{asset_id}` | Tekil arazi varlık detayı ve HAND/TWI istatistikleri | Bulunamazsa `404` |
| 14 | `GET /api/v1/flood/map/layers` | 4 Codex-uyumlu harita katman sözleşmesi | Kaynak vs. gösterim geometrisi ayrı |

> **Henüz `NOT_AVAILABLE` Olan Yetenekler:** `historical_flood_catalog` (FL-2), `flood_susceptibility_model` (FL-5), `hydrological_discharge_forecast` (FL-6), `hydraulic_2d_inundation_scenarios` (pilot senaryo).
