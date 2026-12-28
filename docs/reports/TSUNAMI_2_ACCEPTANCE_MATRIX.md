# AFET360 — TSUNAMI-2 Bilimsel Kabul Matrisi (`TSUNAMI_2_ACCEPTANCE_MATRIX.md`)

**Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** · **Migration:** `ts_0004_ts2_historical_inventory` (`30` tablo) · **API:** `32` salt okunur GET

| # | Kabul Kriteri | Durum | Kanıt |
| --- | --- | --- | --- |
| 1 | TSUNAMI-1R PR #56 exact-head CI PASS (taban checkpoint) | PASS | `916de91bfaa32737a3f121200580ac1ca4f79576`, CI `52293498075` SUCCESS |
| 2 | NOAA/NCEI tam sayfalı tarihsel olay ve run-up edinimi | PASS | `273` olay (`-2000` BCE – `2025` CE), `814` run-up (`298` Türkiye) |
| 3 | 7 sınıflı kayıt ayrımı & Türkiye etkisi kanıt şartı | PASS | `56` doğrulanmış, `217` belirsiz/doğrulanmamış, `51` Türkiye kanıtlı |
| 4 | Açık lisans akademik saha araştırması & telif koruması | PASS | `CC-BY-4.0` NHESS 2021 özet tablo; non-CC-BY `METADATA_REFERENCE_ONLY` |
| 5 | Olay uzlaştırma (`auto_merged=0`, `negative_label=0`) | PASS | `6` aday bağ, `0` otomatik birleştirme, `0` negatif etiket |
| 6 | IOC SLSMF / PSMSL / UHSLC deniz seviyesi & TUDES fail-closed | PASS_WITH_LIMITATIONS | `86` IOC + `45` PSMSL + `0` UHSLC; TUDES/KOERI/AFAD `BLOCKED_PERMISSION_REQUIRED` |
| 7 | Additive migration (`ts_0004_ts2_historical_inventory`) | PASS | `30` tsunami tablosu, `0 BYTEA`, `afet360_app` SELECT-only |
| 8 | Salt okunur API paritesi (`32` GET) | PASS | `25` korunmuş + `7` yeni, `0` write route, `503` & `CONNECTED_EMPTY` |
| 9 | Transfer (`<= 150 MiB`) & Peak RSS (`<= 2 GiB`) | PASS | `3,7317 MiB` transfer, `49,53 MiB` Peak RSS |
| 10 | Frontend (`apps/web/`) değişikliği | PASS | **`0`** değişiklik |
