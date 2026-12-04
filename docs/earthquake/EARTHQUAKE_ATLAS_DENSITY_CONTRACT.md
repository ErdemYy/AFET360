# AFET360 — Deprem Atlası Yoğunluk (Density) Agregasyon Sözleşmesi (EQ-BE4)

- **Uç Nokta:** `GET /api/v1/earthquakes/canonical-events/density`
- **Filtre Tutarlılığı:** `/canonical-events` ve `/canonical-events/temporal-aggregation` ile birebir aynı `build_canonical_filter_sql` (`snapshot_label`, `bbox`, `start`/`end`, `min/max_magnitude`, `magnitude_type`, `min/max_depth_km`, `unknown_depth`, `provider`, `provider_scope` JSONB containment ile sıfır çift sayım, `reconciliation_status`) kullanılır.
- **Parametreler:** `cell_size_deg` (`0.05..1.0`, varsayılan `0.25°`), `max_cells` (`1..2000`, varsayılan `1500`), `SET LOCAL statement_timeout = '8000ms'`.

## 1. Canlı Benchmark & Uzlaşma Kanıtı (`127.0.0.1:18087`)

| Snapshot | Hücre Boyutu | Dönen Hücre | `total_filtered_count` | `reconciled` | `p50` | `max` |
| --- | ---: | ---: | ---: | --- | ---: | ---: |
| `eq4-mugla-offshore-lowmag-v2` | `0.25°` | `144` | **`48.934`** | **`true`** | **`82.78 ms`** | `354.31 ms` |
| `eq2-aegean-v1` | `0.25°` | `513` | **`11.026`** | **`true`** | **`49.98 ms`** | `69.06 ms` |

- **Bilimsel Ayrım:** `is_display_aggregation: true`, `not_physical_hazard_map: true`; EQ-5 bilimsel kümelendirme çalıştırmalarından ve PSHA sismik tehlike haritalarından kesin olarak ayrıdır. Hak kapsamı: `LOCAL_RESEARCH_ONLY; PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`.
