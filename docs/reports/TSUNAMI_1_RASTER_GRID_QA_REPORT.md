# AFET360 — TSUNAMI-1 Raster ve Grid QA Raporu (`TSUNAMI_1_RASTER_GRID_QA_REPORT.md`)

**Motor:** `apps/api/afet360_api/tsunami/raster_qa.py` (`inspect_raster_metadata`, `run_12_gate_raster_qa`)

## 1. On Dört Zorunlu Metadata Alanı Doğrulaması

Edinilen tüm GEBCO (`1`), EMODnet (`4`) ve Copernicus DEM (`34`) rasterları için aşağıdaki 14 alan SHA-256 ile doğrulanıp `ts1_raster_manifest.json` içine kaydedilmiştir:
`sha256`, `file_bytes`, `dataset_revision`, `crs`, `grid_fingerprint`, `extent_wgs84`, `native_resolution_x/y`, `shape_rows_cols`, `transform_affine_6`, `nodata_value`, `valid_pixel_count/fraction`, `elevation_or_depth_unit`, `vertical_datum`, `source_provenance`.

## 2. On İki Zorunlu Sentetik Hata Enjeksiyonu ve Gerçek Raster QA Sonuçları

| # | QA Kontrolü | Sentetik Hata Yakalama (`test_ts1_12_gate_synthetic_raster_qa_fault_injection`) | Gerçek GEBCO (`1`) | Gerçek EMODnet (`4`) |
| --- | --- | --- | --- | --- |
| 1 | `INVERTED_LATITUDE_AXIS` | PASS (Hata yakalandı) | PASS | 4/4 PASS |
| 2 | `INVALID_AFFINE_TRANSFORM` | PASS (Hata yakalandı) | PASS | 4/4 PASS |
| 3 | `HALF_PIXEL_OFFSET` | PASS (Hata yakalandı) | PASS | 4/4 PASS |
| 4 | `NODATA_ZERO_CONFUSION` | PASS (Hata yakalandı) | PASS | 4/4 PASS |
| 5 | `BATHYMETRY_SIGN_CONVENTION_ERROR` | PASS (Hata yakalandı) | PASS | 4/4 PASS |
| 6 | `NAN_OR_INF_VALUES` | PASS (Hata yakalandı) | PASS | 4/4 PASS |
| 7 | `INVALID_OR_MISSING_CRS` | PASS (Hata yakalandı) | PASS | 4/4 PASS |
| 8 | `DISCONNECTED_TILES` | PASS (Hata yakalandı) | PASS | 4/4 PASS |
| 9 | `OVERLAPPING_TILES` | PASS (Hata yakalandı) | PASS | 4/4 PASS |
| 10 | `WRONG_VERTICAL_UNIT` | PASS (Hata yakalandı) | PASS | 4/4 PASS |
| 11 | `VERTICAL_DATUM_MISMATCH` | PASS (Hata yakalandı) | PASS (tekil) | 4/4 PASS (tekil) |
| 12 | `COASTLINE_MASK_INCONSISTENCY` | PASS (Hata yakalandı) | PASS | 4/4 PASS |

Ham NetCDF kaynakları (`raw/`) ve işlenmiş north-up GeoTIFF'ler (`processed/`) ile değişmez manifest (`artifacts/`) birbirinden ayrı tutulmuştur.
