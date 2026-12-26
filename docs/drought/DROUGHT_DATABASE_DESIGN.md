# AFET360 KuraklÄ±k ModÃ¼lÃ¼ â€” VeritabanÄ± TasarÄ±mÄ± ve Migration BaÄŸÄ±mlÄ±lÄ±klarÄ±



**Migration ID:** `dr_0001_foundation` (`infrastructure/alembic/versions/dr_0001_foundation.py` + `.sql`)  

**`down_revision`:** `met_0009_verification` (Meteoroloji MET-9R nihai migration head'i)  

**Å�ema:** `drought` (ayrÄ± ÅŸema; `science`, `operational` ve `meteorology` tablolarÄ± kopyalanmaz ve deÄŸiÅŸtirilmez)



## 1. Meteorolojiâ€“KuraklÄ±k Migration BaÄŸÄ±mlÄ±lÄ±ÄŸÄ±



- `dr_0001_foundation`, doÄŸrudan `met_0009_verification` Ã¼zerine zincirlenmiÅŸtir (tek lineer Alembic head: `dr_0001_foundation`).

- Meteoroloji tablolarÄ± kopyalanmaz; kuraklÄ±k mekÃ¢nsal referanslarÄ± (`drought_spatial_references`) 81 il ve grid referanslarÄ±na metadata baÄŸlantÄ±sÄ± kurar.

- `scripts/quality_recovery.py` dosyasÄ±nda `REQUIRED_HEAD = "dr_0001_foundation"` ve `drought` ÅŸemasÄ± parmak izi doÄŸrulamasÄ±na eklenmiÅŸtir.



## 2. 12 Temel Tablo Ailesi (`drought.*`)



1. `drought_source_registry` â€” Fail-closed lisans allowlist `CHECK` kÄ±sÄ±tÄ± (`OPEN_VERIFIED`, `NON_COMMERCIAL_FREE_VERIFIED`, `AUTH_AND_TERMS_REQUIRED`) ve izin kapÄ±sÄ±.

2. `drought_dataset_revisions` â€” Kaynak dataset revizyon bÃ¼tÃ¼nlÃ¼ÄŸÃ¼ (`UNIQUE(source_id, source_revision)`), `is_synthetic`.

3. `drought_variable_registry` â€” 37 fiziksel deÄŸiÅŸken ve eÅŸdeÄŸersizlik korumasÄ±.

4. `drought_indicator_definitions` â€” Ä°ndeks tanÄ±mlarÄ± (`CHECK (official_declaration_allowed = FALSE)`).

5. `drought_spatial_references` â€” 81 il / 25 havza / native grid referanslarÄ±.

6. `drought_baseline_references` â€” `reference_period`, `fitting_period`, `evaluation_period`, `baseline_frozen`, `is_synthetic`.

7. `drought_research_runs` â€” SÃ¼rÃ¼mlÃ¼ araÅŸtÄ±rma koÅŸularÄ± (`is_synthetic`, `MODEL_NOT_TRAINED`, `official_drought_declaration = FALSE`).

8. `drought_data_quality` â€” TamlÄ±k, eksik ay, homojenizasyon ve baseline uygunluÄŸu.

9. `drought_acquisition_manifests` â€” KontrollÃ¼ transfer bÃ¼tÃ§esi ve SHA-256 defteri.

10. `drought_observation_asset_metadata` â€” **BYTEA raster YOK**; yalnÄ±z `storage_uri`, `file_bytes`, `sha256`, `qc_status`, `is_synthetic`.

11. `drought_readiness_assessments` â€” `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `baseline_frozen=false`, `official_drought_declaration=false`.

12. `drought_cross_hazard_handoffs` â€” 6 Ã§apraz afet devir sÃ¶zleÅŸmesi.



## 3. GÃ¼venlik ve Ä°zole Recovery KorumalarÄ±



- `afet360_app` uygulama rolÃ¼ne yalnÄ±z `GRANT USAGE ON SCHEMA drought` ve 12 tabloda **`SELECT`** yetkisi verilir.

- `downgrade()` yalnÄ±zca izole `afet360_test_*` veritabanÄ±nda ve boÅŸ `drought_research_runs` koÅŸuluyla Ã§alÄ±ÅŸÄ±r. KalÄ±cÄ± yerel DB'ye yazma yapÄ±lmamÄ±ÅŸtÄ±r.





## 4. DROUGHT-1 Additive Migration (`dr_0002_national_data`)



- **`down_revision`:** `dr_0001_foundation` (tam zincir: `met_0009_verification -> dr_0001_foundation -> dr_0002_national_data`).

- **DROUGHT-0R SQL SertleÅŸtirmeleri:** `drought_baseline_references` Ã¼zerine `chk_dr_baseline_frozen_proof`, `chk_dr_baseline_eval_pair`, `chk_dr_baseline_fit_eval_disjoint`; `drought_observation_asset_metadata` Ã¼zerine `chk_dr_obs_asset_sha256_fmt` (`^[0-9a-f]{64}$`), `chk_dr_obs_asset_nonneg_bytes`, `chk_dr_obs_asset_valid_order`.

- **11 Yeni Tablo Ailesi (`drought.*`):** `drought_basin_geometries` (`MultiPolygon, 4326`, GIST + `ST_IsValid`), `drought_native_grids`, `drought_native_grid_cells` (`Polygon, 4326`, GIST + `ST_IsValid`), `drought_spatial_crosswalk`, `drought_land_cover_classes`, `drought_land_cover_summaries`, `drought_acquisition_packages`, `drought_monthly_coverage`, `drought_baseline_adequacy`, `drought_station_grid_comparisons`, `drought_source_qa_records`.

- **GÃ¼venlik:** Zero `BYTEA`, `afet360_app` yalnÄ±z `SELECT`, `scripts/quality_recovery.py` `REQUIRED_HEAD = "dr_0002_national_data"`.





## DROUGHT-2 Migration Güncellemesi (dr_0003_meteorological_drought)

- **Zincir:** `met_0009_verification -> dr_0001_foundation -> dr_0002_national_data -> dr_0003_meteorological_drought` (scripts/quality_recovery.py `REQUIRED_HEAD` güncellendi).

- **Yeni 11 Tablo (drought şeması):** `drought_methodology_revisions`, `drought_scientific_baselines`, `drought_spi_fit_parameters`, `drought_spi_distribution_qc`, `drought_spi_grid_assets`, `drought_indicator_availability`, `drought_precipitation_anomalies`, `drought_spatial_aggregate_summaries`, `drought_severity_area_summaries`, `drought_meteorological_episodes`, `drought_cross_source_comparisons`.

- **Güvenlik:** Ham `BYTEA` raster yok, `afet360_app` yalnız `SELECT`, `is_synthetic` ayrımı ve `global_system_baseline_frozen=false` CHECK kısıtı aktif.

## DROUGHT-3 Migration Güncellemesi (`dr_0004_evapotranspiration_spei`)
- **Zincir:** `met_0009_verification -> dr_0001_foundation -> dr_0002_national_data -> dr_0003_meteorological_drought -> dr_0004_evapotranspiration_spei` (`scripts/quality_recovery.py` `REQUIRED_HEAD` güncellendi).
- **Yeni 11 Tablo (`drought` şeması):** `drought_et_method_registry`, `drought_et_input_readiness`, `drought_evapotranspiration_results`, `drought_climatic_water_balance`, `drought_spei_baselines`, `drought_spei_parameter_artifacts`, `drought_spei_results`, `drought_spei_spatial_summaries`, `drought_spei_episodes`, `drought_spi_spei_comparisons`, `drought_spei_validation_results`.
- **Güvenlik:** Sıfır `BYTEA` raster, `afet360_app` yalnız `SELECT`, `is_synthetic` ayrımı, `global_system_baseline_frozen = FALSE` CHECK kısıtı ve 5-hash provenance sütunları aktif.

## DROUGHT-4 Migration Güncellemesi (`dr_0005_soil_moisture_agricultural_drought`)
- **Zincir:** `met_0009_verification -> dr_0001_foundation -> dr_0002_national_data -> dr_0003_meteorological_drought -> dr_0004_evapotranspiration_spei -> dr_0005_soil_moisture_agricultural_drought` (`scripts/quality_recovery.py` `REQUIRED_HEAD` güncellendi).
- **Yeni 11 Tablo (`drought` şeması):** `drought_soil_moisture_layers`, `drought_soil_moisture_monthly`, `drought_root_zone_moisture`, `drought_soil_moisture_climatology`, `drought_ssmi_baselines`, `drought_ssmi_results`, `drought_soil_moisture_spatial_summaries`, `drought_soil_moisture_episodes`, `drought_land_cover_readiness`, `drought_soil_moisture_cross_source`, `drought_agricultural_readiness`.
- **Güvenlik:** Sıfır `BYTEA`, `afet360_app` yalnız `SELECT`, `is_synthetic`, `is_in_situ_observation = FALSE`, `is_plant_available_water = FALSE`, `crop_yield_prediction_active = FALSE` CHECK kısıtları aktif.

## DROUGHT-5 Additive Şema Uzantısı (`dr_0006_vegetation_stress`)

- **Migration Zinciri:** `dr_0005_soil_moisture_agri -> dr_0006_vegetation_stress` (`25` karakter `<= VARCHAR(32)`).
- **10 Yeni Tablo (`drought.*`):** `drought_satellite_products`, `drought_satellite_vi_observations`, `drought_satellite_lst_observations`, `drought_vegetation_climatology`, `drought_vegetation_stress_indices`, `drought_land_cover_fractions`, `drought_evaporative_stress_exploratory`, `drought_vegetation_stress_episodes`, `drought_vegetation_spatial_summaries`, `drought_vegetation_cross_indicator`.

## DROUGHT-6 Additive Şema Uzantısı (`dr_0007_hydrological_drought`)

- **Migration Zinciri:** `dr_0006_vegetation_stress -> dr_0007_hydrological_drought` (`28 <= VARCHAR(32)`).
- **14 Yeni Tablo (`drought.*`):** `drought_hydrological_sources`, `drought_runoff_observations`, `drought_runoff_climatology`, `drought_sri_results`, `drought_river_network_points`, `drought_streamflow_observations`, `drought_ssi_results`, `drought_snow_storage_research`, `drought_surface_water_observations`, `drought_tws_research_records`, `drought_groundwater_readiness`, `drought_hydrological_episodes`, `drought_hydrological_spatial_summaries`, `drought_hydrological_propagation`.

## DROUGHT-8 Additive Migration (`dr_0009_historical_impacts`)
- **Zincir:** `dr_0008_compound_drought -> dr_0009_historical_impacts` (`14` yeni tablo, `0 BYTEA`, `afet360_app` `SELECT`-only).
- **Tablolar:** `drought_source_documents`, `drought_historical_source_records`, `drought_canonical_events`, `drought_event_reconciliations`, `drought_impact_observations`, `drought_crop_registry`, `drought_crop_calendars`, `drought_agricultural_statistics`, `drought_yield_anomaly_records`, `drought_water_resource_impacts`, `drought_economic_impact_records`, `drought_impact_indicator_links`, `drought_impact_coverage`, `drought_label_readiness`.

## DROUGHT-9 Additive Migration (`dr_0010_forecast_verification`)
- **Zincir:** `dr_0009_historical_impacts -> dr_0010_forecast_verification` (`15` yeni tablo, `0 BYTEA`, `afet360_app` `SELECT`-only).
- **Tablolar:** `seasonal_forecast_sources`, `seasonal_forecast_runs`, `seasonal_forecast_members`, `seasonal_forecast_coverage`, `seasonal_forecast_grid_crosswalk`, `seasonal_model_climatologies`, `drought_forecast_indicators`, `drought_forecast_ensemble_statistics`, `drought_verification_pairs`, `drought_reference_baselines`, `drought_deterministic_metrics`, `drought_categorical_metrics`, `drought_probabilistic_metrics`, `drought_calibration_readiness`, `drought_prospective_capture`.

## DROUGHT-10 Nihai Şema Denetimi
- `dr_0001_foundation` .. `dr_0010_forecast_verification` (`10/10` revizyon) bütüncül olarak doğrulandı; DROUGHT-10'da gereksiz yeni migration eklenmedi. Tüm tablolar `afet360_app` için `SELECT`-only ve `0 BYTEA`.
