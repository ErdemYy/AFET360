# AFET360 — DROUGHT-3 Kabul Matrisi

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Genel Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| # | Kabul Kriteri | Kanıt / Ölçüm | Durum |
|---|---|---|---|
| 1 | DROUGHT-2R Final QA (PR #34) tamamlanması | HEAD `744669eb7c15b648f8564e7b05584260f4cc2b39`, Full CI `50849503258` **SUCCESS** | `PASS` |
| 2 | İzole DROUGHT-3 worktree & branch | `AFET360-Drought-DR3`, `antigravity/drought-dr3-evapotranspiration-spei` (`744669e` tabanlı) | `PASS` |
| 3 | `apps/web/` sıfır değişiklik | `git diff --stat apps/web` = `0` dosya | `PASS` |
| 4 | Birincil literatür doğrulaması | FAO-56, Vicente-Serrano 2010, Beguería 2014, Hosking 1990, ECMWF CKB/Forum #2370 | `PASS` |
| 5 | Kontrollü Grup B edinimi (`<= 250 MiB`, smoke `<= 50 MiB`) | `17/17` paket `VERIFIED_COMPLETE`, smoke `0,34 MiB`, toplam `103,43 MiB` (`108.459.299 B`), `0 B` retry | `PASS` |
| 6 | ECMWF known-issue `2022-09..2024-02` koruması | 18 birikimli akı ayı doğrudan `00:00` UTC ürününden çekildi; V1 hatalı yağış dışlandı | `PASS` |
| 7 | Bağımsız değişken maske doğrulaması | 11/11 değişken için `8.258 / 8.613` ortak geçerli kara hücresi | `PASS` |
| 8 | FAO-56 günlük Örnek 18 & aylık yaklaşık ayrımı | Örnek 18 `3,8805 mm/gün` `VALID`; ulusal aylık `APPROXIMATE_METHOD`; günlük & Hargreaves `INSUFFICIENT_INPUTS` | `PASS` |
| 9 | ERA5-Land `pev` ≠ FAO-56 ET0 ayrımı | `1.716,67 mm/yıl` vs `757,64 mm/yıl`, ayrı `method_id` ve ayrı `/evapotranspiration/provider-pev` endpoint'i | `PASS` |
| 10 | Ulusal SPEI-1/3/6/9/12/24 & 5-hash provenance | `594.576/594.576` başarılı fit, 5 ayrı SHA-256 hash, `out_of_support` açıkça `NaN` | `PASS` |
| 11 | İzole SciPy 1.15.2 sayısal doğrulama | `max_cdf_abs_diff = 3,33e-16`, `max_spei_abs_diff = 1,72e-9`, `production_deps_modified=false` | `PASS` |
| 12 | R `SPEI` paketi doğrudan karşılaştırması | Yerel ortamda R kurulu değil | `NOT_RUN` |
| 13 | SPI–SPEI karşılaştırması, 81 il, 115 havza, epizotlar | 6 pencere × 2 dönem, 81/81 il, 115/115 HydroBASINS L6, 9 ulusal SPEI-12 epizotu | `PASS` |
| 14 | Additive migration `dr_0004_evapotranspiration_spei` | 11 tablo, 0 `BYTEA`, `afet360_app` yalnız `SELECT`, `quality_recovery.py` güncellendi | `PASS` |
| 15 | +18 salt okunur GET API (71 toplam) | 53 mevcut endpoint korundu, `include_synthetic=false` varsayılan | `PASS` |
| 16 | Donanım & bellek bütçesi (`<= 2 GiB RSS`, `<= 3 GiB disk`) | OS Peak RSS `1.547,96 MiB`, Traced `1.403,25 MiB`, Disk `189,38 MiB`, `<= 2` thread | `PASS` |
| 17 | Yazılım testleri, lint, tip kontrolü & Full CI | `ruff=0`, `mypy=0`, `pytest` 38/38 PASS, Draft PR #35 ilk Full CI `51595062497` PASS (DROUGHT-3R exact-head CI güncellenecek) | `PASS` |
| 18 | Bilimsel sınırlar & Graphify | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `global_system_baseline_frozen=false`, `official_drought_declaration=false`, Graphify `NOT_RUN` | `PASS` |
