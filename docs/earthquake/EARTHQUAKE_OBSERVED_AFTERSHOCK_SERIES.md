# AFET360 — Gözlenen Artçı Deprem Zaman Serisi Sözleşmesi (EQ-BE2)

- **Tablo:** `science.earthquake_observed_aftershock_series` (`15` kalıcı seri: `5` kohort × `3` granülarite)
- **Uç Nokta:** `GET /api/v1/earthquakes/aftershocks/sequences/{sequence_id}/observed-series`
- **Granülariteler:** `DAILY_1D` (`90` kova, `[0, 90]` gün), `THREE_DAY_3D` (`30` kova, `[0, 90]` gün), `SIX_HOUR_6H` (`56` kova, ilk `14` gün).

## 1. Model Eğrisinden Ayrım ve Uzlaşma

- `is_observed_empirical_histogram = true` — bu seri **gerçek gözlenen uygun artçı üyelerinden** hesaplanmıştır; Omori–Utsu veya ETAS model uyum eğrisi gözlenen seri yerine kullanılmaz.
- Her kova `bin_start_days`, `bin_end_days`, `bin_start_utc`, `bin_end_utc`, `exposure_duration_days`, `event_count` ve `observed_rate_per_day = event_count / exposure_duration_days` (`events_per_day`) alanlarını taşır.
- `DAILY_1D` toplamı 5/5 kohortta `eligible_aftershock_count` ile birebir uzlaşır (`3.187`, `465`, `186`, `53`, `7`).
- Sıfır olaylı kovalar `ZERO_OBSERVED_EVENTS_NOT_ABSENCE_OF_SEISMICITY` ile işaretlenir; katalog kapsama eksikliğinden ayrılır. Mevcut retrospektif holdout sonuçları (`5` kayıt) değişmeden korunur.
