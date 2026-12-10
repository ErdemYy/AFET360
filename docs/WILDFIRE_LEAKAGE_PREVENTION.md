# AFET360 — Phase 4B Veri Sızıntısı Önleme ve Bölme Protokol Taslağı

- **Durum:** Taslak (Phase 4A çıktısı; kesin eğitim/kalibrasyon/test bölmeleri henüz kilitlenmemiştir ve Phase 4B'de veri yeterliliği doğrulamasıyla kilitlenecektir)
- **Referanslar:** [WILDFIRE_RESEARCH_PROTOCOL.md](research/WILDFIRE_RESEARCH_PROTOCOL.md) · [FORECAST_TIME_INTEGRITY.md](research/FORECAST_TIME_INTEGRITY.md) · [SPATIOTEMPORAL_VALIDATION.md](research/SPATIOTEMPORAL_VALIDATION.md)

## 1. Değerlendirilen 9 Veri Sızıntısı Riski

| # | Sızıntı Riski | Mekanizma | Zorunlu Önlem |
| --- | --- | --- | --- |
| 1 | **Aynı fiziksel olayın farklı bölmelere düşmesi** | Çok günlük büyük bir yangının (ör. Temmuz–Ağustos 2021 Muğla yangınları) farklı gün veya uydulardaki tespitlerinin hem eğitim hem test kümesine düşmesi | Mekân-zaman bağlantılı bileşenlerle olay gruplaması (`event_group_id`) + grup bazlı bölme |
| 2 | **Gelecek zaman bilgisinin geçmiş feature'a girmesi** | `valid_time > forecast_issue_time` olan gözlem veya geç revizyonun özelliğe eklenmesi | Katı `availability_time <= forecast_issue_time` kontrolü ve `join_audit` |
| 3 | **Reanalysis leakage** | ERA5 geçmiş yeniden analizinin operasyonel tahmin gibi kullanılarak gerçek zamanlı tahmin performansının abartılması | `DataOrigin=REANALYSIS` ve `as_of_eligible=false` zorunlu ayrımı; reanalysis yalnızca retrospektif fiziksel taban/FWI duyarlılığı için ayrı deneyde kullanılır |
| 4 | **Temporal composite leakage** | 8/16 günlük NDVI/EVI (ör. `VNP13A1`, `MOD13Q1`) bileşik ürünlerinin pencere bitişinden önce `forecast_issue_time` için kullanılması | Yalnızca `composite_end_time + publication_latency <= forecast_issue_time` koşulunu sağlayan bileşik ürünler |
| 5 | **Raster publication leakage** | ESA WorldCover 2021 (Ekim 2022 yayını) haritasının 2018–2021 dönemine geçmişte biliniyormuş gibi uygulanması | Statik haritalar için referans yıl ve yayın tarihi kapısı; retrospektif deneylerde açık etiketleme |
| 6 | **Spatial adjacency leakage** | 5 km/10 km komşu hücrelerin aynı 0,25° ERA5 pikselini ve yangın dumanı/kıvılcım korelasyonunu paylaşması | Mekânsal blok duyarlılık analizi (`spatial_block_cv`) ve paylaşılan ERA5 native piksel kimliğinin korunması |
| 7 | **Random train/test split** | Rastgele satır veya k-fold bölmenin zamansal otokorelasyonu ve olay sürekliliğini sızdırması | Rastgele bölme kesinlikle **YASAK**; yalnızca kronolojik sezon blokları |
| 8 | **Tüm veri üzerinde normalizasyon** | Ortalama/standart sapma/ölçekleyicinin tüm 2018–2025 verisi üzerinde fit edilmesi | Tüm scaler, imputer ve encoder yalnızca eğitim bölmesinde fit edilir |
| 9 | **Test dönemine göre eşik seçimi** | Karar eşiği veya kalibrasyon eğrisinin holdout test sonuçlarına bakılarak ayarlanması | Ayrı kalibrasyon bölmesi; dokunulmamış holdout test yalnızca tek seferlik nihai değerlendirmede açılır |

## 2. Aday Bölme ve Doğrulama Mimarisi (Phase 4B İçin)

- **Kronolojik sezon blokları:** Yangın sezonu bütünlüğünü bozmayan tam takvim yılı / sezon blokları (aday: eğitim 2018–2022, kalibrasyon 2023, dokunulmamış holdout test 2024–2025 — kesin karar Phase 4B'de olay sayısı ve coverage kanıtı doğrulandıktan sonra alınacaktır).
- **Olay gruplaması (`event_group_id`):** Tüm split sınırlarında aynı fiziksel olay grubu tek bir bölmede kalır.
- **Temporal purge (zaman tamponu):** Eğitim → kalibrasyon ve kalibrasyon → test sınırlarında en az `max(horizon) + max_event_duration_buffer` (minimum 7–14 gün) temizlik penceresi uygulanır.
- **Mekânsal blok duyarlılığı:** Ana kronolojik değerlendirmeye ek olarak Muğla alt bölgeleri (kıyı / iç kesim) arasında mekânsal genelleme duyarlılık testi yapılır.
- **Ayrı kalibrasyon ve dokunulmamış holdout test:** Olasılık kalibrasyonu (Platt / isotonic) ve eşik seçimi yalnızca kalibrasyon setinde yapılır; holdout test seti geliştirme sırasında kilitli kalır.
