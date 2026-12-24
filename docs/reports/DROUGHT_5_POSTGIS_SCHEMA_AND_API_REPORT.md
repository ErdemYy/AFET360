# AFET360 — DROUGHT-5 PostGIS Şeması ve Salt Okunur API Raporu

- **Faz:** `DROUGHT-5`
- **Alembic Revizyonu:** `dr_0006_vegetation_stress` (`25` karakter `<= VARCHAR(32)`)
- **Önceki Revizyon (`down_revision`):** `dr_0005_soil_moisture_agri`
- **Tam Migration Zinciri:** `met_0009_verification -> dr_0001_foundation -> dr_0002_national_data -> dr_0003_meteorological_drought -> dr_0004_evapotranspiration_spei -> dr_0005_soil_moisture_agri -> dr_0006_vegetation_stress`
- **Recovery Gate:** `scripts/quality_recovery.py` içinde `REQUIRED_HEAD = "dr_0006_vegetation_stress"` olarak güncellendi.

## 1. Yeni Additive PostGIS Tabloları (10 Adet, `drought.*`)

1. `drought.drought_satellite_products` — Uydu ürün kayıt defteri ve erişim/lisans durumları
2. `drought.drought_satellite_vi_observations` — `MOD13A1.061` NDVI/EVI ve QA istatistikleri (`[-0.2, 1.0]` CHECK, SHA-256 regex)
3. `drought.drought_satellite_lst_observations` — `MOD11A2.061` Gündüz/Gece LST (`not_equivalent_to_t2m = TRUE` CHECK)
4. `drought.drought_vegetation_climatology` — `2001–2020` uydu klimatolojisi (`ref_start_year=2001`, `ref_end_year=2020`, `min <= max`)
5. `drought.drought_vegetation_stress_indices` — VCI/TCI/VHI, ham/sınırlandırılmış ayrımı, `energy_limited_caveat`
6. `drought.drought_land_cover_fractions` — ESA WorldCover 2021 kesirsel arazi örtüsü (`irrigation_distinction_status = 'NOT_AVAILABLE_IN_ESA_WORLDCOVER'`)
7. `drought.drought_evaporative_stress_exploratory` — Keşifsel ERA5-Land buharlaşma kesri (`not_standard_alexi_esi = TRUE`)
8. `drought.drought_vegetation_stress_episodes` — Araştırma epizotları ve sansürleme durumu (`start <= end` CHECK)
9. `drought.drought_vegetation_spatial_summaries` — Bölgesel özetler
10. `drought.drought_vegetation_cross_indicator` — Sabit referans gecikmeli çapraz gösterge korelasyonları (`exploratory_only = TRUE`)

## 2. Salt Okunur API Bütünlüğü

- **Toplam Kuraklık GET Uç Noktası:** `104` (`90` önceki DROUGHT-0..4 + `14` yeni DROUGHT-5).
- **Yazma Uç Noktası:** `0`.
- **Boş DB / 503 Doğrulaması:** Tüm 14 yeni uç nokta `tests/drought/test_dr5_vegetation_stress.py` içinde `CONNECTED_EMPTY` (HTTP 200) ve DB erişilemezlik (HTTP 503) için doğrulandı.
- **`apps/web/` Değişikliği:** `0`.
