# Veri ve model sözleşmeleri

Phase 1B bilimsel girdi sözleşmesi 1.0 Pydantic, JSON Schema ve TypeScript olarak sürümlenir. Saha, model ve veri kaynakları kendi sürümünü taşır. Aşağıdaki kavramsal ürün zarfı ileri tasarım kapsamıdır. Uygulanan servis içi alanlar ve oluşturulan şema için [Phase 1B sözleşmelerine](API_CONTRACTS.md) bak.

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

## Phase 1B uygulanan domain modelleri

| Alan | Fiziksel model | Fiziksel model içinde | Yalnız sözleşme |
| --- | --- | --- | --- |
| Kaynak ve provenance | DataSource, SourceDataset, SourceRevision, ProvenanceRecord | ForecastAvailability ve kaynak ingest zamanı | IngestionRecord |
| Coğrafi | SpatialRegion, GridDefinition, SpatialCell | Point/MultiPolygon | SpatialCoverage, BoundingBox |
| Gözlem | Observation, ObservationCoverage, HazardEvent | ActiveFireDetection, DataQualityAssessment | EventCluster |
| Meteoroloji | ForecastRun, WeatherForecast | ForecastVariable, ForecastHorizon, ForecastAvailability | — |
| Araştırma | DatasetVersion, ModelVersion, PredictionRun, ResearchPrediction, PredictionOutcome, PredictionCorrection | ModelArtifact metadata'sı ve Uncertainty | FeatureDefinition, EvaluationRecord |
| Risk ve iletişim | — | — | HazardForecast, RiskAssessment, Scenario, SimulationRun, OfficialAlert, ResearchAdvisory |

Observation ve HazardEvent ayrı kimlik ve zaman taşır. Aktif yangın tespiti sensör, ürün, acquisition ve ürün güven ölçeğiyle tanımlanır. FRP MW, parlaklık sıcaklığı K. İlgili ölçümler yoksa alanlar null. Olayın oluş zamanı ilk tespitten türetilmez. EventCluster ileride birden fazla gözleme referans verir. [Etiketleme protokolü](research/LABELING_PROTOCOL.md)

## Kontrollü enum semantiği

| Enum | Değerler ve geçerli kullanım |
| --- | --- |
| HazardType | WILDFIRE, EARTHQUAKE, FLOOD, LANDSLIDE, WEATHER, DROUGHT, STORM, EXTREME_HEAT, FROST, AVALANCHE, TSUNAMI tehlike sınıflarıdır. Varlıkları doğrulanmış yetenek anlamına gelmez. |
| DataOrigin | OBSERVED ölçüm, FORECAST tahmin koşusu, REANALYSIS geriye dönük yeniden analiz, DERIVED işlenmiş ürün, SIMULATED senaryo, SYNTHETIC yapay örnek. |
| DataAvailability | AVAILABLE erişilebilir, UNAVAILABLE erişilemez, UNKNOWN bilinmiyor, STALE vadesi geçmiş, PARTIAL eksik. Doğrulama durumu ayrıca kaydedilir. |
| ValidationStatus | VALID kayıt doğrulaması geçti, STALE eski, PARTIAL eksik, QUARANTINED incelemede, UNKNOWN değerlendirme bilinmiyor. Quality veya accuracy skoru olasılık değildir. |
| VerificationStatus | VERIFIED kanıtla doğrulandı, UNVERIFIED teyit bekliyor, REJECTED doğrulamada reddedildi. |
| CoverageStatus | SUFFICIENT yeterli, UNKNOWN bilinmiyor, NO_OPPORTUNITY fırsat yok, INSUFFICIENT yetersiz. Yeterlilik protokol ve kanıt gerektirir. |
| ObservationLabel | POSITIVE tespit kanıtlı, OBSERVED_NEGATIVE yeterli ölçümde tespit sıfır, UNKNOWN bilinmiyor, INSUFFICIENT_OBSERVATION ölçüm yetersiz, EXCLUDED_NON_WILDFIRE_SOURCE kanıtla dışlandı. |
| PredictionStatus | PRODUCED değer üretildi, ABSTAINED seçici kaçınma, INSUFFICIENT_DATA girdi yetersiz, NOT_AVAILABLE üretim koşulları yok veya servis dışı, FAILED işlem hatası. Dört sayısız sonuçta gerekçe ve null değer gerekir. |
| CalibrationStatus | CALIBRATED kalibrasyon kanıtı, UNCALIBRATED kalibrasyon yok, NOT_APPLICABLE ölçüte uygulanamaz, UNKNOWN kanıt bilinmiyor. Olay olasılığı yalnız CALIBRATED ve kalibrasyon referansıyla üretilir. |
| ScoreKind | EVENT_PROBABILITY olay olasılığı [0,1], RISK_INDEX ölçekli indeks [0,100]. |
| EvidenceClassification | OBSERVATION ölçüm, OFFICIAL_ALERT yetkili kanal, RESEARCH_PREDICTION araştırma tahmini, RESEARCH_ADVISORY araştırma bildirisi, SIMULATION_OUTPUT koşullu simülasyon. |
| EvaluationMode | FORECAST_TIME kanıtlı kesim, RETROSPECTIVE geriye dönük analiz, SYNTHETIC yapay koşu. |
| ForecastHorizon | 24, 48, 72 saat. |

