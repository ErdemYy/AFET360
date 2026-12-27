# AFET360 — AVALANCHE-8 Referans Baseline Hazırlık Raporu

**Tarih:** 27 Aralık 2026 · **Genel Durum:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY`

| Baseline Kimliği | Aile | Mevcut Statü | Fit İzni | Gerekli Veri |
| --- | --- | --- | :---: | --- |
| `TOPOGRAPHIC_SUSCEPTIBILITY_BASELINE` | `STATIC_TERRAIN_PROXY` | `RESEARCH_PROXY_ONLY_NOT_VALIDATED` | `false` | Gözlenmiş `OBSERVED_RELEASE_POLYGON` |
| `ELEVATION_SLOPE_RESEARCH_BASELINE` | `STATIC_TERRAIN_PROXY` | `RESEARCH_PROXY_ONLY_NOT_VALIDATED` | `false` | Gözlenmiş başlangıç poligonu + kontrol alanı |
| `SEASONAL_CLIMATOLOGY_BASELINE` | `CLIMATOLOGICAL_REFERENCE` | `INSUFFICIENT_DATA_FIT_BLOCKED` | `false` | `>= 10` kış sezonu sürekli kurum envanteri |
| `METEOROLOGICAL_PERSISTENCE_BASELINE` | `TEMPORAL_PERSISTENCE` | `INSUFFICIENT_DATA_FIT_BLOCKED` | `false` | Günlük sürekli çığ aktivitesi + yüksek irtifa meteoroloji |
| `EVENT_FREQUENCY_BASELINE` | `EMPIRICAL_BASE_RATE` | `INSUFFICIENT_DATA_FIT_BLOCKED` | `false` | Yansız bölgesel envanter + doğrulanmış olay-yok günleri |
| `LOGISTIC_REGRESSION_FEASIBILITY` | `SUPERVISED_BINARY_CLASSIFIER` | `INSUFFICIENT_DATA_FIT_BLOCKED` | `false` | `>= 50` pozitif + `>= 30` doğrulanmış negatif + strict-as-of |
| `POISSON_COUNT_MODEL_FEASIBILITY` | `COUNT_REGRESSION` | `INSUFFICIENT_DATA_FIT_BLOCKED` | `false` | Tam mevsimsel/günlük sayımlar + gözlem eforu offset'i |

**Kural:** AV-4R ağırlıklı duyarlılık skoru çığ gerçekleşme olasılığı değildir (`av4r_score_is_event_probability = false`). Etiket yetersizliğinde fit edilmiş model veya tahmin skoru üretilmemiştir.
