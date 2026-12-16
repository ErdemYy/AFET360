# AFET360 — Çığ (Avalanche) Modülü Meteorolojik Özellik Devir Sözleşmesi

**Tarih:** 2026-12-16 | **Sözleşme:** `AvalancheMeteorologicalFeatureHandoff` (`met7.avalanche_handoff.v1`)

## 1. Teslim Edilen 16 Meteorolojik Özellik
1. `new_snowfall_depth_cm` *(GHCN `0/59` -> `NULL`)*
2. `snow_depth_cm` *(GHCN `SNWD` 43/59 istasyon)*
3. `snow_water_equivalent_mm` *(doğrudan kaynak yok -> `NULL`; asla sahte üretilmez)*
4. `snow_density_kg_m3` *(doğrudan kaynak yok -> `NULL`)*
5. `snowfall_24h_cm`, `snowfall_48h_cm`, `snowfall_72h_cm` *(gerçek birikim aralığı kanıtıyla)*
6. `recent_wind_speed_ms`, `recent_wind_direction_deg`, `recent_wind_gust_ms` *(ISD / MET-5R)*
7. `temp_24h_change_c` *(MET-4R)*
8. `freeze_thaw_favorable_day` *($T_{\max}>0$ ve $T_{\min}<0$ — günlük araştırma koşulu, döngü sayısı `NULL`)*
9. `rain_on_snow_status` *(sıvı faz kanıtı yoksa `PRECIP_ON_SNOW_PHASE_UNKNOWN`)*
10. `rapid_warming_flag`
11. `snow_transport_env_favorable` *(çevresel gösterge; gerçek wind slab veya kırılma düzlemi değildir)*
12. `temporal_completeness_ratio`, `terrain_elevation_m`, `source_spatial_support`

## 2. Kesin Çığ Sınırları
- `avalanche_susceptibility_score = NULL`, `snowpack_stability_verified = false`, `official_warning = false`.
- Gelecekteki Çığ Modülü için eksik katmanlar: yüksek irtifa dağ geçidi istasyonları, ölçülmüş SWE/yoğunluk, kar paketi stratigrafisi/stabilite testleri ve doğrulanmış Türkiye çığ olay envanteri.
