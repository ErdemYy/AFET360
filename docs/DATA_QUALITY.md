

## FL-2C Veri Kalitesi Güncellemesi (2026-12-15)
- `source_record_count = 63` (61 DFO + 2 CEMS), `source_product_count = 6`, `canonical_event_count = NULL` (`UNRESOLVED_MANUAL_REVIEW`: `DFO-4764 / EMSR364`).
- `by_event_type = {"UNKNOWN": 63}` (`trigger_cause_raw` ham değerleri korundu).
- Q09: `batch_comparison_status = ASSESSED` (1.953 çift), `database_comparison_status = NOT_RUN` (offline dry-run; CI izole PostGIS'te `ASSESSED`).
- Q10: `61 NOT_APPLICABLE`, `2 CONFLICTS_FOUND` (`geometry`).
