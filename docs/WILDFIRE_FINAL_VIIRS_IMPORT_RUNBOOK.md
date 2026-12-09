# AFET360 — Nihai VIIRS Sharded Export İçe Aktarım Operasyon Kılavuzu (`WILDFIRE_FINAL_VIIRS_IMPORT_RUNBOOK`)

- **Tarih:** 9 Aralık 2026
- **İncelenen Donmuş İmporter Sözleşmesi (Salt Okunur):** `AFET360-CloudAcquisition/apps/api/afet360_api/wildfire/cloud_production.py` (`validate_and_import_sharded_export`, lines `2279–2441`) ve `AFET360-CloudAcquisition/docs/wildfire/{WILDFIRE_CLOUD_LOCAL_IMPORT,WILDFIRE_CLOUD_PRODUCTION_CHECKPOINT}.md`
- **Politika:** Mevcut Colab importer uygulaması değiştirilmemiştir; bu kılavuz Google Colab VIIRS üretimi (`pkg-04..pkg-31`) tamamlandığında veya tamamlanmış paketler kademeli indirildiğinde uygulanacak kesin fail-closed içe aktarım prosedürünü belgeler.

---

## 1. Google Drive'dan Alınacak Zorunlu Artefaktlar (`exported_bundles/`)

Her tamamlanmış paket (`pkg-04..pkg-31`) için Google Drive `MyDrive/AFET360_Cloud_Outputs/production/exported_bundles/` dizininden şu dosyalar indirilir:

1. **Export Index JSON:** `<export_id>_index.json` (`schema_version == PRODUCTION_EXPORT_INDEX_SCHEMA_VERSION`)
2. **Export Index SHA-256 Sidecar:** `<export_id>_index.json.sha256`
3. **Shard ZIP Dosyaları:** `<export_id>_shard_001.zip .. _shard_N.zip` (her biri `<= 100 MiB` açılmamış ZIP güvenlik limitine uyumlu)
4. **Shard SHA-256 Sidecar Dosyaları:** Her shard için `<zip_filename>.sha256`

---

## 2. 10 Adımlı Fail-Closed Karantina İçe Aktarım Sözleşmesi (`validate_and_import_sharded_export`)

1. **Doğrudan Gerçek Arşive Yazma Yasağı:** `commit=True` veya `quarantine_dir` yolunun `.local/research/wildfire/` içinde olması `ValueError` ile anında reddedilir. İçe aktarım önce izole bir karantina dizinine (ör. `.local/quarantine/viirs_import/<package_id>/`) yapılır.
2. **Export Index SHA-256 Doğrulaması:** `.json.sha256` sidecar ile index dosyasının gerçek SHA-256 özeti birebir karşılaştırılır.
3. **Şema, Paket Kimliği ve Veri Kökeni Kontrolü:** `schema_version`, `package_id` (`pkg-04..pkg-31`), `data_origin` (`OBSERVED`, karışık `OBSERVED/SYNTHETIC` yasak) ve `shard_count` doğrulanır.
4. **Shard Path Güvenliği ve SHA-256 Kontrolü:** `zip_filename` içinde `/`, `\`, `..` yasaktır; hem index içindeki `zip_sha256` hem de `.sha256` sidecar birebir doğrulanır.
5. **11 Tehditlik Kanonik ZIP Güvenlik Taraması (`validate_and_inspect_bundle_zip`):** Path traversal, symlink, zip bomb (`<= 100 MiB` uncompressed), yasak uzantı, mükerrer üye, SHA-256 sapması ve sır taraması.
6. **Granül Çift Kimliği (`pair_keys`) ve Shard-Arası Mükerrer Kontrolü:** Index'te beyan edilen `pair_keys` ile ZIP içindeki `*.coverage.json` listesi birebir eşleşmelidir; shard'lar arasında mükerrer `pair_key` çıkarsa fail-closed reddedilir.
7. **Toplam Çift ve `all_pair_keys_sha256` Doğrulaması:** Tüm shard'ların birleşik sıralı `pair_keys` SHA-256 özeti index'teki `all_pair_keys_sha256` ile birebir eşleşmelidir.
8. **Kademeli (Incremental) Paket Aktarımı ve Kümülatif Export Mükerrer Tespiti:**
   - Tamamlanmış paketler (`pkg-04`, `pkg-05`, …) Colab tüm 28 paketi bitirmeden de karantinaya kademeli aktarılabilir.
   - Kümülatif export'larda daha önce aktarılmış bir paket veya `pair_key` yeniden gelirse, yerel karantina/arşiv makbuzu (`import_receipts/`) üzerinden `source_revision` ve `output_sha256` karşılaştırılır:
     - **Birebir aynıysa:** `IDEMPOTENT_NOOP` olarak güvenle atlanır (dosya üzerine yazılmaz).
     - **Farklı `source_revision` veya farklı `output_sha256` ise:** `CONFLICT_BLOCKED` — sessizce üzerine yazılmaz, manuel inceleme gerekir.
9. **Yerel 14 Pilot Çifti ile Çakışma (Overlap) Deduplikasyonu:**
   - Yerel arşivdeki `14` ardışık pilot çifti (`block_2021_fire_season_jul15_18`, `2021-07-15..18`) **değişmez referans** olarak korunur.
   - Buluttan gelen `pkg-04..31` çıktıları içinde bu `14` çiftten herhangi biri varsa, `reconcile_pilot_outputs` kuralı uygulanır: `source_revision`, `processing_algorithm_version`, `EPSG:32635`, `MUGLA_REFERENCE_SHA256` ve `output_sha256` eşleşiyorsa tekil kanonik kayıt olarak deduplicate edilir; uyuşmazlık varsa `CONFLICT` işaretlenir ve yerel pilot artefaktı asla ezilmez.
10. **Oturum Provenance & Bilimsel Sınır:** Her `.coverage.json` kaydında `product_revision`, `session_id`, `source_revision_id` ve `negative_label_generation_blocked = true` korunur; karantina doğrulaması tek başına negatif etiket üretmez.
