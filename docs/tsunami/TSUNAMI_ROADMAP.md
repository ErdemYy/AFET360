# AFET360 — Türkiye Ulusal Tsunami Araştırma Modülü Yol Haritası (`TSUNAMI_ROADMAP.md`)

**Durum:** `TSUNAMI-0` (`REVIEW_REQUIRED_WITH_LIMITATIONS`) · `TSUNAMI-1` (`PLANNED_NOT_STARTED`)
**Bilimsel Statü:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `official_tsunami_warning=false`

## 1. Faz Yapısı ve Onay Kapıları

Her faz yalnızca kullanıcının açık onayıyla başlatılır. Bir faz tamamlanmadan ve kalite kapılarından geçmeden sonraki faza geçilmez.

| Faz | Başlık | Kapsam Özeti | Durum |
| --- | --- | --- | --- |
| **TSUNAMI-0** | Bilimsel ve Teknik Temel | 26 kavram taksonomisi, 8 ürün sınıfı ayrımı, 23 fail-closed veri kaynağı doğrulaması, 28 dikey datum korumalı değişken, 13 fiziksel/sayısal yöntem, 20 alanlı kanonik tarihsel olay sözleşmesi, 81 il & 7 kıyı/kaynak sistemi mimarisi, 4 salt okunur çapraz afet handoff'u, `ts_0001_foundation` (13 tablo), 11 salt okunur GET API. | **ACTIVE — REVIEW_REQUIRED_WITH_LIMITATIONS** |
| **TSUNAMI-1** | Ulusal Kıyı Coğrafyası, Batimetri, Kıyı DEM ve Dikey Datum Altyapısı | 81 il geoBoundaries salt okunur kıyı kesişimi, 28 kıyı ili geodezik kıyı şeridi muhasebesi, GEBCO/EMODnet batimetri edinimi, kıyı Copernicus GLO-30 DEM tamamlama, MSL/LAT/EGM2008/TUDKA-99 dikey datum uzlaştırma raporu. | **PLANNED_NOT_STARTED** |
| **TSUNAMI-2** | Tarihsel Tsunami Envanteri ve Deniz Seviyesi Gözlem Arşivi | NOAA/NCEI tarihsel tsunami veritabanı + lisans denetimli açık akademik saha araştırmaları (2017 Bodrum-Kos, 2020 Samos-İzmir vb.) + IOC/PSMSL/UHSLC deniz seviyesi kayıtlarının kanonik 20 alanlı şemaya aktarımı; sıfır otomatik birleştirme, sıfır negatif etiket varsayımı. | **PLANNED_NOT_STARTED** |
| **TSUNAMI-3** | Sismik ve Denizaltı Heyelanı Kaynak Karakterizasyonu | Global CMT / USGS ComCat / ISC kaynak mekanizmaları, Marmara/Ege/Doğu Akdeniz/Karadeniz fay parametreleri, Okada + Tanioka-Satake + Kajiura başlangıç su yüzeyi yer değiştirmesi ve denizaltı heyelanı veri boşluğu muhasebesi. | **PLANNED_NOT_STARTED** |
| **TSUNAMI-4** | Kontrollü Fizik Tabanlı Dalga Yayılımı Araştırma Senaryoları | Seçili pilot havzalarda (Ege / Marmara) açık kaynak çözücü (öncelikli aday GeoClaw BSD-3-Clause) ile NTHMP kıyaslaması ve 2020 Samos / 2017 Bodrum gözlemsel geri doğrulaması. Operasyonel erken uyarı DEĞİLDİR. | **PLANNED_NOT_STARTED** |
| **TSUNAMI-5** | Kıyı Su Basması Duyarlılığı ve Maruziyet Araştırması | Yüksek çözünürlüklü pilot kıyı grid nesting, wetting/drying hassasiyeti, WorldPop/GHSL/OSM maruziyet bindirmesi (can kaybı/hasar/ekonomik kayıp tahmini yapılmadan). | **PLANNED_NOT_STARTED** |
| **TSUNAMI-6** | Model Doğrulama, Belirsizlik ve Nihai Backend Denetimi | Bağımsız gözlemsel doğrulama, belirsizlik ayrıştırması, izole PostGIS QA ve Codex frontend devir belgeleri (`TS-FE-01`). | **PLANNED_NOT_STARTED** |

## 2. Değişmez Güvenlik ve Bilimsel Sınırlar

- AFET360 gelecekte gerçekleşecek bir depremin kesin zamanını, konumunu veya büyüklüğünü tahmin ettiğini iddia etmez.
- Araştırma senaryoları ve batimetri tabanlı seyahat süresi yaklaşımları hiçbir zaman resmî tsunami erken uyarısı (KOERI-RETMC / AFAD / UNESCO IOC NEAMTWS) yerine kullanılmaz.
- Frontend geliştirmesi (`apps/web/`) TSUNAMI-0 kapsamında **0 değişiklik** ile dondurulmuştur ve ileride Codex tarafından yürütülecektir.
