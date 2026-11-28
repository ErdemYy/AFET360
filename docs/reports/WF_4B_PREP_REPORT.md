# AFET360 — WF-4B-PREP Faz Raporu (Scientific Feature Engineering & Dataset Foundation)

- **Faz:** `WF-4B-PREP` (**`REVIEW_REQUIRED`**) — Gerçek `Phase 4B` DEĞİLDİR (`Phase 4B = NOT_STARTED`, `WF-4C-PREP = NOT_STARTED`)
- **İzole Worktree:** `C:\Users\Erdem\Documents\AFET360-WildfireML`
- **Dal & Baz:** `antigravity/wf-4b-prep-dataset-foundation` (baz: `806e8286e38c9b893eff4cf7ecbcef39458d754d` — Phase 4A review checkpoint)
- **Staged Draft PR:** `antigravity/wf-4b-prep-dataset-foundation` → `antigravity/phase-4a-wildfire-historical-data` (`main` merge yapılmadı, PR `#6` ve PR `#7` değiştirilmedi)
- **Wildfire Acquisition İzolasyonu:** Ana `C:\Users\Erdem\Documents\AFET360` dizini, aktif Python süreçleri, `.venv`, `.env`, checkpoint'ler, bilimsel arşiv ve ana `graphify-out/` üzerinde **0 değişiklik**.
- **Frontend Dondurma:** `apps/web/` üzerinde **0 dosya değişikliği**.

## 1. Uygulanan Saf Python Bilimsel Motor (`apps/api/afet360_api/wildfire_ml/`)

Mevcut `afet360_api.science` (`Contract`, `DataOrigin`, `ForecastHorizon`, `ObservationLabel`, `CoverageStatus`, `EventCluster`, `FeatureDefinition`) ve `afet360_api.wildfire.catalog` sözleşmelerini yeniden kullanarak (yeni DB migration eklemeden ve yeni Python bağımlılığı kurmadan) 9 modül geliştirildi:

1. `contracts.py`: `WildfireFeatureDefinition`, `FeatureObservation`, `SpatialAlignmentRecord`, `FeatureVector`, `TargetClusterRecord`, `LabelEligibilityDecision`, `TrainingSampleCandidate`, `LeakageFinding`, `SplitManifest`, `DatasetReadinessReport`, `DatasetManifest`, `DatasetBuildResult`.
2. `feature_registry.py`: `wf-4b-prep.features.v1` — **46 sürümlü bilimsel özellik** (`METEOROLOGY: 19`, `VEGETATION: 6`, `TOPOGRAPHY: 7`, `LAND_COVER: 7`, `SEASONALITY: 2`, `HISTORICAL_THERMAL: 4`, `OBSERVATION_COVERAGE: 1`).
3. `engineering.py`: Open-Meteo ERA5 ↔ CDS ERA5-Land kesin ayrımı, ERA5-Land `00:00→01:00 UTC` de-accumulation (negatif farkı sıfıra kırpmayan `INVALID_MEASUREMENT` koruması), GFS `f012/f030/f054/f078` + `APCP` kontrolü (`strict_as_of_eligible=False`), VNP13A1 v002 çift fill (`-15000`, `-13000`) & QA (`rank 8/9`, bulutlu hücreye asla `0` atamaz), dairesel aspect (`sin`/`cos`), WorldCover 2021 statik proxy & kategorik interpolasyon engeli, `TrainingOnlyImputer`.
4. `labeling.py`: Deterministik `TargetClusterRecord` (mükerrer revizyon korumalı, `independent_fire_event_claim=False`) ve 8 koşullu fail-closed `evaluate_label_eligibility` (33 düşük pikselli kıyı hücresi ve kısmi pencere engeli korunur).
5. `leakage.py`: 11 fail-closed kuralı kapsayan `detect_feature_leakage` ve `detect_split_leakage`.
6. `splitting.py`: Horizon purge/embargo + `EventCluster` korumalı `build_chronological_split` ve coğrafi tampon + `10 km ↔ 5 km` hiyerarşi korumalı `build_spatial_holdout_split`.
7. `readiness.py`: 13+1 kapılı `evaluate_dataset_readiness` (gerçek veri için fail-closed `BLOCKED` / `INSUFFICIENT_PUBLICATION_EVIDENCE`).
8. `synthetic.py`: 16 hücre, 60 gün, 24/48/72s ufuk ve 15 zorunlu senaryoyu kapsayan deterministik sentetik fixture (`DataOrigin.SYNTHETIC`).
9. `builder.py`: Chunked işleme, deterministik SHA-256 checksum ve `RealDatasetBlockedError` / `LeakageGateError` kapılı `build_wildfire_dataset`.

## 2. CLI, Test ve Kaynak Ölçümleri

- **CLI:** [`scripts/wildfire_dataset_prep.py`](../../scripts/wildfire_dataset_prep.py) (`describe-features`, `validate-contracts`, `build-synthetic`, `validate-synthetic`, `inspect-readiness`, `build-real`).
- **Doğrulanan PowerShell Komutları:**
  ```powershell
  $env:PYTHONPATH = "C:\Users\Erdem\Documents\AFET360-WildfireML\apps\api"
  $py = "C:\Users\Erdem\Documents\AFET360\.venv\Scripts\python.exe"
  $cli = "C:\Users\Erdem\Documents\AFET360-WildfireML\scripts\wildfire_dataset_prep.py"
  & $py $cli describe-features
  & $py $cli validate-contracts
  & $py $cli validate-synthetic --seed 42
  & $py $cli build-synthetic --seed 42 --split chronological
  & $py $cli inspect-readiness
  & $py $cli build-real   # Fail-closed exit code 2
  ```
- **Testler:** `pytest tests/wildfire/test_wf_4b_prep_dataset_foundation.py` **11/11 PASSED** (`0,73 s`), `ruff check` **0 hata**. Yerel `mypy` Windows Uygulama Denetimi (WDAC) tarafından engellendi (`NOT_RUN_LOCAL_WDAC`), GitHub Actions üzerinde doğrulanır.
- **Kaynak Tüketimi:** Ağ indirme `0 B`, yeni bağımlılık `0`, sentetik build süresi `0,15 s`, tepe traced RAM **`3,20 MiB`** (`<< 1 GiB`), ek disk `< 1 MiB` (`<< 500 MiB`).
- **Gelecek Entegrasyon Planı:** Phase 4A (`PR #6`) kabul edilip `main`'e alındıktan sonra `antigravity/wf-4b-prep-dataset-foundation` dalı güncellenmiş `main` üzerine rebase edilerek Phase 4A acquisition dosyalarıyla sıfır çakışmayla birleştirilecektir.
