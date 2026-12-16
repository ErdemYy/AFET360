# AFET360 — MET-8 Tahmin Zamansal Bütünlük Raporu

**Tarih:** 2026-12-16 | **Motor:** `ForecastTemporalEnvelopeV2` (`met8.strict_as_of.v1`)

- Tüm tahmin varlıklarında `valid_time_utc == initialization_time_utc + lead_hours` matematiksel tutarlılığı, UTC saat dilimi zorunluluğu ve `lead_hours >= 0` koşulu uygulanır.
- `initialization_time_utc`, `issue_time_utc`, `publication_time_utc` ve `retrieved_at_utc` birbirinden kesin olarak ayrılır.
- Gerçek GFS `2026-12-15 00Z` smoke pilotunda S3 `Last-Modified` zamanlarının vade bazında ilerlediği (`f012: 03:36:54Z` → `f024: 03:38:51Z` → `f048: 03:49:15Z` → `f072: 03:52:39Z`) ampirik olarak doğrulanmış; her vade/değişken/üye için bağımsız erişilebilirlik kaydı zorunlu kılınmıştır.
- Yağış birikimi (`compute_interval_precip_from_cumulative`) farklı model koşuları arasında fark almayı ve kova sıfırlama sınırlarını (`reset boundary`) reddeder.
