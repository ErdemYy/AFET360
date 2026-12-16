# AFET360 — LS-4 Kabul Matrisi

**Tarih:** 2026-12-16  
**Aşama:** LS-4 — Spatiotemporal Research & Dynamic Triggering Factors (`REVIEW_REQUIRED_WITH_LIMITATIONS`)

| # | Kriter | Hedef / Sınır | Gerçek Kanıt | Durum |
|---|---|---|---|---|
| 1 | LS-3R exact-head CI öncesi tamamlanma | PR #17 19/19 PASS | `3afdf24ade43565e15deddb821be70ce0b8eb70b`, CI `49773110279` **SUCCESS** | **PASS** |
| 2 | Stacked branch & worktree | `antigravity/landslide-ls4-spatiotemporal-triggers` | `AFET360-Landslide-LS4` base `3afdf24a` | **PASS** |
| 3 | 8 epizot tarih doğrulaması | Dosya yılı ≠ kesin tarih | 5 `EXACT_DATE` (`9.818` fp), 3 `YEAR` (`388` fp, 24s/72s engelli) | **PASS** |
| 4 | Kontrollü meteorolojik edinim | `<= 100 MiB` bütçe | Open-Meteo `era5` (`5` epizot, `258.741 B`; toplam LS-3R+LS-4 `0,60 MiB`) | **PASS** |
| 5 | Öncül pencere tamlığı ve sızıntı | `< cutoff`, sıfır-doldurma yok | 5/5 epizotta `24s/72s/7g/30g` `%100` tamlık, `event_period` ayrı | **PASS** |
| 6 | Reanalysis vs as-of ayrımı | `as_of_eligible = false` | `is_station_observation = false`, `as_of_eligible = false` zorunlu | **PASS** |
| 7 | Pseudo-replication koruması | `N = 8` epizot (`5` tarihli) | `Dogankent_2020 = %58,37`, klasik p-değeri yasak (`EXPLORATORY_NOT_VALIDATED`) | **PASS** |
| 8 | Deprem tetikleyici hazırlığı | Earthquake PR #7 uyumu | `EarthquakeTriggerCandidateContract`; sahte PGA/PGV yok; KMaraş kilitli | **PASS** |
| 9 | 13 boyutlu LS-5 readiness | Fail-closed | `2 PASS / 5 PARTIAL / 6 BLOCKED` → **`NOT_MODEL_READY`** | **PASS** |
| 10 | Additive migration `ls_0006` | 7 tablo, `afet360_app` yalnız `SELECT` | `ls_0006_spatiotemporal_triggers`, SQL leakage/YEAR/readiness kısıtlı | **PASS** |
| 11 | Salt okunur LS-4 API | 11 yeni + 34 mevcut = 45 | Tüm 45 uç nokta salt okunur, `forecast_active=false`, `official_warning=false` | **PASS** |
| 12 | Frontend koruma | `apps/web/` `0` değişiklik | `0` dosya değişti; 7 yüzeyli Codex handoff güncellendi | **PASS** |
| 13 | ML & negatif etiket sınırı | Eğitim=0, negatif=0 | `MODEL_NOT_TRAINED`, `negative_label_count = 0`, `confirmed_independent_event_count = NULL` | **PASS** |
