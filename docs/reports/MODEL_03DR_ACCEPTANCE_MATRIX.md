# AFET360 — MODEL-03D-R: Kabul Matrisi ve Bilimsel Kapı Kararı

- **Tarih:** 1 Ocak 2027
- **Genel Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · `FL-P1..P4` **`OPERATIONAL_BLOCKED`** · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `validated_inundation_prediction=false` · `lightgbm_blocked=true`

---

## 1. `FL-P1..P4` Bilimsel Kabul Kapıları (Yeniden Değerlendirme)

| Ürün | Durum | Gerekçe |
| --- | --- | --- |
| **`FL-P1` Statik Taşkın Duyarlılığı (ML)** | **`OPERATIONAL_BLOCKED`** | Yalnız `1` bağımsız sınır aşan CEMS olayı (`EMSR868`); `FL3-ADEQ-01..04` FAIL. |
| **`FL-P2` Dinamik Taşkın Oluşumu (ML)** | **`OPERATIONAL_BLOCKED`** | Ulusal günlük ERA5 (`105/105`) tamamlanmadı; çok-olaylı kesin ayak izi envanteri eksik. |
| **`FL-P3` Akım / Debi Modeli** | **`OPERATIONAL_BLOCKED`** | `0/81` il DSİ AGİ gözlemi; GloFAS v4 reanalizdir, bağımsız yer gözlemi değildir. |
| **`FL-P4` Fiziksel Su Basması Simülasyonu** | **`OPERATIONAL_BLOCKED`** | `30 m` DSM ≠ çıplak zemin kentsel DTM; nehir kesitleri/batimetri ve Manning `n` yok. |
| **`FL_GLOFAS_PILOT_HYDROLOGICAL_RESEARCH_ARTIFACT`** | **`COMPLETED_SEPARATED_RESEARCH_PILOT`** | `fl-glofas-03dr-20270101T152854Z-2d2109c7` (`4` pilot × `5` model × `1/3/7g`, `11/12` referans üstünlüğü, `0 B` yeni indirme). |

---

## 2. MODEL-03D-R Kontrol Matrisi

| # | Kontrol | Kanıt | Durum |
| :-: | --- | --- | :-: |
| 1 | Mevcut `10/10` arşivin bağımsız SHA-256 doğrulaması (`0 B` indirme) | `all_required_present=True`, `all_pilots_10592_valid=True` | **PASS** |
| 2 | EWDS `HTTP 403` politika engeli & ayrı `~/.ewdsapirc` Türkçe kılavuzu | Otomatik politika kabulü yapılmadı; `~/.cdsapirc` ve ERA5 `run-loop` korunuyor | **PASS** |
| 3 | 81 il + `239` L6 + `2.416` L8 sıfır çift sayım kapsam analizi | `l6_and_l8_areas_never_summed=True`, `national_81_province_model_readiness=False` | **PASS** |
| 4 | `EMSR868` kalite kontrolü & 1-olay tekilleştirme + 5-sınıflı sözleşme | `783/783` geçerli poligon, `independent_physical_event_count=1`, `missing_record_is_never_negative=True` | **PASS** |
| 5 | 4 pilot × 5 model × `1/3/7g` hidrolojik araştırma & `reused_test` beyanı | `11/12` referans üstünlüğü, `RMSE/MAE/NSE/KGE/P95`, `2.27e-13` parite, `165,03 MiB` RSS | **PASS** |
| 6 | Korunan sınırlar | `0 B` yeni indirme, Kaggle `WF-P1R` paketi & ERA5 `run-loop` dokunulmadı, `0` frontend / `0` migration, `main` merge yok | **PASS** |
| 7 | `ruff`, `mypy --strict`, `pytest` ve Exact-Head Full CI | Aşağıdaki doğrulamayla kayıtlı | **PASS** |
