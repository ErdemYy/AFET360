# AFET360 — AVALANCHE-8R Zamansal ve Mekânsal Sızıntı (Leakage) QA Raporu (`AVALANCHE_8R_LEAKAGE_QA_REPORT`)

**Tarih:** 27 Aralık 2026 · **Yöntem Sürümü:** `av8r.model_verification.v2` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Kronolojik Split ve Gerçek Embargo (`build_winter_season_chronological_splits`)

- **Parametre Doğrulaması:** `embargo_days >= 0`, `val_seasons_count >= 1`, `test_seasons_count >= 1` (`bool` hariç tamsayı); geçersiz parametreler `ValueError` ile reddedilir.
- **Kayıt ve Zaman Bütünlüğü:** `YYYY-YYYY` ardışık kış sezonu biçimi, mükerrer `record_id`, çelişen zaman aralığı (`feature_window_start_utc > feature_window_end_utc` veya `label_horizon_end_utc < feature_window_end_utc`) ve eksik zaman damgası (`MISSING_TIMESTAMPS_FOR_EMBARGO_ENFORCEMENT`) fail-closed denetlenir.
- **Gerçek Sınır Embargosu:** `train|val` sınırında `train.label_horizon_end_utc + embargo_days > min(val.feature_window_start_utc)` koşulunu ihlal eden train kayıtları; `val|test` sınırında `val.label_horizon_end_utc + embargo_days > min(test.feature_window_start_utc)` koşulunu ihlal eden val kayıtları fiilen `embargo_purged_*_record_ids` olarak ayrılır.
- **Olay Grubu Bütünlüğü:** Aynı `event_group_id` birden fazla katmana düşerse `LEAKAGE_DETECTED_EVENT_GROUP_STRADDLES_FOLDS` döndürülür.
- **Yetersiz Sezon:** `len(seasons) < test_seasons_count + val_seasons_count + 1` ise `INSUFFICIENT_SEASONS_FOR_CHRONOLOGICAL_SPLIT` ve `evaluation_permitted=false` döndürülür.

## 2. Mekânsal Sızıntı Koruması (`build_spatial_group_splits`)

Yalnız `record_id` ayrıklığı mekânsal bağımsızlık kanıtı kabul edilmez. Aşağıdaki 6 sızıntı mekanizması denetlenir:

1. **Eksik `group_key`:** `MISSING_SPATIAL_GROUP_ID`, `spatial_leakage_detected=true`.
2. **Mükerrer `record_id`:** `DUPLICATE_RECORD_IDS_DETECTED`, `spatial_leakage_detected=true`.
3. **Aynı olayın farklı coğrafi gruplarda tekrarı:** `canonical_event_id`/`event_id` çapraz grup denetimi (`SPATIAL_LEAKAGE_SAME_EVENT_ACROSS_GROUPS`).
4. **Çakışan mekânsal bloklar:** `bbox_wgs84` kesişimi (`SPATIAL_LEAKAGE_OVERLAPPING_BLOCKS`).
5. **Ortak DEM / meteorolojik hücre / feature support:** `dem_tile_id`, `meteo_cell_id`, `feature_support_id` paylaşımı tespit edilir; `purge_shared_support=true` ile train'den ayıklanır veya `false` iken `SPATIAL_LEAKAGE_SHARED_FEATURE_SUPPORT` bildirilir.
6. **WGS84 Jeodezik Sınır Komşuluğu (`min_buffer_km`):** `pyproj.Geod(ellps="WGS84")` ile train–test mesafesi ölçülür; `apply_spatial_buffer_purge=true` iken tampon içi kayıtlar `purged_buffer_record_ids` içine alınır.

## 3. Gerçek Veri Durumu

Mevcut Türkiye envanterinde gerçek doğrulama etiketleri yetersiz olduğundan (0 gözlenmiş başlangıç/yayılım poligonu, 0 doğrulanmış negatif etiket) bu fazda yalnızca split sözleşmesi ve sentetik regresyon testleri (`test_r04_*`, `test_r05_*`) yürütülmüştür.
