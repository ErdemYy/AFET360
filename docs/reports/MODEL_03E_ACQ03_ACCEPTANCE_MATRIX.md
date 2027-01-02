# AFET360 — MODEL-03E-ACQ-03: Bilimsel ve Teknik Kabul Matrisi

**Tarih:** 2027-01-02 · **Dal:** `antigravity/model02-multihazard-kaggle-training` (PR #74) · **Durum:** **`COMPLETE_81_PROVINCES_12_LAYERS_250M`** (Toprak Arşivi) / **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Model Hazırlığı)

---

## 1. Kabul Kriterleri Matrisi

| Kriter ID | Gereksinim | Kanıt / Gerçek Ölçüm | Durum |
| --- | --- | --- | :-: |
| `ACQ03-01` | Mevcut Rize SoilGrids bağımsız SHA-256 doğrulaması (`0 B` tekrar indirme) | `24 / 24` GeoTIFF SHA-256 `PASS` (`612.154 B`, `0 B` tekrar indirme) | **`PASS`** |
| `ACQ03-02` | Rize dışı pilot edinim `<= 10 MiB` ve QA | Kahramanmaraş `12` GeoTIFF: `1,8158 MiB` (`1.904.051 B`), `12/12 PASS`, tekstür toplamı `%100,00` | **`PASS`** |
| `ACQ03-03` | Toplam yeni SoilGrids transferi `<= 160 MiB` | `158,9796 MiB` (`166.702.167 B`, `420/420` GeoTIFF, `0` hata, kalan `1,0204 MiB`) | **`PASS`** |
| `ACQ03-04` | Çözünürlük ve projeksiyon dürüstlüğü (`250 m` IGH, sahte `30 m` yok) | Tüm `420` GeoTIFF native `250,0 m` `EPSG:152160`; `fake_30m_downscaling_forbidden = true` | **`PASS`** |
| `ACQ03-05` | Kanonik toprak maskesi ve eksik piksel doldurma yasağı | `bdod > 0` maskesiyle deniz/su pikselleri dışlandı; `missing_pixel_imputation_forbidden = true` | **`PASS`** |
| `ACQ03-06` | `81` il ve havza ortak toprak özellikleri üretimi | `81 / 81` il (`%100`) ve `139 / 239` L6 havza (`%100` Türkiye içi `115` çekirdek havza dahil) | **`PASS`** |
| `ACQ03-07` | Belirsizlik katmanı maliyeti ayrımı ve toprak ≠ ana kaya sınırı | `Q0.05/Q0.95` maliyeti `~318–389 MiB` raporlandı (`uncertainty_layers_acquired = false`); `soil_depth_is_not_bedrock_depth = true` | **`PASS`** |
| `ACQ03-08` | `0 B` VIIRS / DEM / GFS / Sentinel ve `0 B` bulut yüklemesi | Transfer defterinde `0 B` doğrulandı (`cloud_upload_performed = false`) | **`PASS`** |
| `ACQ03-09` | Kaynak sınırları (`<= 2` CPU thread, `<= 2 GiB` RSS, disk preflight) | Peak OS RSS `226,258 MiB`, `<= 2` thread, `25,43 GiB` boş disk | **`PASS`** |
| `ACQ03-10` | Yeni model eğitimi yok ve paralel süreç/model izolasyonu | `training_executed = false`; ERA5, EWDS GloFAS, `LS-P1`/`LS-P1R` ve diğer 7 afet korundu | **`PASS`** |
| `ACQ03-11` | `0` frontend, `0` migration, `main` merge yok | Yalnız Python edinim/QA modülü, regresyon testi ve Türkçe raporlar | **`PASS`** |
| `ACQ03-12` | Bilimsel sınırlar | `NOT_CALIBRATED`, `forecast_active = false`, `official_warning = false`, `lightgbm_blocked = true` | **`PASS`** |

---

## 2. Teslim Edilen Dosyalar

- **Kod & Regresyon Testleri:** `scripts/afet360_training/soilgrids_national_acquisition.py`, `tests/integration/test_model03e_acq03_soilgrids.py`
- **Türkçe Teknik Raporlar (`8/8`):** `docs/reports/MODEL_03E_ACQ03_{SOILGRIDS_SOURCE_REGISTRY,ACQUISITION_REPORT,SOIL_DATA_QA,NATIONAL_COVERAGE_MATRIX,SHARED_FEATURE_REGISTRY,LANDSLIDE_READINESS,RESOURCE_REPORT,ACCEPTANCE_MATRIX}.md`
