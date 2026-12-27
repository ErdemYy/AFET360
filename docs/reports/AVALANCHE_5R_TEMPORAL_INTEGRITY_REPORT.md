# AFET360 — AVALANCHE-5R Meteorolojik Zaman Bütünlüğü Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av5r.v2r` (`av5r.dynamic_triggers.v2`) · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. İki Ayrı Ürün Sözleşmesi

AV-5'te farklı zaman adımlarından alınan epizot maksimumları (`max_sf24`, `max_hourly_wind_speed_ms`, `circular_mean_wind_from_deg`, `swe_state_mean_mm`, `max_dt24`, `ft_cnt`, `ros_hours`, `max_sm24`) tek bir bileşik tetikleyici gibi birleştiriliyordu. AV-5R bu bilimsel hatayı iki kesin olarak ayrılmış ürünle giderir:

1. **`EPISODE_PERIOD_SUMMARY` (`is_co_temporal_compound=false`):** 10 günlük (240 saatlik) dönem boyunca her bileşenin kendi dönem özet istatistiklerini ayrı sunar; ekstrem değerlerin eş zamanlı gerçekleştiği iddiasını açıkça reddeder.
2. **`CO_TEMPORAL_TRIGGER_CONTEXT` (`never_combines_non_simultaneous_maxima=true`):** Her saatlik `valid_time_utc` adımında yalnızca o zaman desteğinde geçerli ve sonlu gözlemlerle (24s biten `SF_WE_24H`, aynı saat `wind[t] × dir[t] × swe[t] × sf_we_24h[t] × Sx`, 24s biten `ΔT_24H`, 24s ardışık donma–çözülme, 24s geçerli RoS ve 24s kar erimesi) bileşik araştırma göstergesini hesaplar.

## 2. Zaman Serisi ve Fiziksel Bütünlük Kapıları

- **Saatlik UTC sıralaması ve mükerrer kontrolü:** `validate_hourly_series_qa` tüm 18 pilot-epizot serisinde (`4.320` saatlik adım) `qa_status=PASS`, `duplicate_count=0`, `missing_hour_count=0`, `irregular_interval_count=0`, `is_monotonic_increasing=true` doğrulamıştır.
- **Kesintili seri ve boşluk koruması:** Eksik saat içeren serilerde sahte süreklilik üretilmez; `SF_WE_6..72H` (`MEASUREMENT_SUPPORT_INSUFFICIENT`), RoS (`t-1h` SWE eksikse `INSUFFICIENT_INPUTS`) ve ısınma dönemleri (`cur_warm_h` sıfırlama) fail-closed çalışır.
- **Non-finite ve fiziksel aralık reddi:** `validate_physical_series` tüm `NaN`/`±inf` ve fiziksel sınır dışı değerleri `None` olarak reddeder.
- **Strict As-Of:** Geriye dönük ERA5-Land yeniden analizi için `strict_as_of_eligible=false` korunur.

## 3. Gerçek 18 Pilot-Epizot Eş Zamanlı Destek Özeti

Tüm 18 pilot-epizotta saatlik co-temporal değerlendirme sonucunda:
- İlk 24 saat (24s kayan pencereler henüz dolmadığından) ve AV-4R 4-azimut `Sx` dışındaki rüzgâr yönlerine denk gelen saatler fail-closed `COMPOUND_UNASSESSED_MISSING_COMPONENTS` olarak ayrılmıştır.
- Eş zamanlı tüm 6 bileşenin geçerli olduğu saat sayısı epizot başına **64 ile 211 saat** arasında değişmiştir (toplam `4.320` saatlik seri üzerinde sıfır sessiz ağırlık dağıtımı).
