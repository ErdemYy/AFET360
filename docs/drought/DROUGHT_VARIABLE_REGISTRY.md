# AFET360 Kuraklık Modülü — 37 Değişkenli Fiziksel ve Semantik Sicil

**Kod Referansı:** `apps/api/afet360_api/drought/variable_registry.py` (`DROUGHT_VARIABLE_REGISTRY`, 37 değişken)  
**Eksik Veri & Sonluluk Politikası:** `NaN` ve `Inf` kesinlikle reddedilir (`ValueError`); eksik değerler yalnız `None` / SQL `NULL` olarak taşınır.

## Zorunlu Fiziksel Eşdeğersizlik Korumaları

1. **`ET0 ≠ PET ≠ AET`:** `reference_evapotranspiration` (FAO-56 standart çim referansı), `potential_evapotranspiration` (yöntem etiketli üst sınır) ve `actual_evapotranspiration` (toprak nemiyle kısıtlı gerçek buharlaşma) birbirinin yerine kullanılamaz. Kuraklıkta `ET0/PET` artarken `AET` azalır.
2. **`GRACE TWSA ≠ Groundwater Level`:** `terrestrial_water_storage_anomaly` (`cm_equivalent_water_height`, ~300–400 km) toplam su sütununu (toprak + kar + yüzey + yeraltı suyu) ölçer; doğrudan yerel akifer seviyesi (`groundwater_level`, `m`) olarak yorumlanamaz.
3. **`Reservoir Surface Area ≠ Reservoir Storage`:** `reservoir_surface_area` (`km2`) ile `reservoir_storage` (`million_m3`) ayrıdır; batimetri olmadan alandan hacim üretilemez.
4. **`SNWD ≠ SWE`:** `snow_depth` (`cm`, MET-7 GHCN) ile `snow_water_equivalent` (`mm`) ayrıdır; doğrulanmış kar yoğunluğu olmadan SNWD'den SWE üretilmez.
5. **Toprak Nemi Katmanları ve Birimler:** `soil_moisture_l1` (`0–7 cm`), `soil_moisture_l2` (`7–28 cm`), `soil_moisture_l3` (`28–100 cm`), `soil_moisture_l4` (`100–289 cm`) ve `root_zone_soil_moisture` (`0–100 cm` kalınlık ağırlıklı) hacimsel `m3/m3` olarak tanımlanır; gravimetrik (`kg/kg`) veya uydu yüzey `0–5 cm` ürünleriyle karıştırılmaz.
6. **Rüzgâr & Sıcaklık:** `wind_speed_2m` ≠ `wind_speed_10m` (FAO-56 Eq. 47 dönüşümü etiketlenir); `land_surface_temperature` (uydu açık-gökyüzü yüzey radyatif sıcaklığı) ≠ `daily_tmax`/`mean_air_temperature` (`2m AGL`).

Tam 37 değişkenin birim, aralık, ölçüm temeli ve Türkiye erişilebilirlik bilgisi `GET /api/v1/drought/variables` endpoint'inde sunulmaktadır.
