# AFET360 — AVALANCHE-2R Tarihsel Olay Zaman Hassasiyeti QA Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · **Sözleşme:** `av2r.contracts.v3` / `av2r.historical_inventory.v2`

---

## 1. Denetim Özeti

AV-2 ilk teslimatında (`32f4adcaa32944d26ac084110c7a7391d8fa62b2`) tespit edilen iki bilimsel zaman hassasiyeti kusuru AV-2R ile giderilmiştir:

1. **Üzengili 1. ardışık çığ (`tr69_uzengili_1993_01_18_first_channel_fill`)**: Kaynak belge (Aydın vd. 2014, NHESS, Böl. 4.1 & 7.1) yalnızca ikinci yıkıcı çığdan (`07:30 LT`) "birkaç dakika önce" gerçekleştiğini belirtmesine rağmen `05:25 UTC` kesin dakikası atanmıştı. AV-2R'de uydurma `05:25 UTC` kaldırılmış, `event_time_utc = NULL`, `event_time_precision = EXACT_HOUR`, `time_interval_start = 1993-01-18T05:00:00Z`, `time_interval_end = 1993-01-18T05:30:00Z` ve `relative_event_order = 1` olarak kaydedilmiştir.
2. **Dört `EXACT_DAY` olayı (Zigana 2009-01-25, Demirkazık 2006-02-11, Kastamonu 1992-12-25 ve 1992-12-30)**: Yalnız tarih bilgisi bulunan bu olaylara `00:00:00Z` gece yarısı zaman damgası atanmıştı. AV-2R'de `event_time_utc = NULL` yapılmış ve her biri IANA `Europe/Istanbul` tarihsel zaman dilimi kurallarıyla (`resolve_turkiye_local_day_interval_utc`) doğrulanmış UTC gün aralığı (`time_interval_start` .. `time_interval_end`) olarak temsil edilmiştir.

## 2. Yeni Ayrıştırılmış Zaman Alanları (`contracts.py` & `av_0003`)

`CanonicalAvalancheEventContract` ve `avalanche.avalanche_historical_events` + `avalanche.avalanche_event_uncertainty` tablolarında şu 8 alan açıkça ayrılmıştır:

- `event_time_utc`: Yalnızca kaynakta belgelenen gerçek anlık zaman için (EXACT_MINUTE veya dakikası `00` olan EXACT_HOUR).
- `event_date_local`: Doğrulanmış yerel tarih (`YYYY-MM-DD`).
- `event_time_precision` (`time_precision`): `EXACT_MINUTE`, `EXACT_HOUR`, `EXACT_DAY`, `MONTH_ONLY`, `YEAR_ONLY`, `SEASON_ONLY`, `UNKNOWN`.
- `time_interval_start` / `time_interval_end`: UTC zaman aralığı alt ve üst sınırları (`start <= end`).
- `timezone_evidence`: IANA `Europe/Istanbul` tarihsel UTC ofset kanıtı (1992–2009 kış tarihleri için EET `UTC+02:00`; Eylül 2016 sonrası kalıcı TRT `UTC+03:00`).
- `relative_event_order`: Ardışık olaylarda göreli sıra (`1`, `2`).
- `source_reported_time_text`: Kaynak belgede geçen özgün zaman ifadesi.

## 3. Sözleşme ve Veritabanı Korumaları

- `EXACT_HOUR` kayıtlarında sıfır olmayan dakika/saniye içeren `event_time_utc` (örn. `05:25`) Pydantic doğrulayıcısı tarafından reddedilir (**saatlik zaman desteği kesin dakika desteği değildir**).
- `EXACT_DAY` gün aralığı kayıtlarında `event_time_utc != NULL` reddedilir (gece yarısı `00:00` uydurulmaz).
- İzole PostGIS doğrulamasında `exact_day_midnight_fake = 0` (`11/11` belirsizlik kaydı dolu) doğrulanmıştır.
