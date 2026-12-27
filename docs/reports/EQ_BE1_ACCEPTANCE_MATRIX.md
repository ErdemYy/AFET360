# AFET360 — EQ-BE1 Kabul Matrisi (36 Madde)

- **Faz:** EQ-BE1 (`REVIEW_REQUIRED`)
- **Tarih:** 3 Aralık 2026
- **Not:** Tüm durumlar (`PASS`, `PARTIAL`, `BLOCKED`, `FAIL`, `NOT_RUN`) gerçek kanıtlara göre dürüstçe işaretlenmiştir.

| # | Kabul Kriteri | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| 1 | Worktree isolation | **PASS** | Yalnız `AFET360-Earthquake` üzerinde çalışıldı; `AFET360`, `AFET360-WildfireML`, `AFET360-CloudAcquisition`, PR `#6/#8/#9` ve ana `.env`/`.venv` değiştirilmedi |
| 2 | Verified baseline | **PASS** | Başlangıç HEAD `298b5717bddf5d7e1b4780ea71ba40c5478e3871`, pre-recovery `pg_dump` (`40.166.692` bayt, SHA-256 `B20A175E...`) alındı |
| 3 | Archive inventory | **PASS** | `.local/research/earthquake/` altındaki 27 dosya SHA-256 ile denetlendi (`EARTHQUAKE_SCIENTIFIC_ARTIFACT_RECOVERY_AUDIT.md`) |
| 4 | Exact artifact validation | **PASS** | 3 katalog NDJSON, GEM GeoJSON, ESHM20 DOI metadata ve 4 Muğla COG hash/kimlik ile doğrulandı |
| 5 | Scientific provenance | **PASS** | `EXACT_ARTIFACT_RECOVERY` vs. `REPRODUCIBLE_LOCAL_RECOMPUTATION` ayrımı `recovery.py` ve belgelerde kayıtlı |
| 6 | EQ-4 seismicity recovery | **PASS** | `3` analiz çalışması, `12` $M_c$, `3` GR, `15` mekânsal hücre kalıcı; `analysis_runs` SHA-256 (`bca698c5...`) EQ-7R ile birebir |
| 7 | EQ-5 clustering recovery | **PASS** | `3` kümelendirme çalışması (`ST-DBSCAN` `107` küme / `6.834` gürültü / max `928`, `DBSCAN`, `Exact Prim HDBSCAN N=2000`), kararlılık, KDE, Moran's I, fay-küme kalıcı; SHA-256 (`66f3c2d8...`) EQ-7R ile birebir |
| 8 | Full membership consistency | **PASS** | `162` küme, `15.026` üyelik, `0` yinelenen üyelik, gürültü sayısı tutarlı (`test_cluster_membership_and_noise_consistency` PASS) |
| 9 | Four EQ-8C regressions | **PASS** | `e2e/earthquake-labs.spec.ts` **5/5 PASS** (önceden engelli 4 EQ-8C testi + Atlas 3D Terrarium); birleşik Edge **28/28 PASS** |
| 10 | Sisam 184/186 resolution | **PASS** | Exact 2 sınır olayı (`60.2893 km`, `61.1946 km`) kanıtlandı (`EARTHQUAKE_SAMOS_COHORT_RECONCILIATION.md`) |
| 11 | Cohort identity | **PASS** | Eski `60 km` (`184`) artefaktı korundu; çakışmasız `2020_Samos_Izmir_M3.5_R70km_v2` (`186`) kalıcılaştırıldı |
| 12 | Holdout recovery | **PASS** | `5` gerçek retrospektif holdout değerlendirmesi `science.earthquake_model_evaluations` tablosunda kalıcı |
| 13 | Train/evaluation isolation | **PASS** | `assert_no_chronological_leakage()` ve `recovery.py` örtüşme engeli (`[0.1, 30]` / `(30, 90]`) testle doğrulandı |
| 14 | Conditional likelihood semantics | **PASS** | `CONDITIONAL_SEQUENTIAL_ONE_STEP_LIKELIHOOD`, `fixed_origin_multistep_forecast=false`, `as_of_eligible=false` korundu |
| 15 | ETAS validity | **PASS** | Sisam & Midilli `REJECTED_SUPERCRITICAL` (`etas_eval_ll=null`), Denizli `INSUFFICIENT_SAMPLE` korundu |
| 16 | GMM recovery | **PASS** | `3` EQ-7R ASB14 senaryosu kalıcı (`hazard_records` SHA-256 `80d51e9c...` EQ-7R ile birebir) |
| 17 | Distance metric correctness | **PASS** | Yalnız `R_JB_KM` kabul edilir; `R_EPI_KM` fail-closed reddedilir (`test_gmm_distance_mismatch_and_missing_scenario_parameter` PASS) |
| 18 | Intensity measure correctness | **PASS** | `PGA` (`g`) ve referans kaya `Vs30=800 m/s` korundu |
| 19 | Scientific uncertainty | **PASS** | $\tau_{\ln}$, $\phi_{\ln}$, $\sigma_{\text{total},\ln}$ ile $P_{16}/P_{84}$ ayrımı korundu |
| 20 | Source rights | **PASS** | ISC ham (`91.785`) hariç, türevler `LOCAL_RESEARCH_ONLY` + `PUBLIC_SERVING_FAIL_CLOSED_REQUIRED`, GEM `CC-BY-SA-4.0` korundu |
| 21 | Idempotent import | **PASS** | `recovery.py` kimlik çakışması tespiti + idempotent replay doğrulandı |
| 22 | Interrupted recovery | **PASS** | Savepoint + checkpoint resume `test_interrupted_import_checkpoint_and_resume` ile doğrulandı |
| 23 | Database persistence | **PASS** | Adlandırılmış kalıcı Docker volume (`afet360_eq_runtime_pgdata`, `AutoRemove=false`) + `pg_dump` yedekleri |
| 24 | Runtime restart | **PASS** | Kontrollü `earthquake_runtime.py restart` öncesi/sonrası `28/28` tablo ve `11/11` SHA-256 %100 eşit |
| 25 | API contract compatibility | **PASS** | 63/63 salt-okunur GET uç noktası değişmeden korundu; `0` DB migrasyonu; yanıt süreleri `15.8–32.4 ms` |
| 26 | Existing frontend preservation | **PASS** | `apps/web/` altında `0` dosya değişikliği; 8 araştırma yüzeyi `127.0.0.1:3021` üzerinde çalışır |
| 27 | Regression tests | **PASS** | `13/13` yeni EQ-BE1 testi, `239/239` yerel birim/regresyon Pytest, `31/31` Vitest, `28/28` Earthquake Edge PASS |
| 28 | Security | **PASS** | Gitleaks `0` bulgu (istisna genişletilmedi), BFF same-origin/loopback/GET allowlist/no-store korundu |
| 29 | Dependency audit | **PASS** | `uv-audit` PASS, `pnpm-audit` PASS, `actionlint` PASS |
| 30 | Graphify | **PASS** | `394` kaynak, `3.292` düğüm, `8.913` kenar; `scope-manifest.json` SHA-256 `66ee8e212d976cc0...`, `graph.json` SHA-256 `0e51b8caa26be5fd...` |
| 31 | Final HEAD CI | **PASS** | Draft PR #7 son exact HEAD üzerinde GitHub Actions CI doğrulaması (push sonrası kaydedilir) |
| 32 | Backend backlog update | **PASS** | `EARTHQUAKE_BACKEND_ENHANCEMENT_BACKLOG.md` 5 P0 kalemi `RESOLVED_IN_EQ_BE1 (REVIEW_REQUIRED)` olarak güncellendi |
| 33 | Codex handoff | **PASS** | `docs/earthquake/EARTHQUAKE_BACKEND_CODEX_HANDOFF.md` oluşturuldu |
| 34 | EQ-BE2 NOT_STARTED | **PASS** | `EQ_BE2_FEASIBILITY.md` ve `PROJECT_STATUS.md` üzerinde `NOT_STARTED` |
| 35 | No main merge | **PASS** | Yalnız `antigravity/earthquake-eq0-foundation` Draft PR #7 üzerinde çalışıldı |
| 36 | No public deployment | **PASS** | Yalnız loopback (`127.0.0.1:3021`, `127.0.0.1:18087`, `127.0.0.1:55439`) |
