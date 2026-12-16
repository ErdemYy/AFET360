# AFET360 — MET-1 İstasyon–ERA5 Grid Eşleştirme ve Karşılaştırma Raporu (2024 Pilotu)

**Tarih:** 2026-12-16 · **Kaynak:** Open-Meteo Historical Weather (`models=era5`, `0,25°`, `CC BY 4.0` akademik pilot; transfer **`1.838.919 B` / `1,75 MiB` <= `20 MiB`**).  
**Kritik Bilimsel Uyarı:** Bu pilot **bağımsız tahmin doğrulaması DEĞİLDİR** (`is_independent_forecast_validation=false`). ERA5 küresel veri asimilasyonunda WMO SYNOP istasyon gözlemlerini kullanabilir; ayrıca noktasal istasyon ölçümü ile `0,25°` (`~27,8 × 21,3 km`) grid hücresi ortalaması aynı mekânsal destek değildir. CDS ERA5 ve Open-Meteo ERA5 aynı model ailesidir.

## 1. 7 Pilot İstasyon × Native ERA5 `0,25°` (2024 Saatlik Karşılaştırma, `ERA5 − ISD`)

| İstasyon | İl (Bölge) | İstasyon Yük. (m) | ERA5 Model Yük. (m) | ΔYük. (m) | Hücre Mesafesi (km) | `T2m` `n` | `T2m` Bias (°C) | `T2m` MAE (°C) | `T2m` RMSE (°C) | `W10m` Bias (m/s) | `W10m` RMSE (m/s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `17155099999` KUTAHYA | Kütahya (Ege) | 969,0 | 1.022,0 | `-53,0` | `9,65` | `5.754` | `+0,379` | `1,133` | `1,477` | `+1,428` | `1,770` |
| `17020099999` BARTIN | Bartın (Karadeniz) | 33,0 | 20,0 | `+13,0` | `16,32` | `2.588` | `+1,615` | `1,896` | `2,414` | `+1,191` | `1,536` |
| `17080099999` CANKIRI | Çankırı (İç Anadolu) | 751,0 | 738,0 | `+13,0` | `14,88` | `2.639` | `+1,207` | `1,569` | `2,084` | `-0,128` | `1,359` |
| `17046099999` ARDAHAN | Ardahan (Doğu Anadolu) | 1.829,0 | 1.823,0 | `+6,0` | `13,30` | `3.787` | `+1,704` | `2,392` | `3,367` | `+1,005` | `1,385` |
| `17050099999` EDIRNE | Edirne (Marmara) | 51,0 | 41,0 | `+10,0` | `10,78` | `4.035` | `+0,038` | `0,977` | `1,297` | `+1,974` | `2,333` |
| `17238099999` BURDUR | Burdur (Akdeniz) | 967,0 | 1.261,0 | **`-294,0`** | `11,77` | `5.954` | **`-2,115`** | `2,273` | `2,645` | `+0,637` | `1,182` |
| `17098199999` SIIRT | Siirt (Güneydoğu) | 609,9 | 601,0 | `+8,9` | `8,23` | `3.517` | `+0,363` | `1,351` | `1,865` | `-0,444` | `1,624` |

## 2. Ampirik Bilimsel Bulgular
- **Orografik Yükseklik Sapması (Burdur):** İstasyon `967 m`, ERA5 model orografisi `1.261 m` (`-294 m` fark) olduğunda ERA5 `T2m` sistematik olarak **`-2,115 °C`** daha soğuk kalmaktadır (~`6,5–7 °C/km` lapse-rate etkisi).
- **Yüksek Plato Gece Soğuması (Ardahan `1.829 m`):** Yükseklik farkı küçük (`+6 m`) olmasına rağmen Doğu Anadolu vadi/plato radyatif soğuma rejiminde `RMSE = 3,367 °C` ölçülmüştür.
- **Düz Ova Uyumu (Edirne `51 m`):** En düşük sıcaklık sapması (`Bias = +0,038 °C`, `MAE = 0,977 °C`) düz ovada gözlenirken 10 m rüzgâr hızında model pürüzlülük farkı (`+1,974 m/s`) belirgindir.
- **En Yakın Komşu vs Bilinear:** Bu pilotta `NEAREST_NATIVE_CELL` kullanılmıştır; bilinear interpolasyon kıyı/dağ sınırlarında kara-deniz ve yükseklik karışımı ürettiğinden lapse-rate varsayımı kayıt altına alınmadan uygulanmamıştır.
