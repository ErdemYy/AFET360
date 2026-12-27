# AFET360 — AVALANCHE-5R Kabul Matrisi (`AVALANCHE_5R_ACCEPTANCE_MATRIX`)

**Tarih:** 27 Aralık 2026 · **Branch:** `antigravity/avalanche-av5-dynamic-triggers` (PR #49) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kapı | Gereksinim | Gerçek Kanıt | Durum |
| --- | --- | --- | --- |
| **R01** | Kaynak SHA-256 ve provenance | 4/4 ERA5-Land NetCDF SHA-256, CF time/calendar, boyut/birim QA `PASS` (`0 B` tekrar indirme); `av5r_artifact_manifest.json` SHA-256 `7b4a59fa...` | **`PASS`** |
| **R02** | AV-4R Peak OS RSS `<= 2.048 MiB` | `2.071,72 MiB → 747,34 MiB` (`GDAL_CACHEMAX=64`, `strip_h=256`); 19 DEM, `643` PRA, `36/36` pilot artifact SHA-256 bit-birebir | **`PASS`** |
| **R03** | Zaman ve birim bütünlüğü | `EPISODE_PERIOD_SUMMARY` vs `CO_TEMPORAL_TRIGGER_CONTEXT` ayrımı, `validate_hourly_series_qa` + `validate_physical_series` `PASS` | **`PASS`** |
| **R04** | Eş zamanlı rüzgâr-kar analizi | `compute_hourly_wind_snow_transport_series` saatlik eş zamanlı; `snow_factor=0.5` kaldırıldı; sakin rüzgâr yön üretmez; hamle/sürekli/kar ayrımı | **`PASS`** |
| **R05** | Eksik veri durumunda fail-closed | Eksik `sf_we_24h` → `INSUFFICIENT_INPUTS`; tümü eksik RoS/sıcaklık serileri `None` (`INSUFFICIENT_INPUTS`, sıfır olay uydurulmaz) | **`PASS`** |
| **R06** | RoS ve ısınma epizotları | RoS `t-1h` SWE katı (otomatik ikame yok), bağımsız epizot sayısı (`1` epizot / `4` saat Aladağlar); ısınma boşlukları dönemleri birleştirmez | **`PASS`** |
| **R07** | Deterministik kayıt kimliği | `4.320` satır → `4.320` benzersiz gözlem ID, `4.320` benzersiz pilot-analiz link ID, `0` çakışma; idempotent import sözleşmesi | **`PASS`** |
| **R08** | Tam mekânsal crosswalk | `643` PRA, `26` native `0,1°` hücre, `723` benzersiz ilişki, `2.169` epizot-genişletilmiş ilişki, `232,8546 km²` kapsanan alan, `av5r_full_pra_weather_crosswalk.json`, `is_downscaling_model=false` | **`PASS`** |
| **R09** | Önceki ve sonraki bilimsel sonuç karşılaştırması | 18/18 pilot-epizot önce/sonra farkları ve kök nedenleri `AVALANCHE_5R_BEFORE_AFTER_REPORT.md` içinde şeffaf belgelendi | **`PASS`** |
| **R10** | Sentetik ve gerçek veri regresyonları | `69/69` avalanche pytest PASS, Ruff `0`, Mypy `0` (`14` dosya) | **`PASS`** |
| **R11** | Mevcut 93 GET sözleşmesinde kırıcı değişiklik yok | OpenAPI doğrulandı: `93` salt okunur GET endpoint, `apps/web/` = `0` değişiklik | **`PASS`** |
| **R12** | Exact-head Full CI 19/19 PASS | PR #49 üzerinde AV-5R commit push sonrası doğrulanacak (`PENDING_CI_RUN`) | `PENDING_CI_RUN` |
| — | Yerel İzole PostGIS Import | Yerel Docker Desktop daemon kapalı | `NOT_RUN` |
