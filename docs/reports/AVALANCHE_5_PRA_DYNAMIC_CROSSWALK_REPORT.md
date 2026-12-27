# AFET360 — AVALANCHE-5 PRA – Dinamik Meteoroloji Mekânsal Crosswalk Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. AV-4R Kesin PRA Poligonları ↔ Doğal `0,1°` ERA5-Land Izgarası

- AV-4R (`av4r.v2r`) kesin raster-poligonize `643` PRA aday poligonu, her pilotun doğal `0,1°` (~9 km) ERA5-Land hücresiyle WGS84 geodezik kesişim üzerinden eşleştirilmiştir.
- Toplam üretilen PRA–hava crosswalk bağlantısı: **`528`** (`176` benzersiz pilot PRA kesişimi × `3` kış epizodu).
- Pilot başına epizot bazlı kesişen PRA poligonu: `van_bahcesaray = 119`, `hakkari_cilo = 21`, `erzurum_palandoken = 18`, `rize_kackar = 14`, `toroslar_aladaglar = 4`, `bayburt_uzengili = 0` (merkez ERA5 hücresi pilot PRA kümesinin kenarında kaldığından).

## 2. Çözünürlük Dürüstlüğü

- **`is_downscaling_model = false`**
- **`native_resolution_preserved = true`** (`native_meteo_resolution_deg = 0,1`)
- Aynı `0,1°` meteorolojik hücreden çok sayıda 30 m DEM pikseline/PRA poligonuna bağ kurmak bağımsız yüksek çözünürlüklü hava gözlemi değildir.
