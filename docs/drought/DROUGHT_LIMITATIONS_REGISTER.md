# AFET360 Kuraklık Modülü — Bilimsel ve Teknik Sınırlamalar Sicili

1. **Ulusal Klimatolojik Baseline Donmadı (`baseline_frozen = false`):** ERA5 1991–2020 ulusal üretimi `0/105` (smoke `2/3`). Bu nedenle ulusal SPI/SPEI hesaplamaları kapalıdır.
2. **GHCN-Daily İstasyon Yetersizliği (`0/59`):** Mevcut 59 Türkiye istasyonunun hiçbiri katı WMO-No. 1203 PRCP 1991–2020 şartını sağlamamaktadır; homojenizasyon `NOT_APPLIED`.
3. **Toprak Nemi, Radyasyon, ET ve SWE Eksikliği:** ERA5-Land `swvl1..4`, `ssrd`, `e`, `pev`, `ro`, `sd` (SWE) ve MODIS NDVI/LST verileri DROUGHT-0'da indirilmemiştir.
4. **Resmî Kurumsal Veriler Kısıtlı (`BLOCKED_PERMISSION_REQUIRED`):** MGM istasyon ham verileri, DSİ akım/baraj/piyezometre serileri ve GRDC açık yeniden dağıtıma kapalıdır.
5. **Fiziksel Eşdeğersizlik Sınırları:** `ET0 ≠ PET ≠ AET`, `GRACE TWSA ≠ yeraltı suyu seviyesi`, `rezervuar alanı ≠ su hacmi`, `SNWD ≠ SWE`, `MET-9 T2m/Wind doğrulaması ≠ yağış tahmini doğrulaması`.
6. **Sulama ve Baraj Regülasyonu:** ERA5-Land toprak nemi ve GloFAS akış modelleri Türkiye'deki yerel sulama çekimlerini ve baraj kapak işletmesini tam temsil etmez.
7. **Model ve Resmî İlan Sınırı:** `MODEL_NOT_TRAINED`, `NOT_MODEL_READY`, `forecast_active=false`, `official_drought_declaration=false`.
