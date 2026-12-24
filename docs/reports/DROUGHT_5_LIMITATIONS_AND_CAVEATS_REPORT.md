# AFET360 — DROUGHT-5 Bilimsel Sınırlılıklar ve Uyarılar Raporu

1. **NASA Earthdata `AUTH_REQUIRED`:** Yerel Earthdata kimlik bilgisi olmadığından `MOD13C2`/`MOD11C3` 0.05° ulusal aylık CMG ve `NASA/USDA ALEXI ESI` edinilmemiştir.
2. **Pilot Kapsam Sınırı:** Gerçek MODIS C6.1 ve ESA WorldCover 2021 verileri 5 Türkiye agro-iklim pilot bölgesi içindir; 81 il wall-to-wall uydu kapsamı değildir.
3. **COG Overview Yasağı:** Planetary Computer MODIS overview piramitleri kategorik QA bitmask'larını bozduğu için yasaklanmış ve yalnızca native çözünürlük kullanılmıştır.
4. **Farklı Referans Dönemleri:** Uydu klimatolojisi `2001–2020` (`N <= 20`), ERA5-Land iklim referansları `1991–2020` (`N = 30`) olarak kesin ayrılmıştır.
5. **VHI Enerji-Kısıtlı Uyarı:** `alpha=0.5` keşifseldir; kış/kar/bulutlu ve nemli bölgelerde su kuraklığı kanıtı değildir.
6. **LST != `t2m`:** MODIS LST radyometrik yüzey sıcaklığıdır; 2m hava sıcaklığı yerine kullanılamaz.
7. **Sulama Ayrımı Yok:** ESA WorldCover 2021 (`CC-BY-4.0`) sulanan ve kuru tarımı ayırmaz (`NOT_AVAILABLE_IN_ESA_WORLDCOVER`).
8. **Standart ESI Yok:** `ERA5_LAND_EVAPORATIVE_FRACTION_EXPLORATORY` (`E/ET0`) standart uydu ALEXI ESI değildir.
9. **Değişmez Sınırlar:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `crop_yield_prediction_active=false`, `crop_loss_estimation_active=false`, `official_drought_declaration=false`, `operational_drought_declaration=false`.
