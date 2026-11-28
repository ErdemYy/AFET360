# AFET360 — WF-4B-PREP Kabul Matrisi (42 Madde)

- **Faz:** `WF-4B-PREP` (**`ACCEPTED / CLOSED`** — CI `46164369242` `19/19 PASS` on `a6dc19903710fb6889cffceb068f285c49bba98c`) · **Gerçek Phase 4B:** `NOT_STARTED` · **WF-4C-PREP:** Başlatıldı (kapanış sonrası)

| # | Kabul Kriteri | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| 1 | EQ-7R kapanış denetimi | `PASS` | `AFET360-Earthquake`: CI `46161331685` (`19/19 PASS`), ISC 6 boyutlu denetim, EQ-4/5 arşiv kapsamı ve 184/186 yarıçap farkı doğrulandı |
| 2 | Earthquake backend freeze | `PASS` | `EARTHQUAKE_BACKEND_FREEZE.md`, commit `0ad7dd10d52866acf09bddf8c080e9d808497d3d` (PR `#7`) |
| 3 | EQ-8 ertelenme durumunun korunması | `PASS` | `EQ-8 = NOT_STARTED — DEFERRED_UNTIL_USER_CODEX_APPROVAL`, `EQ-9 = NOT_STARTED` |
| 4 | Wildfire acquisition izolasyonu | `PASS` | Ana `C:\Users\Erdem\Documents\AFET360` çalışma ağacı, `.venv`, `.env`, süreçler, arşiv ve PR `#6` üzerinde `0` değişiklik |
| 5 | Ayrı ML hazırlık worktree | `PASS` | `C:\Users\Erdem\Documents\AFET360-WildfireML` (`git worktree add`) |
| 6 | Doğru wildfire base commit | `PASS` | `806e8286e38c9b893eff4cf7ecbcef39458d754d` (`antigravity/phase-4a-wildfire-historical-data` doğrulanmış PR `#6` head) |
| 7 | Mevcut scientific contracts denetimi | `PASS` | `afet360_api.science` (`Contract`, `ObservationLabel`, `CoverageStatus`, `EventCluster`, `FeatureDefinition`, `ForecastHorizon`) yeniden kullanıldı |
| 8 | Feature registry | `PASS` | `wf-4b-prep.features.v1`: 7 grupta `46` sürümlü özellik (`feature_registry.py`) |
| 9 | Meteoroloji feature sözleşmeleri | `PASS` | 19 meteoroloji özelliği (24s/72s/7g/14g/30g), birimler ve fiziksel aralıklar doğrulandı |
| 10 | ERA5/ERA5-Land ayrımı | `PASS` | `SeriesMixingError`, `00:00→01:00 UTC` de-accumulation ve negatif farkın sıfıra kırpılmaması test edildi |
| 11 | GFS availability semantiği | `PASS` | `f012/f030/f054/f078`, `APCP` aralık kontrolü ve S3 `Last-Modified` ile `strict_as_of_eligible=False` doğrulandı |
| 12 | NDVI quality handling | `PASS` | VNP13A1 v002 çift fill `[-15000,-13000]`, `rank 8/9`, bulutlu hücreye `None + CLOUD_CONTAMINATION` |
| 13 | Terrain circular statistics | `PASS` | `compute_circular_aspect_stats` (`355°`/`5°` → `northness > 0.99`), DSM semantiği korundu |
| 14 | Land-cover source version | `PASS` | ESA WorldCover 2021 v200 resmi kodları, statik proxy ve Ekim 2022 öncesi strict-as-of engeli |
| 15 | Grid identity koruması | `PASS` | Muğla AOI v1, `EPSG:32635`, 229/813 grid sözleşmesi ve `parent_10km_cell_id` korundu |
| 16 | Temporal alignment | `PASS` | `feature_history_end <= issue_time`, `outcome = [issue_time, issue_time + horizon)` |
| 17 | Spatial alignment | `PASS` | `SpatialAlignmentRecord`: kategorik sürekli interpolasyon engeli + `0.25°→5 km` downscaling uyarısı |
| 18 | Label eligibility | `PASS` | `POSITIVE`, `OBSERVED_NEGATIVE`, `UNKNOWN`, `INSUFFICIENT_OBSERVATION` ayrımı (`labeling.py`) |
| 19 | Negative-label fail-closed | `PASS` | 8 zorunlu koşul ve `negative_label_generation_blocked=True` koruması |
| 20 | Partial-window koruması | `PASS` | Kısmi pencere ve 33 düşük pikselli kıyı hücresi reddi (`INSUFFICIENT_OBSERVATION`) |
| 21 | Missing data | `PASS` | 10 açık `MissingReason`, sıfırla doldurma yok, `TrainingOnlyImputer` yalnız `TRAIN` üzerinde fit |
| 22 | Dataset builder | `PASS` | Chunked `build_wildfire_dataset` + `RealDatasetBlockedError` + `LeakageGateError` |
| 23 | Dataset manifest | `PASS` | Deterministik UUIDv5 + SHA-256 `input_checksum`/`output_checksum` |
| 24 | Chronological split | `PASS` | Rastgele split yok; horizon purge/embargo (`32` sınır örneği temizlendi) |
| 25 | Spatial holdout | `PASS` | Sürümlü mekânsal bloklar, coğrafi tampon bloğu ve `10 km ↔ 5 km` hiyerarşi koruması |
| 26 | Event cluster leakage | `PASS` | `cluster_id` düzeyinde split çakışma engeli ve `LEAK_CLUSTER_CROSS_SPLIT` testi |
| 27 | Strict-as-of ayrımı | `PASS` | `RETROSPECTIVE_EXPLANATORY` vs `STRICT_AS_OF_FORECAST_RESEARCH` + `INSUFFICIENT_PUBLICATION_EVIDENCE` |
| 28 | Synthetic/real isolation | `PASS` | `DataOrigin.SYNTHETIC` ayrımı + CLI `research/wildfire` yazma engeli |
| 29 | Dataset readiness | `PASS` | 13+1 kapılı `evaluate_dataset_readiness` gerçek veri için `BLOCKED` |
| 30 | Sentetik fixture doğrulaması | `PASS` | 16 hücre, 60 gün, 24/48/72s, 15 senaryo, deterministik checksum doğrulandı |
| 31 | CLI | `PASS` | `scripts/wildfire_dataset_prep.py` 6 komut doğrulandı (`build-real` exit code `2`) |
| 32 | Testler | `PASS` | `pytest` `12/12` (CI `210/210 PASS`), `ruff` `0` hata, uzak CI `mypy` strict `PASS` (`15,491 s`) |
| 33 | Kaynak bütçesi | `PASS` | Ağ `0 B`, tepe traced RAM `3,20 MiB << 1 GiB`, disk `< 1 MiB << 500 MiB`, GPU yok |
| 34 | Graphify | `PASS` | İzole `AFET360-WildfireML/graphify-out/` güncellendi ve SHA-256 manifest doğrulandı |
| 35 | Security | `PASS` | `git diff --check`, secret taraması, büyük dosya/arşiv dışlama ve TLS/credential sıfır sızıntı |
| 36 | Frontend freeze | `PASS` | `apps/web/` = `0` dosya değişikliği |
| 37 | Draft PR | `PASS` | Staged Draft PR (`antigravity/wf-4b-prep-dataset-foundation` → `antigravity/phase-4a-wildfire-historical-data`) |
| 38 | Review CI | `PASS` | GitHub Actions `46164369242` (`AFET360 quality`, **19/19 PASS** on `a6dc19903710fb6889cffceb068f285c49bba98c`) |
| 39 | Phase 4B NOT_STARTED | `PASS` | Gerçek Phase 4B başlatılmadı |
| 40 | Gerçek negative label count=0 | `PASS` | `real_negative_labels_generated = 0` |
| 41 | Gerçek research prediction count=0 | `PASS` | `real_research_predictions_generated = 0` |
| 42 | WF-4C-PREP NOT_STARTED | `PASS` | Model eğitimi başlatılmadı; fizibilite `WF_4C_PREP_FEASIBILITY.md` içinde belgelendi |
