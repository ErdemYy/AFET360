# AFET360 — EQ-7R Faz Raporu (Tam Gerçek Veri Aktarımı, 63 Uç Nokta Doğrulaması & Codex Handoff Freeze)

- **Faz:** `EQ-7R` (`ACCEPTED / CLOSED` — Review CI `46161331685` `19/19 PASS`, nihai dondurma: [`EARTHQUAKE_BACKEND_FREEZE.md`](../earthquake/EARTHQUAKE_BACKEND_FREEZE.md))
- **Önceki Fazlar:** `EQ-0..EQ-7 ACCEPTED / CLOSED`, `EQ-7` CI `46157906232` (`19/19 PASS`), `EQ-7R` CI `46161331685` (`19/19 PASS`) doğrulandı
- **Sonraki Fazlar:** `EQ-8 = NOT_STARTED — DEFERRED_UNTIL_USER_CODEX_APPROVAL` · `EQ-9 = NOT_STARTED`
- **Wildfire Durumu:** Phase 4A `IN_PROGRESS / REVIEW_REQUIRED` (sıfır müdahale), Phase 4B `NOT_STARTED` (`WF-4B-PREP` yalnızca dokümantasyon önerisi)
- **Frontend Dondurma:** `apps/web/` üzerinde **0 dosya değişikliği**

## 1. EQ-7R Kapsamında Giderilen Eksiklikler

1. **Tam Bilimsel Arşiv Envanteri:** [EARTHQUAKE_FULL_ARCHIVE_INVENTORY.md](../earthquake/EARTHQUAKE_FULL_ARCHIVE_INVENTORY.md) ile tüm `.local/research/earthquake/` dosyaları SHA-256 ve satır bazında belgelendi.
2. **Eksiksiz Sağlayıcı Kayıtları, Revizyonlar ve 3 Snapshot İçe Aktarımı:**
   - [import_earthquake_archives.py](../../scripts/import_earthquake_archives.py) yükseltilerek `eq2-aegean-v1` (`11.026`), `eq4-mugla-offshore-lowmag-v1` (`43.872`) ve `eq4-mugla-offshore-lowmag-v2` (`48.934`) snapshot'larının tamamı + **`40.710` benzersiz izinli EMSC+USGS sağlayıcı revizyonu** (`source_revisions`, `provenance_records`, `observations`, `earthquake_provider_records`) aktarıldı; ISC ham kayıtları (`may_persist_isc=False`) lisans kapısıyla bilinçli olarak hariç tutuldu.
3. **11.026 Ege Fay Yakınlığı Tamamlandı:** Önceki 500 satırlık performans alt kümesi kaldırılarak **`11.026/11.026`** Ege kanonik olayının 2B WGS84 fay yakınlığı aktarıldı; Muğla v2 olayları için API'nin `COMPUTED_ON_DEMAND` (`200 OK`) çalıştığı doğrulandı.
4. **Tam EQ-4, EQ-5 ve EQ-6 Bilimsel Sonuçları:** 3 EQ-4 analiz çalıştırması (+15 mekânsal tamlık hücresi), 3 EQ-5 kümelendirme çalıştırması (DBSCAN, Exact Prim HDBSCAN, ST-DBSCAN; 162 küme, 15.026 üyelik), **tüm 5 EQ-6 dizi/kohort** (20 model çalıştırması, `REJECTED_SUPERCRITICAL` ve `INSUFFICIENT_SAMPLE` dahil) ve **tüm 3 GMM senaryosu** (`INSUFFICIENT_GROUND_MOTION_INPUTS` dahil) aktarıldı.
5. **Snapshot-Farkındalı API & 63/63 Canlı HTTP Doğrulaması:**
   - `/canonical-events`, `/reconciliation/runs` ve `/reconciliation/ambiguous-queue` uçlarına geriye uyumlu `snapshot_label` filtresi eklendi (`63` toplam uç nokta korundu).
   - **63/63** uç nokta canlı izole PostGIS üzerinde test edildi: **`61` `PASS_200` + `2` `EXPECTED_EMPTY_PHASE2D_404` (`0` hata, `0` eksik şablon)**.
6. **İçerik Düzeyinde İdempotency, Backup/Restore ve Yüksek Çözünürlüklü Benchmark:**
   - Run 1 ↔ Run 2 ve `pg_dump`/`pg_restore`: **`28/28` tablo + `10/10` SHA-256 içerik özeti birebir eşit**.
   - `time.perf_counter()` benchmark (`212,88 MiB` tam DB): `p50 = 8,5–18,9 ms`, `p95 = 563,7–686,6 ms` (`<= 1.000 ms` hedefi karşılandı, `0` hata); tepe OS RAM `1.203,47 MiB` (`< 2 GiB`).
7. **Tek Komutlu İzole Çalışma Zamanı & Codex Handoff Freeze:**
   - [earthquake_runtime.py](../../scripts/earthquake_runtime.py) (`start`/`import`/`serve`/`health`/`status`/`stop`, Windows `SelectorEventLoop` destekli) eklendi.
   - [EARTHQUAKE_CODEX_FRONTEND_HANDOFF.md](../earthquake/EARTHQUAKE_CODEX_FRONTEND_HANDOFF.md) 3 snapshot, varsayılan `eq4-mugla-offshore-lowmag-v2`, gerçek kimlikler ve 17 ekran sözleşmesiyle donduruldu.
   - Salt-okunur [WF_4B_PREP_FEASIBILITY.md](../earthquake/WF_4B_PREP_FEASIBILITY.md) hazırlandı (Wildfire Phase 4B başlatılmadı).
