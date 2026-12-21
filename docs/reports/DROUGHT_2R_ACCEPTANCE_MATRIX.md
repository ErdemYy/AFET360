# DROUGHT-2R — Bilimsel Veri Incident Recovery Kabul Matrisi

- **Genel Statü:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Değişmez Bayraklar:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `operational_drought_declaration=false` · `official_drought_declaration=false` · `forecast_active=false` · `global_system_baseline_frozen=false`

| # | Kabul Kalemi | Durum | Kanıt |
| ---: | --- | --- | --- |
| 1 | ECMWF Resmî Known Issue Doğrulaması | `PASS` | `DROUGHT_2R_PROVIDER_INCIDENT_REPORT.md` (`DR2_ERA5L_ACCUMULATION_202209_202402`) |
| 2 | 00 UTC Smoke Kontrol (2022-08 & 2023-01) | `PASS` | `2022-08` fark `0.0 mm`; `2023-01` `+20.35 mm` (+100.15%) |
| 3 | 18 Aylık Kontrollü Onarım (`<= 50 MiB`) | `PASS` | `734.959 B` (`0,70 MiB`), 3/3 paket SHA-256 & grid parity |
| 4 | Reusable Known-Issue Guard (Grup B/C/D dahil) | `PASS` | `apps/api/afet360_api/drought/source_issues.py` |
| 5 | Kanonik 444 Aylık Okuyucu & Virtual Manifest | `PASS` | `drought2r_canonical_444m_manifest.json` (`426` orijinal + `18` onarılmış) |
| 6 | Gamma Yakınsama & Incomplete Gamma `NaN` QA | `PASS` | `0` `max_iter`, maks artık `2,66e-15`, `0` nonfinite CDF |
| 7 | Bağımsız Harici `scipy==1.15.2` Sayısal QA | `PASS` | `max_spi_abs_diff = 1,05e-10` (84 gerçek fit, 2.520 SPI) |
| 8 | Gerçek Referans Parametre Artifact & Hash Ayrımı | `PASS` | `ERA5_LAND_MONTHLY_PRCP_1991_2020_V2` (`fitted_parameter_artifact_sha256`) |
| 9 | Ulusal SPI-1..24 + 81 İl + 115 Havza Yeniden Hesap | `PASS` | SPI-12 kırpma `11.629 -> 0`, il sınırı `29/81 -> 0/81` |
| 10 | MGM 2022–2024 Resmî Özet Kıyaslaması | `PASS` | 2023 `+13,97%` (ERA5-Land) vs `+11,9%` (MGM) |
| 11 | CHIRPS / GPCC Çok Kaynaklı Kıyas | `NOT_ACQUIRED` | DWD SSL / UCSB HTTP 429 (`0 B`, TLS açık korundu) |
| 12 | API Additive Güncellemesi (53 GET, 0 breaking) | `PASS` | `routes.py` + `test_dr2r_incident_recovery.py` |
| 13 | Regresyon Testleri, Ruff, Mypy | `PASS` | 30/30 pytest, 0 ruff, 0 mypy |
| 14 | Donanım & Disk Bütçesi | `PASS` | OS Peak RSS `533,46 MiB <= 2 GiB`, DR2R disk `82,96 MiB <= 1 GiB` |
| 15 | Frontend (`apps/web/`) & Graphify | `PASS / NOT_RUN` | `apps/web/` = `0`; Graphify `NOT_RUN` |
| 16 | DROUGHT-3 Hazırlık Kapısı | `READY_FOR_USER_APPROVAL_WITH_LIMITATIONS` | 18 aylık incident çözüldü ve SciPy QA geçti; CHIRPS/GPCC açık sınırlama olarak korundu |
