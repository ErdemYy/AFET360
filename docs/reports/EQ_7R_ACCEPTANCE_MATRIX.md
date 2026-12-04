# AFET360 — EQ-7R Kabul Matrisi (27 Madde)

- **Faz:** `EQ-7R` (`ACCEPTED / CLOSED`)
- **Önceki Fazlar:** `EQ-0..EQ-7 ACCEPTED / CLOSED` · `EQ-7` CI `46157906232` (`19/19 PASS`) · `EQ-7R` CI `46161331685` (`19/19 PASS` on `bed0b22cd22b1f1bc7136b14c8514f0176c9cec7`)

| # | Nihai Kabul Kriteri | Durum | Kanıt |
| --- | --- | --- | --- |
| 1 | EQ-7 CI kanıtı güncellendi | `PASS` | `EQ_7_ACCEPTANCE_MATRIX.md` madde 40 → CI `46157906232` (`19/19 PASS`) |
| 2 | Tam scientific archive inventory hazırlandı | `PASS` | `docs/earthquake/EARTHQUAKE_FULL_ARCHIVE_INVENTORY.md` |
| 3 | Bütün izinli provider kayıtları doğrulandı | `PASS` | `40.710` benzersiz EMSC+USGS revizyonu aktarıldı; ISC fail-closed hariç |
| 4 | Provider revision geçmişi korundu | `PASS` | `source_revisions`, `provenance_records`, `observations`, `earthquake_provider_records` = `40.710` |
| 5 | Ege snapshot eksiksiz doğrulandı | `PASS` | `eq2-aegean-v1` = `11.026` kanonik olay |
| 6 | Muğla v2 snapshot eksiksiz doğrulandı | `PASS` | `eq4-mugla-offshore-lowmag-v2` = `48.934` kanonik olay |
| 7 | Mevcut v1 snapshot korundu | `PASS` | `eq4-mugla-offshore-lowmag-v1` = `43.872` kanonik olay |
| 8 | Fay proximity import eksikliği giderildi | `PASS` | `11.026/11.026` Ege proximity aktarıldı; Muğla v2 `COMPUTED_ON_DEMAND` (`200`) |
| 9 | Analytics sonuçları doğrulandı | `PASS` | 3 analiz çalıştırması (Ege + Muğla v1 + Muğla v2) + 15 mekânsal tamlık hücresi |
| 10 | Clustering sonuçları doğrulandı | `PASS` | 3 çalıştırma (DBSCAN, Exact Prim HDBSCAN, ST-DBSCAN), 162 küme, 15.026 üyelik, KDE, Moran's I, `EQ-H3` |
| 11 | Aftershock ve model sonuçları doğrulandı | `PASS` | 5 dizi/kohort, 20 model çalıştırması (`REJECTED_SUPERCRITICAL`, `INSUFFICIENT_SAMPLE` dahil), 3 GMM, ESHM20 |
| 12 | Snapshot-aware API çalışıyor | `PASS` | `snapshot_label` ile Ege / Muğla v1 / Muğla v2 kesin ayrımı doğrulandı |
| 13 | 63 endpoint kapsamı canlı HTTP ile denetlendi | `PASS` | `63/63` test edildi (`61` `200 OK` + `2` `EXPECTED_EMPTY_PHASE2D_404`, `0` hata) |
| 14 | İçerik düzeyinde idempotency doğrulandı | `PASS` | `28/28` tablo + `10/10` SHA-256 içerik özeti Run 1 = Run 2 |
| 15 | Backup/restore geçti | `PASS` | `pg_dump`/`pg_restore` (`afet360_eq7r_restored`): `28/28` tablo + `10/10` içerik özeti eşit |
| 16 | Performans hedefi değerlendirildi | `PASS` | `perf_counter` (`212,88 MiB` DB): `p50=8,5–18,9 ms`, `p95=563,7–686,6 ms <= 1000 ms`, `0` hata |
| 17 | Runtime startup tekrar üretilebilir | `PASS` | `scripts/earthquake_runtime.py` (`start`/`import`/`serve`/`health`/`status`/`stop`, `SelectorEventLoop`) |
| 18 | Codex handoff güncellendi | `PASS` | `docs/earthquake/EARTHQUAKE_CODEX_FRONTEND_HANDOFF.md` donduruldu |
| 19 | Wildfire izolasyonu korundu | `PASS` | Başlangıç + final salt-okunur kontrol; `0` müdahale |
| 20 | Frontend değişikliği sıfır | `PASS` | `apps/web/` = `0` dosya değişikliği |
| 21 | Graphify güncellendi | `PASS` | İzole `graphify-out/scope-manifest.json` doğrulandı (`293` dosya, `2.586` düğüm, `6.893` kenar, `manifest_sha256=6b34de2f40210bfa...`, `graph_json_sha256=454b66f53f747df7...`) |
| 22 | Güvenlik kapıları başarılı | `PASS` | Salt-okunur rol engeli, TLS/lisans fail-closed, `gitleaks` temiz |
| 23 | Review CI SUCCESS | `PASS` | GitHub Actions `46161331685` (`AFET360 quality`, **19/19 PASS / SUCCESS** on `bed0b22cd22b1f1bc7136b14c8514f0176c9cec7`) |
| 24 | Otomatik scheduler DISABLED | `PASS` | `automatic_collection_enabled = false` |
| 25 | EQ-8 NOT_STARTED | `PASS` | `NOT_STARTED — DEFERRED_UNTIL_USER_CODEX_APPROVAL` |
| 26 | EQ-9 NOT_STARTED | `PASS` | Başlatılmadı |
| 27 | Main merge yapılmadı | `PASS` | Yalnızca Draft PR `#7` (`antigravity/earthquake-eq0-foundation`) |
