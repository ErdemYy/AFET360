# AFET360 — DROUGHT-6R Girdi Bütünlüğü ve Sızıntı (Leakage) QA Raporu

- **Grid Fingerprint:** `e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda` (10/10 paket birebir doğrulandı).
- **Decoded UTC `valid_time`:** `444 / 444` benzersiz ay (`1989-01..2025-12`, duplicate=0, eksik=0).
- **Leakage Koruması:** `reference_eligible_mask` (`8258` hücre) yalnız `1989–2020` üzerinden üretildi; `2021–2025` `evaluation_valid_mask` (`8258` hücre) ayrı tutuldu.

| Paket | Decoded UTC Kapsam | `00:00` UTC Onarım | SHA-256 |
|---|---|---|---|
| `era5l_group_d_accum_1989_2005.nc` | `1989-01..2005-12` (204m) | `False` | `f2f1cb3b12554c71...` |
| `era5l_group_d_accum_2006_2021.nc` | `2006-01..2021-12` (192m) | `False` | `e7f9409335232d2a...` |
| `era5l_group_d_accum_2022_01_08.nc` | `2022-01..2022-08` (8m) | `False` | `c91f0dfec4381cbe...` |
| `era5l_group_d_accum_2022_09_12_00utc.nc` | `2022-09..2022-12` (4m) | `True` | `bae7207b6ca59ed8...` |
| `era5l_group_d_accum_2023_01_12_00utc.nc` | `2023-01..2023-12` (12m) | `True` | `5ab30650dc3cee67...` |
| `era5l_group_d_accum_2024_01_02_00utc.nc` | `2024-01..2024-02` (2m) | `True` | `0188dc0d29b686de...` |
| `era5l_group_d_accum_2024_03_12.nc` | `2024-03..2024-12` (10m) | `False` | `e63a077f42d2b3e8...` |
| `era5l_group_d_accum_2025_01_12.nc` | `2025-01..2025-12` (12m) | `False` | `a783ac8bffc636e8...` |
| `era5l_group_d_snow_state_1989_2007.nc` | `1989-01..2007-12` (228m) | `False` | `4c4b04b782fb85d4...` |
| `era5l_group_d_snow_state_2008_2025.nc` | `2008-01..2025-12` (216m) | `False` | `a936e409b2de3594...` |
