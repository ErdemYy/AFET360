# AFET360 — MODEL-03E-ACQ-01: Bilimsel ve Teknik Kabul Matrisi

**Tarih:** 2027-01-02 · **Dal:** `antigravity/model02-multihazard-kaggle-training` (PR #74) · **Genel Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**

---

## 1. Kabul Kriterleri Matrisi

| Kriter ID | Gereksinim | Kanıt / Gerçek Ölçüm | Durum |
| --- | --- | --- | --- |
| `ACQ01-01` | Pilot transfer `<= 5 MiB` | `0,0701 MiB` (`73.495 B`, `Zenodo 25707955` pilot paketi) | **`PASS`** |
| `ACQ01-02` | Toplam yeni transfer `<= 60 MiB` | `22,0812 MiB` (`23.153.841 B`, `4` doğrulanmış `CC-BY-4.0` ZIP) | **`PASS`** |
| `ACQ01-03` | `0 B` ham VIIRS / DEM / GFS / SoilGrids / Sentinel | Transfer defterinde `0 B` doğrulandı | **`PASS`** |
| `ACQ01-04` | Lisans ve erişim fail-closed kapısı | `Zenodo 18532071` (`license=None`), `MTA/AFAD/MGM` (kısıtlı), `15530717` (`15.9 GiB`), `20683726` (`257 MiB`) hariç tutuldu; yalnız `CC-BY-4.0` indirildi | **`PASS`** |
| `ACQ01-05` | Bağımsız MD5, SHA-256 ve ZipSlip güvenliği | `4/4` MD5 `PASS`, `4/4` SHA-256 kayıtlı, `safe_extract_zip` + regresyon testi | **`PASS`** |
| `ACQ01-06` | CRS, geometri ve Türkiye kesişim doğrulaması | `TR_subbasins_1991_2020.shp` (`1.870` `L_b > 0` aktif alt-havza, `8.265` kayıt, `81` il, `7` bölge); `Coseismic_landslide_with_ID_studyarea.shp` (`9.571` poligon, `10` il, `4` bölge) | **`PASS`** |
| `ACQ01-07` | Etiket sınıflarının sıkı ayrımı ve `0` sahte negatif | `VERIFIED_LANDSLIDE_POLYGON` ≠ `SUBBASIN_ANNUAL_AGGREGATED_RECORD`; `4.603` `L_b=0` alt-havza `UNLABELED`; `verified_negative_count = 0` | **`PASS`** |
| `ACQ01-08` | Yeni model eğitimi ve bulut yüklemesi yok | `training_executed = false`, `cloud_upload_performed = false` | **`PASS`** |
| `ACQ01-09` | Mevcut `LS-P1` / `LS-P1R` ve ERA5 / EWDS izolasyonu | Önceki tüm modeller ve aktif PowerShell süreçleri değiştirilmedi | **`PASS`** |
| `ACQ01-10` | Kaynak sınırları (`<= 2` CPU thread, `<= 2 GiB` RSS) | Peak OS RSS `89,895 MiB`, `<= 2` CPU thread, `148,375 s` | **`PASS`** |
| `ACQ01-11` | `0` frontend, `0` migration, `main` merge yok | Yalnız Python eğitim/edinim modülü, regresyon testi ve Türkçe raporlar | **`PASS`** |
| `ACQ01-12` | Ulusal operasyonel yeterlilik ve bilimsel sınırlar | `national_operational_readiness = false`, `NOT_CALIBRATED`, `forecast_active = false`, `official_warning = false`, `lightgbm_blocked = true` | **`PASS`** |

---

## 2. Teslim Edilen Rapor ve Kod Dosyaları

- **Kod & Testler:**
  - `scripts/afet360_training/landslide_multi_region_acquisition.py`
  - `tests/integration/test_model03e_acq01_landslide.py`
- **Türkçe Teknik Raporlar (`8/8`):**
  - `docs/reports/MODEL_03E_ACQ01_SOURCE_REGISTRY.md`
  - `docs/reports/MODEL_03E_ACQ01_ACQUISITION_REPORT.md`
  - `docs/reports/MODEL_03E_ACQ01_LANDSLIDE_INVENTORY_QA.md`
  - `docs/reports/MODEL_03E_ACQ01_EVENT_DEDUPLICATION_REPORT.md`
  - `docs/reports/MODEL_03E_ACQ01_NATIONAL_COVERAGE_MATRIX.md`
  - `docs/reports/MODEL_03E_ACQ01_TRAINING_READINESS.md`
  - `docs/reports/MODEL_03E_ACQ01_RESOURCE_REPORT.md`
  - `docs/reports/MODEL_03E_ACQ01_ACCEPTANCE_MATRIX.md`
