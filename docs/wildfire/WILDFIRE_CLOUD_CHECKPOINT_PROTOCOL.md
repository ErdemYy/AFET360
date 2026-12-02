# AFET360 — Bulut Checkpoint, Resume ve Tek-Otorite Atama Protokolü

## 1. Atomik Granül-Çifti Checkpoint Sözleşmesi (`GranuleCheckpointEntry`)

Bulut runtime'ları (Colab/Kaggle) herhangi bir anda kesilebilir ve geçici disk (`/content/`, scratch) silinebilir. Bu nedenle her atomik granül çifti için aşağıdaki alanlar kalıcı depolamaya (`tmp -> fsync -> os.replace`) atomik olarak yazılır:

- `package_id`, `shard_id`, `granule_identity`, `source_revision`
- `transfer_bytes`, `input_checksum` (SHA-256)
- `processing_version` (`wf-4a-cloud-prep.v1`)
- `output_checksum` (SHA-256), `output_relative_path`
- `completion_status` (`PENDING`, `DOWNLOADING`, `PROCESSING`, `COMPLETED`, `FAILED_DOWNLOAD`, `FAILED_PROCESSING`, `SKIPPED_BUDGET`)
- `error_status`, `recorded_at_utc`

**Değişmez kural:** `COMPLETED` durumu yalnızca hem `input_checksum` hem `output_checksum` mevcut olduğunda kabul edilir; yarım kalan indirme veya işleme asla `COMPLETED` işaretlenmez.

## 2. Kesinti Sonrası Güvenli Devam (Resume)

1. Runtime yeniden başladığında geçici disk boş olsa bile `CloudCheckpointStore` kalıcı depolamadan (`GoogleDriveAdapter` veya `KaggleOutputAdapter`) son checkpoint dosyasını okur.
2. `is_completed(granule_identity) == True` olan çiftler otomatik atlanır (`skipped_already_done`), tekrar indirilmez ve tekrar işlenmez.
3. `FAILED_DOWNLOAD` veya `FAILED_PROCESSING` durumundaki çiftler yeniden denenir; ham geçici dosya ancak işlenmiş çıktı ve checkpoint doğrulandıktan sonra silinir.

## 3. Tek Otorite ve Eşzamanlılık Koruması (`PackageAssignmentLedger`)

Aynı granül çiftinin hem yerel Windows bilgisayar hem de bir veya daha fazla bulut oturumu tarafından aynı anda işlenmesini önlemek için `PackageAssignmentLedger` kullanılır:

1. Gerçek çalışma öncesi yerel checkpoint dışa aktarılır ve ilgili `(package_id, shard_id)` tek bir `(owner_runtime, owner_session_id)` oturumuna atanır (`ASSIGNED`).
2. Başka bir oturum aynı shard veya örtüşen `item_ids` için hak talep ederse `AssignmentConflictError` fırlatılır.
3. Bulut çıktısı doğrulandıktan ve yerel ortama uzlaştırıldıktan sonra atama `COMPLETED` olarak kapatılır.
