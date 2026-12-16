# AFET360 — MET-8R + MET-9 Kabul Matrisi

**Genel Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (Kullanıcı açık onayı olmadan `ACCEPTED` / `CLOSED` / `FROZEN` ilan edilmez.)

| # | Kriter | Hedef / Gereksinim | Gerçekleşen Kanıt | Durum |
|---|--------|--------------------|-------------------|-------|
| 1 | **MET-8R PR #28 QA** | Üye kimliği, `ddof=1` `n<=1->NULL`, bucket reset, `cos(lat)` alan ağırlığı, `b'GRIB'` imzası | PR #28 HEAD `879a1fe6ca2ef732c3495e16ad14336d3d99b521`, CI `49869049643` **SUCCESS** | PASS |
| 2 | **MET-9 Taksonomi & Motor** | 17 kavram, Det/Cat/CRPS/Fair-CRPS/Brier/Reliability/Rank/Spread-Skill/FSS/Bootstrap/Leakage | `verification_engine.py` + analitik birim testleri | PASS |
| 3 | **Smoke Kapısı & 2 GiB Bütçe** | Smoke `≤ 50 MiB`, toplam `≤ 2 GiB`, MET-3 ERA5 defterinden ayrı | Smoke `27,50 MiB`, toplam `211,90 MiB` (`222.195.380 B`), `440/440` GRIB2 | PASS |
| 4 | **Gerçek Deterministik & Persistence** | 2023–2024 GFS vs 7 ISD istasyonu, sızıntısız Persistence | T2m `n=227` (`RMSE=3,003 °C`, +skill); Wind `n=228` (`RMSE=2,514 m/s`, -skill) | PASS |
| 5 | **Gerçek Tam 31/31 Üyeli GEFS** | Full roster CRPS, Fair CRPS, Rank Histogram, Spread–Skill | `31/31` üye, `n=20`, Emp CRPS `1,614 °C`, Fair `1,607 °C`, Spread/Skill `0,207` | PASS |
| 6 | **Alembic Migration** | `met_0009_verification` (≤32 krk), `BYTEA` yok, salt okunur `afet360_app`, izole downgrade | `met_0009_verification.sql` & `.py` + `quality_recovery.py` | PASS |
| 7 | **17 Salt Okunur API (140 Toplam)** | `CONNECTED_EMPTY`/`503` dürüstlüğü, `MODEL_NOT_TRAINED`, `official_warning=false` | `routes.py` + `test_met9_verification_calibration.py` | PASS |
| 8 | **Frontend & Diğer Afet İzolasyonu** | `apps/web/` 0 değişiklik, `main` ve diğer afet branch'lerine dokunmama | `git diff --name-only apps/web/` boş | PASS |
| 9 | **Strict As-Of & Fiziksel Afet Sınırı** | `strict_as_of=false`, `baseline_frozen=false`, `negative_label_count=0`, `NOT_CALIBRATED` | Tüm kod, API ve raporlarda korundu | PASS (LIMITATION) |
| 10 | **Graphify** | Bu fazda mutasyon yok | `NOT_RUN` (kullanıcı kabulü sonrası incremental güncelleme) | DEFERRED |
