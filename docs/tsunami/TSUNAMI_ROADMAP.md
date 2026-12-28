# AFET360 — Türkiye Ulusal Tsunami Araştırma Modülü Yol Haritası (`TSUNAMI_ROADMAP.md`)

**Durum:** **`TSUNAMI-0` → `TSUNAMI-9` TAMAMLANDI (`REVIEW_REQUIRED_WITH_LIMITATIONS`)**
**Codex Frontend Devri (`TS-FE-01`):** **`READY_FOR_FRONTEND_IMPLEMENTATION_WITH_LIMITATIONS`**
**Bilimsel Statü:** `MODEL_NOT_TRAINED` · `NOT_MODEL_READY` · `NOT_CALIBRATED` · `official_tsunami_warning=false`

| Faz | Başlık | Teslimat Özeti | Durum |
| --- | --- | --- | --- |
| **TSUNAMI-0 + 0R** | Bilimsel/Teknik Temel & Sözleşme Sertleştirmesi | 26 kavram, 23 fail-closed kaynak, 28 değişken, 13 yöntem, `ts_0001`–`ts_0002` (14 tablo), 11 GET API | **DELIVERED (PR #55 CI PASS)** |
| **TSUNAMI-1 + 1R** | Ulusal Kıyı Coğrafyası, Batimetri, DEM & Raster QA | 81 il (`28/53`), `8.933,968 km`, çoklu-UTM kara/deniz tamponları, GEBCO+EMODnet+`51/51` DEM (`441,50 MiB` TS1R), pencere tabanlı marine `<0 m` QA, gerçek OS RSS (`1.002,55 MiB`), `ts_0003` (24 tablo), 25 GET | **DELIVERED (PR #56 CI PASS)** |
| **TSUNAMI-2** | Tarihsel Tsunami Envanteri & Deniz Seviyesi Gözlemleri | 273 NOAA/NCEI olay (`-2000..2025`), 56 doğrulanmış / 217 belirsiz / 51 Türkiye, 814 run-up (298 TR), 131 IOC/PSMSL istasyon, `ts_0004` (30 tablo), 32 GET | **DELIVERED (PR #57 CI PASS)** |
| **TSUNAMI-3** | Tsunami Kaynak Karakterizasyonu | Okada/Tanioka-Satake/Kajiura (`5/5` PASS), 90 USGS M>=6 + 2020/2017 MT (NP1/NP2 ayrı), 5 non-sismik veri boşluğu, `ts_0005` (35 tablo), 38 GET | **DELIVERED (PR #58 CI PASS)** |
| **TSUNAMI-4** | Fiziksel Dalga Yayılımı Araştırması | 2B LSWE (`7/7` PASS), water-only seyahat süresi, 5 GEBCO pilotu (`CONVERGED_STABLE`), GeoClaw `DYNAMIC_SOLVER_NOT_RUN`, `ts_0006` (40 tablo), 44 GET | **DELIVERED (PR #59 CI PASS)** |
| **TSUNAMI-5** | Kıyı Taşkını Araştırması | `INUNDATION_MODEL_BLOCKED_INPUTS` + 3 pilot 12 hidrolik bağlantılı DSM taraması, `ts_0007` (44 tablo), 48 GET | **DELIVERED_BLOCKED_INPUTS (PR #60 CI PASS)** |
| **TSUNAMI-6** | Nüfus, Bina ve Altyapı Maruziyeti | `COASTAL_BUFFER_RESEARCH_EXPOSURE_NON_SCENARIO`, WorldPop 2020 (`0 B`) + 3 pilot OSM (`10,18 MiB`), `ts_0008` (48 tablo), 52 GET | **DELIVERED (PR #61 CI PASS)** |
| **TSUNAMI-7** | İzleme & Erken Uyarı Entegrasyon Hazırlığı | `CONTRACT_ONLY_NOT_ACTIVE` (`0` worker), 6 adaptör, sinyal replay QC, 11 alanlı bülten sözleşmesi, `ts_0009` (52 tablo), 56 GET | **DELIVERED (PR #62 CI PASS)** |
| **TSUNAMI-8** | Bilimsel Doğrulama ve Belirsizlik | 9 doğrulama sınıfı, 2020 Samos keşifsel varış (`MAE=16,33 dk`), `runup/IoU=NULL`, 11 belirsizlik ekseni, 8B ML matrisi, `ts_0010` (56 tablo), 60 GET | **DELIVERED (PR #63 CI PASS)** |
| **TSUNAMI-9** | Nihai Backend Denetimi & Codex `TS-FE-01` Devri | `30/30` disk SHA-256, izole PostGIS 10-migration & `60/60` canlı GET PASS, 18 final/devir belgesi | **DELIVERED (PR #64)** |
