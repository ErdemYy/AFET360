# AFET360 — FL-3R-FINAL-QA Bağımsız Kabul Denetimi ve Bilimsel API Sertleştirme Raporu

- **Faz:** FL-3R-FINAL-QA (Son Kabul Düzeltmesi)
- **Tarih:** 2026-12-15
- **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` *(PR #10, #11 ve #12 OPEN / DRAFT; merge edilmedi)*

---

## 1. Başlangıç ve Hedef Branch Checkpoint'leri

| PR | Dal | Başlangıç HEAD | Güncel / Hedef Durum |
|---|---|---|---|
| **PR #10** (FL-1) | `antigravity/flood-fl0-foundation` | `7cfd30b906778ad4aada165da973ee77ad94f004` | Değiştirilmedi (OPEN / DRAFT) |
| **PR #11** (FL-2C) | `antigravity/flood-fl2-historical-events` | `147084a8d7a6e46f34a3ef617803e4d311db50c6` | `439ecd0bc73b611b39b962ea1a0b576010254a76` — CI **`49542563460` PASS** (OPEN / DRAFT) |
| **PR #12** (FL-3R) | `antigravity/flood-fl3-analysis-modeling` | `f14b72d9154584c633916b7641c3a87c1d1e5acd` | PR #11 (`439ecd0`) non-destructive `git merge` ile aktarıldı; FL-3R-FINAL-QA düzeltmeleri uygulandı (OPEN / DRAFT) |

---

## 2. Tespit Edilen Sorunlar, Root Cause ve Önce / Sonra Davranış

### P0-1 — Eksik Koordinatın `0.0` Sentinel Değerine Zorlanması
- **Root Cause:** `GeoEventPoint.lon` ve `lat` alanları `float` (non-null) tanımlı olduğundan `analysis_routes.py` ve `scripts/flood_fl3_analyze.py` eksik koordinatları `0.0` olarak dolduruyordu; bu durum gerçek geçerli `(0.0, 0.0)` noktasıyla çakışıyor ve `NULL` geometrili `EXACT_POINT`/`APPROXIMATE_POINT` kayıtlarının kümelemeye sızma riskini oluşturuyordu.
- **Düzeltme:** `GeoEventPoint` alanları `lon: float | None`, `lat: float | None`, `geometry_type`, `has_geometry`, `is_empty_geometry` olarak genişletildi. Tüm doğrulama tekil `classify_point_eligibility()` fonksiyonunda toplandı:
  - Dışlanan durumlar (birbirini dışlayan birincil gerekçe ile): `MISSING_OR_UNKNOWN_PRECISION_FAIL_CLOSED`, `MISSING_GEOMETRY`, `EMPTY_GEOMETRY`, `EXCLUDED_GEOMETRY_ROLE_*`, `COARSE_REGION_EXCLUDED_FROM_POINT_CLUSTERING`, `BASIN_AREA_EXCLUDED_FROM_POINT_CLUSTERING`, `ADMIN_AREA_EXCLUDED_FROM_POINT_CLUSTERING`, `POLYGON_EXCLUDED_FROM_POINT_CLUSTERING`, `NON_POINT_GEOMETRY_WITH_POINT_PRECISION`, `GEOMETRY_ROLE_PRECISION_MISMATCH`, `MISSING_COORDINATES`, `NON_FINITE_COORDINATES`, `INVALID_WGS84_COORDINATES`, `COHORT_MISMATCH_*`.
  - Gerçek geçerli `(0.0, 0.0)` `POINT` koordinatı geçerli kabul edilir (`0.0` sentinel tamamen kaldırıldı).

### P0-2 — Kanonik Olay Muhasebesi ve Çapraz Kapsamlı Mükerrerlik Görünürlüğü
- **Root Cause:** (1) `event_routes.py` ve `analysis_routes.py` içinde `unresolved_dups == 0` olduğunda `confirmed_independent_events = total_src` atanıyordu. (2) `flood_historical_events` satır sayısı doğrudan `source_record_count` olarak dönüyordu. (3) Mükerrerlik SQL sorgusu her iki tarafın da `is_production = TRUE` olmasını şart koştuğundan, lisans nedeniyle üretim dışı (`is_production = FALSE`) kalan bir kaynağın üretim kaydıyla olan `MANUAL_REVIEW` ilişkisi görünmez oluyordu.
- **Düzeltme (PR #11 `event_routes.py` + PR #12 `analysis.py` & `analysis_routes.py`):**
  - `persisted_historical_event_rows` (`flood.flood_historical_events`) ile `persisted_production_source_records` (`flood.flood_event_source_records`) kesin olarak ayrıldı.
  - `unresolved_duplicate_relations` en az bir tarafı üretim kaydı olan tüm sentetik-dışı bağlantıları sayar; karşı tarafı üretim dışı (lisans engelli) olan bağlantılar `cross_scope_license_blocked_duplicate_links` toplu sayacıyla raporlanır (ham engelli içerik asla ifşa edilmez).
  - `unresolved_duplicate_relations == 0` olması kanonik bağımsızlığı kanıtlamaz: açık doğrulama kanıtı olmadan `confirmed_independent_physical_event_count = NULL` ve `canonical_assessment_status = UNVERIFIED_CANONICAL_INDEPENDENCE` (`0` kayıt varsa `UNASSESSED`, çözülmemiş ilişki varsa `UNRESOLVED_MANUAL_REVIEW`).

### P0-3 — `LIMIT 2000` Kesilme (Truncation) ve Kapsam Tutarlılığı
- **Root Cause:** `/api/v1/flood/analysis/spatiotemporal` sorgusunda `LIMIT 2000` uygulanmasına rağmen `len(rows)` tüm veri seti sayısı gibi sunuluyor, yıllık/aylık özetler ise tüm tablodan ayrı sorgulanıyordu.
- **Düzeltme:** `ANALYSIS_ROW_LIMIT = 2000` korunurken `total_records_in_requested_scope`, `returned_records`, `analyzed_records`, `unanalyzed_records`, `is_truncated`, `analysis_row_limit`, `analysis_scope`, `temporal_scope.temporal_analyzed_records` ve `temporal_scope.missing_event_time_count` aynı analiz kapsamından hesaplanır.
- **Doğrulanan Matematiksel Invariant'lar:**
  - `total_records_in_requested_scope == analyzed_records + unanalyzed_records`
  - `analyzed_records == eligible_count + excluded_count`
  - `excluded_count == sum(exclusion_reasons.values())`
  - `temporal_analyzed_records + missing_event_time_count == analyzed_records`

### P1 — Hassasiyet Kohortu ve `min_samples` Keşifsel Override Politikası
- Varsayılan preregistered baseline: `eps_km = 120.0`, `min_samples = 3`.
- `min_samples < 3` (örn. `min_samples = 2`) kullanıldığında yanıt `exploratory_parameter_override = True`, `preregistered_baseline = {"eps_km": 120.0, "min_samples": 3}`, açık `override_warning`, `cohort_classification = EXPLORATORY_APPROXIMATE_CENTROID_ONLY_NOT_PHYSICAL_HOTSPOT` ve `is_physical_flood_hotspot = False` döndürür; `FL3-ADEQ-01..05` kapılarını ve `MODEL_NOT_TRAINED` statüsünü asla değiştirmez.

---

## 3. Çevrimdışı Edinilen Envanter vs Canlı PostGIS Üretim Kapsamı

| Kapsam | `OFFLINE_ACQUIRED_RESEARCH_INVENTORY` (`FL-2C-v1` / CLI `--input`) | `LIVE_POSTGIS_PRODUCTION_SCOPE` (API / DB) |
|---|---|---|
| Kaynak Kayıtları | `63` Türkiye (`61` DFO lisans-engelli + `2` CEMS üretim-uygun) + `31` komşu ülke hariç | Canlı PostGIS `flood_event_source_records` satır sayısı (yerel kalıcı DB yazımı yapılmadı) |
| Çözülmemiş Mükerrer | `1` (`DFO-4764 / EMSR364`, çapraz kapsamlı) | Çapraz kapsamlı `flood_event_duplicates` toplu sayacı |
| Kanonik Bağımsız Olay | `NULL` (`UNRESOLVED_MANUAL_REVIEW`) | `NULL` (`UNASSESSED` / `UNRESOLVED_MANUAL_REVIEW` / `UNVERIFIED_CANONICAL_INDEPENDENCE`) |
| Model Durumu | `MODEL_NOT_TRAINED` (5/5 `FL3-ADEQ` FAIL) | `MODEL_NOT_TRAINED` (5/5 `FL3-ADEQ` FAIL) |

---

## 4. Testler, Kalite Kapıları ve Kalan Bilimsel Engeller

- **Yerel Testler (`AFET360-Flood-FL3`):** `ruff check` PASS, `mypy` 0 hata (16 dosya), `pytest tests/ -q` **209 passed, 35 skipped, 0 failed** (atlanan 35 test izole Docker PostGIS gerektirir — CI'da gerçek PostGIS 17-3.6 ile çalışır; `2.005` satırlı truncation + çapraz kapsamlı lisans-engelli duplicate + `source_record_count != event_row_count` entegrasyon testi dahildir).
- **Korunan Açık Bilimsel Engeller:**
  1. `dfo_global_flood_records_2026` lisans çelişkisi (`LICENSE_REVIEW_REQUIRED`, `production_ingest_allowed = False`).
  2. `DFO-4764 / EMSR364` `MANUAL_REVIEW` (otomatik birleştirilmedi).
  3. `FL1-OPEN-01 / FL1-R17` yerel Docker kalıcı DB restart testi (Docker başlatılmadı, açık).
  4. `FL3-ADEQ-01..05` denetimli ML ön koşulları (`0` doğrulanmış negatif etiket, `0` yüksek hassasiyetli ayak izi, `0` çapraz kaynak doğrulanmış olay, `MODEL_NOT_TRAINED`).
