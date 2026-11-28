# AFET360 — WF-4B-PREP Nihai Kapanış Raporu (Closure Report)

- **Faz:** `WF-4B-PREP` (**`ACCEPTED / CLOSED`**)
- **Kapanış Head SHA:** `a6dc19903710fb6889cffceb068f285c49bba98c` (Staged Draft PR `#8`, baz: `antigravity/phase-4a-wildfire-historical-data` `806e8286e38c9b893eff4cf7ecbcef39458d754d`)
- **Review CI Kanıtı:** GitHub Actions **`46164369242`** (`AFET360 quality` — **`19/19 PASS`**, `0` FAIL, `0` BLOCKED, `0` NOT_RUN)
- **Sonraki Faz:** `WF-4C-PREP` (sentetik model eğitim altyapısı, kullanıcı onayıyla başlatıldı) · Gerçek `Phase 4B` = **`NOT_STARTED`**

## 1. Staged CI ve Uzak `mypy` Çözümü

1. **Staged PR CI Doğrulaması:** `.github/workflows/quality.yml` iş akışının en az yetkili (`permissions: contents: read`, `persist-credentials: false`, `pull_request_target` yok) `on: pull_request:` tetikleyicisi PR `#8` üzerinde doğrudan çalıştı. `scripts/quality.py` içine `tests/wildfire/test_wf_4b_prep_dataset_foundation.py` (pytest) ve `tests/wildfire` (ruff-lint) eklendi; `scripts/quality_security.py` içinde Earthquake PR `#7` CI `46162614248` ile kabul edilmiş doğrulanmış zararsız tanımlayıcı kontrolü (`bearer_token=earthdata_token` — sıfır gizli sabit) korunarak `--log-opts=--all` taraması eksiksiz geçti.
2. **Gerçek Uzak `mypy` Doğrulaması:** Yerel Windows ortamında Windows Uygulama Denetimi (WDAC) tarafından engellenen `mypy` Cython uzantısı için işletim sistemi güvenlik politikası kapatılmadan uzak Ubuntu 24.04 CI üzerinde **`mypy apps/api/afet360_api` (strict=true)** çalıştırıldı ve **`PASS` (`15,491 s`, exit `0`)** elde edildi.
3. **Tam CI `46164369242` Sonuçları:** `19/19 PASS` — `ruff-lint` PASS, `ruff-format` PASS, `mypy` PASS, `pytest` **`210/210 PASS`** (`198` API/DB + `12` WF-4B-PREP testi), `vitest` `12/12 PASS`, `playwright` `3/3 PASS`, `isolated-operations` PASS, `migration-drift` PASS, `backup-restore` PASS, `gitleaks` PASS, `uv-audit` PASS (`0` zafiyet), `pnpm-audit` PASS, `actionlint` PASS.

## 2. Ek Bilimsel Denetim (Bölüm 8)

- **Outcome Coverage Sızıntı Koruması:** `leakage.py` içine `FORBIDDEN_PREDICTIVE_FEATURE_NAMES` ve `LEAK_OUTCOME_COVERAGE_IN_FEATURES` kuralı eklendi; outcome penceresi coverage/etiket alanlarının (`outcome_coverage*`, `coverage_status`, `pass_count`, `valid_pixel_count`, `fire_mask_valid`, `label`, `target_cluster_ids`, `negative_label_generation_blocked`) tahmin özellik matrisine girmesi fail-closed engellendi.
- **Prior Coverage Zaman Sınırı:** `viirs_prior_coverage_fraction_7d` özelliğinin yalnızca `valid_end <= forecast_issue_time` aralığından geldiği `test_outcome_coverage_and_future_prior_coverage_rejected` regresyon testiyle doğrulandı.
- **Observation-Selection Bias Kaydı:** Pozitif hedef kümesi (`POSITIVE`) tespiti ile tam kapsamlı `OBSERVED_NEGATIVE` seçimi aynı gözlem koşullarını paylaşmayabilir (ör. kısmi bulutlu/kıyı hücrelerde parlak bir sıcak nokta yakalanabilirken negatif etiket engellenir). Bu seçim yanlılığı açık bilimsel sınırlama olarak kaydedildi; `UNKNOWN`, `INSUFFICIENT_OBSERVATION` ve `NO_OPPORTUNITY` kayıtları hiçbir koşulda eğitilebilir negatif sınıfa dönüştürülmez.

## 3. 10 Maddelik WF-4B-PREP Kapanış Kapısı

| # | Kapanış Şartı | Durum | Kanıt |
| --- | --- | --- | --- |
| 1 | Önceki 11/11 + yeni 1 regresyon testi korundu | `PASS` | `12/12 PASSED` (yerel + CI `46164369242` `210/210 pytest`) |
| 2 | Gerçek staged Review CI başarılı | `PASS` | GitHub Actions `46164369242` (`19/19 PASS`) |
| 3 | `mypy` gerçek CI üzerinde başarılı | `PASS` | `mypy apps/api/afet360_api` strict `PASS` (`15,491 s`) |
| 4 | Label eligibility güvenliği korundu | `PASS` | 8 koşullu fail-closed guard; gerçek negatif etiket `0` |
| 5 | Outcome coverage leakage engellendi | `PASS` | `LEAK_OUTCOME_COVERAGE_IN_FEATURES` + birim testi |
| 6 | Gerçek dataset builder hâlâ fail-closed | `PASS` | `RealDatasetBlockedError` + `build-real` exit `2` |
| 7 | v1 sentetik fixture ve manifestler korundu | `PASS` | `288` aday / `282` uygun v1 fixture değiştirilmedi |
| 8 | Wildfire acquisition izolasyonu korundu | `PASS` | `C:\Users\Erdem\Documents\AFET360` (`806e8286...`) `0` değişiklik |
| 9 | Earthquake freeze korundu | `PASS` | `0ad7dd10...`, CI `46162614248`, `EQ-8` ertelenmiş |
| 10 | Frontend freeze korundu | `PASS` | `apps/web/` `0` dosya değişikliği |
