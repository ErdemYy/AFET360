# AFET360 — Veri Seti Hazırlık Kapısı (`WILDFIRE_DATASET_READINESS`)

- **Kaynak Modül:** [`apps/api/afet360_api/wildfire_ml/readiness.py`](../../apps/api/afet360_api/wildfire_ml/readiness.py)

## 1. 13+1 Bilimsel Hazırlık Kapısı

Gerçek eğitim veri seti üretimi açılmadan önce `evaluate_dataset_readiness` şu kapıların tamamını doğrular:
1. `G01_ACQUISITION_PACKAGES` — 31 paket edinim durumu (`BLOCKED`: Phase 4A devam ediyor)
2. `G02_ARCHIVE_COMPLETENESS` — Bilimsel arşiv tamlık denetimi (`BLOCKED`)
3. `G03_SOURCE_CHECKSUMS` — Uçtan uca kaynak SHA-256 doğrulaması (`BLOCKED`)
4. `G04_METEOROLOGY_COVERAGE` — Çok yıllı Open-Meteo ERA5 / CDS ERA5-Land (`BLOCKED`)
5. `G05_VEGETATION_COVERAGE` — NASA VNP13A1 2021–2025 streaming (`BLOCKED`)
6. `G06_THERMAL_COVERAGE` — VIIRS 2018–2025 termal tespit arşivi (`PASS`)
7. `G07_OBSERVATION_MASK_COVERAGE` — Çok yıllı VIIRS swath coverage ledger (`BLOCKED`: `1,268 TiB` transfer onayı bekliyor)
8. `G08_TEMPORAL_SEMANTICS` — Tam arşiv zamansal semantik doğrulaması (`BLOCKED`)
9. `G09_LICENCE_ELIGIBILITY` — Kaynak lisans uygunluğu (`PASS`)
10. `G10_FEATURE_QUALITY` — Gerçek özellik kalite denetimi (`BLOCKED`)
11. `G11_LABEL_ELIGIBILITY` — Gerçek etiket uygunluk defteri (`BLOCKED`; gerçek negatif etiket = `0`)
12. `G12_SPLIT_AND_LEAKAGE` — Gerçek kronolojik/mekânsal split denetimi (`BLOCKED`)
13. `G13_GOVERNANCE_APPROVAL` — Phase 4A nihai kabulü + kullanıcı Phase 4B açık onayı (`BLOCKED`)
14. `G14_STRICT_AS_OF_PUBLICATION_EVIDENCE` — `STRICT_AS_OF_FORECAST_RESEARCH` için kriptografik/doğrulanmış yayın kanıtı (`BLOCKED`: `strict_as_of_eligible = false`)

## 2. Güncel Karar

- `REAL_SCIENTIFIC` (`RETROSPECTIVE_EXPLANATORY`): **`BLOCKED`** (`real_dataset_generation_allowed = false`)
- `REAL_SCIENTIFIC` (`STRICT_AS_OF_FORECAST_RESEARCH`): **`INSUFFICIENT_PUBLICATION_EVIDENCE`** (`real_dataset_generation_allowed = false`)
- `SYNTHETIC`: **`READY_SYNTHETIC_ONLY`** (yalnızca deterministik yazılım doğrulaması)

Bütün 31 paketin tamamlanması tek başına bilimsel readiness kanıtı değildir; coverage ledger, arşiv bütünlüğü, Phase 4A kabulü ve kullanıcı Phase 4B onayı birlikte zorunludur.
