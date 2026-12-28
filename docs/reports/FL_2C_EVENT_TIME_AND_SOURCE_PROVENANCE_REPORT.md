# AFET360 — FL-2C Olay Zamanı Semantiği, Lisans ve Kaynak Kökeni (Provenance) Düzeltme Raporu

- **Faz:** FL-2C (Historical Event Semantics, Source Provenance & Data Quality Correction)
- **Dal / PR:** `antigravity/flood-fl2-historical-events` (Draft PR #11 — açık, merge edilmedi)
- **İşleme Revizyonu:** `FL-2C-v1` (ham indirilen dosyalar değiştirilmedi)
- **Tarih:** 2026-12-15

---

## 1. CEMS Rapid Mapping Olay Zamanı Semantiği (`eventTime` ≠ `activationTime`)

Önceki FL-2B akışında Copernicus EMS Rapid Mapping kayıtlarındaki `activationTime` alanı olay başlangıç zamanı (`start_time`) olarak yazılmıştı. Bu semantik hata FL-2C ile düzeltilmiştir:

| Alan | Bilimsel Anlamı | FL-2B (Eski — Hatalı) | FL-2C (Düzeltilmiş) |
|---|---|---|---|
| `eventTime` | Olayın gerçekleşme/başlama zamanı | Kullanılmadı | `start_time` (yoksa `NULL`, `time_precision = UNKNOWN`) |
| `activationTime` | CEMS resmî aktivasyon zamanı | `start_time` olarak ikame edildi | Ayrı `activation_time` sütununda saklanır |
| `lastUpdate` | Metadata güncelleme zamanı | Yalnız `raw_metadata` içinde | Ayrı `source_last_updated_at` sütununda saklanır |
| `sensitive` | Kısıtlı/hassas aktivasyon bayrağı | Açık dışlama yok | `sensitive=true` kayıtları fail-closed dışlanır |

### Gerçek CEMS Türkiye Kayıtları Yeniden Doğrulaması (`cems_turkey_flood_activations.json`)
- Taranan herkese açık CEMS aktivasyonu: **1.073** (`sensitive=true` dışlanan: **0**)
- Eşleşen kayıt: **2** aktivasyon, toplam **6** harita ürünü:
  1. **`EMSR364`** (*Flood in Arakli- Turkey*): `eventTime = NULL` → `start_time = NULL`, `time_precision = UNKNOWN`, `activation_time = 2019-06-19T09:29:00+00:00`, `source_last_updated_at = NULL`, `n_products = 0`, `n_aois = 1`.
  2. **`EMSR277`** (*Flood in Thrace- Greece*): `eventTime = NULL` → `start_time = NULL`, `time_precision = UNKNOWN`, `activation_time = 2018-03-29T11:27:00+00:00`, `source_last_updated_at = 2018-05-03T15:04:00+00:00`, `n_products = 6`, `n_aois = 3` (Yunanistan sınır aşan Meriç/Trakya aktivasyonu; centroid Türkiye sınırına düşmektedir).

---

## 2. DFO Global Flood Records v0.9.0 Lisans, DOI ve Asset Denetimi (Fail-Closed)

Ham indirilen Zenodo dosyaları ve kayıt metadata'sı doğrudan denetlenmiştir:

| Alan | Doğrulanmış Değer |
|---|---|
| `source_id` | `dfo_global_flood_records_2026` |
| `dataset_version` | `0.9.0` (Zenodo `publication_date: 2026-03-28`; `CITATION.cff date-released: 2025-03-28`) |
| `concept_doi` | `10.5281/zenodo.19288170` (`conceptrecid: 19288170`) |
| `version_doi` | `10.5281/zenodo.19288171` (`id: 19288171`) |
| Zenodo API Lisansı | `metadata.license.id = "cc-by-4.0"` (**CC BY 4.0**) |
| Paket içi `LICENSE.txt` | **CC0 1.0 Universal** (`sha256: a2010f34...`) |
| Paket içi `CITATION.cff` | `license: CC-0` (`sha256: 6eac314e...`) |
| **Lisans Kararı (Fail-Closed)** | **`LICENSE_REVIEW_REQUIRED`** |
| **`production_ingest_allowed`** | **`False`** |
| **Yeniden Dağıtım Uygunluğu** | **`LICENSE_REVIEW_REQUIRED_FAIL_CLOSED`** |

### Alınan Güvenlik Önlemleri
1. `ALLOWED_PRODUCTION_INGEST_STATUSES` yalnızca `READY_FOR_APPROVED_INGESTION` olacak şekilde daraltıldı (`METADATA_VERIFIED_ONLY` ve `LICENSE_REVIEW_REQUIRED` üretim aktarımına geçemez).
2. `FloodEventIngestionService._check_source_policy()` hem `ingestion_status` hem `production_ingest_allowed` denetimi yapar.
3. `dry_run(all_raw, allow_production_ingest=True)` sonucunda **61 DFO kaydının tamamı** `license_blocked = 61` olarak engellenmiş, yalnızca **2 CEMS kamu aktivasyonu** `production_eligible = 2` olmuştur.
4. `dfo_global_flood_db` (Global Flood Database v1, MODIS 250 m, 2000–2018, 913 olay) ayrı kaynak olarak korunmuştur: **`CC BY-NC 4.0`**, Google Earth Engine **`AUTH_REQUIRED`**, `production_ingest_allowed = False`. Yeni raster indirmesi veya kimlik doğrulama aşımı yapılmamıştır.
