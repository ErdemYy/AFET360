# AFET360 — MET-5 Yağış ve Rüzgâr Salt Okunur API Sözleşmesi & Codex Frontend Handoff

**Toplam Meteoroloji Uç Noktası:** `76` (`61` mevcut MET-0..MET-4 + `15` yeni MET-5).  
**Politika:** Salt okunur (`GET`), `afet360_app` SELECT-only, `5000ms` sorgu zaman aşımı, `is_synthetic=false` varsayılan filtresi, boş DB'de dürüst `CONNECTED_EMPTY` (çevrimdışı sayılar asla canlı DB sayısı olarak sunulmaz).

## 1. Yeni 15 Uç Nokta

| Uç Nokta | Kaynak | Açıklama |
| :--- | :--- | :--- |
| `GET /api/v1/meteorology/precipitation/overview` | Live DB | Kalıcı yağış çalıştırma/pencere/epizot sayıları + `era5_acquisition_status=PARTIAL_PENDING_CDS_QUEUE` |
| `GET /api/v1/meteorology/precipitation/definitions` | Metadata | 17 kavram sicili, 5 günlük yağış araştırma eşiği (`10/20/25/50/100 mm`) ve Flood/Landslide/Wildfire handoff |
| `GET /api/v1/meteorology/precipitation/extremes` | Live DB | Yalnız `window_completeness = 'COMPLETE'` çok süreli yağış ekstremleri (`1h..72h`) |
| `GET /api/v1/meteorology/precipitation/windows` | Live DB | Tüm çok süreli pencereler (`COMPLETE`, `PARTIAL`, `CONFLICTING_OVERLAP`, `NOT_AVAILABLE`) |
| `GET /api/v1/meteorology/precipitation/episodes` | Live DB | Günlük yağış araştırma epizotları (`verified_storm=false`, `official_warning=false`) |
| `GET /api/v1/meteorology/precipitation/coverage` | Live DB | Yağış varlık/tam pencere kapsamı ve `national_continuous_grid_available=false` |
| `GET /api/v1/meteorology/wind/overview` | Live DB | Kalıcı rüzgâr çalıştırma/aşım sayıları + `era5_wind_in_core_manifest=false` |
| `GET /api/v1/meteorology/wind/definitions` | Metadata | 8 rüzgâr/hamle araştırma eşiği (`15/20/25/30 m/s`, `beaufort_equated_to_gust=false`) |
| `GET /api/v1/meteorology/wind/extremes` | Live DB | Sürekli rüzgâr (`SUSTAINED_WIND`) maksimum ve eşik aşımları |
| `GET /api/v1/meteorology/wind/gusts` | Live DB | Rüzgâr hamlesi (`WIND_GUST`, `OC1`) maksimum ve eşik aşımları |
| `GET /api/v1/meteorology/wind/direction` | Live DB | Dairesel ortalama yön (`unit_circular_mean_deg`), `R`, vektör vs skaler ortalama hız ve `calm_count` |
| `GET /api/v1/meteorology/wind/coverage` | Live DB | ISD pilot kapsamı (`2023–2024`, 7 istasyon) vs 1991–2025 GHCN ayrımı |
| `GET /api/v1/meteorology/analysis/compound-weather` | Live DB | Tam zaman örtüşmeli bileşik rüzgâr-yağış adayları (`verified_storm=false`) |
| `GET /api/v1/meteorology/analysis/extreme-value-readiness` | Live DB | GEV/GPD yeterlilik kapısı (`INSUFFICIENT_DATA` / `NOT_VALIDATED`; `return_levels_computed=false`) |
| `GET /api/v1/meteorology/analysis/precipitation-wind-quality` | Live DB | MET-5 veri kalitesi ve bilimsel sınır kapısı kayıtları |

## 2. Gelecekteki Codex Frontend Handoff (apps/web/ = 0 Değişiklik)
Aday görselleştirmeler: Daily precipitation chart, multi-duration accumulation window chart (`1h..72h`), rainfall episode inspector, station coverage map, wind speed/gust time series, circular wind rose (`calm` ayrı gösterim), threshold sensitivity, compound weather candidate view, EVT readiness badge. Earthquake/Flood/Landslide tasarım sistemi korunmalıdır.
