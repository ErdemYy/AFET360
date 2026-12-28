# AFET360 — Tsunami Nihai Bilimsel Doğrulama Raporu (`TSUNAMI_FINAL_SCIENTIFIC_VERIFICATION_REPORT.md`)

Yazılım testlerinin (`46+` pytest PASS, Ruff `0`, Mypy `0`, izole PostGIS `56` tablo & `60/60` GET API PASS) başarılı olması bilimsel model doğrulaması değildir.

- **Analitik & Sayısal Benchmark:** Okada/Tanioka-Satake/Kajiura `5/5 PASS`; 2B LSWE `7/7` nicel PASS + `1` açık wet/dry & NTHMP sınırlaması.
- **Bağımsız Gözlemsel Doğrulama:**
  - `arrival_time_2020_samos_exploratory`: `n=3`, `MAE = 16,3333 dk` (`EXPLORATORY_PILOT_COMPARISON_ONLY` — açık deniz LSWE 1 cm eşiği vs kıyı görgü tanığı).
  - `independent_tide_gauge_wave_height_m`: `NULL` (`INSUFFICIENT_COMPATIBLE_SAMPLES` — TUDES/KOERI kısıtlı).
  - `runup_validation`: `NULL` (`BLOCKED_LINEAR_SOLVER_NO_OVERLAND_RUNUP`).
  - `inundation_extent_iou`: `NULL` (`BLOCKED_INUNDATION_MODEL_BLOCKED_INPUTS`).
- **Değişmez Sistem Bayrakları:** `validated_wave_propagation=false`, `validated_arrival_time_prediction=false`, `validated_inundation_prediction=false` kullanıcı bilimsel kabulü olmadan değiştirilmedi.
