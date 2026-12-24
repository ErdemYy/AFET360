# AFET360 — Kuraklık Toprak Nemi ve Tarımsal Kuraklık API Sözleşmesi (DROUGHT-4)

**Faz:** DROUGHT-4  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**Ön Ek (Prefix):** `/api/v1/drought`  
**Toplam Kuraklık GET Endpoint Sayısı:** **90** (71 mevcut + 19 yeni DROUGHT-4 salt okunur GET endpoint; gerçek FastAPI/OpenAPI rotasından doğrulandı)  
**Yazma / Mutasyon Endpoint Sayısı:** 0  
**Migration Bağımlılığı:** `dr_0005_soil_moisture_agricultural_drought` (`down_revision = dr_0004_evapotranspiration_spei`)  
**Resmî İlan Sınırı:** `official_drought_declaration = false` · `official_agricultural_drought_declaration = false` · `crop_yield_prediction_active = false` · `crop_loss_estimation_active = false` · `MODEL_NOT_TRAINED` · `NOT_MODEL_READY`

---

## 1. Yeni DROUGHT-4 Salt Okunur GET Endpoint Listesi (19 Endpoint)

| # | HTTP | Endpoint Yolu | Açıklama ve Bilimsel Korumalar |
|---|---|---|---|
| 1 | `GET` | `/api/v1/drought/soil-moisture/layers` | 4 doğal ERA5-Land katmanı (`swvl1..4`) + `root_zone_0_100cm` derinlik, ağırlık ve birim (`m3/m3`) sicili (`is_in_situ_observation = false`). |
| 2 | `GET` | `/api/v1/drought/soil-moisture/coverage` | Katman bazlı geometrik ve geçerli veri kapsamı ayrımı (`geometric_vs_valid_data_separated = true`). |
| 3 | `GET` | `/api/v1/drought/soil-moisture/timeseries` | Katman (`layer_id`), varlık (`entity_id`) ve tarih aralığı (`start_ym`, `end_ym`) bazında aylık hacimsel toprak nemi (`m3/m3`) + donmuş toprak/kar bağlamı. |
| 4 | `GET` | `/api/v1/drought/soil-moisture/root-zone` | 0–100 cm kalınlık ağırlıklı kök bölgesi toprak nemi (`0.07*L1 + 0.21*L2 + 0.72*L3`) ve toplam su derinliği (mm). `is_plant_available_water = false`, `l4_excluded = true`. |
| 5 | `GET` | `/api/v1/drought/soil-moisture/climatology` | 1991–2020 takvim ayı bazlı klimatoloji (`mean`, `median`, `std`, `p10`, `p20`, `p50`, `p90`, `sample_count`, `missingness`). `evaluation_excluded = true`. |
| 6 | `GET` | `/api/v1/drought/soil-moisture/anomalies` | Mutlak toprak nemi anomalileri (`negative_anomaly_indicates_drier_soil`). |
| 7 | `GET` | `/api/v1/drought/soil-moisture/percentiles` | Takvim ayı bazlı ampirik yüzdelikler (`thresholds_not_official_mgm = true`). |
| 8 | `GET` | `/api/v1/drought/soil-moisture/ssmi/baselines` | Yöntem/katman bazlı SSMI araştırma baseline'ları ve 5-hash provenance (`global_system_baseline_frozen = false`). |
| 9 | `GET` | `/api/v1/drought/soil-moisture/ssmi/timeseries` | SSMI-1/3/6/12 zaman serileri (`ssmi_baseline_id`, `entity_id`, `window_months`, `aggregation_approach` filtreleri). |
| 10 | `GET` | `/api/v1/drought/soil-moisture/provinces` | 81 il için SSMI ve yüzdelik özetleri (`administrative_layer = "81_PROVINCES_REUSED"`). |
| 11 | `GET` | `/api/v1/drought/soil-moisture/basins` | 115 HydroBASINS EU L6 araştırma alt havzası özetleri (`not_official_25_sygm_basins = true`). |
| 12 | `GET` | `/api/v1/drought/soil-moisture/spatial-summaries` | İki yöntem ayrık (`CELL_INDEX_AREA_WEIGHTED_SUMMARY` vs `AGGREGATED_SOIL_MOISTURE_INDEX`) ve çift payda (`total_target_area_km2`, `valid_data_area_km2`). |
| 13 | `GET` | `/api/v1/drought/soil-moisture/episodes` | Yüzey/kök bölgesi/derin toprak araştırma kuraklık epizotları (`left_censored`, `right_censored`, `recovery_confirmed`, `official_agricultural_drought_declaration = false`). |
| 14 | `GET` | `/api/v1/drought/soil-moisture/cross-source-comparison` | ESA CCI / SMAP çapraz kaynak kıyaslama kayıtları (`smap_l4_is_assimilation_not_direct_deep_retrieval = true`). |
| 15 | `GET` | `/api/v1/drought/soil-moisture/spi-spei-ssmi-comparison` | SPI–SPEI–SSMI lag-response korelasyon kayıtları (`attribution_claim = false`, `shared_ecmwf_forcing_not_independent_validation = true`). |
| 16 | `GET` | `/api/v1/drought/agricultural-drought/readiness` | Tarımsal kuraklık hazırlık sicili ve 6 çapraz afet devir sözleşmesi (`crop_yield_prediction_active = false`). |
| 17 | `GET` | `/api/v1/drought/agricultural-drought/land-cover` | Arazi örtüsü ve sulama maskesi hazırlığı (`corine_2018_status = "FEASIBILITY_ONLY_NOT_ACQUIRED"`, `irrigation_mask_status = "NOT_AVAILABLE"`). |
| 18 | `GET` | `/api/v1/drought/soil-moisture/data-quality` | Pencere bazında SSMI fit, geçerli değer ve referans dışı uç sayıları (`genuine_low_moisture_extremes_preserved = true`). |
| 19 | `GET` | `/api/v1/drought/soil-moisture/map/layers` | Harita katmanı metaverisi (`is_tile_endpoint = false`). |

- Tüm 71 mevcut endpoint kırılmadan korunmuştur; boş DB'de `CONNECTED_EMPTY`, erişilemeyen DB'de HTTP `503`, `include_synthetic = false` varsayılanı ve `afet360_app` yalnız `SELECT` politikası aktiftir.
