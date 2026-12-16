# AFET360 — MET-0R Bilimsel Sözleşme Sertleştirme ve Güvenlik QA Raporu

**Tarih:** 2026-12-16  
**Dal / PR:** `antigravity/meteorology-met0-foundation` (Draft PR #19)  
**Önceki Doğrulanmış HEAD:** `03fea3599a76b6b3625f3006ed0b73bac66b569c` (CI `49782307757` SUCCESS)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`)

---

## 1. MET-0R Bilimsel Sözleşme Sertleştirmeleri

1. **ERA5-Land Timestamp-Aware Deaccumulation (`contracts.py`):**
   - Önceki saat-numarası tabanlı `deaccumulate_era5_land_hourly()` yerine tam UTC zaman damgalı, aralık doğrulamalı (`Era5LandHourlyStep`, `Era5LandDeaccumulationStatus`) sürüme geçildi.
   - `01:00 UTC` yeni günlük birikim başlangıcı (`VALID_DAILY_RESET_01UTC`), `00:00 UTC` önceki gün toplamı (`23→00 UTC` farkı), başlangıç saati `12:00 UTC` gibi öncülsüz kayıtlarda sahte yağış üretilmeden `value_mm=None` + `MISSING_PREDECESSOR` döndürülmesi, ay/yıl/artık yıl (`2024-02-28 23Z → 2024-02-29 00Z → 01Z`), eksik öncül saat, mükerrer/sırasız timestamp, `NaN`/`Inf`, negatif birikim, küçük sayısal negatif artefakt (`-1e-7 <= delta < 0` → `0.0` + `VALID_SMALL_NEGATIVE_CLAMPED`), eksik kaynak değeri yayılımı ve çok saatli birikim (`expected_interval_hours=3`) dâhil 14 uç durum birim testleriyle doğrulandı.
2. **Birim Dönüşümleri ve Değişken Bütünlüğü (`contracts.py`, `variable_registry.py`):**
   - Tüm birim dönüşümleri `math.isfinite()` kontrolüyle sertleştirildi (`NaN`/`±Inf` reddedilir).
   - `vertical_wind_shear_0_6km` iki ayrı bilimsel değişkene ayrıldı: **`bulk_shear_10m_500hpa_proxy`** (500 hPa sabit 6 km AGL değildir!) ve **`vertical_wind_shear_0_6km_agl`** (3B jeopotansiyel yükseklik + arazi yüksekliği + düşey interpolasyon gereksinimi açık).
   - Her değişkene fiziksel imkânsızlık sınırı ile istatistiksel aşırı değeri ayıran `qc_extreme_outlier_policy` eklendi (gerçek ekstrem değerler otomatik silinmez).
3. **Tarihsel Olay Sözleşmeleri (`contracts.py`):**
   - `UNKNOWN` hassasiyette uydurma tarih/zaman yasaklandı; `YEAR`/`MONTH` hassasiyette `is_exact_timestamp=True` reddedilir; benzersiz `source_record_ids`, `source_is_aggregate_summary=False` kilidi ve `reconciliation_evidence` olmadan `independent_event_count` ataması engellendi (`NULL` kalır).
4. **Ensemble Muhasebesi ve Strict As-Of Cutoff (`contracts.py`):**
   - `EnsembleSummaryContract`: `expected_member_count == 1 + expected_perturbed_member_count`, `available_member_count <= expected_member_count`, `completeness_fraction`, benzersiz `available_member_ids`, monoton artan quantile doğrulaması, `threshold_exceedance_fraction` tutarlılığı ve `CALIBRATED` durumunda `calibration_artifact_id` + `calibration_version` + `calibration_validation_evidence` zorunluluğu eklendi.
   - `ForecastTemporalEnvelope`: `research_cutoff_time` ve `is_available_at_cutoff()` eklendi (`publication_time > cutoff` ise `False`; `retrieved_at` asla `publication_time` yerine geçmez).
5. **Kaynak Lisansı Ayrımı (`source_registry.py`):**
   - `data_license`, `api_terms`, `acquisition_permission` ve `upstream_third_party_attribution_note` alanları ayrıldı (Open-Meteo CC BY 4.0 vs ticari dışı API ve NOAA GHCN/ISD WMO üçüncü taraf atıfları açık).

---

## 2. Güvenlik Checkpoint Denetimi

- `git diff antigravity/landslide-ls0-foundation..HEAD -- pnpm-workspace.yaml pnpm-lock.yaml scripts/quality_security.py` sonucu **boş (0 satır fark)** olarak doğrulandı.
- MET-0'da uygulanan üç ortak dosya (`pnpm-workspace.yaml`, `pnpm-lock.yaml`, `scripts/quality_security.py`) PR #14'te daha önce doğrulanmış dar ve içerik-doğrulamalı güvenlik yamasıyla birebir özdeştir.
- MET-0R'de yeni dependency veya güvenlik politikası değişikliği yapılmamıştır; hiçbir güvenlik kapısı kaldırılmamış veya gevşetilmemiştir.
