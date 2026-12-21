# DROUGHT-2 — SPI Parametre Artifact Sözleşmesi

`build_frozen_baseline_artifact()` (`meteorological_drought.py`) yalnız `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` için değişmez bir donma kaydı üretir.

| Alan | Anlam |
| --- | --- |
| `baseline_id` | `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` |
| `scope` | `ERA5_LAND_MONTHLY_PRCP_RESEARCH_ONLY` |
| `source_product_id`, `source_revision` | Kaynak ürün ve sürüm |
| `file_manifest_sha256` | 5 Grup A NetCDF dosyasının SHA-256 değerleri |
| `grid_fingerprint` | Native 0,1° ızgara parmak izi |
| `warmup_dates`, `reference_dates`, `evaluation_dates` | 1989-01..1990-12 / 1991-01..2020-12 / 2021-01..2025-12 |
| `canonical_units` | `mm/month` |
| `missing_data_policy` | `NO_ZERO_FILL_STRICT_COMPLETE_WINDOWS_ONLY` |
| `qc_policy` | Negatif ve sonlu olmayan değerler reddedilir |
| `fitting_algorithm`, `method_version` | Thom+Newton MLE, karma `q`; `wmo_spi_gamma_mle_mixed_q_v1.0` |
| `eligible_cells_count`, `excluded_cells_count` | Uygun / hariç hücre sayısı |
| `parameter_artifact_sha256` | Parametre yükünün SHA-256 özeti |
| `baseline_frozen` | `true` (yalnız bu ürün) |
| `global_system_baseline_frozen` | `false` (DB CHECK ile zorunlu) |
| `met3_daily_era5_merged` | `false` (DB CHECK ile zorunlu) |
| `freeze_timestamp_utc` | Dondurma zamanı |

Not: Bu proje sahibinin verdiği kontrollü izin yalnız bu ERA5-Land aylık yağış araştırma baseline'ını kapsar. Başka ürün, genel kuraklık sistemi veya operasyonel model hazırlığı onaylanmış değildir. Başarısız/yetersiz seriler freeze kapsamına girmez (`355` hücre hariç). Parametre dosyası ve SPI dizileri Git dışında `.local/research/drought/dr2/` altındadır; DB yalnız meta veri ve SHA-256 tutar (BYTEA yok).


## DROUGHT-2R V2 Ger�ek Parametre Artifact G�ncellemesi
- V1 (ERA5_LAND_MONTHLY_PRCP_1991_2020_V1) SUPERSEDED_BY_DATA_REPAIR olarak tarihsel kayda al�nd�.
- V2 (ERA5_LAND_MONTHLY_PRCP_1991_2020_V2) ger�ek (window x calendar_month x cell) parametre dizilerini (.npz) saklar ve 4 ayr� hash �retir: reference_input_manifest_sha256, fitted_parameter_artifact_sha256 (yaln�z 1991-2020), evaluation_input_manifest_sha256 ve evaluation_result_artifact_sha256.
