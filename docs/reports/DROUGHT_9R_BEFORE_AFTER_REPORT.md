# AFET360 — DROUGHT-9R Önce / Sonra Karşılaştırma Raporu

| Alan | DROUGHT-9 (V1) | DROUGHT-9R (V2) |
|---|---|---|
| C3S Edinim Statüsü | `PENDING_CDS_SEASONAL_QUEUE_NOT_ACQUIRED` | `PORTAL_REACHABLE` + `REQUEST_NOT_SUBMITTED` + `NOT_ACQUIRED` |
| İndeks Sızıntısı | Yalnız `1991–2020` sabit SPI V2 | Sabit `1991–2020` + Fold-Only `1991–2014` ayrı raporlandı |
| Damped Baseline | Damped AR(1) | `DAMPED_LAG_CORRELATION_PERSISTENCE` |
| Onset/Recovery | `obs_eval[-1]` geçilmişti | `FORECAST_TRANSITION_CANDIDATE` vs `OBSERVED_TRANSITION` ayrıldı |
| Brier & CRPS | Tek skaler ref prob | Takvim-ayı Brier ref + gerçek `CRPSS` + tie-aware rank histogram |
