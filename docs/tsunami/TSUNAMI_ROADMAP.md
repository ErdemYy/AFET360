# AFET360 — Türkiye Ulusal Tsunami Araştırma Modülü Yol Haritası (`TSUNAMI_ROADMAP.md`)

**Durum:** `TSUNAMI-0` & `TSUNAMI-0R` (`REVIEW_REQUIRED_WITH_LIMITATIONS`, CI PASS) · `TSUNAMI-1` (`REVIEW_REQUIRED_WITH_LIMITATIONS`) · `TSUNAMI-2` (`PLANNED_NOT_STARTED`)  
**Bilimsel Statü:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `official_tsunami_warning=false`

## 1. Faz Yapısı ve Onay Kapıları (Tüm Kapsam Öğeleri Korunmuştur)

Her faz yalnızca kullanıcının açık onayıyla başlatılır. Deniz seviyesi gözlemleri, erken uyarı hazırlığı, kıyı maruziyeti, bilimsel doğrulama ve nihai backend denetimi ayrı açık fazlar/iş paketleri olarak korunmuştur:

| Faz | Başlık | Kapsam Özeti | Durum |
| --- | --- | --- | --- |
| **TSUNAMI-0 + 0R** | Bilimsel/Teknik Temel ve Sözleşme Sertleştirmesi | 26 kavram, 8 ürün sınıfı, 23 fail-closed kaynak (10 erişim statüsü), 28 değişken, 13 yöntem, 12 alanlı dikey datum dönüşüm kanıtı, 34 alanlı tarihsel olay sözleşmesi, `ts_0001_foundation` + `ts_0002_ts0r_hardening` (14 tablo), 11 GET API. | **DELIVERED — REVIEW_REQUIRED_WITH_LIMITATIONS** |
| **TSUNAMI-1** | Ulusal Kıyı Coğrafyası, Batimetri, Kıyı DEM ve Dikey Datum Altyapısı | 81 il geoBoundaries + Natural Earth 10m 8 sınıflı sınır ayrımı (`28/81` kıyı ili tam uzlaşma, `8.933,968 km`), 7 deniz sistemi, `GEBCO_2020` (`30,41 MiB`), `EMODnet DTM 2024` 4 havza (`180,03 MiB`), `Copernicus DEM GLO-30` (`9` reuse + `25` yeni, `17` eksik raporlu), 12-kapı Raster QA, GEBCO–EMODnet kıyas, dikey datum engeli (`NOT_READY_FOR_SEAMLESS_COASTAL_INUNDATION_MODEL`), `ts_0003_ts1_coastal_bathymetry` (24 tablo), 25 GET API. | **ACTIVE — REVIEW_REQUIRED_WITH_LIMITATIONS** |
| **TSUNAMI-2** | Tarihsel Tsunami Envanteri ve Deniz Seviyesi Gözlem Arşivi | NOAA/NCEI tarihsel katalog + lisans denetimli açık akademik saha araştırmaları + IOC/PSMSL/UHSLC deniz seviyesi gözlem arşivi (negatif çekilmeler korunur, `auto_merged=false`, negatif etiket yok). | **PLANNED_NOT_STARTED** |
| **TSUNAMI-3** | Sismik ve Denizaltı Heyelanı Kaynak Karakterizasyonu | Global CMT / USGS / ISC kaynak mekanizmaları, Okada + Tanioka-Satake + Kajiura başlangıç yer değiştirmesi ve denizaltı heyelanı veri boşluğu muhasebesi. | **PLANNED_NOT_STARTED** |
| **TSUNAMI-4** | Dalga Yayılımı Araştırma Senaryoları ve Erken Uyarı Hazırlığı Değerlendirmesi | Pilot havzalarda açık kaynak çözücü (GeoClaw) ile NTHMP kıyaslaması, seyahat süresi/yakın alan kör bölge analizi ve resmî erken uyarı hazırlık sınırlarının (KOERI-RETMC / AFAD / NEAMTWS) belgelenmesi. Operasyonel uyarı DEĞİLDİR. | **PLANNED_NOT_STARTED** |
| **TSUNAMI-5** | Kıyı Su Basması Duyarlılığı ve Kıyı Maruziyet Araştırması | Pilot kıyı grid nesting, wetting/drying hassasiyeti, WorldPop/GHSL/OSM/WorldCover kıyı maruziyet bindirmesi (can kaybı/hasar/ekonomik kayıp tahmini yapılmadan). | **PLANNED_NOT_STARTED** |
| **TSUNAMI-6** | Bilimsel Doğrulama, Belirsizlik Ayrıştırması ve Nihai Backend Denetimi | 2017 Bodrum-Kos & 2020 Samos-İzmir bağımsız gözlemsel doğrulaması, belirsizlik ayrıştırması, tam izole PostGIS QA, 25+ API parite denetimi ve Codex frontend devir belgeleri (`TS-FE-01`). | **PLANNED_NOT_STARTED** |

## 2. Değişmez Güvenlik ve Bilimsel Sınırlar

- AFET360 gelecekte gerçekleşecek bir depremin kesin zamanını, konumunu veya büyüklüğünü tahmin ettiğini iddia etmez.
- Araştırma senaryoları ve seyahat süresi yaklaşımları hiçbir zaman resmî tsunami erken uyarısı (KOERI-RETMC / AFAD / UNESCO IOC NEAMTWS) yerine kullanılmaz.
- Frontend geliştirmesi (`apps/web/`) TSUNAMI-0/0R/1 kapsamında **0 değişiklik** ile dondurulmuştur ve ileride Codex tarafından yürütülecektir.
