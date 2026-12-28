# AFET360 — TSUNAMI-0R Tarihsel Tsunami Olay Sözleşmesi QA Raporu (`TSUNAMI_0R_HISTORICAL_EVENT_CONTRACT_REPORT.md`)

**Sözleşme Sürümü:** `ts0r.contracts.v2` (`CanonicalHistoricalTsunamiEvent`)  
**Gerçek Kanonik Model Alan Sayısı:** **`34`** (dinamik olarak `CANONICAL_HISTORICAL_EVENT_FIELD_COUNT` ile `/api/v1/tsunami/events/readiness` çıktısında ve API belgelerinde uzlaştırılmıştır; geriye dönük `canonical_minimum_fields` 20 çekirdek alan korunmuştur).

## 1. Uygulanan Bütünlük Kuralları

1. **Benzersiz `source_record_ids`:** Boş, yalnızca boşluk içeren veya tekrarlı kaynak kimlikleri reddedilir.
2. **Kesin vs Kaba Zaman Semantiği:**
   - `EXACT_SECOND`, `EXACT_MINUTE`, `EXACT_HOUR`, `EXACT_DAY`: `event_time_utc` zorunludur; `event_year`, `event_month` veya `event_day` ile `event_time_utc` uyuşmazsa kayıt reddedilir.
   - `YEAR_ONLY`: `event_year` zorunludur; `event_time_utc`, `event_month` ve `event_day` zorunlu `NULL` kalır.
   - `MONTH_ONLY`: `event_year` ve `event_month` birlikte zorunludur; `event_time_utc` ve `event_day` zorunlu `NULL` kalır (gerçek ay/yıl kaybedilmez, sahte gün/saat üretilmez).
3. **Antik Kayıtlar:** `event_year < 1582` kayıtlarında `calendar_system` (`GREGORIAN`, `PROLEPTIC_GREGORIAN`, `JULIAN`, `HISTORICAL_UNCERTAIN`) açıkça belirtilmek zorundadır. `HISTORICAL_BCE_CE_NO_ZERO` sisteminde yıl `0` reddedilir.
4. **Deprem Büyüklüğü ve Tür Bütünlüğü:** `earthquake_magnitude` varsa `magnitude_type` (`ALLOWED_MAGNITUDE_TYPES`) zorunludur; büyüklük yoksa `magnitude_type` `NULL` olmalıdır.
5. **Doğrulama Kanıtı Sertleştirmesi:**
   - Bilinmeyen dalga ölçümü `NULL` kalır (`0.0` ile doldurulmaz).
   - `observation_station_id` varlığı veya `has_non_earthquake_wave_evidence=True` tek başına `VERIFIED_*` statüsünü doğrulayamaz.
   - Tüm `VERIFIED_*` olayları için en az bir yapısal `TsunamiVerificationEvidence` (`source_record_id`, `evidence_type`, `observation_or_document_reference`, `verification_provenance`) zorunludur ve `source_record_id` olayın `source_record_ids` listesinde bulunmalıdır.
6. **Ayrı Kaynak ve Kıyı Gözlem Konumları:** `location` (geriye dönük uyumlu) yanında `source_location` ve `coastal_observation_location` desteklenir.
7. **Gözlem Bağlamı ve Negatif Çekilme Koruması:** `validate_wave_metric_physical_consistency()` çapraz metrik ilişkilerini (`wave_height_m >= wave_amplitude_m`) yalnızca `same_observation_context=True` olduğunda denetler; negatif `sea_level_anomaly_m` ve `drawdown_m` değerleri otomatik olarak silinmez veya reddedilmez.
