# AFET360 — Deprem Backend Performans Benchmark ve EXPLAIN ANALYZE Raporu (EQ-7)

- **Ortam:** İzole PostGIS 17 / PostGIS 3.6 (`127.0.0.1:55439`) + salt-okunur FastAPI (`afet360_app`, `http://127.0.0.1:18087`, `SelectorEventLoop`)
- **Toplam doğrulama süresi:** `78.09 s` (izole DB ayağa kaldırma + 2× arşiv import + EXPLAIN + 50 canlı HTTP smoke + güvenlik + benchmark + `pg_dump`/`pg_restore` + temiz kapatma)
- **OS-düzeyi işlem RAM (`GetProcessMemoryInfo`):**
  - Çalışma kümesi (Working Set): **`293.75 MiB`**
  - Tepe çalışma kümesi (Peak Working Set): **`449.50 MiB`** (tercih edilen `< 2 GiB` ve sert üst sınır `<= 4 GiB` içinde; GPU kullanılmamıştır)

## 1. PostgreSQL / PostGIS `EXPLAIN (ANALYZE, FORMAT JSON)` Sonuçları

| Sorgu | Plan Düğümü | Planlama Süresi (ms) | Yürütme Süresi (ms) | Durum |
| --- | --- | ---: | ---: | --- |
| `canonical_events_bbox_time` | `Limit` | 0.267 | **0.115** | `PASS` |
| `fault_segments_gist` (`ST_Intersects` GiST) | `Limit` | 13.721 | **1.019** | `PASS` |
| `cluster_memberships_lookup` | `Limit` | 0.161 | **0.119** | `PASS` |
| `analytics_runs_snapshot` | `Limit` | 0.234 | **0.053** | `PASS` |
| `sequences_recent` | `Limit` | 0.201 | **0.030** | `PASS` |

## 2. Sınırlı Eşzamanlılık HTTP Benchmark Sonuçları (`concurrency = 1, 3, 5`)

Ölçüm kapsamı: 8 temsili uç nokta (`/capabilities`, `/canonical-events?limit=50`, `/faults/geojson?limit=100`, `/analytics/runs`, `/clustering/geojson`, `/clustering/clusters/{id}/members?limit=100`, `/research-models/evaluations`, `/hazard/ground-motion-scenarios`), 3 ısınma isteği + eşzamanlılık başına 24 ölçüm isteği (ortalama yanıt boyutu: `21.242 bayt`).

| Eşzamanlılık (`concurrency`) | İstek | Hata | RPS | p50 (ms) | p95 (ms) | Max (ms) | Ortalama Bayt | Hedef (`p95 <= 1000 ms`) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `1` | 24 | 0 | **152.87** | 0.0 | **16.0** | 16.0 | 21.242 | `PASS` |
| `3` | 24 | 0 | **220.18** | 15.0 | **31.0** | 47.0 | 21.242 | `PASS` |
| `5` | 24 | 0 | **255.32** | 16.0 | **47.0** | 62.0 | 21.242 | `PASS` |

- En yüksek eşzamanlılıkta (`concurrency = 5`) dahi `p95 = 47.0 ms` (`max = 62.0 ms`, `0` hata) ölçülerek `<= 1.000 ms` hedefi **21× farkla** karşılanmıştır.
- Benchmark yalnızca sınırlı yük (`<= 5` eşzamanlılık) ile çalıştırılmış ve paralel wildfire ediniminin kaynaklarını etkilememiştir.
