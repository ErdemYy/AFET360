# AFET360 — Kuraklık Frontend Durum (State) Matrisi

14 zorunlu UI state'i gerçek API yanıtlarına bağlıdır:
`LOADING`, `CONNECTED_EMPTY` (`database_status="CONNECTED_EMPTY"`), `CONNECTED_WITH_DATA`, `NOT_AVAILABLE` (`EDDI/SESR/SSMI/SRI forecast`), `INSUFFICIENT_INPUTS` (`SPEI forecast`, eksik T2m kar kuraklığı), `PARTIAL`, `AUTH_REQUIRED`, `PROVIDER_QUEUE` (Konya günlük flash drought), `METADATA_ONLY`, `MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `DB_UNAVAILABLE` (`HTTP 503`), `STALE_DATA`, `SUPERSEDED_REVISION` (`V1` ürünler).
