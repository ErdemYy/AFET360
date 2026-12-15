# AFET360 — FL-3R API Sözleşmesi, Taşınabilir Analiz Betiği ve Model Hazırlık Raporu

- **Faz:** FL-3R
- **Dal / PR:** `antigravity/flood-fl3-analysis-modeling` (Draft PR #12 — OPEN / DRAFT)
- **Tarih:** 2026-12-15

---

## 1. Model Yeterlilik Kapıları (`FL3-ADEQ-01..05` — Sabit & Değiştirilmedi)

| Kapı | Eşik | FL-3R Gözlenen Değer | Sonuç |
|---|---|---|---|
| `FL3-ADEQ-01` | `>= 300` doğrulanmış bağımsız kanonik olay | `AMBIGUOUS (source_records=63, unresolved_manual_review=1, confirmed_independent=UNKNOWN)` | **FAIL** |
| `FL3-ADEQ-02` | `> 0` doğrulanmış negatif etiket | `0 verified negatives (coverage=UNKNOWN)` | **FAIL** |
| `FL3-ADEQ-03` | `>= 50%` yüksek hassasiyetli ayak izi (`EXACT_POLYGON`/`EXACT_POINT`) | `0.0% (0/63)` | **FAIL** |
| `FL3-ADEQ-04` | `>= 25%` çapraz kaynak doğrulama | `0.0% (0/63)` | **FAIL** |
| `FL3-ADEQ-05` | Hizalanmış hidrometeorolojik eş-değişkenler | `NOT_ACQUIRED` | **FAIL** |

- **`supervised_training_permitted`:** `False`
- **`model_status`:** **`MODEL_NOT_TRAINED`** (`EXPLORATORY_ONLY`, `forecast_active = False`, 0 eğitilmiş model, 0 sahte metrik).

---

## 2. Düzeltilmiş FL-3R API Yüzeyi (`apps/api/afet360_api/flood/analysis_routes.py`)
- `GET /api/v1/flood/analysis/adequacy`: `source_record_count`, `confirmed_independent_events`, `canonical_event_ambiguity_status`, `unresolved_duplicate_count` ve 5 `FL3-ADEQ` kapısını PostGIS'ten gerçek sorguyla döndürür.
- `GET /api/v1/flood/analysis/spatiotemporal`: `ST_PointOnSurface` kullanımını tamamen kaldırır; yalnızca native `POINT` ve `EXACT_POINT`/`APPROXIMATE_POINT` kohortlarını ayrı değerlendirir; `analysis_status`, `precision_filter`, `spatial_precision_distribution`, `eligible_count`, `excluded_count`, `exclusion_reasons`, `source_record_count`, `canonical_event_status`, `source_provenance`, `relation_semantics`, `analysis_limitations`, `deterministic_result_metadata` alanlarını döndürür.
- `GET /api/v1/flood/analysis/model-status`: `MODEL_NOT_TRAINED`, `forecast_active=false`, güncel ön koşulları döndürür.
- Veritabanı erişilemez olduğunda tüm uç noktalar fail-closed **`503`** döndürür.

---

## 3. Taşınabilir Analiz Betiği (`scripts/flood_fl3_analyze.py`)
- Sabit kullanıcıya özgü `AFET360-Flood-FL2` yolu tamamen kaldırılmıştır.
- Desteklenen giriş yöntemleri: `--input <path>`, `AFET360_FL2_EVENTS_PATH`, `--database-url`, veya şema doğrulamalı repo-relative fallback (`.local/research/flood/fl2/processed/fl2b_real_turkey_events.json`). Eksik/geçersiz girdide açık hata üretir.

---

## 4. Test ve Kalite Sonuçları (FL-3R)
- `ruff check`: **PASS (0 hata)**
- `mypy`: **PASS (0 hata)**
- Yerel `pytest tests/ -q`: **208 passed, 35 skipped, 0 failed** (atlanan 35 test izole Docker PostGIS gerektirir; yerel Docker Desktop başlatılmadı)
- Yerel kalıcı DB restart testi (`FL1-OPEN-01 / FL1-R17`): **NOT_RUN / AÇIK**.
- **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` (PR #12 OPEN / DRAFT).
