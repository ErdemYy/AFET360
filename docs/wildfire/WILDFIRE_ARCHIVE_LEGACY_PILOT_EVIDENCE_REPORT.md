# AFET360 — Beş Legacy Pilot Kaydı Bilimsel Uzlaştırma Kanıt Raporu (WF-DATASET-R2)

- **Önerilen ve Uygulanan Statü:** `VERIFIED_LEGACY_PILOT_REUSE`
- **Orijinal `commit_journal.jsonl` Değişikliği:** `0` (`original_commit_journal_modified = false`)
- **Uydurulmuş `PAIR_COMMITTED` Olayı:** `0` (`fabricated_pair_committed_events = 0`)
- **Kaynak Modül:** [`reconciliation.py`](../../apps/api/afet360_api/wildfire_archive/reconciliation.py) · [`contracts.py`](../../apps/api/afet360_api/wildfire_archive/contracts.py)

## 1. Beş Kaydın Karantina ve Ledger Kanıtı

PR #9 karantina defterinden (`AFET360-CloudAcquisition/.local/cloud_prep/real_pilot_quarantine/quarantine_import_ledger.json`) doğrulanan kaynak bundle:
- **Bundle ID:** `real-pilot-pkg-04-pilot-s001-20261202T141713Z`
- **İçe Aktarım Zamanı:** `2026-12-02T14:22:18.180829+00:00` (`package_id = pkg-04`, `reused_from_pilot = true`)

| # | `pair_key` | Paket | Orijinal Audit Durumu | Orijinal Hata Nedeni | R2 Uzlaştırma Statüsü |
| --- | --- | --- | --- | --- | --- |
| 1 | `Suomi-NPP_20210501T003000.000Z` | `pkg-04` | `FAIL` | `missing_in_commit_journal` | `VERIFIED_LEGACY_PILOT_REUSE` |
| 2 | `Suomi-NPP_20210501T100600.000Z` | `pkg-04` | `FAIL` | `missing_in_commit_journal` | `VERIFIED_LEGACY_PILOT_REUSE` |
| 3 | `NOAA-20_20210501T110000.000Z` | `pkg-04` | `FAIL` | `missing_in_commit_journal` | `VERIFIED_LEGACY_PILOT_REUSE` |
| 4 | `Suomi-NPP_20210501T114800.000Z` | `pkg-04` | `FAIL` | `missing_in_commit_journal` | `VERIFIED_LEGACY_PILOT_REUSE` |
| 5 | `NOAA-20_20210501T231800.000Z` | `pkg-04` | `FAIL` | `missing_in_commit_journal` | `VERIFIED_LEGACY_PILOT_REUSE` |

## 2. Fail-Closed Kabul Koşulları (Sahte Uzlaştırma Reddi)

`reconcile_legacy_pilot_reuse_records()` yalnız şu **11 koşulun tamamı aynı anda sağlandığında** `VERIFIED_LEGACY_PILOT_REUSE` üretir:
1. `original_audit_qc_status == "FAIL"`
2. `original_failure_reasons == ("missing_in_commit_journal",)` (başka hiçbir hata nedeni bulunmamalı)
3. `package_id == "pkg-04"` ve envanter paritesi `pkg-04`
4. `file_exists == True`
5. `byte_size_matches == True` ve `real_byte_size > 0`
6. `hash_verified_independently == True` (64-hex bağımsız streaming SHA-256)
7. `hash_matches_manifest == True`
8. `drive_metadata_hash_matches == True`
9. `schema_valid == True`
10. `duplicate_remote_file_count == 1`
11. `production_ledger.json` içinde `status == "COMPLETED"`, `reused_from_pilot is True` ve `output_sha256 == computed_streaming_sha256`

Bu koşullardan herhangi birini sağlamayan aday (ör. `pkg-05` kaydı, `reused_from_pilot=False` veya bozuk hash) `rejected_candidates` listesine alınır ve reddedilir (`test_legacy_pilot_reconciliation_accepts_valid_and_rejects_fake` PASS).

## 3. Append-Only Artifact ve Orijinal Durum Ayrımı

- Orijinal `MyDrive/AFET360_Cloud_Outputs/production/checkpoints/commit_journal.jsonl` dosyasına dokunulmaz.
- Yeni kanıtlı uzlaştırma çıktısı yalnızca `MyDrive/AFET360_Cloud_Outputs/ml_dataset/v1/reports/r2_<SESSION_ID>_legacy_pilot_reconciliation.json` olarak SHA-256 ile kaydedilir.
- Her kaydın içinde `original_audit_qc_status: "FAIL"` ve `original_failure_reasons: ["missing_in_commit_journal"]` korunur; sonradan yapılan `VERIFIED_LEGACY_PILOT_REUSE` kararı ayrı alanda tutulur.
