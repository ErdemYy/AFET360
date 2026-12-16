# AFET360 — MET-7 Present-Weather (ISD Global Hourly) Edinim ve Ayrıştırma Raporu

**Tarih:** 2026-12-16 | **Kaynak:** Mevcut MET-1 7 ISD istasyonu / 14 istasyon-yılı (`2023–2024`, `55.167` satır) | **Ek Dış Transfer:** `0 B`

## 1. Kod Sistemi Ayrımı (WMO 4677 vs WMO 4680 vs NOAA AU)
`parse_isd_present_weather_field()` farklı WMO/NOAA kod sözlüklerini kesin olarak ayırır:
- **`WMO_4677_MANUAL_MW` (`MW1`: 8.097, `MW2`: 63):** Manuel istasyon mevcut hava kodları (`66/67` = donan yağmur, `68/69` = karla karışık yağmur, `40–47` = sis, `48–49` = donan sis, `36–39` = tipi/kar savrulması, `06/07/30–35` = toz/kum).
- **`WMO_4680_AUTOMATED_AW` (`AW1`: 1.748):** Otomatik istasyon kodları (`64–66` = donan yağmur, **`67` = karla karışık yağmur**, `30–34` = sis, `35` = donan sis). **`MW 67` ile `AW 67` asla tek sözlükte karıştırılmaz!**
- **`NOAA_ISD_AU`:** Mevcut 14 dosyada `0` satır. Bilinmeyen kodlar `UNKNOWN_OR_UNMAPPED_WEATHER_CODE` olarak korunur; "hava olayı yok" sayılmaz.

## 2. Gerçek Gözlem Özeti (2023–2024)
- **Sis / Donan Sis / Pus:** `684` sis, `104` donan sis (`70` MW + `34` AW), `941` pus (`MW 10`).
- **Donan Yağmur (Gerçek WMO 4677 `MW 66`):** `3` rapor (`17155099999` Kütahya, `2023-03-13 02–04Z`) + `2` son 1 saat donan yağış (`MW 24`); `72` karla karışık yağmurdan (`60` MW 68–69 + `12` AW 67) ayrılmıştır.
- **Kar Yağışı / Sağanak / Graupel:** `293` MW + `39` AW kar, `1` MW + `5` AW kar sağanağı, `10` kar greni, `1` kar paleti.
- **Toz / Kum (`MW 06/07`):** `14` rapor (`17098199999` Kars: `8` savrulan toz `MW 07`, `6` asılı mineral toz `MW 06`).
- **Kar Savrulması / Tipi (`MW 36–39`):** `0` rapor.
