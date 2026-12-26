# AFET360 — DROUGHT-7R Bileşik Epizot QA Raporu

- **Kontroller:** Mükerrer/sırasız ay reddi, takvim boşluğu ve eksik gösterge durumunda `INTERRUPTED_BY_MISSING_DATA` / `RECOVERY_UNCONFIRMED` (asla `recovery_confirmed=true` üretmez), `dataset_revision + baseline_id + method_version + entity_id + window + span` deterministik `episode_id`.

| Pencere | Toplam Epizot (1991–2025) | Eval Epizot (2021–2025) | Confirmed Recovery | Right Censored | Interrupted by Missing |
|---|---|---|---|---|---|
| `W1` | `19` | `10` | `19` | `0` | `0` |
| `W3` | `10` | `5` | `9` | `1` | `0` |
| `W6` | `8` | `5` | `7` | `1` | `0` |
| `W12` | `7` | `4` | `6` | `1` | `0` |
