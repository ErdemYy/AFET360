# AFET360 — Kuraklık Frontend Harita Katmanı Sözleşmesi

| layer_id | endpoint | geometry_type | native_resolution | valid_data_period | baseline_id | unit | scientific_status |
|---|---|---|---|---|---|---|---|
| `tr_provinces_81` | `/api/v1/drought/geography/provinces` | Polygon | Admin-1 | 1991–2025 | N/A | km² | `VERIFIED` |
| `tr_hydrobasins_l6_115` | `/api/v1/drought/geography/basins` | Polygon | HydroBASINS L6 | 1991–2025 | N/A | km² | `RESEARCH_NOT_25_SYGM` |
| `drought_spi_v2` | `/api/v1/drought/spi/provinces` | Polygon/Grid | 0,10° | 1991–2025 | `SPI_V2` | z-score | `VERIFIED_RESEARCH` |
| `drought_spei_v2` | `/api/v1/drought/spei/provinces` | Polygon/Grid | 0,10° | 1991–2025 | `SPEI_V2` | z-score | `VERIFIED_RESEARCH` |
| `drought_ssmi_v2` | `/api/v1/drought/soil-moisture/provinces` | Polygon/Grid | 0,10° | 1991–2025 | `SSMI_V2` | z-score | `VERIFIED_RESEARCH` |
| `drought_sri_v3` | `/api/v1/drought/hydrological/provinces` | Polygon/Grid | 0,10° | 1991–2025 | `SRI_V3` | z-score | `VERIFIED_RESEARCH` |
| `drought_compound_v2` | `/api/v1/drought/compound/provinces` | Polygon | 0,10° | 1991–2025 | `DR7R_V2` | % area | `VERIFIED_RESEARCH` |
| `modis_vhi_pilot_5` | `/api/v1/drought/vegetation/vhi` | BBOX Pilot | 500m/1km | 2001–2025 | `MODIS_2001_2020` | 0–100 | `PILOT_NOT_NATIONAL` |
| `jrc_gsw_5_rois` | `/api/v1/drought/hydrological/surface-water` | ROI Summary | 30m | 1984–2021 | `JRC_V2` | km² | `HISTORICAL_FOOTPRINT_ONLY` |
