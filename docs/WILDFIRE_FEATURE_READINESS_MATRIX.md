# AFET360 — 46 Özellik ve 7 Grup Bilimsel Hazırlık Matrisi (`WILDFIRE_FEATURE_READINESS_MATRIX`)

- **Donmuş Özellik Sözleşmesi:** `wf-4b-prep.features.v1` (`46` özellik, `7` grup — değişiklik yapılmadı, yeni özellik eklenmedi)
- **Mekânsal Grid Kimlikleri:** `229` primary (`10 km`, `EPSG:32635`) ve `813` sensitivity (`5 km`, `EPSG:32635`) = `1.042` hücre korundu.
- **Standart Durum Kodları:** `READY` · `PARTIAL` · `BLOCKED_VIIRS` · `BLOCKED_SCIENTIFIC_VALIDATION` · `OPTIONAL` · `NOT_APPLICABLE`

---

## 1. Kaynak ve Özellik Grubu Özet Matrisi

| Kaynak / Özellik Grubu | Özellik Sayısı | Retrospektif Hazırlık | Strict `as-of` Hazırlık | VIIRS Bağımlılığı |
| --- | ---: | --- | --- | --- |
| `TOPOGRAPHY` (`copernicus_dem_glo30_dsm`) | 7 | **`READY`** | **`READY`** | Bağımsız |
| `LAND_COVER` (`esa_worldcover_2021_v200`) | 7 | **`READY`** *(statik 2021 proxy)* | **`BLOCKED_SCIENTIFIC_VALIDATION`** *(2022-10-01Z öncesi)* | Bağımsız |
| `SEASONALITY` (`deterministic_calendar`) | 2 | **`READY`** | **`READY`** | Bağımsız |
| `METEOROLOGY` — Open-Meteo ERA5 (`0,25°`) | 14 | **`READY`** | **`NOT_APPLICABLE`** *(reanaliz)* | Bağımsız |
| `METEOROLOGY` — CDS ERA5-Land (`0,1°`, 2020Q4–2025) | 3 | **`READY`** *(23 tarihsel ay `OPTIONAL`)* | **`NOT_APPLICABLE`** *(reanaliz)* | Bağımsız |
| `METEOROLOGY` — NOAA GFS `0,25°` (Seçenek G1) | 2 | **`PARTIAL`** *(990/1826 gün G1 penceresi)* | **`BLOCKED_SCIENTIFIC_VALIDATION`** *(`strict_as_of=0`)* | Bağımsız |
| `VEGETATION` (`nasa_vnp13a1_v002`, 232 kompozit) | 6 | **`READY`** *(5 doğrudan + 1 `PARTIAL` split-fit erteli)* | **`BLOCKED_SCIENTIFIC_VALIDATION`** *(`pub_evidence=UNKNOWN`)* | Bağımsız |
| `HISTORICAL_THERMAL` (`firms_viirs_snpp_sp`) | 4 | **`BLOCKED_VIIRS`** *(kapsama defteri zorunlu)* | **`BLOCKED_VIIRS`** | **Bağımlı** |
| `OBSERVATION_COVERAGE` (`nasa_cmr_viirs_l2_catalog`) | 1 | **`BLOCKED_VIIRS`** | **`BLOCKED_VIIRS`** | **Bağımlı** |
| **Copernicus EFFIS** (bağımsız çapraz kontrol) | 0 | **`NOT_APPLICABLE`** *(girdi özelliği değil)* | **`NOT_APPLICABLE`** | Bağımsız |
| **Hedef Etiket (`OBSERVED_NEGATIVE` Kapısı)** | — | **`BLOCKED_VIIRS`** | **`BLOCKED_VIIRS`** | **Bağımlı** |

---

## 2. 46 Özelliğin Birebir Sözleşme ve Hazırlık Eşleştirmesi

