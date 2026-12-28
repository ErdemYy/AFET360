# AFET360 — Heyelan Veri Kaynağı Sicili, Lisans Politikası ve LS-0 Prob Raporu

**Tarih:** 15 Aralık 2026 · **Makine Okunabilir Karşılık:** `apps/api/afet360_api/landslide/source_registry.py` (`GET /api/v1/landslide/sources`)

## 1. Fail-Closed Lisans ve Erişim Politikası

- **MTA ve AFAD:** Haritanın kamuya açık web görüntüleyicide görünmesi, toplu vektör indirme veya yeniden dağıtım izni anlamına **gelmez**. İzinsiz WMS/WFS extraction, tile scraping, ekran görüntüsünden toplu geometri çıkarma veya kimlik doğrulama atlatma **kesinlikle yasaktır**.
- **Durum sınıfları:**
  - `LICENSE_REVIEW_REQUIRED`: Haklar veya yeniden dağıtım koşulları belirsiz.
  - `AUTH_REQUIRED`: Kimlik doğrulama/token gerekiyor (CDSE, CDS, NASA Earthdata).
  - `PURCHASE_REQUIRED`: Ücretli veya kurumsal satış/protokol gerekiyor (MTA, MGM MEVBİS). Kullanıcı adına satın alma yapılmaz.
  - `NO_TURKEY_COVERAGE`: Kaynak Türkiye'yi operasyonel olarak kapsamıyor (Copernicus EGMS). Ulusal kaynak olarak sunulamaz.
- **Açık alternatifler uyarısı:** NASA COOLR, Copernicus EMS veya bölgesel akademik envanterler, MTA/AFAD ulusal kurumsal envanterlerinin eksiksiz karşılığı değildir.

## 2. Ulusal ve Uluslararası Kaynak Sicili Özeti (19 Kaynak)

