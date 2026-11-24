# Veri ve model sözleşmeleri

Taslak sürüm `1.0`. Phase 1'de JSON Schema/OpenAPI ve Python modelleri sürümlenir. TS tipleri sözleşmeden üretilir. Kimlikler değişmez, yeni kaynak veya model sürümleri mevcut kayıtları ezmez. `schema_version`, `id` ve gerektiğinde `revision` kullanılır.

| Varlık | Alanlar ve doğrulama |
| --- | --- |
| HazardType | `WILDFIRE, EARTHQUAKE, FLOOD, LANDSLIDE, WEATHER`. `hazard_subtype` kayıtlı yetenek |
| HazardEvent | `hazard_type, source_id, external_id, occurred_at, geometry, revision`. Ölçüm birimi ve olay tipi |
| Observation | `observed_at, available_at, ingested_at, source_id, geometry, variable, value, unit, data_quality_id`. Ürün edinim zamanı |
| WeatherForecast | `model_artifact_id, initialized_at, available_at, valid_from, valid_to, spatial_resolution, variables`. Model koşusu kimliği |
| RiskAssessment | `hazard_forecast_id, exposure_assessment_id, vulnerability_model_id, metric_kind, unit, prediction_id`. Eksik bileşenle tam risk üretilmez |
| HazardForecast | `hazard_type, target_definition, horizon_hours, prediction_id`. 24/48/72 ayrı pencereler |
| Scenario | `hazard_type, aoi_id, assumptions, input_refs, created_by, schema_version`. İmmutable revision |
| SimulationRun | `scenario_id, model_artifact_id, seed, input_manifest_id, status, outcome_status, output_refs`. Deterministik tekrar ve koşullu çıktı |
| DataSource | `provider, product_id, url, access_status, licence_ref, retention_policy, expected_cadence`. Sır değeri içermez |
| DataQuality | `state, checks, checked_at, missing_fraction, freshness_age, provenance_complete`. Eşikler ürün profiline bağlı |
| ModelArtifact | `model_id, version, digest, repo_revision, dataset_manifest_id, target_definition, calibration_ref, limitations` |
| ModelPrediction | Aşağıdaki tahmin zarfı, `prediction_id, metric_kind, value`. Geçerli değer durumla tutarlı |
| ExposureAssessment | `footprint_ref, population_source, infrastructure_source, raster_year, method, count_estimate, uncertainty` |
| OfficialAlert | `authority_id, original_id, origin_url, issued_at, expires_at, area, original_text, status, supersedes_id`. Otorite kökeni korunur |
| ResearchAdvisory | `analysis_ref, issued_at, expires_at, area, evidence_refs, status`. Görünür araştırma etiketi |
| WatchRegion | `owner_subject_id, geometry, hazard_filters, threshold_rules, locale, consent_at`. Kişisel erişim |
| Notification | `recipient_id, watch_region_id, official_alert_id, research_advisory_id, channel, delivery_state, dedupe_key`. İki uyarı alanından biri dolu |

## Tahmin zarfı

- `model_id, model_version, source_refs[]` ve girdi manifesti. Her girdi için `observed_at` varsa, `available_at`, `ingested_at`, `source_revision`, `data_kind`. Gözlemsiz girdiye gözlem zamanı yazılmaz. Neden, kaynak metadata'sında taşınır.
- `produced_at, valid_from, valid_to, input_cutoff_at, area, crs, grid_id, spatial_resolution, spatial_resolution_unit, units`. Zaman aralığı başlangıç dahil ve bitiş hariçtir. `initialized_at` sağlayıcı koşu zamanı, `available_at` erişilebilirlik zamanı olarak saklanır. Backtest için `available_at <= input_cutoff_at` kanıtı gerekir.
- `uncertainty` yöntemi, nicelikler/interval, örnek sayısı veya `unavailable_reason`. `calibration_status` `NOT_APPLICABLE, UNCALIBRATED, CALIBRATED`. `data_quality_state, limitations[], data_kind, result_status` zorunlu.
- `data_kind` değerleri `OBSERVATION, WEATHER_FORECAST, REANALYSIS, MODEL_OUTPUT, SYNTHETIC, SIMULATION`. Karışık girdiler kendi türünü korur. `metric_kind` `INDEX, PROBABILITY, PHYSICAL_QUANTITY`. PROBABILITY ve CALIBRATED birlikte yayımlanır. Değer [0,1]. `result_status` `AVAILABLE, NOT_AVAILABLE, INSUFFICIENT_DATA`. Son iki durumda `value=null` ve gerekçe gerekir. `data_quality_state` `VALID, STALE, PARTIAL, QUARANTINED`.

## Zaman, CRS ve evrim

UTC offsetli ISO 8601 ve PostgreSQL `timestamptz` kullanılır. Ara yüzde IANA bölgesi ve UTC seçeneği sağlanır. API GeoJSON RFC 7946, WGS84 lon/lat dizimi kullanır. PostGIS SRID 4326. Muğla'da metre ölçümleri için UTM 35N (EPSG:32635) AOI uygunluğu doğrulanır, alan hesaplarında geniş alanlarda eş-alan CRS, gerektiğinde jeodezik hesap kullanılır. EPSG:3857 görselleştirme içindir. Raster native CRS, affine transform, grid, piksel, NoData ve yeniden örnekleme yöntemi korunur. Yeni bölge için grid ve CRS ayrıca belirlenir.

Şema genişletmeleri geriye uyumlu nullable alanlarla yapılır. Birim veya anlam değişikliği yeni major schema/API sürümü ve migration gerektirir. [GeoJSON RFC 7946](https://www.rfc-editor.org/rfc/rfc7946)

## Phase 1B için araştırma gereksinimleri

Bunlar sonraki tasarım girişleridir. Uygulama şeması bu fazda değişmedi.

- Sekiz ayrı UTC zaman alanı ve her source revision için availability proof, kaynak/ürün kimliği, checksum ve koşu sürümü. [Tahmin zamanı](research/FORECAST_TIME_INTEGRITY.md)
- Coverage mask ve `observation_state`, sensor/geolocation/provenance, label version, reason code, bağımsız cluster ID ve label uncertainty. [Etiketleme](research/LABELING_PROTOCOL.md)
- Issue ve valid zaman, effective/native resolution, CRS/grid, ufuk, model ve calibrator hash. Her immutable prediction ID için eklemeli denetim, ayrı outcome, revizyon için supersedes ve iz. [İleriye dönük kayıt](research/PROSPECTIVE_VALIDATION.md)
- DB/uygulama/belge kökeninde lisans, girdi manifesti ve belirsizlik, tahmin ile veri kalite bayrağı ayrı. Abstain gerekçesi ve model hazırlığı ayrı enum.
