# AFET360 — WF-DATASET-R2 Kabul Matrisi

- **Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**
- **Branch / Worktree:** `antigravity/wildfire-wf-archive-dataset` (`PR #69` üzerinde additive R2 tamamlaması)
- **Canlı Kaggle/Drive R2 Çalıştırması:** `NOT_RUN` · **Model Eğitimi:** `NOT_STARTED` · **Frontend (`apps/web/`):** `0` değişiklik · **Ham VIIRS Yeniden İndirme:** `0 B`

| # | Gereksinim / Kalite Kapısı | Durum | Kanıt / Açıklama |
| --- | --- | --- | --- |
| 1 | Beş legacy `pkg-04` pilot kaydının append-only `VERIFIED_LEGACY_PILOT_REUSE` uzlaştırması | `PASS` | Orijinal `commit_journal.jsonl` dokunulmaz, sahte `PAIR_COMMITTED` üretilmez; 11 koşul fail-closed test edildi |
| 2 | Sahte uzlaştırma girişiminin reddi | `PASS` | `test_legacy_pilot_reconciliation_accepts_valid_and_rejects_fake` (pkg-05 & bozuk hash reddi) |
| 3 | 8.193 / 8.189 / 8.203 sayaç uzlaştırması (4 taşma + 14 Phase 4A-R3 `pkg-05` kesişim kanıtı) | `PASS` | 14/14 `pair_key` `block_2021_fire_season_jul15_18` ↔ `pkg-05` kanıtlandı; `8.203` sessizce değiştirilmedi |
| 4 | Checkpoint v34 güvenli geçişi ve 8.184 çiftlik audit kanıtının 0 B yeniden kullanımı | `PASS` | `APPROVED_PRIOR_BUNDLE_SHA256S` + `verify_and_reuse_audit_evidence()` + tamper reddi test edildi |
| 5 | Resume sırasında mekânsal kapsam korunumu ve 5 pilot kaydı sonrası yeniden hesap | `PASS` | `SpatialCoverageAccumulator.to_state_dict()/from_state_dict()`; `is_national_coverage=false` |
| 6 | Gerçek `WildfireFeatureStore` + kompakt SHA-256 doğrulamalı Muğla Feature Bundle v1 | `PASS` | `4,316 MiB`, SHA-256 `bb25a4d8...`, 229 hücre (ERA5 2020–2025, Drought V2, VNP13A1 232, WorldCover, DEM); VCI/VHI=`None` |
| 7 | Zamansal/mekânsal sızıntı engeli (6 zaman damgası, önceki tamamlanmış ay, reanaliz ayrımı) | `PASS` | `test_feature_store_real_temporal_matching_and_multi_session_resume` PASS |
| 8 | Sınırlı RAM chunked Parquet üretimi, çok oturumlu resume ve toplu QA | `PASS` (motor) / `NOT_RUN` (canlı Kaggle) | `already_committed_partitions`, `on_partition_committed`, `STOPPED_WALL_CLOCK_LIMIT != DATASET_COMPLETE` |
| 9 | 3 modlu, arka plan uyumlu, 3 ayrı Secret + `GDRIVE_OAUTH_JSON` destekli Kaggle notebook | `PASS` | `AUDIT_RECONCILIATION_ONLY` (varsayılan), `FEATURE_PREFLIGHT_ONLY`, `APPROVED_DATASET_PRODUCTION` |
| 10 | Güvenlik denetimi (`uv audit`, `gitleaks`, `pnpm audit`, LIVE-1 sözleşme uyumu) | `REVIEW_REQUIRED_WITH_LIMITATIONS` | `lightgbm==4.7.0` (`CVE-2026-92786`, fix yok → model yolu bloke); `apps/web/` freeze (`0` değişiklik) |
| 11 | Hedefli testler (`15/15` + `85/85` wildfire), Ruff (`0`), Mypy strict (`0`) | `PASS` | Tamamı doğrulandı; sentetik testler gerçek bilimsel üretim olarak raporlanmadı |
| 12 | 9 zorunlu Türkçe belge + `PROJECT_STATUS.md` + `AGENT_HANDOFF.md` | `PASS` | Tüm belgeler güncellendi ve oluşturuldu |
