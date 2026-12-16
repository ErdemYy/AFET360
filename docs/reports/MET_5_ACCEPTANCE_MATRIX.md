# AFET360 — MET-5 Kabul Matrisi

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Kullanıcı açık kabulü olmadan `ACCEPTED` veya `CLOSED` ilan edilmez).

| # | Kriter | Durum | Kanıt |
| :--- | :--- | :--- | :--- |
| 1 | MET-4R girdi bütünlüğü, 5-durumlu sınır sansürleme, frost tamlığı, bileşik QA & composite episode ID | **PASS** | PR #23 (`648ad7c8`), CI `49821964640` (`19/19 PASS`) |
| 2 | MET-5 17 kavram taksonomisi, 5 günlük yağış + 8 rüzgâr/hamle araştırma tanımı | **PASS** | `precipitation_wind.py`, `test_met5_precipitation_wind.py` |
| 3 | Gerçek 59 GHCN günlük yağış + epizot araştırması (sıfır doldurma yok) | **PASS** | `MET_5_PRECIPITATION_EXTREMES_REPORT.md` (`1.594` `>=25mm`, `529` `>=50mm` epizot) |
| 4 | Gerçek 7 ISD çok süreli birikim (`1h..72h`, `1h/3h` bölünmedi, overlap korunmalı) | **PASS** | `MET_5_MULTI_DURATION_PRECIPITATION_REPORT.md` |
| 5 | Gerçek 7 ISD rüzgâr, hamle (`OC1`), dairesel yön (`calm` ayrı) & düzensiz raporlama | **PASS** | `MET_5_WIND_GUST_RESEARCH_REPORT.md` (`55.120` rüzgâr, `4.097` hamle, `0` çatışma) |
| 6 | Bileşik rüzgâr–yağış adayları (`verified_storm=false`) & GEV/GPD yeterlilik kapısı | **PASS** | `MET_5_COMPOUND_WEATHER_REPORT.md` (`3` aday), `MET_5_EXTREME_VALUE_READINESS_REPORT.md` (`0` uydurma return level) |
| 7 | Flood/Landslide/Wildfire cross-hazard handoff + ERA5 Wind planı + MET-6 planı | **PASS** | `METEOROLOGY_ERA5_WIND_ACQUISITION_PLAN.md`, `METEOROLOGY_MET6_RESEARCH_PLAN.md` |
| 8 | Additive migration `met_0005_precipitation_wind` (10 tablo, `afet360_app` SELECT-only) | **PASS** | `infrastructure/alembic/versions/met_0005_precipitation_wind.{py,sql}` |
| 9 | 15 yeni salt okunur MET-5 endpointi (`61 + 15 = 76` toplam) | **PASS** | `routes.py`, `METEOROLOGY_PRECIPITATION_WIND_API_CONTRACT.md` |
| 10 | Frontend dondurma (`apps/web/` = 0 değişiklik) & bilimsel sınırlar | **PASS** | `MODEL_NOT_TRAINED`, `baseline_frozen=false`, `official_warning=false` |
