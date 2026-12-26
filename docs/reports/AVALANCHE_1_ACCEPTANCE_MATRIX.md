# AFET360 — AVALANCHE-1 Kabul ve Doğrulama Matrisi (`AVALANCHE_1_ACCEPTANCE_MATRIX`)

**Genel Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (Kullanıcı açık onayı olmadan `ACCEPTED` / `CLOSED` ilan edilmez)

| Kapı | Kriter | Gerçek Sonuç | Durum |
| --- | --- | --- | --- |
| AV-0R Ön Koşulu | PR #43 exact-head Full CI PASS | HEAD `bb0c4997c761c8deb46a60a49d2b18cee9a4433b`, CI `51952610647` SUCCESS | `PASS` |
| Ulusal 81 İl Coğrafyası | geoBoundaries SHA-256 + 0 geçersiz geometri | `7f2bd35a...`, `81` il, `780.043,46 km²`, `0 B` yeni transfer | `PASS` |
| Transfer Bütçesi | Smoke <=20, DEM <=450, WC <=250, Toplam <=700 MiB | Smoke `2,00`, DEM `401,47`, WC `212,42`, Toplam `615,888 MiB`, `0 B` retry | `PASS` |
| Bellek & Disk | Peak OS RSS <=2 GiB, Disk <=5 GiB, CPU <=2 thread | Peak RSS `989.38 MiB`, Disk `804.14 MiB` | `PASS` |
| Sayısal Doğrulama | 8 sentetik analitik test | `8/8 PASS` (`gdaldem` CLI `NOT_RUN`) | `PASS_WITH_LIMITATIONS` |
| Migration & Rol | `av_0002_national_terrain`, `0 BYTEA`, `afet360_app` SELECT-only | `22` tablo, AV-0R CHECK parity, GitHub CI izole PostGIS doğrulaması | `PASS` |
| Salt Okunur API | 25 GET endpoint, sahte URL yok | `25` GET, `0` yazma, `fake_raster_urls_emitted=false` | `PASS` |
| Frontend & Graphify | `apps/web/` = 0, Graphify `NOT_RUN` | `apps/web/` `0` değişiklik, Graphify `NOT_RUN` | `PASS` |
| Bilimsel Statüler | `MODEL_NOT_TRAINED`, `official_avalanche_warning=false` | Tüm değişmez bayraklar korundu | `PASS` |
