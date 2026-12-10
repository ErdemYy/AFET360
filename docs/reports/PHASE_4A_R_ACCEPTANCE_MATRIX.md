# AFET360 — Phase 4A-R 32 Maddelik Bilimsel Kabul Matrisi

- **Tarih:** 26 Kasım 2026 · **Review Dalı:** `antigravity/phase-4a-wildfire-historical-data` · **PR:** #6 (Draft)

| # | Kabul Kriteri | Durum | Gerçek Kanıt |
| --- | --- | --- | --- |
| 1 | CDS authentication başarılı | `PASS` | `%USERPROFILE%\.cdsapirc` (`cdsapi==0.7.7`) ile canlı kimlik doğrulama ve 2 gerçek NetCDF indirmesi tamamlandı |
| 2 | ERA5 gerçek API edinimi başarılı | `PASS` | `reanalysis-era5-single-levels` 2020-07-15 (`122.039 B`, `84` nokta, `2.016/2.016` değer, `0` eksik, SHA-256 `519161f143e3de6a`) |
| 3 | ERA5-Land gerçek API edinimi başarılı | `PASS` | `reanalysis-era5-land` 2020-07-15 (`218.012 B`, `420` 0,1° nokta, `6.360` kara / `3.720` deniz NaN, SHA-256 `ef992d21be41ae79`) |
| 4 | Mevcut ERA5 checkpoint korundu | `PASS` | `era5_checkpoint.json` üzerinden 2018–2020 tekrar indirilmeden 2021 tamamlandı ve 2022'ye devam edildi |
| 5 | Eksik 2021 ERA5 kapsamı değerlendirildi | `PASS` | 2021 `5/5` batch (**411.720 satır, %100 tamlık**) ile `COMPLETED` durumuna ulaştı |
| 6 | 2022–2025 ERA5 kapsamı değerlendirildi | `PARTIAL` | 2022 `2/5` batch (`175.200` satır, `PARTIAL`); 2023–2025 Open-Meteo saatlik kotası nedeniyle `PENDING_QUOTA_WINDOW` (checkpoint ile devam edilebilir) |
| 7 | Çok yıllı meteorolojik bütünlük ölçüldü | `PASS` | `1.823.208` saatlik satır / `20.055.288` değer, `0` eksik; CDS vs. Open-Meteo `1,9264 °C` lapse-rate farkı kanıtlandı |
| 8 | ERA5/ERA5-Land semantiği ayrıldı | `PASS` | 0,25° vs. 0,1°, kara/deniz NaN maskesi ve 1 saatlik vs. 00:00 UTC günlük kümülatif birikim farkı doğrulandı ve test edildi |
| 9 | Earthdata authentication başarılı | `PASS` | `EARTHDATA_TOKEN` ile LP DAAC ve LAADS DAAC `auth_verified: true`; pre-signed S3 yönlendirmesinde token sızdırılmadı |
| 10 | Gerçek NASA granule edinildi | `PASS` | 4 gerçek HDF5/NetCDF-4 granülü (`VJ114IMG`, `VJ103IMG`, `VNP14IMG`, `VNP13A1`) indirildi ve magic-byte + SHA-256 doğrulandı |
| 11 | Geolocation ürünü doğrulandı | `PASS` | `VJ103IMG.A2022173.0100.021` (`185,96 MB`, `6432×6400`) doğrulandı ve `VJ114IMG` ile birebir eşleştirildi |
| 12 | Cloud/fire mask ürünü doğrulandı | `PASS` | `VJ114IMG` & `VNP14IMG` resmî `fire mask` sınıfları (`0..9`) okundu |
| 13 | Granule eşleştirmesi doğrulandı | `PASS` | 2022-06-22 01:00–01:06 UTC NOAA-20 `VJ114IMG` + `VJ103IMG` birebir piksel eşleşmesi (`geolocation_matched: true`) |
| 14 | Gerçek coverage pilotu tamamlandı | `PASS` | `229/229` primary & `813/813` sensitivity hücresi (`94.332` piksel: `46.306` açık kara, `50` yangın, `0` bulut, `24.446` su, `23.530` bow-tie) |
| 15 | Coverage sınıf kodları doğrulandı | `PASS` | Resmî NASA VIIRS 375 m `fire mask` kodları (`0..9`) kullanıldı; tahmin yapılmadı |
| 16 | Gözlem fırsatı fizibilitesi değerlendirildi | `PASS` | Pilot geçişinde `aoi_clear_observation_opportunity_fraction = 1.0` hesaplandı; önceki `UNKNOWN` kayıtlar değiştirilmedi |
| 17 | Çok yıllı coverage bütçesi belirlendi | `PASS` | 2018–2025 `03IMG` ham ~2,6–3,4 TiB (indirilemez); streaming 229/813 Parquet özetleme (<500 MiB tepe disk) planlandı |
| 18 | NDVI/EVI pilotu değerlendirildi | `PASS` | `VNP13A1.A2022137.h20v05` (`62,71 MB`) ölçek `0.0001` & dolgu `-15000` ile çözümlendi (`1.316.970` iyi piksel, NDVI ort `0,3636`) |
| 19 | Historical NWP kaynakları değerlendirildi | `PASS` | NOAA GFS 0,25°, GEFS 0,25°, ECMWF Open Data ve Open-Meteo HF/PR değerlendirildi |
| 20 | Historical forecast pilotu değerlendirildi | `PASS` | Open-Meteo HF 2021–2025 (`168/168`) & PR 2024–2025 24/48/72s (`168/168`) + NOAA GFS 2022-06-22 `f024/f048/f072` doğrulandı |
| 21 | As-of evidence durumu doğru | `PASS` | NOAA GFS S3 `Last-Modified` aynı gün (+3,8–4,0s) kanıtlandı; çok yıllı altküme indirilmediğinden `STRICT_AS_OF_READY = BLOCKED` (`as_of_eligible = 0`) |
| 22 | Önceki veri bütünlüğü korundu | `PASS` | 10.412 AOI VIIRS, 156 EFFIS, 1.042 arazi örtüsü, 1.042 topografya, 6 DEM, 4 COG, 63 QA ekran görüntüsü korundu |
| 23 | Mükerrer edinimler önlendi | `PASS` | Checkpoint ledger ve deterministik UUID5 revizyonları ile sıfır mükerrer |
| 24 | Credential güvenliği korundu | `PASS` | `.env` ve `.cdsapirc` Git/Graphify dışı; Gitleaks `PASS`; sırlar loglanmadı |
| 25 | Kaynak bütçesi korundu | `PASS` | Toplam yerel depolama `439,22 MiB` (<< 20 GiB); CPU öncelikli, RAM < 3 GiB |
| 26 | Frontend freeze korundu | `PASS` | `apps/web/` `44/44` dosya değiştirilmedi (`git diff main -- apps/web/` boş) |
| 27 | Graphify güncel | `PASS` | Yeni `cds_client.py`, `earthdata_coverage.py`, `nwp_feasibility.py` dahil edilerek artımlı güncellendi |
| 28 | Testler değerlendirildi | `PASS` | `12/12` Phase 4A+4A-R birim testi, Ruff, Mypy, Gitleaks, uv-audit ve GitHub Actions Review CI doğrulandı |
| 29 | Negatif eğitim etiketi üretilmedi | `PASS` | `negative_training_labels_generated = 0` |
| 30 | Model eğitimi başlatılmadı | `PASS` | `models_trained = 0`, `fwi_computed = false`, `research_predictions = 0` |
| 31 | Otomatik toplama DISABLED | `PASS` | Otomatik dış veri toplama kapalı (`DISABLED`) |
| 32 | Phase 4B başlatılmadı | `PASS` | Phase 4B `NOT_STARTED` |
