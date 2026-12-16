# AFET360 — MET-1R İstasyon Bilimsel Bütünlük ve QA Raporu

**Tarih:** 2026-12-16 · **Dal:** `antigravity/meteorology-met1-national-infrastructure` (PR #20)  
**Önceki Doğrulanmış HEAD:** `5cbabfa7d7e1c9ee96d3fb52326c7b7631cf3568` (CI `49795527126` SUCCESS)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (`MODEL_NOT_TRAINED`, `baseline_frozen=false`)

---

## 1. MET-1R Bilimsel Düzeltmeleri (`station_normalization.py` & `routes.py`)

1. **GHCN-Daily Zamansal Semantik (Bölüm 6):**
   - Günlük GHCN-Daily kayıtları için sahte `00:00:00+00:00` UTC zaman damgası üretimi kaldırıldı (`actual_observation_timestamp_utc = None`).
   - `observation_date`, `provider_climatological_day`, `time_precision` (`DAILY_LOCAL_NO_TIMESTAMP` / `DAILY_WITH_OBS_TIME_LOCAL`), `timezone_evidence` (`UNKNOWN_PROVIDER_LOCAL_OBSERVING_DAY`) ve ham `obs_time_raw` (CSV 8. sütun) ayrı saklanır.
2. **Duplicate ve Çatışan Gözlem Muhasebesi (Bölüm 7):**
   - İlk görülen kaydı sessizce tutup çelişen ikinci kaydı yutan yaklaşım kaldırıldı.
   - `normalize_ghcn_station_csv_with_accounting()` ve `normalize_isd_global_hourly_csv_with_accounting()` (`NormalizationAccountingResult`) eklendi: `source_record_count`, `exact_duplicate_count`, `conflicts` (`CONFLICTING_VALUE`, `DIFFERENT_QUALITY_FLAG`, `DIFFERENT_REPORT_TYPE`), `malformed_row_count` ve `quarantined_count` ayrı raporlanır.
3. **ISD Alan Bazlı Kalite Kodu Doğrulaması (Bölüm 8):**
   - `interpret_isd_quality_code()` eklendi; kalite kodu **`9`** artık hiçbir değişkende koşulsuz `VALID` kabul edilmez (`UNASSESSED` / `GROSS_LIMITS_ONLY_NOT_FULL_QC`, `scientific_eligible=False`).
   - `TMP`, `DEW`, `WND`, `SLP`, `VIS`, `AA1–AA4` ve `OC1` alanlarında bozuk sayısal değerler, geçersiz tarihler ve `NaN`/`Inf` parser'ı çökertmeden `malformed_row_count` içine kaydedilir.
4. **Yağış Birikim Bütünlüğü (Bölüm 9):**
   - `aggregate_precipitation_intervals()` ile `[observation_interval_start_utc, observation_interval_end_utc)` örtüşme kontrolü eklendi.
   - Bitişik örtüşmeyen aralıklar toplanır; tam/kısmi örtüşen veya çelişen aralıklar (ör. aynı saatte `1h` + `6h` kayıtları) **asla toplanmaz** (`CONFLICTING_OVERLAP`, `total_mm=None`); eksik saatler sıfırla doldurulmaz (`PARTIAL`); GHCN `is_multi_day_accumulation=True` kayıtları tek günlük analizlerden dışlanır.
5. **İstasyon Metadata ve Alias QA (Bölüm 10):**
   - Sonlu koordinat (`math.isfinite`), WGS84 sınırları, tarih aralığı (`record_start <= record_end`), `wmo_id_derivation_method` (`PROVIDER_EXPLICIT_WMO_COLUMN` vs `DERIVED_CANDIDATE_FROM_USAF_PREFIX_UNVERIFIED`) ve `station_relocation_evidence = NOT_AVAILABLE_IN_CATALOG` (katalogda bulunmayan taşınma bilgisi doğrulanmış gibi sunulmaz) eklendi.
6. **Klimatoloji Hazırlık Denetimi (Bölüm 11):**
   - AFET360 muhafazakâr araştırma kriteri (`>=350` gün/yıl, `>=24/30` yıl) ile tam **WMO-No. 1203** aylık %80 / ardışık eksik gün metodolojisi açıkça ayrıldı (`af360_conservative_rule_met` + `wmo_1203_rule_note`, `monthly_completeness_avg`, `max_consecutive_missing_years`, `baseline_frozen=false`).
7. **API Güvenlik ve Kapsam Sertleştirmesi (Bölüm 12):**
   - `/geography/provinces/{id}/geometry` için `2 MiB` payload üst sınırı ve boş geometri reddi eklendi; `DbStatus` `CONNECTED_EMPTY` / `FILTERED_EMPTY` ayrımını destekler.
8. **İstasyon–ERA5 Grid Karşılaştırma QA (Bölüm 13):**
   - 7 istasyonluk 2024 pilotunda `ERA5 − ISD` işaret yönü yeniden doğrulandı: Burdur (`-2,115 °C`, `Δh = -294 m`), Ardahan (`+1,704 °C`, RMSE `3,367 °C`), Edirne (`+0,038 °C`, MAE `0,977 °C`).
   - Yükseklik farkının hata nedeni olması doğrudan kanıtlanmış nedensellik değil **araştırma hipotezi** olarak kaydedildi; düzensiz gözlem frekansı, rüzgâr ölçüm yüksekliği/maruziyet farkı ve ERA5 SYNOP asimilasyonu nedeniyle bu pilot **bağımsız tahmin doğrulaması değildir**.
