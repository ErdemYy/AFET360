# AFET360 — DROUGHT-8R Ekonomik Veri Bütünlüğü QA Raporu

- **Engellenen Hatalar:** `NaN/Inf`, negatif kayıp, geçersiz CPI (`<= 0`), farklı `price_year`, farklı `currency`, `nominal/real` karışımı, farklı `real_base_year`, farklı `economic_class`, mükerrer `record_id`, `NATIONAL+PROVINCE` çakışması, sigorta ödemesi veya `üretim × fiyat` ikamesi.
- **Tüm Tutarlar Eksikken Toplam:** `{'status': 'ALL_AMOUNTS_MISSING', 'total': None}` (`total = None / NULL`, asla `0` değil).
