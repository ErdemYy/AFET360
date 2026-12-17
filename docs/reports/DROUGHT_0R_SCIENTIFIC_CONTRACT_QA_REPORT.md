# AFET360 DROUGHT-0R — Bilimsel Contract QA Raporu

**Tarih:** 17 Aralık 2026  
**Branch / PR:** `antigravity/drought-dr0-foundation` (PR #31)  
**Başlangıç HEAD:** `c100a3ff57feadab018647eeda298d710f49deca` (CI `49994523331` SUCCESS)  
**Contract Sürümü:** `drought0r.contracts.v2` (`apps/api/afet360_api/drought/contracts.py`)

## 1. Sertleştirilen Bilimsel Sözleşmeler

- **`DroughtObservation`:** `missingness_fraction [0, 1]` sınırı, boş kimlik reddi, `DROUGHT_VARIABLE_MAP` birim ve fiziksel aralık (`valid_min/max`) kontrolü, `POINT_STATION` → `station_id` ve `NATIVE_*_GRID` → `native_grid_id` zorunluluğu, pozitif `temporal_accumulation_window_days`, `value=None` ile `qc_status='VALID'` çelişki reddi.
- **`DroughtIndexResult`:** `baseline_frozen=False` ve `is_synthetic=False` iken gerçek standartlaştırılmış indeks (`spi/spei/ssmi/ssi/sri`) `VALID` olamaz; `VALID` standartlaştırılmış indeks için `parameter_artifact_id` zorunlu; eksik/geçersiz değerlerde `severity_category='UNCLASSIFIED_INSUFFICIENT_BASELINE'` zorunlu.
- **`DroughtBaselineReference`:** `reference_start <= fitting_start <= fitting_end <= reference_end`, `evaluation_period` iki ucun birlikte bulunması ve fitting ile örtüşmemesi, `required_min_years >= 1`, `baseline_frozen=True` için gerçek `calendar_month_completeness_verified=True` ve `distinct_complete_years >= required_min_years` zorunluluğu.
- **`DroughtEpisode`:** `onset <= termination`, negatif `duration_days` reddi, `termination=None` iken `boundary_censored=True` zorunluluğu, `unit` ve `severity_provenance` alanları.
- **`CompoundHeatDroughtContract`:** `overlap_start <= overlap_end`, gerçek olaylarda sıfır-süreli boş örtüşme reddi, `spatial_overlap_verified`, `source_dataset_id`, boş kimlik reddi.
- **SPI/SPEI Adequacy & Warm-Up (`evaluate_spi_adequacy`, `evaluate_spei_adequacy`, `compute_warmup_start_date`):** Negatif/tutarsız yıl-örnek sayıları ve desteklenmeyen dağılım aileleri (`ALLOWED_SPI_DISTRIBUTIONS`, `ALLOWED_SPEI_DISTRIBUTIONS`) reddedilir; 12 takvim ayının her biri ayrı doğrulanır; `all_zero_series` ve `constant_series` yozlaşması ayrı tutulur; yüksek sıfır yağış eşiği (`> 0,50`) `AFET360_PROJECT_QC_POLICY_NOT_UNIVERSAL_LAW` olarak etiketlenir. `compute_warmup_start_date(1991-01-01, 24) == 1989-02-01` (1989–1990 warm-up dönemi reference fitting döneminden ayrıdır).
- **Flash Drought Kaynak QA:** `pendergrass_et_al_2020_eddi` `PROTOCOL_UNVERIFIED_METADATA_ONLY` olarak işaretlendi (tam metin doğrulanmadan formal algoritma iddiası yasak); tüm flash drought tanımlarında `monthly_data_eligible=False` (aylık veriden pentad flash drought üretilemez).

## 2. Doğrulama
- `tests/drought/test_dr0_foundation.py`: 7/7 PASS (DROUGHT-0 + DROUGHT-0R).
- `apps/web/` değişikliği: **0**.