| Dataset ID | Sağlayıcı | Kapsam | Çözünürlük | Kimlik | Lisans Durumu | Edinim Durumu | Üretime Uygun? |
| --- | --- | --- | --- | :---: | --- | --- | :---: |
| `mta-national-landslide-inventory` | MTA | Türkiye (81 il) | 1:25.000 poligon | Evet | `PURCHASE_REQUIRED` | `PURCHASE_REQUIRED` | Hayır |
| `mta-turkey-geology-db` | MTA | Türkiye (81 il) | 1:100k–1:500k | Evet | `PURCHASE_REQUIRED` | `PURCHASE_REQUIRED` | Hayır |
| `mta-yerbilimleri-viewer` | MTA | Türkiye (web görünüm) | Görsel servis | Hayır | `LICENSE_REVIEW_REQUIRED` | `LICENSE_REVIEW_REQUIRED` | Hayır |
| `afad-disaster-inventories` | AFAD | Türkiye (81 il) | Nokta / idari | Evet | `LICENSE_REVIEW_REQUIRED` | `LICENSE_REVIEW_REQUIRED` | Hayır |
| `afad-aras-susceptibility` | AFAD / TUCBS | Türkiye (81 il) | İl / bölge | Evet | `LICENSE_REVIEW_REQUIRED` | `LICENSE_REVIEW_REQUIRED` | Hayır |
| `afad-irap-plans` | AFAD | Türkiye (81 il PDF) | İl özeti | Hayır | `LICENSE_REVIEW_REQUIRED` | `LICENSE_REVIEW_REQUIRED` | Hayır |
| `afad-marap` | AFAD | Yalnız Marmara | Bölge | Hayır | `LICENSE_REVIEW_REQUIRED` | `LICENSE_REVIEW_REQUIRED` | Hayır |
| `mgm-mevbis-stations` | MGM | Türkiye (istasyon) | Nokta | Evet | `PURCHASE_REQUIRED` | `PURCHASE_REQUIRED` | Hayır |
| `ibb-dezim-open-data` | İBB | Yalnız İstanbul | İlçe / mahalle | Hayır | `LICENSE_REVIEW_REQUIRED` | `LICENSE_REVIEW_REQUIRED` | Hayır |
| `academic-ebs-rainfall-inventory-2025` | Çömert et al. (2025) | Yalnız Doğu Karadeniz | Yüksek çöz. poligon | Hayır | `LICENSE_REVIEW_REQUIRED` | `LICENSE_REVIEW_REQUIRED` | Hayır (LS-2 teyit) |
| `academic-kahramanmaras-2023-coseismic-inventory` | Görüm et al. (2023/2026) | Yalnız DAFZ (2023) | Yüksek çöz. poligon | Hayır | `LICENSE_REVIEW_REQUIRED` | `LICENSE_REVIEW_REQUIRED` | Hayır (LS-2 teyit) |
| `nasa-coolr` | NASA GSFC | Küresel (kısmi TR) | Nokta (1–50 km hata) | Hayır | `OPEN_WITH_ATTRIBUTION` | `METADATA_PROBED_ONLY` | Hayır (LS-0 kapalı) |
| `nasa-glc` | NASA GSFC | Küresel (kısmi TR) | Nokta | Hayır | `OPEN_WITH_ATTRIBUTION` | `NOT_STARTED_LS0_POLICY` | Hayır |
| `nasa-landslide-reporter` | NASA GSFC | Küresel (kısmi TR) | Nokta | Hayır | `OPEN_WITH_ATTRIBUTION` | `NOT_STARTED_LS0_POLICY` | Hayır |
| `nasa-lhasa-v2` | NASA GES DISC | Küresel (TR dahil) | 1 km raster | Evet | `OPEN_WITH_ATTRIBUTION` | `AUTH_REQUIRED` | Hayır |
| `copernicus-ems-rapid-mapping` | Copernicus EMS | Küresel (aktivasyon) | VHR vektör | Hayır | `OPEN_WITH_ATTRIBUTION` | `METADATA_PROBED_ONLY` | Hayır |
| `copernicus-dem-glo30` | ESA / AWS Open Data | Türkiye tam (DSM) | ~30 m COG | Hayır | `OPEN_WITH_ATTRIBUTION` | `REUSED_FROM_CORE_PLATFORM` | **Evet** |
| `copernicus-egms` | Copernicus / EEA | **TÜRKİYE YOK** | InSAR PSI | Evet | `OPEN_WITH_ATTRIBUTION` | **`NO_TURKEY_COVERAGE`** | **Hayır** |
| `sentinel-1-sar` | ESA / CDSE | Türkiye tam | IW SLC ~5×20 m | Evet | `OPEN_WITH_ATTRIBUTION` | `AUTH_REQUIRED` | Hayır (token) |
| `sentinel-2-l2a` | ESA / CDSE | Türkiye tam | 10–60 m | Evet | `OPEN_WITH_ATTRIBUTION` | `AUTH_REQUIRED` | Hayır (token) |
| `landsat-c2-l2` | USGS / NASA | Türkiye tam | 30 m | Evet | `OPEN_VERIFIED` | `AUTH_REQUIRED` | Hayır (hesap) |
| `copernicus-era5-land` | ECMWF / CDS | Türkiye tam | 0,1° (~9 km), saatlik | Evet | `OPEN_WITH_ATTRIBUTION` | `AUTH_REQUIRED` | Hayır (PAT) |
| `nasa-gpm-imerg` | NASA GES DISC | Türkiye tam | 0,1°, 30 dk | Evet | `OPEN_WITH_ATTRIBUTION` | `AUTH_REQUIRED` | Hayır (token) |
| `esa-worldcover-2021` | ESA WorldCover | Türkiye tam (2021) | 10 m COG | Hayır | `OPEN_WITH_ATTRIBUTION` | `REUSED_FROM_CORE_PLATFORM` | **Evet** |
| `isric-soilgrids-v2` | ISRIC | Türkiye tam | 250 m WCS/GeoTIFF | Hayır | `OPEN_WITH_ATTRIBUTION` | `METADATA_PROBED_ONLY` | **Evet** |
| `hydrosheds-hydrobasins` | HydroSHEDS | Türkiye tam | 15 arc-sec | Hayır | `OPEN_WITH_ATTRIBUTION` | `METADATA_PROBED_ONLY` | **Evet** |
| `usgs-earthquake-catalog` | USGS | Türkiye dahil | Olay episantrı | Hayır | `OPEN_VERIFIED` | `REUSED_FROM_CORE_PLATFORM` | **Evet** |

