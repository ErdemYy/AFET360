# AFET360 — Tam Katalog UTC Zaman Agregasyonu Sözleşmesi (EQ-BE2)

- **Uç Nokta:** `GET /api/v1/earthquakes/canonical-events/temporal-aggregation`
- **Granülariteler:** `hour`, `day`, `week`, `month`, `year` (sınırlı `max_buckets <= 2000`; aşım durumunda `HTTP 422`)
- **Aralık Semantiği:** Kesin UTC yarı-açık `[bucket_start, bucket_end)` (`date_trunc(:granularity, origin_time AT TIME ZONE 'UTC') AT TIME ZONE 'UTC'`). Artık gün (`29 Şubat`), gün/ay/yıl devri ve saat dilimli girdiler UTC'ye normalize edilir.

## 1. Uzlaşma ve Kapsama Ayrımı

- Her yanıtta `total_filtered_count`, `bucket_count`, `bucket_event_sum` ve `reconciled = (bucket_event_sum == total_filtered_count)` döndürülür.
- Boş dilimler (`0` olay) fiziksel depremin yokluğu olarak yorumlanmaz; ISC `2023–2026` bülten gecikmesi ve katalog kapsama farkı `coverage_disclosure` alanında açıkça bildirilir.

## 2. Canlı Doğrulama ve Performans

- `eq2-aegean-v1` (`month`): `414` kova, `bucket_event_sum = 11.026 == total_filtered_count`, `reconciled = true`, p50 `46.96 ms`, p95 `60.07 ms`.
- `eq4-mugla-offshore-lowmag-v2` (`month`): `203` kova, `bucket_event_sum = 48.934 == total_filtered_count`, `reconciled = true`, p50 `53.94 ms`, p95 `75.62 ms`.
- `EXPLAIN (ANALYZE, BUFFERS)` (`48.934` olay aylık agregasyon): **`18.280 ms`**.
