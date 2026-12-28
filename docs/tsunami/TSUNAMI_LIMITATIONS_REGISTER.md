# AFET360 — Tsunami Bilimsel Sınırlamalar Sicili (`TSUNAMI_LIMITATIONS_REGISTER.md`)

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS` · **Faz:** `TSUNAMI-0`

| ID | Önem | Kategori | Özet | Bilimsel Etki | Planlanan Giderim Fazı |
| --- | --- | --- | --- | --- | --- |
| `TS0-LIM-001` | CRITICAL | `BATHYMETRY_AND_DATUMS` | TSUNAMI-0'da batimetri edinilmedi; kaba global gridler kıyı su basmasını çözemez. | GEBCO (~450 m) ve EMODnet (~115 m) Boğazları, limanları ve kara akışını çözmez; MSL/LAT/EGM2008/TUDKA-99 datum karışımı sistematik hata üretir. | TSUNAMI-1 |
| `TS0-LIM-002` | CRITICAL | `SUBMARINE_LANDSLIDES` | Marmara ve Karadeniz denizaltı heyelanı kaynakları için açık jeoteknik veri yok. | Yalnız deprem Okada modelleri doğrultu atımlı fayların tetiklediği heyelan tsunamilerini ciddi biçimde düşük tahmin edebilir. | TSUNAMI-3 / Deniz jeolojisi iş birliği |
| `TS0-LIM-003` | CRITICAL | `OBSERVATIONAL_NETWORK` | Akdeniz/Marmara/Karadeniz'de 0 NOAA DART şamandırası; TUDES ham arşivi kurumsal kısıtlı. | Yakın alan tsunamileri 5–25 dk içinde kıyıya ulaşabilir; AFET360 gerçek zamanlı dalga doğrulama veya uyarı kurumu değildir. | TSUNAMI-2 (tarihsel IOC/PSMSL); resmî uyarı KOERI/AFAD |
| `TS0-LIM-004` | HIGH | `HISTORICAL_CATALOG_COMPLETENESS` | Tarihsel kataloglar seyrek, kaba tarihli ve raporlama yanlılığına açık. | Deprem kaydı olup tsunami kaydı olmaması asla negatif eğitim etiketi sayılamaz; çoklu kaynak otomatik birleştirilemez. | TSUNAMI-2 |
| `TS0-LIM-005` | HIGH | `COASTAL_DSM_BIAS` | Copernicus DEM GLO-30 bir 30 m DSM'dir (bina ve ağaç yüksekliği içerir), çıplak arazi LiDAR DTM değildir. | Kıyı yapıları ve bitki örtüsü modellenen su basma akışını yapay olarak engelleyebilir. | TSUNAMI-1 / TSUNAMI-5 |
| `TS0-LIM-006` | HIGH | `MODEL_AND_WARNING_BOUNDARY` | Sıfır hidrodinamik simülasyon çalıştırıldı; seyahat süresi yaklaşımı erken uyarı değildir. | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `NOT_CALIBRATED`; kesin deprem zamanı/konumu öngörüsü yasaktır. | TSUNAMI-4 / TSUNAMI-5 |
