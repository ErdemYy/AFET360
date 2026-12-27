# AFET360 — AVALANCHE-3 Kar Örtüsü Çift Paydalı Alan Muhasebesi Raporu

**Tarih:** 27 Aralık 2026 · **Sözleşme:** `SnowAreaAccountingContract` (`av3.snow_observations.v1`)

---

## 1. Çift Payda ve Alan Korunumu Kuralı

Her sahne (`36/36`) için 9 ayrı alan metriği (`total_target_area_km2`, `source_footprint_area_km2`, `valid_observation_area_km2`, `classified_area_km2`, `snow_covered_area_km2`, `snow_free_area_km2`, `cloud_obscured_area_km2`, `invalid_area_km2`, `unobserved_area_km2`) ve iki ayrı oran (`snow_fraction_of_target_area`, `snow_fraction_of_valid_observed_area`) üretilmiştir.

- **Geçerli gözlem yoksa `NULL`:** `van_bahcesaray` `2024-02-20` MODIS Aqua sahnesinde `valid_observation_area_km2 = 0,00 km²` (`cloud = 175,16 km²`) olduğundan her iki oran da `NULL` olarak kaydedilmiştir.
- **Alan korunumu:** Tüm 36 sahnede `snow_covered_area_km2 + snow_free_area_km2 == valid_observation_area_km2` doğrulanmıştır.
- **Yöntem etiketi:** `RASTER_PIXEL_AREA_SAMPLING` açıkça etiketlenmiştir; footprint kapsaması gözlem kapsaması olarak sunulmamıştır (`footprint_coverage_is_observation_coverage=false`).
- Örtüşen sahne alanları toplanmamıştır.