*Not: Her kaynak için 24 zorunlu metadata alanı (DOI, geçerlilik, güncelleme sıklığı, indirme hacmi, kısıtlar ve kalite sınırları dahil) `source_registry.py` içinde tanımlı ve `GET /api/v1/landslide/sources` üzerinden okunabilir durumdadır.*

## 3. LS-0 Sınırlı Metadata Prob Kayıtları (15 Aralık 2026)

- **Bütçe uyumu:** CPU-only, tek iş parçacığı, tekil tavan ≤ 64 KiB, toplam harici transfer **`191.131 B` (`186,65 KiB`)** << `50 MiB` üst sınırı. Kalıcı ham veri arşivine **0 B** yazıldı.

| Hedef | URL | HTTP | Content-Type | Bayt | SHA-256 (ilk 16) | `retrieved_at` (UTC) | Sonuç |
| --- | --- | :---: | --- | ---: | --- | --- | --- |
| `soilgrids_wcs_caps` | `https://maps.isric.org/mapserv?map=/map/clay.map&SERVICE=WCS&REQUEST=GetCapabilities` | 200 | `text/xml; charset=UTF-8` | 12.503 | `ebb673cd78ce4373` | `2026-12-15T16:18:26Z` | `REACHABLE_METADATA` |
| `hydrosheds_basins` | `https://www.hydrosheds.org/products/hydrobasins` | 200 | `text/html; charset=utf-8` | 47.551 | `2f445a22939d08af` | `2026-12-15T16:18:28Z` | `REACHABLE_METADATA` |
| `copernicus_egms` | `https://egms.land.copernicus.eu/` | 200 | `text/html` | 65.536* | `9c892e5b5c8237c9` | `2026-12-15T16:18:29Z` | `REACHABLE_METADATA` (**TR kapsamı yok**) |
| `usgs_fdsn_version` | `https://earthquake.usgs.gov/fdsnws/event/1/version` | 200 | `text/plain;charset=UTF-8` | 5 | `6184643630b8a807` | `2026-12-15T16:18:29Z` | `REACHABLE_METADATA` |
| `nasa_landslides_root` | `https://gpm.nasa.gov/applications/landslides` | 200 | `text/html; charset=UTF-8` | 16.384* | `828135b9ef77d71d` | `2026-12-15T16:18:42Z` | `REACHABLE_METADATA` |
| `copernicus_ems_mapping` | `https://mapping.emergency.copernicus.eu/` | 200 | `text/html; charset=utf-8` | 16.384* | `f0708f5805e80444` | `2026-12-15T16:18:43Z` | `REACHABLE_METADATA` |
| `ibb_open_data` | `https://data.ibb.gov.tr/` | 200 | `text/html; charset=utf-8` | 16.384* | `0bdb7bd32efa71e1` | `2026-12-15T16:18:44Z` | `REACHABLE_METADATA` |
| `copernicus_dem_s3_tilelist` | `https://copernicus-dem-30m.s3.amazonaws.com/tileList.txt` | 200 | `text/plain` | 16.384* | `b6d8eefa8b6295e8` | `2026-12-15T16:18:45Z` | `REACHABLE_METADATA` |
| `mta_yerbilimleri` | `https://yerbilimleri.mta.gov.tr/Default.aspx` & `/anasayfa.aspx` | 404 | `text/html` | 0 | — | `2026-12-15T16:18:26Z` | `HTTP_ERROR_404` (veri yokluğu sayılmaz) |
| `afad_irap` | `https://www.afad.gov.tr/il-afet-risk-azaltma-planlari-irap` | — | — | 0 | — | `2026-12-15T16:18:26Z` | `SSL_CERTIFICATE_VERIFY_FAILED` (bilinen TLS zinciri) |

*\*Sınırlı okuma tavanında (16 KiB / 64 KiB) kesildi.*


---

## LS-2 Kontrollü Veri Edinimi ve Lisans Denetimi Güncellemesi (2026-12-15)