Yakın geçmişte tespit olmadığında pencere kendiliğinden negatif etiket almaz. Gözlem fırsatı ve yeterliliği ayrı ölçülür. Bir model olasılığı, kapsama oranı ve ensemble ayrışması farklı niceliklerdir. Tahmin kalitesi ve sınıflandırması ayrı tutulur. [Zaman](TEMPORAL_SEMANTICS.md) · [Coğrafya](GEOSPATIAL_CONVENTIONS.md) · [Kayıt kısıtları](DATABASE_SCHEMA.md)

## Phase 2B meteoroloji

Mevcut `ForecastRun` sözleşmesi başlatma zamanı ister. Open-Meteo canlı `OpenMeteoSnapshot`, `FORECAST` kökeniyle aynı bilimsel saklamaya gider ve bilinmeyen model koşusu ile issue zamanını null taşır. `WeatherForecast` sonlu sayısal değeri korur. Null kaynak örneği yokluk ve kalite metadata'sında temsil edilir. [Veri modeli](METEOROLOGICAL_DATA_MODEL.md)

## Phase 2C uydu sıcak nokta gözlemleri

NASA FIRMS VIIRS tespitleri mevcut `Observation` (`origin=OBSERVED`, `kind=ACTIVE_FIRE`) ve `ActiveFireDetection` sözleşmelerini bozmadan yeniden kullanır; VIIRS'e özgü ek alanlar (`bright_ti5_k`, `scan_km`, `track_km`, `raw_confidence`, `daynight`, `anomaly_type`) `operational.firms_observation_attributes` içinde indekslenir. Area API yanıtından `ObservationCoverage` veya `OBSERVED_NEGATIVE` etiketi üretilmez. [Gözlem modeli](WILDFIRE_OBSERVATION_MODEL.md)

## Katalog ve arşiv metadata

Provider event ID ve immutable revizyon, oluş ve güncelleme UTC alanlarını ayırır. Sürüm, kanıt, kalite, erişim ve lisans için mevcut bilimsel SourceRevision/ProvenanceRecord katmanı kullanılır. Tarihsel kalite ve manifest uygulama içi v1 sözleşmeleridir. Kabul edilmiş Phase 1B üretilen sözleşme paketi korunur. [Manifest](DATASET_MANIFEST_SPEC.md) · [Deprem semantiği](EARTHQUAKE_CATALOG_INTEGRATION.md)

## Geospatial veri sözleşmeleri

Araştırma AOI ve grid manifestleri sürüm, kaynak, zaman, hash ve geometri semantiği taşır. Nokta ilişkileri kaynak revizyonuna ve provenance'a bağlıdır. Çıktılarda bbox, projected alan, geometric intersection fraction ve gözlem kapsamı ayrı alanlardır. [Sözleşme](GEOSPATIAL_API.md)
