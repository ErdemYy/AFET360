# AFET360 — TSUNAMI-8 Bilimsel Doğrulama ve Belirsizlik Analizi Raporu (`TSUNAMI_8_SCIENTIFIC_VERIFICATION_REPORT.md`)

**Tarih:** 28 Aralık 2026 · **Faz:** `TSUNAMI-8` · **Motor:** `ts8.verification_uncertainty.v1` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
**Bilimsel Statü:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `validated_wave_propagation=false` · `validated_arrival_time_prediction=false` · `validated_inundation_prediction=false`

## 1. 9 Sınıflı Bilimsel Doğrulama Protokolü

1. `SOFTWARE_VERIFICATION`: **PASS** (kod sözleşmeleri — bilimsel model doğrulaması DEĞİLDİR)
2. `ANALYTICAL_NUMERICAL_BENCHMARK`: **PASS_WITH_LIMITATIONS** (`5/5` Okada/Tanioka/Kajiura + `7/7` LSWE PASS; wet/dry & NTHMP `NOT_RUN`)
3. `HISTORICAL_RETROSPECTIVE_SIMULATION`: **EXECUTED_PILOT_RESEARCH_ONLY** (2020 Samos NP1/NP2 + 2017 Bodrum NP1/NP2)
4. `INDEPENDENT_OBSERVED_WAVE_VALIDATION`: **INSUFFICIENT_COMPATIBLE_OBSERVATIONS** (`wave_height_rmse = NULL`)
5. `RUNUP_VALIDATION`: **BLOCKED_LINEAR_SOLVER_NO_OVERLAND_RUNUP** (`runup_error = NULL`)
6. `INUNDATION_EXTENT_VALIDATION`: **BLOCKED_INUNDATION_MODEL_BLOCKED_INPUTS** (`IoU = NULL`)
7. `ARRIVAL_TIME_VERIFICATION`: **EXPLORATORY_PILOT_COMPARISON_ONLY** (2020 Samos–İzmir `n=3`, keşifsel `MAE = 16,3333 dk`, açık deniz LSWE 1 cm eşiği vs kıyı görgü tanığı farkı dürüstçe raporlandı)
8. `CALIBRATION_READINESS`: **NOT_CALIBRATED**
9. `OPERATIONAL_PROSPECTIVE_VALIDATION`: **NOT_STARTED_CONTRACT_ONLY**

## 2. 11 Eksenli Belirsizlik Ayrıştırması ve Gelecek ML Hazırlığı

- 11 belirsizlik ekseni (`fault_plane_ambiguity`, `slip_distribution`, `source_magnitude_mw`, `bathymetry_error`, `vertical_datum_mismatch`, `grid_resolution`, `coastal_dsm_bias`, `bottom_friction_manning_n`, `initial_sea_level_tide_stage`, `observational_coverage`, `model_structure_lswe_vs_nswe`) ayrı modellendi. Farklı senaryolar bağımsız olay veya kalibre olasılık sayılmaz (`scenarios_counted_as_probabilities = false`).
- **ML Hazırlık Matrisi (8 boyut):** `56` doğrulanmış tarihsel pozitif, **`0`** doğrulanmış negatif etiket, `217` belirsiz kayıt; ML eğitimi ve kalibrasyon **yapılmadı** (ortak AFET360 entegrasyon fazına devredildi).
- **Migration:** `ts_0010_ts8_verification` (`56` tablo, `0 BYTEA`, SELECT-only) · **API:** **`60`** GET (`+4`) · **Frontend (`apps/web/`):** `0`.
