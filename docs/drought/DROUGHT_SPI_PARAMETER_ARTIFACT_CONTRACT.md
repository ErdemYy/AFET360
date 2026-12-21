# DROUGHT-2 â€” SPI Parametre Artifact SÃ¶zleÅŸmesi

`build_frozen_baseline_artifact()` (`meteorological_drought.py`) yalnÄ±z `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` iÃ§in deÄŸiÅŸmez bir donma kaydÄ± Ã¼retir.

| Alan | Anlam |
| --- | --- |
| `baseline_id` | `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` |
| `scope` | `ERA5_LAND_MONTHLY_PRCP_RESEARCH_ONLY` |
| `source_product_id`, `source_revision` | Kaynak Ã¼rÃ¼n ve sÃ¼rÃ¼m |
| `file_manifest_sha256` | 5 Grup A NetCDF dosyasÄ±nÄ±n SHA-256 deÄŸerleri |
| `grid_fingerprint` | Native 0,1Â° Ä±zgara parmak izi |
| `warmup_dates`, `reference_dates`, `evaluation_dates` | 1989-01..1990-12 / 1991-01..2020-12 / 2021-01..2025-12 |
| `canonical_units` | `mm/month` |
| `missing_data_policy` | `NO_ZERO_FILL_STRICT_COMPLETE_WINDOWS_ONLY` |
| `qc_policy` | Negatif ve sonlu olmayan deÄŸerler reddedilir |
| `fitting_algorithm`, `method_version` | Thom+Newton MLE, karma `q`; `wmo_spi_gamma_mle_mixed_q_v1.0` |
| `eligible_cells_count`, `excluded_cells_count` | Uygun / hariÃ§ hÃ¼cre sayÄ±sÄ± |
| `parameter_artifact_sha256` | Parametre yÃ¼kÃ¼nÃ¼n SHA-256 Ã¶zeti |
| `baseline_frozen` | `true` (yalnÄ±z bu Ã¼rÃ¼n) |
| `global_system_baseline_frozen` | `false` (DB CHECK ile zorunlu) |
| `met3_daily_era5_merged` | `false` (DB CHECK ile zorunlu) |
| `freeze_timestamp_utc` | Dondurma zamanÄ± |

Not: Bu proje sahibinin verdiÄŸi kontrollÃ¼ izin yalnÄ±z bu ERA5-Land aylÄ±k yaÄŸÄ±ÅŸ araÅŸtÄ±rma baseline'Ä±nÄ± kapsar. BaÅŸka Ã¼rÃ¼n, genel kuraklÄ±k sistemi veya operasyonel model hazÄ±rlÄ±ÄŸÄ± onaylanmÄ±ÅŸ deÄŸildir. BaÅŸarÄ±sÄ±z/yetersiz seriler freeze kapsamÄ±na girmez (`355` hÃ¼cre hariÃ§). Parametre dosyasÄ± ve SPI dizileri Git dÄ±ÅŸÄ±nda `.local/research/drought/dr2/` altÄ±ndadÄ±r; DB yalnÄ±z meta veri ve SHA-256 tutar (BYTEA yok).


## DROUGHT-2R V2 Gerçek Parametre Artifact Güncellemesi
- V1 (ERA5_LAND_MONTHLY_PRCP_1991_2020_V1) SUPERSEDED_BY_DATA_REPAIR olarak tarihsel kayda alındı.
- V2 (ERA5_LAND_MONTHLY_PRCP_1991_2020_V2) gerçek (window x calendar_month x cell) parametre dizilerini (.npz) saklar ve 4 ayrı hash üretir: reference_input_manifest_sha256, fitted_parameter_artifact_sha256 (yalnız 1991-2020), evaluation_input_manifest_sha256 ve evaluation_result_artifact_sha256.
