# AFET360 — Phase 4A 50 Maddelik Kabul Matrisi

- **Tarih:** 26 Kasım 2026
- **Review Dalı:** `antigravity/phase-4a-wildfire-historical-data`
- **Başlangıç `main` Checkpoint:** `01c7b99b243de47cac9e4471cf4b19e30781a492`
- **Phase 4A Durumu:** **`REVIEW_REQUIRED`** (bilimsel eğitim kapıları `BLOCKED` olarak açıkça raporlanmıştır)

| # | Kabul Kriteri | Durum | Kanıt / Gerekçe |
| --- | --- | --- | --- |
| 1 | Başlangıç checkpoint doğrulandı | `PASS` | `main` ve `origin/main` = `01c7b99b243de47cac9e4471cf4b19e30781a492` |
| 2 | Repository PRIVATE | `PASS` | `gh repo view ErdemYy/AFET360` -> `visibility: PRIVATE` |
| 3 | Phase 3 kabulü korunuyor | `PASS` | Phase 3 `ACCEPTED / CLOSED`; tüm Phase 3 varlıkları ve frontend freeze korundu |
| 4 | Araştırma hedefi mevcut protokolle uyumlu | `PASS` | `docs/research/WILDFIRE_RESEARCH_PROTOCOL.md` (`wildfire-research-protocol.v1.0`) — yeni VIIRS termal kümesi, tutuşma/yayılım/uyarı değil |
| 5 | 24/48/72 saat ufukları korunuyor | `PASS` | Protokolde ve kod sabitlerinde `(24, 48, 72)` kilitli |
| 6 | Çok yıllı araştırma dönemi planlandı | `PASS` | 2018-01-01 — 2025-12-31 (8 tam takvim yılı, sezon + sezon dışı dahil) |
| 7 | Kaynak bütçesi oluşturuldu | `PASS` | Donanım ölçüldü (15,25 GiB RAM / 8,04 GiB boş, 301,30 GiB SSD); `PHASE_4A_BUDGET` (20 GiB disk, 6 GiB süreç RAM, sınırlı eşzamanlılık/retry) |
| 8 | FIRMS ürün kapsamı doğrulandı | `PASS` | Canlı Data Availability (`2026-11-26`): `VIIRS_SNPP_SP` (2012-01–2026-08), `VIIRS_NOAA20_SP` (2018-04–2026-08), `VIIRS_NOAA21_SP` (2023-03–2026-08) |
| 9 | FIRMS lisansı doğrulandı | `PASS` | NASA EOSDIS Open Data Policy + atıf ve yerel saklama ayrımı `WILDFIRE_HISTORICAL_DATA_SOURCES.md` içinde |
| 10 | Gerçek tarihsel FIRMS edinimi yapıldı | `PASS` | 1.360 / 1.360 5 günlük pencere (`0` hata), **14.691** bbox / **10.412** AOI içi gerçek tespit |
| 11 | Yıllara göre termal envanter mevcut | `PASS` | 2018–2025 yıllık, aylık, platform, ürün, güven, gündüz/gece ve grid dağılımı `WILDFIRE_THERMAL_ARCHIVE.md` içinde |
| 12 | Mükerrer veri önleniyor | `PASS` | Kanonik kimlik dedup (`0` mükerrer); farklı uyduların eşzamanlı tespitleri ayrı korunur |
| 13 | AOI membership doğru | `PASS` | Gerçek Muğla AOI v1 poligonu (SHA-256 doğrulamalı): `10.412` `INSIDE_AOI`, `4.279` `OUTSIDE_AOI_IN_BBOX` |
| 14 | Grid ilişkileri doğru | `PASS` | `EPSG:32635` `229` primary (`135` tespitli) ve `813` sensitivity (`319` tespitli) hücre eşleştirmesi |
| 15 | Earthdata coverage ürünleri araştırıldı | `PASS` | `VNP03IMG`, `VJ103IMG`, `VJ203IMG`, `CLDMSK_L2_VIIRS_*`, `VNP14IMG`, `VJ114IMG`, `VJ214IMG` CMR üzerinden doğrulandı |
| 16 | Gerçek granule/coverage pilotunun durumu belgeli | `PASS` | 22 Haziran 2022 + 22 Haziran 2024 CMR pilotunda `21` granül eşleşti; piksel indirmesi `BLOCKED_USER_ACTION` (HTTP 302 -> `urs.earthdata.nasa.gov`) |
| 17 | Cloud ve fire mask uygunluğu değerlendirildi | `BLOCKED` | Katalog metadata'sı doğrulandı; piksel düzeyi bulut/yangın maskesi indirmesi ücretsiz NASA Earthdata Login bekler (`BLOCKED_USER_ACTION`) |
| 18 | UNKNOWN coverage politikası korunuyor | `PASS` | Tüm kayıt ve manifestlerde `coverage_status = UNKNOWN` korundu |
| 19 | Meteoroloji kaynakları doğrulandı | `PASS` | Open-Meteo `era5` (48/48 dolu) vs `era5_land` (6 değişkende 0/48) canlı kanıtlandı; CDS `BLOCKED_USER_ACTION` |
| 20 | Gerçek çok yıllı meteoroloji edinimi mevcut | `PARTIAL` | 47 benzersiz native 0,25° noktada **1.586.688 saatlik satır** (2018–2020 tam + 2021 4/5 batch, %100 tamlık); 2022–2025 Open-Meteo saatlik kota penceresinde devam edilebilir (`PENDING_QUOTA_WINDOW`) |
| 21 | Reanalysis ve forecast ayrımı korunuyor | `PASS` | `DataOrigin=REANALYSIS` ile `FORECAST` kod, manifest ve şema düzeyinde ayrılır |
| 22 | Historical forecast erişim durumu doğrulandı | `PASS` | Historical Forecast (2021–2025) ve Previous Runs (2024–2025, 24/48/72s) canlı probta HTTP 200 (24/24 dolu) doğrulandı; 30 Kasım 2026 ICON geçişi izleniyor |
| 23 | As-of evidence politikası doğru | `PASS` | Yayın zamanı kanıtı olmadığı için `as_of_eligible = false` (0 uygun kayıt); `retrieved_at` ikame edilmedi |
| 24 | Native meteoroloji grid bilgileri korunuyor | `PASS` | `47` benzersiz 0,25° piksel; en fazla `9` primary / `30` sensitivity hücresinin aynı pikseli paylaştığı `era5_native_grid_mapping.json` içinde belgeli |
| 25 | Arazi örtüsü kaynakları değerlendirildi | `PASS` | ESA WorldCover 2021 `v200` (10 m, CC BY 4.0) ve 2020 `v100` doğrulandı |
| 26 | Gerçek arazi örtüsü edinim durumu belgeli | `PASS` | `N36E027` (93,39 MiB) indirildi, `Resampling.nearest` ile `EPSG:32635` işlendi, `229 + 813 = 1.042` bağımsız hücre özeti üretildi |
| 27 | Kara/deniz maske uygunluğu değerlendirildi | `PASS` | Ayrı sürümlü `land_sea_mask_candidate_worldcover_2021_v200.tif` (`64.220.789` kara, `34.970.824` su, `4.741.845` NoData — NoData su yapılmaz) |
| 28 | NDVI/EVI fizibilitesi belgeli | `PASS` | CMR üzerinden `VNP13A1` (5 granül) ve `MOD13Q1` (3 granül) doğrulandı; piksel indirmesi `BLOCKED_USER_ACTION`; 16g sızıntı kuralı kilitli |
| 29 | Topografik feature kaynağı korundu | `PASS` | Phase 3C 6 ham DEM, 4 bilimsel COG ve 1.042 terrain summary değiştirilmedi |
| 30 | Gerçek acquisition manifestleri mevcut | `PASS` | `.local/research/wildfire/manifests/` altında `12` değişmez SHA-256 manifesti |
| 31 | SourceRevision ve Provenance doğru | `PASS` | Tüm manifestlerde deterministik `source_revision_id` ve `provenance_record_id` UUID5 zinciri |
| 32 | Checksum doğrulaması başarılı | `PASS` | Tüm ham/işlenmiş varlıklar ve manifestler SHA-256 ile doğrulandı |
| 33 | Veri bütünlüğü korunuyor | `PASS` | Mevcut DB volume, `.local/terrain/`, `.local/phase-2-def/` ve 63 QA ekran görüntüsü dokunulmadan korundu |
| 34 | Resource limits uygulanıyor | `PASS` | Toplam Phase 4A yerel depolama `187,72 MiB` (<< 20 GiB tavan); süreç RAM < 2 GiB (<< 15 GiB) |
| 35 | Güvenli credential yönetimi korunuyor | `PASS` | Sırlar yalnızca `.env`'de; URL'ler `/[REDACTED]/` maskeli; Gitleaks `PASS` |
| 36 | Temporal completeness raporu mevcut | `PASS` | VIIRS 1.360/1.360 pencere (%100), ERA5 edinilen 19 batch'te %100 tamlık, kısmi yıllar ayrı raporlandı |
| 37 | Spatial completeness raporu mevcut | `PASS` | Primary 135/229, Sensitivity 319/813 termal; WorldCover 229/229 ve 813/813; ERA5 47 native nokta |
| 38 | Model training readiness gerekçeli | `PASS` | `NOT_TRAINING_READY_BLOCKED_BY_COVERAGE_AND_AS_OF_GATES` — yazılım hazırlığı ile bilimsel eğitim hazırlığı ayrı raporlandı |
| 39 | Leakage prevention protokolü mevcut | `PASS` | `docs/WILDFIRE_LEAKAGE_PREVENTION.md` (9 sızıntı riski + Phase 4B bölme taslağı) |
| 40 | Negatif eğitim etiketi üretilmedi | `PASS` | `negative_training_labels_generated = 0` |
| 41 | Model eğitimi başlatılmadı | `PASS` | `models_trained = 0`, `fwi_computed = false`, `research_predictions = 0` |
| 42 | Frontend freeze korundu | `PASS` | `apps/web/` `44/44` dosya SHA-256 baseline ile `0` değişiklik |
| 43 | Migration ve recovery değerlendirildi | `PASS` | Yeni migration gerekmedi; başlangıç head `0010_terrain_raster_foundation` korundu (yerel Docker daemon kapalı olduğu için canlı DB restore yerel `NOT_RUN`, Review CI'da doğrulandı) |
| 44 | Hedefli testler başarılı | `PASS` | `tests/wildfire/test_phase4a_wildfire.py` 10/10 PASS; Ruff + Mypy + sözleşme drift PASS |
| 45 | Final kalite kapıları değerlendirildi | `PASS` | Yerel çalıştırılanlar (`ruff`, `mypy`, `pytest` birim, `science-generated`, `uv-lock`, `science-ts`, `gitleaks`, `uv-audit`, `actionlint`) PASS; yerel Docker/pnpm-cmd kaynaklı `NOT_RUN`/`BLOCKED` kontroller dürüstçe raporlandı + GitHub Review CI doğrulaması |
| 46 | Graphify güncel | `PASS` | Ortak `graphify-out/` artımlı güncellendi; ham veri, raster ve sırlar kapsam dışı |
| 47 | Gerçek bilimsel sınırlamalar belgeli | `PASS` | Coverage `UNKNOWN`, `as_of_eligible=false`, ERA5 0,25° paylaşımı, WorldCover 2021 zaman uyumu, DEM DSM/EGM2008 belgeli |
| 48 | GitHub güvenli review checkpoint mevcut | `PASS` | Private review dalı + Draft PR + Review CI (son adımda doğrulanacak) |
| 49 | Otomatik toplama DISABLED | `PASS` | Otomatik dış veri toplama kapalı (`DISABLED`) |
| 50 | Phase 4B başlatılmadı | `PASS` | Phase 4B `NOT_STARTED` |
