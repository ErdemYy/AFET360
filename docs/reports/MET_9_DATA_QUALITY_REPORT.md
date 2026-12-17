# AFET360 — MET-9 Veri Kalitesi ve Bütünlük Raporu

**Tarih:** 16 Aralık 2026  
**Yöntem Sürümü:** `met9.verification_engine.v1`

## 1. Edinim ve Çözümleme Kalitesi

- **Aktarım Bütçesi:** `222.195.380 B` (`211,90 MiB`) / `2,00 GiB` üst sınırı (%10,3 kullanım).
- **Smoke Kapısı:** `28.838.932 B` (`27,50 MiB ≤ 50 MiB`) — GEÇTİ.
- **Mesaj Bütünlüğü:** `440/440` GRIB2 byte-range mesajı `HTTP 206`, `Content-Range`, kesin bayt uzunluğu, `b'GRIB'` başlık imzası ve `SHA-256` doğrulamasından geçti.
- **Birim Doğrulaması:** GDAL/rasterio `GRIB_UNIT` etiketi (`[C]` vs `[K]`) çalışma zamanında okunarak çift Kelvin-Celsius dönüşüm hatası engellendi.
- **Gözlem Kalitesi:** 7 yerel NOAA ISD istasyonundan `55.166` geçerli zaman damgalı kayıt okundu; `VALID_ISD_QC = {0,1,4,5,9}` dışındaki kayıtlar ve fiziksel aralık dışı değerler dışlandı.

## 2. Tespit Edilen Veri Sınırlamaları

1. 00Z gece saatlerinde ISD gözlem yoğunluğu 12Z gündüz saatlerinden düşüktür (`f012` n=111 vs `f024..f072` n=36–41). Eksik gözlemler asla doldurulmamıştır.
2. GEFS `f024` (00Z) tam 31/31 üye pilotunda 8 gün × 7 istasyon = 56 nominal fırsattan `20` kesin eşleşme oluşmuştur; 20 örnekli Brier/Reliability çıktıları küçük örneklem uyarısıyla sunulmuştur.
3. `strict_as_of_eligible = 0/440`, `baseline_frozen = false`, `negative_label_count = 0`.
