# AFET360 — FL-2C Kanonik Olay Muhasebesi, Q09/Q10 Kalite Denetimi ve API/Migration Raporu

- **Faz:** FL-2C
- **Dal / PR:** `antigravity/flood-fl2-historical-events` (Draft PR #11 — OPEN / DRAFT)
- **Alembic Head:** `fl_0004_flood_fl2c_semantics` (28 karakter ≤ 32)
- **Tarih:** 2026-12-15

---

## 1. Kaynak Kaydı ≠ Kanonik Bağımsız Fiziksel Olay

| Metrik | FL-2C Doğrulanmış Değer | Açıklama |
|---|---|---|
| `source_record_count` | **63** | 61 DFO Türkiye + 2 CEMS Türkiye kaynak kaydı |
| `source_product_count` | **6** | 6 CEMS harita ürünü (ayrı olay değildir) |
| `dfo_transboundary_neighbor_records` | **31** | Komşu ülke/sınır aşan DFO kayıtları (Türkiye toplamına eklenmez) |
| `candidate_event_count` | **63** | Aday olay havuzu |
| `canonical_event_count` | **`NULL` (belirsiz)** | Çözülmemiş `MANUAL_REVIEW` çifti nedeniyle kesinleştirilmedi |
| `confirmed_independent_physical_event_count` | **`NULL` (belirsiz)** | İnsan incelemesi olmadan otomatik birleştirme yasaktır |
| `unresolved_duplicate_count` | **1** | `DFO-4764` ↔ `EMSR364` (`PENDING_HUMAN_REVIEW`) |
| `cross_source_verified_count` | **0** | Çapraz kaynak doğrulanmış olay yok |
| `canonical_event_ambiguity_status` | **`UNRESOLVED_MANUAL_REVIEW`** | İnsan incelemesi bekleniyor |
| `synthetic_records` | **0** | Üretim sayımlarından kesin ayrılmış |

### Korunan `MANUAL_REVIEW` Çifti (Otomatik Birleştirilmedi)
- **Kayıt A:** `DFO-4764` (`dfo_global_flood_records_2026`, `event_time = 2019-06-18T00:00:00Z`, `COARSE_REGION`, `trigger_cause_raw = Torrential rain`, `event_type = UNKNOWN`)
- **Kayıt B:** `EMSR364` (`cems_rapid_mapping`, `event_time = NULL`, `activation_time = 2019-06-19T09:29:00Z`, `APPROXIMATE_POINT / ACTIVATION_CENTROID`, `event_type = UNKNOWN`)
- **Eşleşme Sinyali:** `activation_time_proxy_manual_review_only` (`1.395 gün` fark + ortak aday il `61 / Trabzon`), `match_score = 0.50`, çelişki: `geometry` (ayrık geometriler), `review_status = PENDING_HUMAN_REVIEW`.

---

## 2. Q09 ve Q10 Kalite Muhasebesi

### Q09 — Batch ve Veritabanı Karşılaştırma Ayrımı
- `batch_comparison_status`: **`ASSESSED`** (`63` aday, `1.953` çift değerlendirildi, `1` `MANUAL_REVIEW`)
- `database_comparison_status`: **`NOT_RUN`** (çevrimdışı/dry-run modda kalıcı yerel PostGIS yazımı yapılmadı; CI izole PostGIS 17-3.6 testinde `ASSESSED` doğrulaması çalışır)
- DB ön filtreleme politikası (`_fetch_db_candidates`): `start_time ± 4 gün` veya `start_time IS NULL`, `LIMIT 250` — zaman penceresi tek başına mükerrer kararı değildir.

### Q10 — Çelişki Durumları (4 Ayrı Statü)
- `NOT_APPLICABLE`: **61** tek kaynaklı kayıt
- `CONFLICTS_FOUND`: **2** kayıt (`DFO-4764` + `EMSR364` geometri uyuşmazlığı)
- `NO_CONFLICTS_FOUND`: **0**
- `NOT_ASSESSED`: **0** (hiçbir karşılaştırma yapılmadan `NO_CONFLICTS_FOUND` üretilmez; `NULL` değer çelişki sayılmaz).

---

## 3. Additive Migration ve API Uyumluluğu
- **Migration:** `infrastructure/alembic/versions/0014_flood_fl2c_semantics.{py,sql}` (`fl_0004_flood_fl2c_semantics` → `down_revision: fl_0003_flood_hist_events`).
- **Downgrade:** Yalnız izole `afet360_test_*` test veritabanında izinli; kalıcı veritabanında destructive rollback engelli.
- **API Güncellemeleri:** `/api/v1/flood/events`, `/events/statistics`, `/events/geojson`, `/events/{id}`, `/events/{id}/geometry` uç noktaları `activation_time`, `source_last_updated_at`, `geometry_role`, `trigger_cause_raw`, `classification_basis`, `classification_confidence`, `source_record_count`, `canonical_event_ambiguity_status`, `by_geometry_role` ve ilişki `confidence`/`evidence_note` alanlarını döndürür.

---

## 4. Test ve Kalite Sonuçları (FL-2C)
- `ruff check`: **PASS (0 hata)**
- `mypy` (`apps/api/afet360_api/flood`, `scripts/flood_fl2b_real_catalog_pipeline.py`): **PASS (0 hata, 14 dosya)**
- Yerel `pytest tests/ -q`: **201 passed, 34 skipped, 0 failed** (atlanan 34 test izole Docker PostGIS gerektirir; yerel Docker Desktop başlatılmadı)
- Yerel kalıcı DB yazımı / `FL1-OPEN-01 / FL1-R17`: **NOT_RUN / AÇIK** (kapsam dışı, korunuyor).
