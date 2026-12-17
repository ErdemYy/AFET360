# AFET360 — MET-9 İstasyon–Tahmin Eşleştirme (Collocation) Raporu

**Gözlem Kaynağı:** Yerel NOAA ISD Global Hourly arşivi (7 Türkiye istasyonu, 14 istasyon-yıl, 2023–2024, `55.166` geçerli zaman damgalı kayıt).  
**Eşleştirme Yöntemi:** En yakın grid hücresi (`NEAREST_GRID_CELL`), kesin geçerlilik zamanı öncelikli (`±30 dakika` tolerans), `VALID` QC (`{0,1,4,5,9}`), GDAL `GRIB_UNIT` doğrulaması (`[C]` otomatik kontrol).

## 1. Eşleştirme Muhasebesi

| Kapsam | Planlanan Fırsat (İstasyon × Gün × Vade) | Edilen / Çözümlenen Mesaj | Kesin Karşılaştırılabilir Eşleşme | Reddedilen | Benzersiz İstasyon | Benzersiz Başlatma Günü |
|--------|------------------------------------------|---------------------------|-----------------------------------|------------|--------------------|-------------------------|
| **GFS `0.25°` T2m (`f012/24/48/72`)** | 448 | 64 / 64 | **227** | 0 | 7 | 16 |
| **GFS `0.25°` 10m Rüzgâr Hızı (`f012/24/48/72`)** | 448 | 128 / 128 (U+V) | **228** | 0 | 7 | 16 |
| **GEFS `0.50°` 31/31 Üye `f024` T2m** | 56 | 248 / 248 | **20** | 0 | 7 | 8 |

## 2. Gözlem Eksikliği ve Temsiliyet Notları

- `f012` (12Z gündüz) vadesinde 7 istasyonun neredeyse tamamında (`111/112` T2m, `112/112` rüzgâr) gözlem bulunurken, `f024/f048/f072` (00Z gece) vadelerinde bazı istasyonların gece SYNOP/METAR raporlaması seyrek olduğundan `36–41/112` eşleşme elde edilmiştir. Eksik gözlemler kesinlikle doldurulmamıştır.
- İstasyon rakımları (`33 m` Bartın – `1.829 m` Ardahan) korunmuş, doğrulanmamış model orografi düzeltmesi sessizce uygulanmamıştır.
- İstasyon × gün × vade eşleşmeleri bağımsız fiziksel afet olayı sayısı değildir.
