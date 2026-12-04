# AFET360 — Gerçek Bilimsel Arşiv İçe Aktarım ve İdempotency Raporu (EQ-7)

- **İçe aktarım aracı:** [`scripts/import_earthquake_archives.py`](../../scripts/import_earthquake_archives.py)
- **Hedef ortam:** İzole PostGIS 17 / PostGIS 3.6 (`afet360-eq7-postgis`, `127.0.0.1:55439`, veritabanı `afet360_eq7`, sahip `afet360_owner`)
- **Dış ağ transferi:** `0 MiB` (yalnızca `.local/research/earthquake/` altındaki doğrulanmış gerçek arşivler)
- **İki kez art arda çalıştırma (Run 1 → Run 2) idempotency sonucu:** `PASS` (`import_idempotent_counts_match = true`, tüm 18 tabloda birebir aynı satır sayısı)

## 1. Kaynak Arşiv Bütünlüğü

| Arşiv Snapshot | İçerik | SHA-256 / Kapsam |
| --- | --- | --- |
| `eq2-aegean-v1` | `19.582` sağlayıcı kaydı → `11.026` kanonik olay (`387` belirsiz inceleme kuyruğu) | Kesim: `2026-11-27T16:00:00Z` |
| `eq4-mugla-offshore-lowmag-v2` | `72.729` sağlayıcı kaydı → `48.934` kanonik olay (ISC `41.916`, EMSC `30.350`, USGS `463`) | Kesim: `2026-11-27T16:00:00Z` |
| `gem-gaf-db-harmonized-v1` | `215` tamponlu Ege aktif fay segmenti (`181` Ege AOI, `47` Muğla Açıkları) | Ham SHA-256: `37babb516edfac22b5ae91744495d8546b3ae4676b4d4f68cc77da8222df20e1` |

## 2. Tablo Bazlı Beklenen, Run 1, Run 2 ve Backup/Restore Satır Sayıları

| # | Tablo (`science.*`) | Run 1 | Run 2 (İdempotent) | `afet360_eq7_restored` (`pg_restore`) | Durum |
| --- | --- | ---: | ---: | ---: | --- |
| 1 | `earthquake_reconciliation_runs` | 1 | 1 | 1 | `PASS` |
| 2 | `canonical_earthquake_events` | 11.026 | 11.026 | 11.026 | `PASS` |
| 3 | `earthquake_ambiguous_reviews` | 387 | 387 | 387 | `PASS` |
| 4 | `earthquake_fault_datasets` | 1 | 1 | 1 | `PASS` |
| 5 | `earthquake_fault_segments` | 215 | 215 | 215 | `PASS` |
| 6 | `earthquake_fault_proximity_results` | 500 | 500 | 500 | `PASS` |
| 7 | `earthquake_analysis_runs` | 2 | 2 | 2 | `PASS` |
| 8 | `earthquake_spatial_completeness_cells` | 15 | 15 | 15 | `PASS` |
| 9 | `earthquake_clustering_runs` | 3 | 3 | 3 | `PASS` |
| 10 | `earthquake_clusters` | 145 | 145 | 145 | `PASS` |
| 11 | `earthquake_cluster_memberships` | 11.026 | 11.026 | 11.026 | `PASS` |
| 12 | `earthquake_density_runs` | 1 | 1 | 1 | `PASS` |
| 13 | `earthquake_spatial_statistics_studies` | 2 | 2 | 2 | `PASS` |
| 14 | `earthquake_sequences` | 1 | 1 | 1 | `PASS` |
| 15 | `earthquake_declustering_runs` | 2 | 2 | 2 | `PASS` |
| 16 | `earthquake_aftershock_model_runs` | 4 | 4 | 4 | `PASS` |
| 17 | `earthquake_model_evaluations` | 1 | 1 | 1 | `PASS` |
| 18 | `earthquake_hazard_research_records` | 4 | 4 | 4 | `PASS` |

- **EQ-7R Tam Güncelleme:** Tam arşiv envanteri ve 28 tabloluk içerik düzeyinde doğrulama için bkz. [`EARTHQUAKE_FULL_ARCHIVE_INVENTORY.md`](EARTHQUAKE_FULL_ARCHIVE_INVENTORY.md) ve [`EARTHQUAKE_FULL_IMPORT_VALIDATION.md`](EARTHQUAKE_FULL_IMPORT_VALIDATION.md).
- **EQ-7R Tam Aktarım Özeti:** `40.710` benzersiz izinli EMSC+USGS sağlayıcı revizyonu (ISC ham kayıtları `may_persist_isc=False` ile hariç), `3` kanonik snapshot (`eq2-aegean-v1`: `11.026`, `eq4-mugla-offshore-lowmag-v1`: `43.872`, `eq4-mugla-offshore-lowmag-v2`: `48.934` → `103.832` snapshot-kapsamlı satır), **`11.026/11.026`** Ege fay yakınlığı, `5` EQ-6 dizi/kohort (`20` model çalıştırması, `REJECTED_SUPERCRITICAL` ve `INSUFFICIENT_SAMPLE` dahil), `3` GMM senaryosu, `212,88 MiB` izole DB, `28/28` tablo + `10/10` SHA-256 içerik özeti Run 1 = Run 2 = `pg_restore`.

## 3. Gerçek Doğrulanmış Örnek Kimlikler (EQ-8 Handoff İçin)

- `aegean_canonical_event_id`: `883269ac-71db-521d-8d4c-b74a2b630992`
- `mugla_v2_canonical_event_id`: `605ae8a0-f4c9-5bdf-a34e-f5e62d5fe6ba`
- `provider_sample`: `emsc` / `20261127_0000194`
- `fault_segment_id`: `7c9bdab2-e9d8-54ce-8b4a-bebf471b956e`
- `analysis_run_id`: `c6b457b7-1a36-53b0-ac0e-7f805e275ca4`
- `clustering_run_id`: `1fb85c8e-2690-53b4-b091-7ca85571fe3c`
- `cluster_id`: `c10cbfb3-a409-5987-8d50-4348920c66a4`
- `sequence_id`: `d2c575ce-bc92-528c-9218-5d6df49df0d3`