| # | Feature Name | Group | Source | Temporal Window | Spatial Grid | Unit | Aggregation | Missing-Data Policy | As-Of Eligibility | VIIRS Dependency | Implementation Readiness |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `era5_t2m_mean_24h` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `24h` backward | `0.25°→10/5km` | `degC` | `backward_24h_mean` / bilinear | Null + `MissingReason`, no 0-fill | `false` (Reanalysis) | No | `READY` |
| 2 | `era5_t2m_max_24h` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `24h` backward | `0.25°→10/5km` | `degC` | `backward_24h_max` / bilinear | Null + `MissingReason`, no 0-fill | `false` (Reanalysis) | No | `READY` |
| 3 | `era5_rh2m_min_24h` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `24h` backward | `0.25°→10/5km` | `%` | `backward_24h_min` / bilinear | Null + `MissingReason`, no 0-fill | `false` (Reanalysis) | No | `READY` |
| 4 | `era5_d2m_mean_24h` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `24h` backward | `0.25°→10/5km` | `degC` | `backward_24h_mean` / bilinear | Null + `MissingReason`, no 0-fill | `false` (Reanalysis) | No | `READY` |
| 5 | `era5_u10_mean_24h` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `24h` backward | `0.25°→10/5km` | `m/s` | `backward_24h_vector_mean` / bilinear | Null + `MissingReason` | `false` (Reanalysis) | No | `READY` |
| 6 | `era5_v10_mean_24h` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `24h` backward | `0.25°→10/5km` | `m/s` | `backward_24h_vector_mean` / bilinear | Null + `MissingReason` | `false` (Reanalysis) | No | `READY` |
| 7 | `era5_wind_speed_mean_24h` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `24h` backward | `0.25°→10/5km` | `m/s` | `backward_24h_mean` / bilinear | Null + `MissingReason` | `false` (Reanalysis) | No | `READY` |
| 8 | `era5_precip_sum_24h` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `24h` backward | `0.25°→10/5km` | `mm` | `backward_24h_sum` / area-weighted | Null if incomplete, never 0-fill | `false` (Reanalysis) | No | `READY` |
| 9 | `era5_precip_sum_72h` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `72h` backward | `0.25°→10/5km` | `mm` | `backward_72h_sum` / area-weighted | Null if incomplete | `false` (Reanalysis) | No | `READY` |
| 10 | `era5_precip_sum_7d` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `168h` backward | `0.25°→10/5km` | `mm` | `backward_168h_sum` / area-weighted | Null if incomplete | `false` (Reanalysis) | No | `READY` |
| 11 | `era5_precip_sum_14d` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `336h` backward | `0.25°→10/5km` | `mm` | `backward_336h_sum` / area-weighted | Null if incomplete | `false` (Reanalysis) | No | `READY` |
| 12 | `era5_precip_sum_30d` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `720h` backward | `0.25°→10/5km` | `mm` | `backward_720h_sum` / area-weighted | Null if incomplete | `false` (Reanalysis) | No | `READY` |
| 13 | `era5_soil_moisture_mean_7d` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `168h` backward | `0.25°→10/5km` | `m3/m3` | `backward_168h_mean` / area-weighted | Null + `MissingReason` | `false` (Reanalysis) | No | `READY` |
| 14 | `era5_ssrd_mean_24h` | `METEOROLOGY` | `open_meteo_era5_reanalysis` | `24h` backward | `0.25°→10/5km` | `W/m2` | `backward_24h_mean` / area-weighted | Null + `MissingReason` | `false` (Reanalysis) | No | `READY` |
| 15 | `era5_land_t2m_mean_24h` | `METEOROLOGY` | `cds_era5_land_reanalysis` | `24h` backward | `0.1°→10/5km` | `degC` | `backward_24h_mean` / area-weighted | Null; never merge with Open-Meteo | `false` (Reanalysis) | No | `READY` |
| 16 | `era5_land_tp_sum_24h` | `METEOROLOGY` | `cds_era5_land_reanalysis` | `24h` backward | `0.1°→10/5km` | `mm` | `backward_24h_deaccumulated_sum` | Reject neg non-reset delta | `false` (Reanalysis) | No | `READY` |
| 17 | `era5_land_ssrd_mean_24h` | `METEOROLOGY` | `cds_era5_land_reanalysis` | `24h` backward | `0.1°→10/5km` | `W/m2` | `backward_24h_deaccumulated_mean` | Reject neg non-reset delta | `false` (Reanalysis) | No | `READY` |
| 18 | `gfs_t2m_lead_point` | `METEOROLOGY` | `noaa_gfs_0p25_archive` | `0h` (lead point) | `0.25°→10/5km` | `degC` | `lead_point_instantaneous` / bilinear | Block in strict-as-of w/o proof | `false` (`strict_as_of=0`) | No | `PARTIAL` (G1) / `BLOCKED_SCIENTIFIC_VALIDATION` (strict as-of) |
| 19 | `gfs_apcp_interval_sum` | `METEOROLOGY` | `noaa_gfs_0p25_archive` | `0h` (6h steps) | `0.25°→10/5km` | `mm` | `verified_forecast_interval_sum` | Null if any 6h step missing | `false` (`strict_as_of=0`) | No | `PARTIAL` (G1) / `BLOCKED_SCIENTIFIC_VALIDATION` (strict as-of) |
| 20 | `vnp13a1_ndvi_latest` | `VEGETATION` | `nasa_vnp13a1_v002` | `384h` (16d comp) | `500m→10/5km` | `dimensionless` | `latest_completed_composite_before_issue` | Reject fill/rank 8-9; no 0-fill | `false` (`pub=UNKNOWN`) | No | `READY` (retro) |
| 21 | `vnp13a1_evi_latest` | `VEGETATION` | `nasa_vnp13a1_v002` | `384h` (16d comp) | `500m→10/5km` | `dimensionless` | `latest_completed_composite_before_issue` | Reject fill/rank 8-9; no 0-fill | `false` (`pub=UNKNOWN`) | No | `READY` (retro) |
| 22 | `vnp13a1_ndvi_delta_prev` | `VEGETATION` | `nasa_vnp13a1_v002` | `768h` (2 comp) | `500m→10/5km` | `dimensionless` | `backward_composite_difference` | Null (`INSUFFICIENT_HISTORY`) | `false` (`pub=UNKNOWN`) | No | `READY` (retro) |
| 23 | `vnp13a1_ndvi_seasonal_anomaly` | `VEGETATION` | `nasa_vnp13a1_v002` | `384h` + train clim | `500m→10/5km` | `dimensionless` | `seasonal_reference_anomaly` | Train-split-only climatology fit | `false` (`pub=UNKNOWN`) | No | `PARTIAL` (deferred to train split fit) |
| 24 | `vnp13a1_veg_quality_fraction` | `VEGETATION` | `nasa_vnp13a1_v002` | `384h` (16d comp) | `500m→10/5km` | `fraction` | `latest_completed_composite_before_issue` | Null if composite absent | `false` (`pub=UNKNOWN`) | No | `READY` (retro) |
| 25 | `vnp13a1_obs_age_days` | `VEGETATION` | `nasa_vnp13a1_v002` | `0h` (elapsed) | `500m→10/5km` | `days` | `elapsed_days_since_composite_end` | Null if no prior; `<0` CRITICAL | `false` (`pub=UNKNOWN`) | No | `READY` (retro) |
| 26 | `dem_elevation_mean_m` | `TOPOGRAPHY` | `copernicus_dem_glo30_dsm` | Static (`0h`) | `30m→10/5km` | `m` | `static_invariant` / area-weighted | Null outside DEM land support | `true` (`STRICT_AS_OF_SAFE`) | No | `READY` |
| 27 | `dem_elevation_std_m` | `TOPOGRAPHY` | `copernicus_dem_glo30_dsm` | Static (`0h`) | `30m→10/5km` | `m` | `static_invariant` / area-weighted | Null if `valid_pixel_count < 2` | `true` (`STRICT_AS_OF_SAFE`) | No | `READY` |
| 28 | `dem_slope_mean_deg` | `TOPOGRAPHY` | `copernicus_dem_glo30_dsm` | Static (`0h`) | `30m→10/5km` | `deg` | `static_invariant` / area-weighted | Null outside DEM support | `true` (`STRICT_AS_OF_SAFE`) | No | `READY` |
| 29 | `dem_slope_p90_deg` | `TOPOGRAPHY` | `copernicus_dem_glo30_dsm` | Static (`0h`) | `30m→10/5km` | `deg` | `static_invariant` / area-weighted | Null outside DEM support | `true` (`STRICT_AS_OF_SAFE`) | No | `READY` |
| 30 | `dem_aspect_northness` | `TOPOGRAPHY` | `copernicus_dem_glo30_dsm` | Static (`0h`) | `30m→10/5km` | `dimensionless` | `static_invariant` / `CIRCULAR_SIN_COS` | Null on flat/NoData cells | `true` (`STRICT_AS_OF_SAFE`) | No | `READY` |
| 31 | `dem_aspect_eastness` | `TOPOGRAPHY` | `copernicus_dem_glo30_dsm` | Static (`0h`) | `30m→10/5km` | `dimensionless` | `static_invariant` / `CIRCULAR_SIN_COS` | Null on flat/NoData cells | `true` (`STRICT_AS_OF_SAFE`) | No | `READY` |
| 32 | `dem_valid_land_fraction` | `TOPOGRAPHY` | `copernicus_dem_glo30_dsm` | Static (`0h`) | `30m→10/5km` | `fraction` | `static_invariant` / zonal fraction | Null if geometry invalid | `true` (`STRICT_AS_OF_SAFE`) | No | `READY` |
| 33 | `wc2021_tree_cover_frac` | `LAND_COVER` | `esa_worldcover_2021_v200` | Static 2021 | `10m→10/5km` | `fraction` | `static_2021_proxy` / zonal fraction | Null outside raster support | `false` pre-2022-10-01Z | No | `READY` (retro proxy) |
| 34 | `wc2021_shrubland_frac` | `LAND_COVER` | `esa_worldcover_2021_v200` | Static 2021 | `10m→10/5km` | `fraction` | `static_2021_proxy` / zonal fraction | Null outside raster support | `false` pre-2022-10-01Z | No | `READY` (retro proxy) |
| 35 | `wc2021_grassland_frac` | `LAND_COVER` | `esa_worldcover_2021_v200` | Static 2021 | `10m→10/5km` | `fraction` | `static_2021_proxy` / zonal fraction | Null outside raster support | `false` pre-2022-10-01Z | No | `READY` (retro proxy) |
| 36 | `wc2021_cropland_frac` | `LAND_COVER` | `esa_worldcover_2021_v200` | Static 2021 | `10m→10/5km` | `fraction` | `static_2021_proxy` / zonal fraction | Null outside raster support | `false` pre-2022-10-01Z | No | `READY` (retro proxy) |
| 37 | `wc2021_built_up_frac` | `LAND_COVER` | `esa_worldcover_2021_v200` | Static 2021 | `10m→10/5km` | `fraction` | `static_2021_proxy` / zonal fraction | Null outside raster support | `false` pre-2022-10-01Z | No | `READY` (retro proxy) |
| 38 | `wc2021_bare_ground_frac` | `LAND_COVER` | `esa_worldcover_2021_v200` | Static 2021 | `10m→10/5km` | `fraction` | `static_2021_proxy` / zonal fraction | Null outside raster support | `false` pre-2022-10-01Z | No | `READY` (retro proxy) |
| 39 | `wc2021_water_frac` | `LAND_COVER` | `esa_worldcover_2021_v200` | Static 2021 | `10m→10/5km` | `fraction` | `static_2021_proxy` / zonal fraction | Null outside raster support | `false` pre-2022-10-01Z | No | `READY` (retro proxy) |
| 40 | `season_doy_sin` | `SEASONALITY` | `deterministic_calendar` | `0h` (issue time) | `aoi_invariant` | `dimensionless` | `exact_issue_time_cyclic` | Never missing | `true` (`STRICT_AS_OF_SAFE`) | No | `READY` |
| 41 | `season_doy_cos` | `SEASONALITY` | `deterministic_calendar` | `0h` (issue time) | `aoi_invariant` | `dimensionless` | `exact_issue_time_cyclic` | Never missing | `true` (`STRICT_AS_OF_SAFE`) | No | `READY` |
| 42 | `viirs_prev_hotspot_count_7d` | `HISTORICAL_THERMAL` | `firms_viirs_snpp_sp` | `168h` backward | `375m→10/5km` | `count` | `backward_168h_count` | Null (`NO_OBSERVATION_OPPORTUNITY`) | `true` (past-only) | **Yes** | **`BLOCKED_VIIRS`** |
| 43 | `viirs_prev_cluster_count_30d` | `HISTORICAL_THERMAL` | `firms_viirs_snpp_sp` | `720h` backward | `375m→10/5km` | `count` | `backward_720h_cluster_count` | Null if prior coverage unknown | `true` (past-only) | **Yes** | **`BLOCKED_VIIRS`** |
| 44 | `viirs_days_since_last_eligible_obs` | `HISTORICAL_THERMAL` | `firms_viirs_snpp_sp` | `720h` backward | `375m→10/5km` | `days` | `backward_elapsed_days` | Null if coverage unknown/no obs | `true` (past-only) | **Yes** | **`BLOCKED_VIIRS`** |
| 45 | `viirs_recent_cluster_persistence_72h` | `HISTORICAL_THERMAL` | `firms_viirs_snpp_sp` | `72h` backward | `375m→10/5km` | `hours` | `backward_72h_persistence_hours` | Null if prior coverage unknown | `true` (past-only) | **Yes** | **`BLOCKED_VIIRS`** |
| 46 | `viirs_prior_coverage_fraction_7d` | `OBSERVATION_COVERAGE` | `nasa_cmr_viirs_l2_catalog` | `168h` backward | `375m→10/5km` | `fraction` | `backward_168h_mean` | Null (`NO_OBSERVATION_OPPORTUNITY`) | `true` (past-only) | **Yes** | **`BLOCKED_VIIRS`** |
