# AFET360 DROUGHT-0 — Meteoroloji Veri Varlıkları Yeniden Kullanım Raporu

**Kaynak Belge:** `docs/meteorology/METEOROLOGY_DROUGHT_DATA_HANDOFF.md`  
**Değiştirilen Meteoroloji Arşivi:** **`0`** (tüm meteoroloji arşivleri salt okunur korunmuştur; yeniden indirme = `0 B`).

| Meteoroloji Varlığı | Kuraklık Modülünde Yeniden Kullanım | Korunan Bilimsel Sınırlar |
|---|---|---|
| **59 GHCN-Daily Türkiye İstasyonu (1991–2025)** | İstasyon bazlı CDD, günlük yağış/sıcaklık kalite araştırması | **`0/59` strict WMO PRCP baseline yeterliliği** korunur; homojenizasyon `NOT_APPLIED`; ulusal SPI için yetersizdir. |
| **7 ISD İstasyonu (14 istasyon-yılı, 2023–2024)** | VPD ve nem/rüzgâr hesaplama yöntemi pilotu | 2 yıllık pilot klimatolojik baseline olamaz; MET-9R `12Z (%99,1)` vs `00Z (%34,5; Siirt %0)` seçilim etkisi korunur. |
| **MET-4 Sıcaklık Aşırılıkları (`temperature_extremes.py`)** | Bileşik sıcaklık–kuraklık (`CompoundHeatDroughtContract`) sıcak hava dalgası epizot girdisi | `baseline_frozen = false` korunur. |
| **MET-5 Yağış & CDD Motoru (`precipitation_wind.py`)** | Kurak gün dizisi (CDD) ve çok günlük yağış eksikliği | `0/295` strict tam istasyon-yılı sınırı korunur. |
| **MET-7 Kar Derinliği (`winter_hazards.py`)** | Kış kar örtüsü derinliği (SNWD, `43/59` istasyon) bağlamı | **SNWD ≠ SWE.** Kar derinliğinden doğrulanmamış kar su eşdeğeri üretilmez (`SNOW = 0/59`). |
| **MET-8/9 NWP & Doğrulama (`verification_engine.py`)** | Kısa/orta vade doğrulama mimarisi ve istatistik motoru | **MET-9 T2m/Wind doğrulaması yağış tahmini doğrulaması değildir**; mevsimsel kuraklık tahmini değildir. |
| **81 İl Geometrisi (`geoBoundaries ADM1`)** | İdari il katmanı salt okunur yeniden kullanım (`780.043,46 km²`) | Havza/tarım/arazi örtüsü analizi yerine tek başına geçmez. |
| **Native ERA5 `0,25°` & Provisional `10 km` Grid** | Referans grid metadata bağlantısı | ERA5 ulusal baseline **`0/105`** (smoke `2/3`) → **`baseline_frozen = false`**; provisional `10 km` kesin kuraklık çözünürlüğü değildir. |
