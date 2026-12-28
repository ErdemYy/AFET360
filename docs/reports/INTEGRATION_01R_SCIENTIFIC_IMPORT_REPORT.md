# AFET360 — INTEGRATION-01R Bilimsel Artifact Import Sertleştirme ve Tarihsel Veritabanı Doldurma Raporu

**Tarih:** 28 Aralık 2026  
**Dal / PR:** `antigravity/integration-01-multihazard-backend` (PR #66 · Başlangıç HEAD `1f174e4bf719a13de6974aa699eda1791ec2a6c7` · Başlangıç CI `52328775420 SUCCESS`)  
**Genel Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**  
**İzole Hedef Veritabanı:** `afet360_test_int01r` (`127.0.0.1:55492`, geçici Docker `postgis/postgis:17-3.6` konteyneri `afet360_int01r_research`; kullanıcıya ait kalıcı DB'lere 0 yazma).

---

## 1. Artifact Integrity ve Ortak Importer Sertleştirmeleri

### 1.1 `apps/api/afet360_api/integration/artifact_registry.py`
- **Güvenilir Manifest Hash vs Yeni Hesaplanan Hash Ayrımı:** `expected_sha256` (bağımsız manifest özeti) ile `computed_sha256` (1 MiB streaming SHA-256) ayrıldı. `expected_sha256` bulunmayan dosyalar artık asla `VERIFIED` ilan edilmez; `status="DISCOVERED_UNVERIFIED"` ve `hash_verification_status="DISCOVERED_UNVERIFIED_HASH"` olarak raporlanır.
- **Fail-Closed Hash Uyuşmazlığı:** Yanlış biçimli (`INVALID_EXPECTED_HASH`) veya uyuşmayan (`HASH_MISMATCH`) SHA-256 durumları fail-closed `SHA256_MISMATCH` / `QUARANTINE_HASH_MISMATCH` üretir.
- **Fail-Closed Lisans Allowlist:** Eski denylist kaldırıldı. Yalnızca `ALLOWED_LICENSE_STATUSES = {"APPROVED_OPEN", "RESEARCH_ONLY"}` ve `BLOCKED_LICENSE_ID_TOKENS` (`PURCHASE_REQUIRED`, `LICENSE_REVIEW_REQUIRED`, `PROPRIETARY`, `RESTRICTED`, `NO_REDISTRIBUTION`, `UNVERIFIED`, `UNKNOWN`, `BLOCKED`) dışındaki lisanslar kabul edilir; bilinmeyen/boş lisans durumları `LICENSE_BLOCKED` ile karantinaya alınır.
- **6 Sınıflı Artifact Sınıflandırması:** `METADATA`, `SCIENTIFIC_RESULT`, `FITTED_PARAMETER`, `OBSERVATION`, `RASTER`, `GEOMETRY`. Büyük `RASTER` (GeoTIFF/COG) dosyaları `RASTER_REFERENCE_ONLY` olarak işaretlenir ve `IMPORT` çağrısında `RASTER_BYTEA_PROHIBITED` ile fail-closed reddedilir (0 BYTEA).
- **Aktif / Superseded / Sentetik Ayrımı:** `is_superseded=True` (`SUPERSEDED_EXCLUDED`) ve `is_synthetic=True` (`SYNTHETIC_EXCLUDED`) dosyaları aktif import hattından dışlanır.

### 1.2 `apps/api/afet360_api/integration/importer.py`
- **`drought_spi_national_v2` → `drought.drought_satellite_products` Kök Neden Doğrulaması ve Kapatılması:**
  - *Kök neden:* INTEGRATION-01 ilk smoke testinde `int_0002` ile eklenen `dr_0006` `SELECT` yetkisini doğrulamak amacıyla `drought_spi_national_v2` özeti geçici olarak `drought.drought_satellite_products` tablosuna yönlendirilmişti. Bu bilimsel olarak hatalıdır çünkü SPI V2, ERA5-Land meteorolojik kuraklık çıktısıdır; uydu ürünü değildir.
  - *Çözüm:* 28 kanonik dataset-to-table sözleşmesi (`DATASET_TABLE_CONTRACTS`) eklendi ve canlı PostGIS `information_schema.columns` üzerinde 28/28 doğrulandı. `drought_spi_national_v2` artık yalnızca `drought.drought_spi_grid_assets` tablosuna, gerçek MODIS C6.1 + ESA WorldCover 2021 verisi (`drought_dr5_modis_vegetation_summary`) ise `drought.drought_satellite_products` tablosuna yönlendirilir. SPI'yi uydu tablosuna yönlendirme girişimi `CONTRACT_TABLE_MISMATCH` ile karantinaya alınır (`test_spi_cannot_be_misrouted_to_satellite_products` PASS).
- **Gerçek Şema, Sütun ve Payload Doğrulaması:** `pg_tables` varlık kontrolü yerine `information_schema.columns` ile zorunlu sütun denetimi + `validate_scientific_record(...)` (alan, birim, ISO tarih, entity, sonlu koordinat, revizyon, sentetik/superseded reddi) eklendi.
- **Loader Zorunluluğu ve Boş Çıktı / Idempotency Ayrımı:**
  - `loader=None` ile `dry_run=False` (`IMPORT`) çağrısı artık fail-closed `FAILED` (`LOADER_NOT_REGISTERED`) döner.
  - `rows_read == 0` çıktısı `EMPTY_SOURCE` (`EMPTY_LOADER_OUTPUT`) döner; asla `IDEMPOTENT_NOOP` sayılmaz.
  - `BatchLoadStats` tam muhasebe değişmezi (`rows_inserted + rows_skipped_duplicate + rows_rejected + rows_missing == rows_read`) zorunludur.
- **Transaction Rollback, Karantina ve Fail-Closed Audit:** Savepoint (`conn.begin_nested()`) içinde oluşan herhangi bir loader hatası otomatik geri alınır, `integration.import_quarantine` ve `integration.import_audit_journal` (`FAILED`) kayıtları yazılır. Audit yazım hatası sessiz yutulmaz; `AuditWriteError` fırlatır.

---

## 2. Modül Bazında Gerçek Tarihsel Veri Import Sonuçları (Önce vs Sonra)

| Afet Modülü / Şema | Önceki Satır (INTEGRATION-01) | Yeni Gerçek Satır (INTEGRATION-01R) | Dolu Tablo / Toplam Tablo | Pass 2 Idempotency Delta | Aktarılan Gerçek Tarihsel Arşiv Kapsamı |
| --- | ---: | ---: | :---: | ---: | --- |
| **Earthquake (`science`)** | 0 | **339.019** | 31 / 58 | +0 | 3 tarihsel katalog (`103.832` kanonik olay, provider revizyonları), GEM GAF-DB `215` aktif fay, `11.026` fay yakınlık sonucu, EQ-4/5/6 çalışmaları, ESHM20 sayısal tehlike eğrileri |
| **Landslide (`landslide`)** | 0 | **1.236** | 6 / 24 | +0 | `1.211` Doğu Karadeniz tarihsel heyelan izi, `17` Rize GLO-30 COG arazi katmanı metadata referansı (0 BYTEA), `5` tarihsel yağış tetikleyici epizotu (`hopa_2015`, `besikduzu_2016`, `persembe_2016`, `kaptanpasa_2017`, `dogankent_2020`) |
| **Tsunami (`tsunami`)** | 0 | **580** | 31 / 56 | +0 | TS-1R..TS-8: `81` il kıyı bağlantısı, `131` IOC/PSMSL deniz seviyesi istasyonu, tarihsel olay/run-up/saha araştırmaları, fay senaryoları, 2B LSWE yayılım koşuları, maruziyet ve doğrulama |
| **Flood (`flood`)** | 0 | **241** | 2 / 21 | +0 | `239` HydroBASINS EU L6 havzası (PostGIS `MultiPolygon` geometri) + `2` onaylı CEMS taşkın olayı (`61` DFO kaydı `LICENSE_REVIEW_REQUIRED` nedeniyle reddedildi) |
| **Avalanche (`avalanche`)** | 1 | **141** | 8 / 104 | +0 | AV-1R..AV-8R (`8/8` bağımsız manifest SHA-256 doğrulamalı): kaynak sicili, `11` kanonik olay / `13` kaynak kaydı, kapsam, `81` il maruziyet, doğrulama ve hazırlık matrisi |
| **Meteorology (`meteorology`)** | 0 | **74** | 6 / 91 | +0 | `59` gerçek Türkiye NOAA GHCN-Daily istasyonu (`PostGIS Point`), `9` WMO-No.1203 1991–2020 klimatoloji serisi, `2` MET-9R GFS/GEFS doğrulama çalışması |
| **Drought (`drought`)** | 1 *(hatalı tablo)* | **56** | 12 / 121 | +0 | Aktif SPI V2 (`drought_spi_grid_assets`), SPEI V2 (`6` pencere), gerçek MODIS C6.1 + WorldCover (`3` uydu ürünü), SRI V3 (`5`), Compound V2 (`1` seri + özet), `34` yıl World Bank WDI Türkiye tahıl istatistiği |
| **Integration (`integration`)** | 30 | **55** | 2 / 2 | +16 *(audit)* | Kalıcı `import_audit_journal` ve `import_quarantine` (superseded V1, DFO lisans karantinası, eksik legacy dosya kaydı) |
| **TOPLAM (7 Afet Verisi)** | **2** | **341.347** | **96 / 475** | **+0** | **170.673× artış · 0 BYTEA raster · 0 sentetik · 0 superseded** |

---

## 3. İzole Araştırma Veritabanı, Yedekleme/Geri Yükleme ve Kaynak Ölçümü

- **Tekrarlanabilir Provisioning & Idempotent Script:** `scripts/integration01r_research_db_populate.py` (`afet360_test_*` fail-closed DB kilidi, `.local/integration01r/import_checkpoint.json` checkpoint/resume, CPU-only `<= 2` thread, `0 B` yeni büyük veri transferi).
- **Veritabanı Boyutu:** `247,36 MiB` (`afet360_test_int01r`, 488 tablo, migration head `int_0002_permissions_and_audit`).
- **Yedekleme ve Geri Yükleme (`pg_dump -Fc` → `pg_restore`):** `42 MiB` sıkıştırılmış yedek izole `afet360_test_int01r_restore` DB'sine geri yüklendi; `103.832` deprem olayı, `239` sel havzası, `1.211` heyelan izi, `59` meteoroloji istasyonu, `34` kuraklık tarım istatistiği, `131` tsunami istasyonu ve `48` audit satırı birebir doğrulandı (**PASS**).
- **Kapsam Dışı / Aktarılmayan Veriler:** Büyük GeoTIFF/COG rasterlar (`386` dosya, `4.357 MiB`), NetCDF/GRIB2/NPZ ham gridler (`614` dosya, `1.259 MiB`) kasıtlı olarak PostgreSQL BYTEA'ya aktarılmamıştır; yalnız metadata/URI/SHA-256 referansları tutulur. DFO (`61` kayıt), MTA 1:25k (`PURCHASE_REQUIRED`), AFAD TABB/MGM kısıtlı kaynaklar lisans kapısı nedeniyle aktarılmamıştır.
