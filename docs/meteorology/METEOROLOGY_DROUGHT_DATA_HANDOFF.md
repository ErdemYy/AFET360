# AFET360 Meteoroloji → Kuraklık (Drought) Modülü Veri ve Özellik Devir Belgesi

**Hedef Modül:** AFET360 Kuraklık (Meteorological / Agricultural / Hydrological Drought)  
**Kaynak Fazlar:** MET-1R..MET-9  
**Bilimsel Hazırlık Durumu:** `PARTIAL_RESEARCH_READY` (`baseline_frozen = false`, `MODEL_NOT_TRAINED`)

## 1. Yeniden Kullanılabilir Doğrulanmış Veri Varlıkları

| Varlık | Kaynak & Kapsam | Kuraklık Modülünde Kullanım | Mevcut Sınırlama |
|--------|-----------------|-----------------------------|------------------|
| **GHCN-Daily 59 Türkiye İstasyonu** | 1991–2025 günlük `PRCP`, `TMAX`, `TMIN`, `SNWD` | İstasyon bazlı kurak gün (CDD), yağış eksikliği, SPI aday serisi, sıcaklık/PET proxy girdileri | Homojenizasyon `NOT_APPLIED`; istasyon kapsamı tüm illerde eşit değil |
| **ISD Global Hourly 7 İstasyon (14 istasyon-yıl)** | 2023–2024 saatlik `T2m`, `Td`, `WND`, `VIS` | Buhar basıncı açığı (VPD) ve saatlik nem/rüzgâr kalibrasyon pilotu | Yalnız 7 istasyon ve 2 yıl; klimatolojik kuraklık referansı için yetersiz |
| **MET-4 Sıcaklık Aşırılıkları Motoru** | `temperature_extremes.py` | Sıcak hava dalgası, Tmax/Tmin anomalisi, kuraklık-sıcaklık bileşik (compound) analizi | `baseline_frozen = false` |
| **MET-5 Yağış Motoru** | `precipitation_wind.py` | CDD, Rx1day/Rx5day, mevsimsel yağış eksikliği | 1991–2020 ulusal grid baseline henüz donmadı |
| **MET-7 Kar Örtüsü (SNWD) & Çığ Devir Sözleşmesi** | `winter_hazards.py`, `atmospheric_dust.py` | Hidrolojik kuraklık için kış kar depolama bağlamı | SWE (kar su eşdeğeri) yok; `SNOW` 0/59 istasyon |
| **MET-8/9 NWP & Doğrulama Motoru** | `nwp_ensemble.py`, `verification_engine.py` | Kısa/orta vadeli yağış/sıcaklık tahmini doğrulaması (0–16 gün) | Mevsimsel (S2S / SEAS5) kuraklık tahmini henüz eklenmedi |

## 2. Kuraklık Modülü İçin Zorunlu Eksikler ve Bilimsel Kısıtlar

1. **ERA5 Ulusal Klimatoloji (`0/105`):** SPI-3/6/12 ve SPEI-3/6/12 gibi standart kuraklık indeksleri için 30 yıllık kesintisiz 1991–2020 ulusal grid referansı (`baseline_frozen = true`) zorunludur. Mevcut durumda `baseline_frozen = false` korunur.
2. **Toprak Nemi ve Evapotranspirasyon:** ERA5-Land `volumetric_soil_water_layer_1..4`, güneş radyasyonu ve FAO-56 Penman–Monteith PET bileşenleri henüz edinilmemiştir.
3. **Resmî Kuraklık İlanı Sınırı:** AFET360 kuraklık çıktıları araştırma göstergesidir; MGM/Tarım ve Orman Bakanlığı resmî kuraklık beyanı veya tarımsal destek kararı yerine geçmez.
