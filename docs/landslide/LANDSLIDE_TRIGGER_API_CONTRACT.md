# AFET360 — LS-4 Dinamik Tetikleyici ve Mekânsal-Zamansal Analiz API Sözleşmesi

**Tarih:** 2026-12-16  
**Ön ek:** `/api/v1/landslide`  
**Rol:** Salt okunur (`afet360_app`), `MODEL_NOT_TRAINED`, `forecast_active=False`, `official_warning=False`

## 1. LS-4 Yeni Uç Noktalar (11 Adet; Mevcut 34 LS-0..LS-3 Korunur = 45 Toplam)

| Yöntem | Yol | DB Bağımlılığı | Açıklama |
|---|---|---|---|
| `GET` | `/api/v1/landslide/episodes` | Hayır | 8 Doğu Karadeniz yağış epizodunun tarih hassasiyeti, payı ve öncül uygunluk durumu |
| `GET` | `/api/v1/landslide/episodes/{episode_id}` | Hayır | Tekil epizot detayı |
| `GET` | `/api/v1/landslide/episodes/{episode_id}/temporal-evidence` | Hayır | DOI/URL kanıtları, zaman dilimi, konservatif kesim (`cutoff_utc`) ve belirsizlik notları |
| `GET` | `/api/v1/landslide/episodes/{episode_id}/weather` | Evet (503) | Saatlik meteoroloji zaman serisi (`period_class` ayrı, `as_of_eligible=False`, `limit<=500`) |
| `GET` | `/api/v1/landslide/episodes/{episode_id}/antecedent-factors` | Evet (503) | Sızıntısız `24s/72s/7g/30g` öncül özellikler + ayrı `event_period`; `YEAR` epizotlarda `BLOCKED_INSUFFICIENT_TEMPORAL_PRECISION` |
| `GET` | `/api/v1/landslide/analysis/spatiotemporal` | Hayır | Genel mekânsal-zamansal özet ve Earthquake PR #7 çapraz afet hazırlık durumu |
| `GET` | `/api/v1/landslide/analysis/episode-distribution` | Hayır | Epizot-dengeli vs footprint-ağırlıklı dağılım, Doğankent `%58,37` uyarısı ve pseudo-replication koruması |
| `GET` | `/api/v1/landslide/analysis/terrain-associations` | Hayır | Rize pilotu keşifsel arazi ilişkileri (`1.209/1.211` `<4` etkili piksel ve `3.998` parçalı yamaç birimi uyarısıyla) |
| `GET` | `/api/v1/landslide/analysis/trigger-associations` | Hayır | `N=5` tarihli epizot keşifsel tetikleyici özeti (`EXPLORATORY_NOT_VALIDATED`) |
| `GET` | `/api/v1/landslide/analysis/readiness` | Hayır | 13 boyutlu fail-closed LS-5 model hazırlık değerlendirmesi (`NOT_MODEL_READY`) |
| `GET` | `/api/v1/landslide/analysis/limitations` | Hayır | Korunan açık bilimsel ve erişim engelleri listesi |
