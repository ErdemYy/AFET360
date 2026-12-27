# AFET360 — AVALANCHE-8R Kritik Kabul Matrisi (`AVALANCHE_8R_ACCEPTANCE_MATRIX`)

**Tarih:** 27 Aralık 2026 · **PR #52 Branch:** `antigravity/avalanche-av8-model-verification` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kapı | Açıklama | Kanıt | Durum |
| --- | --- | --- | --- |
| **R01** | Tarihsel olay kaynak kanıtı ve etiket bütünlüğü | `audit_historical_avalanche_labels()`, `10 VERIFIED / 1 UNVERIFIED / 0 spatial / 6 temporal / 2 met / 0 runout / 5 impact`, `test_r01_*` | `PASS` |
| **R02** | Negatif label benzersizlik ve gerçek gözlem kanıtı | `evaluate_negative_label_adequacy()`, duplicate reddi, `0` gerçek negatif, aday kapı etiketi, `test_r02_*` | `PASS` |
| **R03** | Strict-as-of kaynak bazlı zorunlu zaman alanları | UTC-aware zorunluluk, 8 ihlal sınıfı reddi, 4 gerçek AV-5R CDS revizyonu `RETROSPECTIVE_RESEARCH_ONLY`, `test_r03_*` | `PASS` |
| **R04** | Gerçek kronolojik embargo | `train\|val` ve `val\|test` sınırlarında zaman damgalı gerçek purge, geçersiz parametre reddi, `test_r04_*` | `PASS` |
| **R05** | Mekânsal leakage guard | Eksik group ID, çapraz grup olay, çakışan blok, ortak DEM/meteo/feature desteği + WGS84 buffer purge, `test_r05_*` | `PASS` |
| **R06** | Binary label ve kategorik metrik QA | Yalnız `{0,1}` tamsayı, non-finite reddi, `F1=2TP/(2TP+FP+FN)` ile `F1=0.0` koruması, `test_r06_*` | `PASS` |
| **R07** | Olasılık değer aralığı | `[0,1]` dışı olasılık reddi (sessiz kırpma yok), `n_bins` doğrulama, bin toplam muhasebesi, `test_r06_*` | `PASS` |
| **R08** | Tie-aware PR metriği | Skor-gruplu sıradan bağımsız `average_precision` + `pr_auc_trapezoidal` + tie-aware `roc_auc`, `test_r06_*` | `PASS` |
| **R09** | Bağımsız Brier referansı | Dondurulmuş eğitim referansı yoksa `brier_skill_score=NULL`, held-out taban oranı yasak, `test_r06_*` | `PASS` |
| **R10** | OLS ve lojistik calibration ayrımı | `probability_scale_ols_*` vs `logistic_calibration_*=NULL`, NumPy OLS çapraz doğrulaması, `test_r06_*` | `PASS` |
| **R11** | Eksik ve sansürlü geometri doğrulama davranışı | 6 geometri durumu (`PREDICTED_ARTIFACT_MISSING -> NULL`), `boundary_censored` endpoint `NULL`, `test_r11_*` | `PASS` |
| **R12** | Bootstrap veri ve estimator QA | `POOLED_SAMPLE_MEAN` vs `EQUAL_WEIGHT_GROUP_MEAN`, non-finite/seed/replicates QA, `test_r11_*` | `PASS` |
| **R13** | Gerçek artifact üzerinden dinamik yeterlilik hesabı | AV-2R/AV-5R/AV-6R V2/AV-7R V2 SHA-256 doğrulama, `11/13/18/4320/26/6/379/643` dinamik türetim, `test_r13_*` | `PASS` |
| **R14** | Nihai dosya SHA-256 ve deterministik V2 payload | V1 korundu, V2 özet + dış manifest + `.sha256`, 2 bağımsız koşu `PASS` (`eef8a0df...` / `ac9289d9...`) | `PASS` |
| **R15** | Mevcut 138 GET API geriye uyumluluğu | `test_av8_138_read_only_api_endpoints_and_migration_av0009_security` `PASS`, `apps/web/` `0` değişiklik | `PASS` |
| **R16** | Kaynak bütçesi, testler ve exact-head Full CI 19/19 | `0 B` transfer, `56,01 KiB` disk, `75,51 MiB` RSS, `99/99` pytest, `ruff=0`, `mypy=0`, PR #52 CI beklemede/doğrulanacak | `PENDING_CI` |

> **Bilimsel Sınır Notu:** Tüm R01–R15 kapılarının `PASS` olması yazılım/sözleşme/sayısal doğrulamadır; Türkiye için gerçek model eğitimi veya ampirik tahmin doğrulaması değildir (`MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`).
