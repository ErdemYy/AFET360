# AFET360 — AVALANCHE-8 Mekânsal ve Zamansal Sızıntı (Leakage) Koruma Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** Protokoller kodlandı ve sentetik fixture'larla test edildi (`MODEL_NOT_TRAINED` — gerçek model değerlendirmesi yapılmadı)

## 1. Uygulanan Sızıntı Korumaları

1. **Kış Sezonu Bazlı Kronolojik Split (`build_winter_season_chronological_splits`):** `embargo_days=14`, değiştirilemez `immutable_held_out_test_seasons` ve olay grubunun tek fold içinde kalması (`LEAKAGE_DETECTED_EVENT_GROUP_STRADDLES_FOLDS` denetimi).
2. **Mekânsal Grup CV (`build_spatial_group_splits`):** `region_id`, `mountain_massif_id` (Leave-Mountain-Massif-Out) ve `spatial_block_id` (Spatial Block CV). Komşu DEM hücrelerinin rastgele train/test ayrılması yasaktır (`random_adjacent_cell_split_prohibited = true`).
3. **Rolling-Window Zamansal Örtüşme Kontrolü (`check_rolling_window_temporal_overlap`):** 72 saatlik kar/meteoroloji pencerelerinin train–test sınırında örtüşmesi yakalanır.
4. **Preprocessing & Eşik Kuralı:** Ölçekleme, eksik veri doldurma ve eşik seçimi yalnızca eğitim fold'u üzerinde yapılabilir; test verisinden hiperparametre/eşik seçilmez.
