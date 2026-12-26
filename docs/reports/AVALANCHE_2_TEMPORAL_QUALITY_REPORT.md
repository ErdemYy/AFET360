# AFET360 — AVALANCHE-2 Zamansal Kalite ve Bütünlük Raporu (`AVALANCHE_2_TEMPORAL_QUALITY_REPORT`)

**Tarih:** 26 Aralık 2026 · **Faz:** `AVALANCHE-2`

---

## 1. Zamansal Hassasiyet Dağılımı (`11` Kanonik Olay)

| Zaman Hassasiyeti | Olay Sayısı | Açıklama ve Korunan Kurallar |
| --- | --- | --- |
| `EXACT_MINUTE` | `1` | Üzengili 1993 yıkıcı çığı (`1993-01-18 07:30 LT` = `05:30 UTC`, Ocak 1993 Türkiye EET UTC+2 doğrulandı) |
| `EXACT_HOUR` | `1` | Üzengili 1993 ilk kanal dolduran çığı (dakikalar önce) |
| `EXACT_DAY` | `4` | Zigana (`2009-01-25`), Demirkazık (`2006-02-11`), Kastamonu (`1992-12-25`, `1992-12-30`). `00:00 UTC` yalnızca tarih çıpasıdır, gerçek olay saati olarak sunulmaz. |
| `YEAR_ONLY` | `4` | Yaylaönü (`1981`, `1974`, `1993`), Üzengili (`~1890`). `event_time_utc = NULL`; uydurma gün/ay üretilmedi. |
| `UNKNOWN` | `1` | Yaylaönü `1850s` (yalnızca onyıl bilindiğinden `event_year = NULL`, `event_time_utc = NULL`). |

## 2. Zamansal Bütünlük Garantileri

- **Üç Ayrı Tarih:** Olay tarihi (`event_time_utc` / `event_year`), kaynak yayın tarihi (`2014-05-19`) ve edinim tarihi (`2026-12-26 UTC`) birbirinden kesin olarak ayrılmıştır.
- **Yıl Hassasiyetli Olaydan Saatlik Tetikleyici Yasağı:** `YEAR_ONLY` ve `UNKNOWN` olaylar `DYNAMIC_HAZARD_TIMING` hedefinden otomatik olarak dışlanmıştır.
- **Raporlama Yoğunluğu ≠ İklimsel Trend:** `reporting_density_change_is_climate_trend = false` değişmez olarak korunur.
