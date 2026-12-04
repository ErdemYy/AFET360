# AFET360 — Deprem Atlası Gelişmiş Sunucu-Tarafı Sorgu Sözleşmesi (EQ-BE2)

- **Uç Nokta:** `GET /api/v1/earthquakes/canonical-events` (geriye dönük uyumlu eklemeli genişletme)
- **Kapsam:** Salt-okunur, `SET LOCAL statement_timeout = '8000ms'`, `LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`

## 1. Desteklenen Sunucu-Tarafı Filtreler

| Parametre | Tip / Kısıt | Semantik |
| --- | --- | --- |
| `snapshot_label`, `run_id`, `aoi` | Mevcut sözleşme | Değişmez snapshot ve onaylı AOI kapsamı |
| `bbox` | `west,south,east,north` (WGS84) | `-180..180`, `-90..90`, `south < north`; antimeridyen (`west > east`) sessiz yanlış sonuç yerine `HTTP 422` ile reddedilir |
| `start`, `end` | UTC ISO-8601 | Yarı-açık aralık `[start, end)`; `start >= end` → `HTTP 422` |
| `min_magnitude`, `max_magnitude` | `-10..15` | `min > max` → `HTTP 422` |
| `magnitude_type` | Aile veya tam tip | `ML_FAMILY`, `MW_FAMILY`, `MB_FAMILY`, `MD_FAMILY` veya tam ölçek (`ml`, `mw`) |
| `min_depth_km`, `max_depth_km` | `-5..1000` | `min > max` → `HTTP 422` |
| `unknown_depth` | `include` \| `exclude` \| `only` | `only` sayısal derinlik sınırlarıyla birlikte `HTTP 422` döner |
| `provider`, `provider_scope` | `preferred` \| `any_contributing` | `any_contributing` JSONB `c.providers_present @> ...` kullanır; çoklu sağlayıcılı kanonik olay **asla** iki kez sayılmaz |
| `cursor`, `offset`, `limit` | Keyset cursor veya offset (`limit <= 100`) | Deterministik sıralama `origin_time DESC, canonical_event_id ASC`; `cursor` ile sıfır-dışı `offset` birlikte reddedilir |
| `include_total` | `bool` (varsayılan `true`) | Aynı filtreler üzerinden kesin `total_filtered_count` döner |

## 2. İndeks ve Canlı Benchmark Kanıtı (48.934 Muğla v2 & 11.026 Ege)

- Eklenen bileşik indeksler (`eq_be2_advanced_backend`): `ix_eq_canonical_run_time_id (reconciliation_run_id, origin_time, canonical_event_id)` ve `ix_eq_canonical_run_lat_lon (reconciliation_run_id, latitude, longitude)`.
- `EXPLAIN (ANALYZE, BUFFERS)` bbox + sıralı sayfa: **`0.128 ms`**.
- Canlı p50 / p95 gecikmeler:
  - Muğla v2 filtresiz (`48.934`): p50 `36.33 ms`, p95 `486.86 ms` (`50.803` bayt)
  - Muğla v2 bbox (`16.661`): p50 `34.79 ms`, p95 `40.61 ms`
  - Muğla v2 sağlayıcı + derinlik (`23.570`): p50 `76.19 ms`, p95 `81.39 ms`
  - Muğla v2 birleşik filtre (`365`): p50 `29.92 ms`, p95 `40.92 ms`
  - Boş sorgu (`0`): p50 `59.22 ms`, p95 `80.50 ms` (`672` bayt)
  - Antimeridyen bbox (`175,36,-175,38`): **`HTTP 422`** · Keyset cursor sayfa 2 çakışma: **`0`**
