# AFET360 — AVALANCHE-3R Tarihsel Kar Gözlemi Eşleştirme QA Raporu

**Tarih:** 27 Aralık 2026 · **Değerlendirilen AV-2R Kanonik Olay:** `11`

## 1. Görev Fırlatma vs Arşiv Kapsamı ve Aynı Gün Koruması

- Uydu fırlatma tarihi (MODIS Terra `1999-12-18`) ile ürün arşiv başlangıç tarihi (MOD10A1.061 `2000-02-24`) ayrı tutulmuştur.
- Yalnız yıl veya onyıl hassasiyetindeki olaylarda sahte kesin tarih üretilmez; `2000` öncesi olaylar `PRE_SATELLITE_ERA_CONFIRMED`, belirsiz zamanlı olaylar `UNKNOWN_EVENT_TIME`, uydu çağında olup arşivi edinilmemiş olaylar `ARCHIVE_NOT_ACQUIRED` olarak ayrılır.
- Aynı gün uydu gözlemi, `satellite_observation_time_utc < event_interval_start_utc` kanıtı olmadıkça `PRE_EVENT_OBSERVATION_AVAILABLE` olarak sınıflandırılamaz (`SAME_DAY_ORDERING_UNPROVEN_NOT_PRE_EVENT`).

| Olay ID | Yerel Tarih | Yıl | Zaman Hassasiyeti | Terra Launch Era | MOD10A1 Arşiv Era | AV-3R Durum |
| --- | --- | --- | --- | --- | --- | --- |
| `av2ev_0c36a966ac5fbaa1` | `1993-01-18` | `1993` | `EXACT_MINUTE` | `False` | `False` | `PRE_SATELLITE_ERA_CONFIRMED` |
| `av2ev_7ee88e3af125b31c` | `1993-01-18` | `1993` | `EXACT_HOUR` | `False` | `False` | `PRE_SATELLITE_ERA_CONFIRMED` |
| `av2ev_3a103c28cbead4b0` | `None` | `1890` | `YEAR_ONLY` | `False` | `False` | `PRE_SATELLITE_ERA_CONFIRMED` |
| `av2ev_97a1ca4f616c319c` | `None` | `1981` | `YEAR_ONLY` | `False` | `False` | `PRE_SATELLITE_ERA_CONFIRMED` |
| `av2ev_4e0747409f5cfc67` | `None` | `None` | `UNKNOWN` | `False` | `False` | `UNKNOWN_EVENT_TIME` |
| `av2ev_5d9b5ac179c5da83` | `None` | `1974` | `YEAR_ONLY` | `False` | `False` | `PRE_SATELLITE_ERA_CONFIRMED` |
| `av2ev_f0a93c3d2e13ac17` | `None` | `1993` | `YEAR_ONLY` | `False` | `False` | `PRE_SATELLITE_ERA_CONFIRMED` |
| `av2ev_b4b04c5fc1ddbe81` | `2009-01-25` | `2009` | `EXACT_DAY` | `True` | `True` | `ARCHIVE_NOT_ACQUIRED` |
| `av2ev_0bb188cf919545c4` | `2006-02-11` | `2006` | `EXACT_DAY` | `True` | `True` | `ARCHIVE_NOT_ACQUIRED` |
| `av2ev_9c9c29bd4a05c270` | `1992-12-25` | `1992` | `EXACT_DAY` | `False` | `False` | `PRE_SATELLITE_ERA_CONFIRMED` |
| `av2ev_75fd8ad63bbe27a3` | `1992-12-30` | `1992` | `EXACT_DAY` | `False` | `False` | `PRE_SATELLITE_ERA_CONFIRMED` |
