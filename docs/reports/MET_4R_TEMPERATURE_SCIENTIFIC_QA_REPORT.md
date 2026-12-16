# AFET360 — MET-4R Sıcaklık Epizotları Bilimsel Kalite Güvencesi (QA) Raporu

**Tarih:** 2026-12-16  
**Kapsam:** `apps/api/afet360_api/meteorology/temperature_extremes.py` bilimsel bütünlük sertleştirmesi ve 59 gerçek Türkiye GHCN-Daily istasyonunun (2021–2025) yeniden doğrulaması.

---

## 1. MET-4R Bilimsel Düzeltmeler

1. **Girdi Bütünlüğü ve Çatışma Koruması (`validate_temperature_series_for_episodes`):**
   - `_detect_single_variable_episodes()` içindeki sessiz `dict` üzerine yazma davranışı kaldırıldı.
   - Çelişkili mükerrer tarihler (`Conflicting duplicate`), kaynak revizyon çatışmaları (`Source revision conflict`), karışık istasyon/grid kimlikleri, geçersiz kaynak QC bayrakları ve sıralanmamış tarihler hata fırlatarak engellenir; birebir tekrarlar (`exact_duplicate_days`) muhasebeleştirilir.
2. **7 Durumlu Gün ve 5 Durumlu Sınır Sınıflandırması (`EpisodeDayStatus`, `EpisodeBoundaryStatus`):**
   - Eksik gözlem (`INTERRUPTED_BY_MISSING_OBSERVATION`) ile eksik baseline eşiği (`INTERRUPTED_BY_MISSING_THRESHOLD`) kesin olarak ayrıldı.
   - Dönem başı/sonu epizotları `LEFT_CENSORED` / `RIGHT_CENSORED`, komşu günleri doğrulanan epizotlar `CONFIRMED` olarak etiketlenir.
3. **Don (`FD`), Buz (`ID`) ve Tropikal Gece (`TR`) MET-3R Tamlık Uyumu (`compute_frost_and_ice_season_summary`):**
   - Yıllık `<=15` eksik gün VE aylık `<=3` eksik gün kuralı uygulandı; eksik yıllarda strict yıllık değerler `None`, ham keşifsel sayılar ayrı `raw_exploratory_*` alanlarında tutulur.
   - `frost_free_span_days` yalnızca ilkbahar son donu ile sonbahar ilk donu arasında `0` eksik `Tmin` günü olduğunda doğrulanmış (`frost_free_span_verified=true`) olarak döndürülür.
4. **Bileşik Gündüz/Gece Sıcaklığı QA'sı (`detect_compound_day_night_heat`):**
   - Aynı takvim günü eşleşmesinde `Tmax >= Tmin` fiziksel tutarlılığı kontrol edilir (`tmax_lt_tmin_conflict_days`).
   - `min_duration_days` tanım kimliğiyle birebir doğrulanır (`min_duration_days=3`).
   - Gündüz (`cumulative_exceedance_c`) ve gece (`secondary_cumulative_exceedance_c`) eşik aşımları ayrı kaydedilir.
   - `ERA5_NATIVE_CELL` varlıklarında `noaa_ghcn_daily` varsayılan provenance'ı asla taşınmaz (`_default_provenance_for_entity`).
5. **Kararlı Bileşik Epizot Kimliği (`_make_episode_id`):**
   - Kimlik özeti `entity_id`, `entity_type`, `definition_id`, `definition_version`, `source_dataset_id`, `source_revision`, `threshold_version`, `cross_year_policy`, `start_date`, `end_date` ve `analysis_run_id` alanlarının bileşik SHA-256 özetidir.

---

## 2. 59 Gerçek GHCN-Daily İstasyonunda Yeniden Doğrulama (2021–2025)

| Gösterge | MET-4 Önceki | MET-4R Yeni | Bilimsel QA Açıklaması |
| :--- | ---: | ---: | :--- |
| `hw_tx90p_3d` (`20/59` istasyon) | `398` | **`398`** (`272` `CONFIRMED`, `126` `CENSORED/INTERRUPTED`) | `0` mükerrer çatışma; epizotların `%31,7`'si eksik komşu/sınır sansürlü |
| `hw_tx90p_5d / 6d / hw_abs35c_3d` | `133 / 85 / 513` | **`133 / 85 / 513`** | 3/5/6 gün tanımları örtüşür; bağımsız afet sayısı gibi toplanmaz |
| `cw_tn10p_3d / 5d / 6d / cw_abs0c_3d` | `211 / 42 / 17 / 1.300` | **`211 / 42 / 17 / 1.300`** (`44` cross-year) | Yıl sınırını aşan 44 soğuk epizot korundu |
| `compound_tx90p_tn90p_3d / tr20_3d` | `79 / 37` | **`79 / 37`** (`0` `Tmax < Tmin` çatışması) | Gündüz + gece aşımı ayrı hesaplandı |
| Strict tam `FD/TR` istasyon-yılı (`295` içinden) | Uygulanmadı | **`26 / 295` (`%8,8`)** | Kalan `269` istasyon-yılı eksik veri nedeniyle `PARTIAL` (`strict=None`) |
| Doğrulanmış `0`-eksik-gün frost-free span | Uygulanmadı | **`0 / 295`** | Ara günlerde eksik gözlem bulunduğu için kesin don-serbest süre ilan edilmedi |
