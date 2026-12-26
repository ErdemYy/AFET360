# AFET360 — Çığ Araştırma Modülü Sınırlamalar Sicili (`AVALANCHE_LIMITATIONS_REGISTER`)

**Sürüm:** `av0.foundation.v1` · **Genel Kabul Durumu:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kimlik | Kategori | Önem | Başlık | Bilimsel / Teknik Sınırlama | Planlanan Azaltım Fazı |
| --- | --- | --- | --- | --- | --- |
| `AV0-LIM-001` | `SNOWPACK_PHYSICS` | `CRITICAL` | Kar Paketi Stratigrafisi ve Zayıf Katman Gözlemi Yokluğu | Ulusal kar profili, zayıf katman (depth hoar, surface hoar, köşeli kristaller) veya mekanik kararlılık testi (ECT/PST) verisi yoktur. DROUGHT-6R aylık ERA5-Land SWE (`~9 km`) günlük kararlılık ölçümü olarak kullanılamaz. | AV-3 / AV-5 / AV-8 |
| `AV0-LIM-002` | `METEOROLOGICAL_OBSERVATIONS` | `CRITICAL` | Yüksek İrtifa İstasyon Seyrekliği ve MGM Erişim Kapısı | Yeniden kullanılan NOAA GHCN-Daily (59 istasyon) ve ISD (7 istasyon) ağırlıklı olarak vadi/havaalanı kotundadır (`SNOW` 0/59, SWE/yoğunluk yok). MGM yüksek irtifa ağı `BLOCKED_PERMISSION_REQUIRED` durumundadır. | AV-5 |
| `AV0-LIM-003` | `HISTORICAL_INVENTORY` | `CRITICAL` | Eksik ve Raporlama Yanlılıklı Tarihsel Envanter | AFAD TABB toplu aktarımı izin kapısındadır. Türkiye kayıtları tarihsel olarak bina/yerleşim (~%87 can kaybı) ve karayolu olaylarına yöneliktir; ıssız dağlık alan çığları büyük ölçüde kayıtsızdır. Kayıt bulunmaması negatif örnek değildir. | AV-2 |
| `AV0-LIM-004` | `TERRAIN_RESOLUTION` | `HIGH` | 30 m DSM Yumuşatması ve Kısmi Ulusal DEM Kapsamı | Yerel arşivde yalnızca Muğla (6 pafta) ve Rize (2 pafta) Copernicus GLO-30 paftası bulunur. 30 m DSM ağaç/bina yüksekliğini içerir ve dar kulvar/kornişleri yumuşatır. | AV-1 / AV-4 |
| `AV0-LIM-005` | `REMOTE_SENSING` | `HIGH` | Kış Bulutluluğu ve Dik Vadilerde SAR Geometrik Bozulması | MODIS ve Sentinel-2 fırtına dönemlerinde yoğun kış bulutluluğundan etkilenir. Sentinel-1 C-bant SAR dik Türk vadilerinde layover/shadow (gölgeleme) yaşar ve kuru karda sınırlı duyarlılığa sahiptir. | AV-3 / AV-6 |
| `AV0-LIM-006` | `THRESHOLDS_AND_STANDARDS` | `HIGH` | Yabancı Çığ Uyarı Eşiklerinin Türkiye İçin Doğrulanmamış Olması | EAWS (Avrupa Alpleri) tehlike matrisi ve dış ülke kar/rüzgâr eşikleri yalnız bilimsel referanstır; Türkiye'de doğrulanmış resmî eşik olarak kullanılamaz (`NOT_CALIBRATED`). | AV-5 / AV-8 |
| `AV0-LIM-007` | `INSTITUTIONAL_BOUNDARY` | `CRITICAL` | Resmî Çığ Uyarısı Yetki Ayrımı | Resmî kamu çığ uyarıları yalnız AFAD, MGM ve Valiliklerin yetkisindedir (`official_avalanche_warning=false`, `operational_avalanche_forecast=false`, `forecast_active=false`). | Kalıcı Platform Kuralı |
