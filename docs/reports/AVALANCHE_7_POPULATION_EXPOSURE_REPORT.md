# AFET360 — AVALANCHE-7 Nüfus Maruziyeti Araştırma Raporu

**Tarih:** 27 Aralık 2026 · **Ürün:** `worldpop_tur_ppp_2020_UNadj_constrained_100m` (`CC-BY-4.0`, `19,56 MiB`)  
**Statü:** `ESTIMATED_RESIDENT_POPULATION_WITHIN_RESEARCH_ENVELOPE` (`casualty_prediction_active=false`, `is_real_time_occupancy_or_casualty_estimate=false`)

## 1. Yöntem ve Kütle Korunumu

- **Native Çözünürlük Korundu:** `3 arc-second` (~100 m) WorldPop 2020 yerleşim-kısıtlı UN-düzeltilmiş nüfus sayısı (`PERSONS_PER_CELL_COUNT_NOT_DENSITY`, referans yılı `2020`).
- **Mekânsal Yöntem:** Her kesişen 100 m hücrede kesin WGS84 geodezik alan oranı (`geodesic_area(cell ∩ scenario) / geodesic_area(cell)`) ile hücre nüfusu çarpılmıştır (hücre içi homojen dağılım varsayımı açıkça beyan edilir; kütle korunumu birim testi `PASS`).
- Raster bulunmadığında motor fail-closed biçimde `POPULATION_EXPOSURE_NOT_AVAILABLE` döndürür (`test_av7_spatial_overlay_road_length_dedup_population_mass_conservation_and_retro` PASS).

## 2. Dört Senaryo Boyunca Tahmini Yerleşik Nüfus (6 Pilot Toplamı)

| Senaryo | Tam İç PRA (`ESTIMATED_RESIDENT_POPULATION`) | Tüm 643 PRA (`ESTIMATED_RESIDENT_POPULATION`) |
| --- | ---: | ---: |
| `ANGLE_28_RESEARCH` | **`9,35`** | **`18,52`** |
| `ANGLE_24_RESEARCH` | **`1.408,63`** | **`1.417,80`** |
| `ANGLE_20_RESEARCH` | **`1.472,94`** | **`1.482,10`** |
| `ANGLE_18_RESEARCH` | **`1.489,56`** | **`1.509,04`** |

- `erzurum_palandoken` (`1.354,95` @ `24°`, `1.409,42` @ `18°`) toplam tahminin büyük kısmını oluşturmaktadır; bu değer gerçek olay anındaki insan sayısı, kayak merkezi anlık ziyaretçi sayısı veya can kaybı tahmini **değildir**.
