# AFET360 — AVALANCHE-5 Strict As-Of Zaman Sözleşmesi Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Zamansal Provenance Zarfı (`build_strict_as_of_envelope`)

Her dinamik gözlem/reanalysis kaydı için şu 8 zamansal alan tutulmaktadır: `observation_time_utc`, `valid_start_utc`, `valid_end_utc`, `publication_time_utc`, `revision_available_time_utc`, `retrieval_time_utc`, `information_cutoff_utc`, `data_vintage_id`.

## 2. Retrospective Reanalysis vs Operational Forecast Ayrımı

- Edinilen tüm `18 / 18` ERA5-Land pilot-epizodu `source_class = "RETROSPECTIVE_REANALYSIS"` olarak sınıflandırılmıştır.
- **`strict_as_of_eligible = false` (`18 / 18` kayıt, `eligibility_reason = "RETROSPECTIVE_REANALYSIS_NOT_REALTIME_AS_OF_ELIGIBLE"`).**
- Güncel ERA5-Land tarihsel arşivi geçmişte gerçek zamanlı erişilebilirmiş gibi kullanılmamaktadır.
- Kesim zamanı (`information_cutoff_utc`) sonrasına taşan veriler `temporal_leakage_detected = true` olarak fail-closed işaretlenir.
