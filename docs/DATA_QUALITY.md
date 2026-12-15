# AFET360 — Taşkın Modülü Veri Kalitesi Özeti (`DATA_QUALITY.md`)

**Güncelleme:** 15 Aralık 2026 (FL-2C + FL-3R)

- **FL-1 Coğrafya:** 81/81 il (`ST_IsValid=true`, `0` çakışma, TR/EN bağımsız doğrulamalı), HydroBASINS L6 (`115` TR kesişim / `239` bbox, `11` onarımlı), L8 (`1.206` TR kesişim / `2.416` bbox, `36` onarımlı), HydroRIVERS (`40.424` TR kesişim / `49.900` bbox, `0` geçersiz).
- **FL-2C Gerçek Kaynak Kayıtları (`FL-2C-v1`):**
  - `source_record_count = 63` (`61` DFO Türkiye + `2` CEMS kamu aktivasyonu), `source_product_count = 6`, `dfo_transboundary_neighbor_records = 31` (hariç), `synthetic_records = 0`.
  - `canonical_event_count = NULL` (`UNRESOLVED_MANUAL_REVIEW`: `1` çift `DFO-4764 / EMSR364`, otomatik birleştirilmedi), `cross_source_verified_count = 0`.
  - `by_event_type = {"UNKNOWN": 63}` (`trigger_cause_raw` korundu); `by_spatial_precision = {"COARSE_REGION": 61, "APPROXIMATE_POINT": 2}` (`0` `EXACT_POINT`, `0` `EXACT_POLYGON`).
  - Q09: `batch_comparison_status = ASSESSED` (`1.953` çift), `database_comparison_status = NOT_RUN` (offline dry-run; CI izole PostGIS'te `ASSESSED`).
  - Q10: `61 NOT_APPLICABLE`, `2 CONFLICTS_FOUND` (`geometry`).
  - `50` pozitif / `13` `NULL` can kaybı (`NULL ≠ 0`); `2` CEMS kaydında `start_time = NULL / UNKNOWN`.
- **FL-3R Analiz & Yeterlilik:** 5/5 denetimli ML kapısı karşılanmadı (`MODEL_NOT_TRAINED`); nokta DBSCAN `CLUSTERING_NOT_RUN` (`INSUFFICIENT_PRECISE_LOCATIONS`); eski `7` küme çıktısı `SUPERSEDED — COARSE REPRESENTATIVE POINT ARTIFACT`.
