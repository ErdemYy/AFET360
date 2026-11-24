# Feature registry tasarımı

İlk aday set `features-v0-candidate`. Birim dönüşümleri, native/effective çözünürlük, source product, işlem zamanı ve hash tutulur. Aşağıdaki aralıklar kaba QA adaylarıdır. Girdi kırpma veya otomatik imputasyonla kalite hatası örtülmez. Her işlem issue ve valid aralığı ayrı taşır.

| Feature name ve açıklama | Kaynak, birim, native destek | Agregasyon ve dönüşüm | Availability, eksik/kalite ve leakage kontrolü |
| --- | --- | --- | --- |
| temperature_2m, hava sıcaklığı | IFS 9 km veya doğrulanmış NWP, °C | Ufuk başına mean/max, [-60,65] aday sınır | Run proof. Eksik kritik saat → kaçın. ERA5 yalnız retrospektif. |
| relative_humidity_2m | NWP, % | Min/mean, [0,100] | Issue ve aynı run, valid saate hizala. |
| wind_speed_10m / wind_direction_10m | NWP, m/s ve derece | Max/mean, yön sin/cos veya u/v, hız ≥0, yön [0,360) | Koşu/yer seviyesi sabit. Sakin rüzgârda yön eksik flag. |
| precipitation_history / precipitation_forecast | NWP/izinli istasyon, mm/saat | Ayrı lag ve ufuk toplamları, ≥0, reset işlemi | Deaccumulation sağlayıcı kuralı. Gelecek gözlem yok. Eksik saat sıfır kabul edilmez. |
| soil_moisture | NWP veya ERA5-Land, m³/m³, yaklaşık 9 km | Katman ayrı, median [0,1] | Derinlik ve yayın kanıtı, eksiklik flag. Reanaliz şeridi ayrı. |
| vapor_pressure_deficit | Aynı run temp/RH, kPa | Doygunluk farkı, ≥0 | Hesap girdileri aynı valid time. Fiziksel QA. |
| ndvi / ndmi | Sentinel-2 L2A 10–20 m, [-1,1] | Maske sonrası nominal grid median ve geçerli piksel oranı, SWIR uyumlu grid | Sadece kesimden önceki clear mosaic. Bulut NoData ve stale flag. |
| elevation / slope / aspect | Copernicus DEM yaklaşık 30 m, m/değ/derece | Median, quantile, slope [0,90], aspect sin/cos | Yayımlanan DEM sürümü, CRS ve NoData. İleri tarihli ürün geriye eklenmez. |
| land_cover | WorldCover 10 m, class code | Sınıf alan oranı [0,1], toplam ve geçerli maske | Tarihsel snapshot önceliği. 2020/2021 algoritma farkı. |
| fire_weather_index | Canadian FWI, birimsiz, NWP grid | Yerel öğle, FFMC/DMC/DC state, ≥0 | Warm-up ve önceki gün durumu as-of. Eksik state → gösterme. |
| drought_indicators | NWP geçmişi veya izinli bağımsız ürün, std/skor | 30/90 günlük istatistik ve eğitim climatology | Normalizasyon sadece train. İhraç sonrası pencere yok. |
| historical_detection_density | VIIRS geçmiş kümeleri / km² / gün | Önceden kilitli lag ve exposure, ≥0 | Yalnız olgun ve önceden erişilebilir kümeler. Test labels kullanılmaz. |
| seasonal_features | UTC takvim, day-of-year | sin/cos, [−1,1] | Deterministik. Leap day politikası sabit. |
| forecast_horizon | Tahmin planı, saat | 24/48/72 kategorik veya ayrı estimator | Işletim konfigürasyonu. Sonuç bağlantısı yok. |
| observation_coverage | VIIRS planlı geçiş veya geçmiş swath mask, [0,1] | Geçmiş kapsama feature, gelecek gerçekleşen maske sadece label | Edinim/valid flags. Gelecek gerçek gözlem bilgisi sızıntıdır. |
| data_freshness / missingness_flags | Lineage kayıtları, saat/boolean | Kaynak/özellik bazlı yaş ve eksiklik | İhraç zamanında bilinen durum. Etiketlerden türetilmez. |

Yüksek çözünürlüklü statik girdiler grid içi varyansı tanımlar. NWP alanı kaba ise 5 km tahmin ek fiziksel çözünürlük iddiası taşımaz. [Grid ve disk bütçesi](DATASET_STRATEGY.md) · [As-of](FORECAST_TIME_INTEGRITY.md)
