# AFET360 — Checkpoint v34 Geçiş ve Audit Kanıtı Yeniden Kullanım Raporu (WF-DATASET-R2)

- **Kaynak Modül:** [`checkpoint_store.py`](../../apps/api/afet360_api/wildfire_archive/checkpoint_store.py) · [`integrity_audit.py`](../../apps/api/afet360_api/wildfire_archive/integrity_audit.py)
- **Önceki Onaylı PR #69 Kaynak Paketi SHA-256:** `49678f5a3af1e9c08f582e2a7f9f73ff9c524107ff0c3a8f456b3ea75f80a67a`
- **Yeni R2 Kaynak Paketi SHA-256:** `dd807c95dd8092223e0ef36fd73af6a4ac34f4eb638ced998cb688bb9ec73cb7`

## 1. Sürümlü Checkpoint v34 Geçiş Mekanizması

PR #69'daki sıkı `source_bundle_sha256` eşitlik kontrolü, yeni R2 kaynak paketi yüklendiğinde mevcut `checkpoint_v0034.json` kanıtlarının reddedilmesine yol açıyordu. WF-DATASET-R2 ile açık, sürümlü ve denetlenebilir geçiş eklendi:

1. `manifest_fingerprint` eşleşmesi **her zaman zorunludur** (değişmiş manifestte geçiş fail-closed reddedilir).
2. `source_bundle_sha256` yalnız `APPROVED_PRIOR_BUNDLE_SHA256S` izin listesinde yer alan önceki onaylı paket özetinden yeni R2 özetine yükseltilir.
3. Geçiş sırasında şema `afet360.wildfire.archive_audit_checkpoint.v3` olarak güncellenir ve `previous_source_bundle_sha256`, `migrated_from_checkpoint_version = 34`, `migration_reason` alanları kaydedilir.
4. Bilinmeyen kaynak paket özetleri fail-closed `CheckpointCompatibilityError` ile reddedilir.

## 2. Audit Kanıtı Doğrulama ve 0 B Yeniden Kullanım (`verify_and_reuse_audit_evidence`)

Yeni oturumda `8.07 GiB` arşivin tamamı tekrar okunmaz:
- Her çift için checkpoint içindeki `computed_streaming_sha256` ve `real_byte_size`, güncel Drive metadata (`file_id`, `sha256Checksum`, `size`), manifest SHA-256 ve `duplicate_remote_file_count == 1` ile çapraz doğrulanır.
- Kaydedilmiş `archive_audit_records.jsonl.gz` artifact'ının SHA-256'sı doğrulanır; artifact değiştirilmişse fail-closed tam yeniden denetim zorlanır.
- **Mevcut v34 durumundaki beklenen çalışma profili:**
  - **Yeniden kullanılacak doğrulanmış audit kanıtı:** `8.184` çift (`0 B` yeniden okuma)
  - **Yeniden okunacak / uzlaştırılacak dosya:** `5` legacy `pkg-04` pilot dosyası (`~5 MiB`, bağımsız doğrulama + `VERIFIED_LEGACY_PILOT_REUSE` uzlaştırması + mekânsal kapsam birikimine ekleme)

## 3. Oturumlar Arası Mekânsal Kapsam Korunumu

`SpatialCoverageAccumulator.to_state_dict()` / `from_state_dict()` ile birikmiş `primary_valid_cells`, `primary_fire_cells`, `sensitivity_valid_cells`, `sensitivity_fire_cells` ve zaman aralığı `checkpoint.spatial_coverage_state` içinde kalıcı olarak saklanır; resume sırasında önceki oturumların mekânsal birikimi kaybolmaz.
