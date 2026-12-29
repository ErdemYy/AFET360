# AFET360 — Çok Oturumlu Resumable Veri Seti Üretim Raporu (WF-DATASET-R2)

- **Kaynak Modüller:** [`dataset_pipeline.py`](../../apps/api/afet360_api/wildfire_archive/dataset_pipeline.py) · [`checkpoint_store.py`](../../apps/api/afet360_api/wildfire_archive/checkpoint_store.py)
- **Canlı Kaggle Üretimi:** `NOT_RUN` (yerel deterministik çok oturumlu resume testleriyle doğrulandı)

## 1. Sınırlı Bellek (Bounded RAM) Yıl-Ay Bölümleme Mimarisi

`run_batch_dataset_production()` 8.189 dosyanın tamamını RAM'de biriktirmez:
1. Doğrulanmış `pair_key` listesini `YYYY-MM` yıl-ay bölümlerine ayırır (`_extract_ym_from_pair_key`).
2. Her seferinde **yalnız bir yıl-ay bölümünü** (~250–300 geçiş) işler, `DatasetSampleRecord` örneklerini üretir, 6-zaman-damgalı sızıntı denetimini uygular, `wildfire_dataset_YYYY-MM.parquet` + `.jsonl.gz` dosyalarını yazar ve SHA-256 doğrulamasıyla `MyDrive/AFET360_Cloud_Outputs/ml_dataset/v1/batches/` altına yükler.
3. Yükleme doğrulandıktan sonra yerel geçici dosyalar silinir ve bölüm bellekten serbest bırakılır.

## 2. İdempotent Çok Oturumlu Resume ve Batch Commit Journal

- Her başarılı bölüm sonrası `_on_partition_committed` callback'i `checkpoint.batch_commit_journal` listesine bölümün `partition_key`, `row_count`, `parquet_sha256`, `parquet_file_id`, `jsonl_gz_sha256`, `jsonl_gz_file_id` ve `committed_at_utc` kayıtlarını ekleyip yeni sürümlü Drive checkpoint yayınlar ve oturum lease'ini yeniler.
- Sonraki oturum `already_committed_partitions` kümesiyle daha önce başarıyla yazılmış bölümleri atlar (`skipped_partitions`).
- 11 saatlik (`39.600 s`) süre sınırında duran oturum yarım kalan bölümü commit etmez, `all_partitions_complete = false` ve `stage = "STOPPED_WALL_CLOCK_LIMIT"` yazar; **asla `DATASET_COMPLETE` ilan etmez**.

## 3. Tüm Oturumlar Üzerinden Toplu Dataset QA

Notebook Hücre 10 yalnız mevcut oturumun batch'lerini değil, `checkpoint.batch_commit_journal` içindeki **tüm oturumlarda üretilmiş benzersiz bölümlerin tamamını** Drive'dan SHA-256 doğrulamalı okuyarak `run_dataset_qa_and_split()` ile toplu QA raporu ve kilitli split manifesti üretir.
