# Phase 3C Backend kabul matrisi (80 kriter)

**Tarih:** 25 Kasım 2026 · **Kapsam:** Phase 3C Backend (3C.1–3C.4). Phase 3C Frontend (**NOT_STARTED**) ve Phase 4 (**NOT_STARTED**) kapsam dışıdır. Kesin `ACCEPTED / CLOSED` backend kapanışı Review CI, merge commit ve Main CI başarısıyla yürürlüğe girer (nihai SHA ve CI ID'leri `.local/phase-3c-backend/closure.json` dosyasında kaydedilir).

| # | Kriter | Durum | Kanıt |
| ---: | --- | --- | --- |
| 1 | Phase 3B kabulü korunuyor | PASS | Başlangıç `main` `dbb6b5bc`, Phase 3B belgeleri ve frontend freeze |
| 2 | Başlangıç Git checkpoint doğrulandı | PASS | `main` == `origin/main` == `dbb6b5bcbc13782fb872686c8158d8bf6298fac5` |
| 3 | Repository PRIVATE | PASS | `gh repo view ErdemYy/AFET360`: `PRIVATE` |
| 4 | DEM resmî ürün dokümantasyonu doğrulandı | PASS | AWS Open Data `readme.html`, `tileList.txt` ve Copernicus lisans belgesi |
| 5 | Gerçek ürün sürümü belirlendi | PASS | `COP-DEM_GLO-30-DGED` / `GLO-30-Public-COG-v1` |
| 6 | DSM/DTM ayrımı korunuyor | PASS | `surface_type='DSM'` DB CHECK kısıtı ve API/belge uyarıları |
| 7 | Yatay CRS doğrulandı | PASS | Ham paftalardan gerçek `EPSG:4326` doğrulaması |
| 8 | Vertical datum doğrulandı | PASS | `EGM2008` (`EPSG:3855`) ortometrik yükseklik korunuyor |
| 9 | Lisans koşulları doğrulandı | PASS | `CSCDI_License_Terms.pdf` ve `DEM_SOURCE_POLICY.md` |
| 10 | Atıf gereksinimleri belirlendi | PASS | DLR / Airbus / Copernicus / AWS Open Data tam atıf metni |
| 11 | Yerel saklama ve işleme hakkı doğrulandı | PASS | Copernicus GLO-30 Public açık kullanım koşulları |
| 12 | Gerçek erişim doğrulandı | PASS | HTTP 200 canlı `HEAD`/`GET` (`copernicus-dem-30m.s3.amazonaws.com`) |
| 13 | Mevcut AOI kullanıldı | PASS | `science.aoi_manifests` Muğla AOI v1 doğrudan DB'den okundu |
| 14 | AOI sürümü korundu | PASS | Muğla AOI v1 (`TR-48`, `5db83bec...`) değişmedi |
| 15 | Gerçek pafta gereksinimi hesaplandı | PASS | Gerçek AOI geometrisinden `tileList.txt` ile 6 pafta |
| 16 | Acquisition plan oluşturuldu | PASS | `.local/terrain/manifests/acquisition-plan.json` |
| 17 | Download budget uygulanıyor | PASS | Pafta `128 MiB`, toplam `1 GiB` tavanı (`download.py`) |
| 18 | Disk budget uygulanıyor | PASS | `20 GiB` tavanı, `2 GiB` ön boşluk kontrolü; gerçek kullanım `364,7 MB` |
| 19 | Güvenli streaming download çalışıyor | PASS | 6 gerçek pafta streaming + atomik rename ile indirildi |
| 20 | TLS doğrulaması korunuyor | PASS | `verify=True`, `follow_redirects=False`, HTTPS allowlist |
| 21 | Raster dosya doğrulaması çalışıyor | PASS | TIFF magic bytes, CRS, boyut, NaN/Inf ve `validate_raster_file` |
| 22 | Ham pafta checksum'ları kaydedildi | PASS | 6 paftanın SHA-256 ve `content_sha256` değerleri manifest ve DB'de |
| 23 | Gerçek Muğla DEM paftaları edinildi | PASS | 6 GLO-30 paftası (`175.105.454 B`) `.local/terrain/raw/` altında |
| 24 | Ham rasterlar Git ve Graphify dışında | PASS | `.gitignore` ve `.graphifyignore` ile `.local/` tamamen hariç |
| 25 | Mosaic oluşturuldu | PASS | `10.800 × 7.200` `EPSG:4326` mosaic (`12,85 s`) |
| 26 | EPSG:32635 reprojection başarılı | PASS | `7.951 × 5.013`, `30,0 m` metrik `EPSG:32635` |
| 27 | Deterministic pixel alignment mevcut | PASS | 30 m katlarına hizalı origin (`floor`/`ceil`) |
| 28 | Resampling politikası belgeli | PASS | Yükseklik `bilinear`, aspect overview `nearest`, diğerleri `average` |
| 29 | Vertical datum korundu | PASS | `VERTICAL_DATUM=EGM2008` TIFF tag ve DB metadata |
| 30 | NoData maskesi korundu | PASS | `-9999.0` (float32) ve `0` (hillshade uint8) |
| 31 | Geçerli sıfır değerler korundu | PASS | Muğla min `-3,258 m`, p10 `0,0 m` korundu + birim testi |
| 32 | Kenar tamponu doğru uygulanıyor | PASS | 4 piksel (`120 m`) tamponla türev hesaplanıp sonra maskelendi |
| 33 | AOI masking doğru | PASS | `PIXEL_CENTER_IN_CLIPPED`, `19.728.136` geçerli piksel |
| 34 | Windowed processing doğrulandı | PASS | `512×512` halo=1 pencere tam diziyle bit-birebir (`test_windowed_horn`) |
| 35 | Elevation raster üretildi | PASS | `elevation.cog.tif` (`51,96 MB`, `-3,258` – `3.012,471 m`) |
| 36 | Slope raster üretildi | PASS | `slope.cog.tif` (`60,97 MB`, `0,0°` – `72,409°`, Horn 1981) |
| 37 | Aspect raster üretildi | PASS | `aspect.cog.tif` (`60,52 MB`, `13.800.044` yönlü piksel, grid kuzeyi) |
| 38 | Hillshade raster üretildi | PASS | `hillshade.cog.tif` (`16,14 MB`, `uint8 1..255`, `0=NoData`) |
| 39 | COG doğrulaması başarılı | PASS | `validate_cog`: 4/4 `cog_valid=true`, `issues=[]` |
| 40 | Raster provenance oluşturuldu | PASS | `SourceRevision` + `ProvenanceRecord` + `raster_assets.manifest` |
| 41 | Raster manifestleri oluşturuldu | PASS | Her varlık için SHA-256 ve parametre manifesti DB + `.local/` |
| 42 | Offline regeneration doğrulandı | PASS | `--offline` replay'de 4/4 `file_sha256` ve `content_sha256` birebir eşleşti |
| 43 | Düz yüzey fixture başarılı | PASS | `test_flat_plane_slope_zero_and_aspect_undefined` PASS |
| 44 | Bilinen slope rampaları başarılı | PASS | 4 ana yön rampası exact `45,0°` ve `%100` PASS |
| 45 | Aspect yön testleri başarılı | PASS | K `0°`, D `90°`, G `180°`, B `270°` PASS |
| 46 | Flat aspect tanımsız davranışı doğru | PASS | Düz pikseller `ASPECT_NODATA` (`-9999.0`), asla Kuzey değil |
| 47 | Circular statistics doğru | PASS | `mean_sin`, `mean_cos`, `R`, `circular_mean_deg` doğrulandı |
| 48 | 359°/1° regresyonu başarılı | PASS | `test_circular_aspect_wraparound_and_cancellation` PASS |
| 49 | NoData komşuluk davranışı doğru | PASS | `test_nodata_hole_and_valid_zero_and_negative_elevation` PASS |
| 50 | Pafta sınırı davranışı doğru | PASS | 2 sentetik pafta mosaic + 6 gerçek Muğla paftası doğrulandı |
| 51 | Elevation statistics doğru | PASS | Min/max/mean/median/std/range/p10/p90 gerçek + sentetik doğrulandı |
| 52 | Slope statistics doğru | PASS | Min/max/mean/median/std/p90/flat_fraction doğrulandı |
| 53 | Aspect statistics doğru | PASS | Dairesel istatistik + `R < 0,15` güvenilirlik kapısı doğrulandı |
| 54 | Valid pixel fraction doğru | PASS | Ayrı `elevation`, `slope`, `aspect` oranları + `max_pixel_count_delta=0` |
| 55 | 229 primary grid hücresi korunuyor | PASS | 229 hücre kimliği ve geometrisi değişmedi |
| 56 | 813 sensitivity grid hücresi korunuyor | PASS | 813 hücre kimliği ve geometrisi değişmedi |
| 57 | 10 km terrain summaries üretildi | PASS | `229/229 AVAILABLE` gerçek Muğla özeti |
| 58 | 5 km terrain summaries üretildi | PASS | `813/813 AVAILABLE` gerçek Muğla özeti |
| 59 | NoData hücreleri doğru temsil ediliyor | PASS | Sentetik sliver `NO_VALID_PIXELS` ve `null` metrikler doğrulandı |
| 60 | Terrain persistence idempotent | PASS | Gerçek `--offline` + izole DB testinde `idempotent_replay=true` |
| 61 | SourceRevision ve provenance korunuyor | PASS | Değişmez tetikleyiciler + FK zinciri izole testle doğrulandı |
| 62 | Terrain status API çalışıyor | PASS | `GET /api/v1/terrain/status` (`TERRAIN_AVAILABLE` & `ASSET_MISSING`) |
| 63 | Dataset metadata API çalışıyor | PASS | `GET /api/v1/terrain/datasets` & `/{id}` (`6,40 ms`) |
| 64 | Grid terrain summary API çalışıyor | PASS | `GET /api/v1/terrain/grids/{id}/summaries` & `/cells/{cid}` (`7,67 ms`) |
| 65 | Point sampling çalışıyor | PASS | `GET /api/v1/terrain/sample` (`AVAILABLE`, `NO_DATA`, `OUTSIDE_AOI`) |
| 66 | API query limits ve path safety doğrulandı | PASS | `limit<=100`, `422`, `404`, path traversal reddi, gizli yol yok |
| 67 | Migration başarılı | PASS | `0010_terrain_raster_foundation` ön yedek + mevcut DB + izole DB |
| 68 | Schema ve contract drift bulunmuyor | PASS | `science_db.py check`, `migration-drift`, `science-generated` PASS |
| 69 | İzole recovery başarılı | PASS | `backup-restore` izole geri yükleme + eksik COG tespiti PASS |
| 70 | Önceki bilimsel veriler korundu | PASS | Başlangıç/final parmak izi eşleşti (576 ilişki, 1.314 hava, 139 gözlem) |
| 71 | Frontend görsel kaynakları korunuyor | PASS | `apps/web/` `38/38` dosya SHA-256 `0` değişiklik |
| 72 | Gerçek performans ölçümleri mevcut | PASS | `docs/qa/phase-3c-backend/mugla-verification-summary.json` |
| 73 | Testler başarılı | PASS | 195 benzersiz Pytest (12 yeni terrain testi dahil) + Integration PASS |
| 74 | Nihai kalite ve güvenlik kapıları değerlendirildi | PASS | Yerel Integration + Review CI / Main CI 19/19 kapı |
| 75 | Graphify güncellendi ve doğrulandı | PASS | Artımlı AST + Markdown güncellemesi ve kapsam hash doğrulaması |
| 76 | Codex frontend handoff hazır | PASS | `docs/TERRAIN_FRONTEND_HANDOFF.md` |
| 77 | Review branch ve CI başarılı | NOT_RUN | Push ve Review CI sonrası `.local/phase-3c-backend/closure.json` içinde doğrulanır |
| 78 | Güvenli merge ve main CI başarılı | NOT_RUN | Merge commit ve Main CI sonrası `.local/phase-3c-backend/closure.json` içinde doğrulanır |
| 79 | Otomatik dış veri toplama kapalı | PASS | `automatic_collection_enabled=false`, 19/19 sağlayıcı `DISABLED` |
| 80 | Phase 3C frontend ve Phase 4 başlatılmadı | PASS | `Phase 3C Frontend: NOT_STARTED`, `Phase 4: NOT_STARTED` |