| Kaynak | Durum | Lisans / Checksum Kanıtı | Üretim Edinimi |
|---|---|---|---|
| **Zenodo `15017591`** (Çömert et al., 2025 — Doğu Karadeniz) | **EDİNİLDİ (Karantina)** | `CC BY 4.0`, `5.677.777 B`, MD5 `7f3f6f0b1aea228962df140f50408a97`, SHA-256 `bfb098e9b6b5059320ae76c45bbf198132d8cbfe5c8a1b6b643ff2254d39239c`, `8` epizot / `10.206` poligon + `10.206` eşleştirilmiş nokta | İzole PostGIS doğrulandı (kalıcı DB yazma yok) |
| **ISRIC SoilGrids 2.0 (250 m)** (Rize çekirdek pilotu) | **EDİNİLDİ (Pilot)** | `CC BY 4.0`, `24/24` GeoTIFF (`612.154 B`), `27.110/44.255` kara pikseli (`clay+sand+silt=100,00%`) | Pilot kalite doğrulandı; geoteknik parametre değildir |
| **NASA COOLR / GLC** (Türkiye altkümesi) | **`ACCESS_UNREACHABLE_BLOCKED`** | `maps.nccs.nasa.gov` DNS hata, eski Socrata `404`, CKAN timeout | Engelli; veri yokluğu olarak sunulmaz |
| **Kahramanmaraş (`18532071`, `17662343`)** | **`LICENSE_REVIEW_REQUIRED`** | Zenodo API `license: null`, Crossref `10.1038/s41597-026-08188-x` makale `CC BY 4.0`; ham dosya indirilmedi | `production_ingestion_eligible=false` |

---

## LS-3 / LS-3R + LS-4 Kontrollü Veri Edinimi Güncellemesi (2026-12-16)

| Kaynak | Kapsam / Aşama | Lisans / Checksum Kanıtı | Bilimsel Sınır ve Durum |
|---|---|---|---|
| **Copernicus DEM GLO-30 (DEM)** | LS-3 Rize pilotu (`2` pafta: `N40_00_E040_00`, `N41_00_E040_00`) | Copernicus DEM Lisansı (AWS Open Data), `42,52 MiB`, `2/2` ETag/MD5 + SHA-256 doğrulandı | DSM (çıplak zemin DTM değil); `EPSG:32637` `30 m` 17 COG üretildi |
| **Copernicus DEM GLO-30 WBM** | LS-3R Rize pilotu (`2` yardımcı `WBM.tif` paftası) | Copernicus DEM Lisansı (AWS Open Data), `112.609 B` (`0,11 MiB`), `2/2` ETag/MD5 + SHA-256 doğrulandı | Resmi su maskesi (`0=kara, 1=okyanus, 2=göl, 3=nehir`); SoilGrids `10.855` `verified_water` ve `6.290` `verified_land_zero_coded` ayrıştırıldı |
| **Open-Meteo Historical Weather (`models=era5`)** | LS-4 doğrulanmış `5` Doğu Karadeniz epizodu (`hopa_2015`, `persembe_2016`, `besikduzu_2016`, `kaptanpasa_2017`, `dogankent_2020`) | `CC BY 4.0` (ECMWF ERA5 `0,25°` saatlik), `258.741 B` (`0,25 MiB`), `5/5` SHA-256 manifestli, `%100` saatlik doluluk | Yeniden analiz ürünü (`is_station_observation=false`, `as_of_eligible=false`); `YEAR`-only `3` epizot (`hopa_2012`, `kaptanpasa_2015`, `of_2020`) bloklandı |
| **Open-Meteo (`models=era5_land` probu)** | LS-4 teknik uyumluluk probu (`5` epizot) | `258.737 B` (`0,25 MiB`), `precipitation` alanı `0/864` (`null`) döndü | Yalnız teknik tanı kaydı; ERA5 ile aynı ECMWF ailesi olduğundan bağımsız doğrulama sayılmaz |
| **MGM MEVBİS / NASA COOLR / Kahramanmaraş / MTA / AFAD / EGMS** | Değişmedi | Önceki engeller korundu (`PURCHASE_REQUIRED`, `ACCESS_UNREACHABLE_BLOCKED`, `LICENSE_REVIEW_REQUIRED`, `NO_TURKEY_COVERAGE`) | Bypass yapılmadı; izinsiz indirme `0 B` |
