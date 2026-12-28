# AFET360 — Tsunami Veri Kaynakları Kayıt Defteri (`TSUNAMI_DATA_SOURCE_REGISTRY.md`)

**Doğrulama Tarihi (UTC):** `2026-12-28T10:27:32Z` – `2026-12-28T10:31:00Z`
**Toplam Metadata Prob Transferi:** `7.217 B` (`7,05 KiB` ≤ `20 MiB` bütçe; TLS `verify=True` her istekte zorunlu)
**Kural:** Portalın erişilebilir olması veri edinildiği anlamına gelmez. Yetki engeli, TLS hatası veya lisans belirsizliğinde **fail-closed** çalışılır.

| # | source_id | Kategori | Resmî URL | API/Servis Durumu | Lisans & Yeniden Dağıtım | Kimlik Doğrulama | Edinim Durumu |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `noaa_ncei_global_historical_tsunami_db` | HISTORICAL_TSUNAMI | https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/tsunamis/events | HTTP 200 JSON (7.030 B) | Public Domain (atıfla yeniden dağıtım izinli) | NONE | `NOT_ACQUIRED_TS0_PORTAL_VERIFIED` |
| 2 | `unesco_ioc_neamtws_docs` | HISTORICAL_TSUNAMI | https://www.ioc-tsunami.org/ | HTTP 200 HEAD | UNESCO Open / CC-BY-SA 3.0 IGO | NONE | `NOT_ACQUIRED_TS0_PORTAL_VERIFIED` |
| 3 | `koeri_bdtim_tsunami_research` | HISTORICAL_TSUNAMI | http://www.koeri.boun.edu.tr/sismo/2/en/ | HTTP 200 HEAD (non-HTTPS) | Kurumsal kısıtlı (yeniden dağıtım izinsiz yasak) | INSTITUTIONAL_PROTOCOL | `NOT_ACQUIRED_TS0_LICENSE_REVIEW_REQUIRED` |
| 4 | `afad_tsunami_and_disaster_portal` | HISTORICAL_TSUNAMI | https://www.afad.gov.tr/ | TLS_VERIFY_FAILED (fail-closed) | Kurumsal kısıtlı | INSTITUTIONAL_PROTOCOL | `NOT_ACQUIRED_TS0_ENDPOINT_ERROR_FAIL_CLOSED` |
| 5 | `academic_turkiye_med_tsunami_catalogs` | HISTORICAL_TSUNAMI | https://doi.org/10.5194/nhess-11-273-2011 | Makale bazlı lisans denetimi gerekli | Değişken (NHESS CC-BY / diğerleri izinli) | NONE | `NOT_ACQUIRED_TS0_LICENSE_REVIEW_REQUIRED` |
| 6 | `afad_earthquake_catalog_api` | EARTHQUAKE | https://deprem.afad.gov.tr/apiv2/event/filter | HTTP 200 JSON (2 B) | Kurumsal kısıtlı (Phase 2D politikası) | INSTITUTIONAL_PROTOCOL | `NOT_ACQUIRED_TS0_LICENSE_REVIEW_REQUIRED` |
| 7 | `usgs_comcat_fdsn` | EARTHQUAKE | https://earthquake.usgs.gov/fdsnws/event/1/ | HTTP 200 TEXT (5 B) | US Public Domain (`catalog=us, net=us`) | NONE | `REUSED_READONLY_FROM_AFET360` |
| 8 | `isc_bulletin_fdsn` | EARTHQUAKE | https://www.isc.ac.uk/fdsnws/event/1/ | HTTP 200 TEXT (6 B) | ISC Open / CC-BY-SA | NONE | `NOT_ACQUIRED_TS0_PORTAL_VERIFIED` |
| 9 | `global_cmt_catalog` | EARTHQUAKE | https://www.globalcmt.org/ | HTTP 200 HEAD | Açık bilimsel katalog (atıf zorunlu) | NONE | `NOT_ACQUIRED_TS0_PORTAL_VERIFIED` |
| 10 | `gebco_gridded_bathymetry` | BATHYMETRY | https://www.gebco.net/data_and_products/gridded_bathymetry_data/ | HTTP 200 HEAD | Public Domain / GEBCO atıflı | NONE | `NOT_ACQUIRED_TS0_PORTAL_VERIFIED` |
| 11 | `emodnet_bathymetry` | BATHYMETRY | https://emodnet.ec.europa.eu/en/bathymetry | HTTP 200 HEAD | CC-BY-4.0 | NONE | `NOT_ACQUIRED_TS0_PORTAL_VERIFIED` |
| 12 | `noaa_etopo_2022` | BATHYMETRY | https://www.ncei.noaa.gov/products/etopo-global-relief-model | HTTP 200 HEAD | US Public Domain | NONE | `NOT_ACQUIRED_TS0_PORTAL_VERIFIED` |
| 13 | `copernicus_dem_glo30_coastal` | BATHYMETRY | https://copernicus-dem-30m.s3.amazonaws.com/readme.html | HTTP 200 HEAD | Copernicus DEM Açık Lisans | NONE | `PARTIAL_PILOT_REUSED_LOCAL` (Muğla 6 + Rize 2) |
| 14 | `ioc_sea_level_station_monitoring` | SEA_LEVEL | https://www.ioc-sealevelmonitoring.org/service.php?query=stationlist&showall=all | HTTP 200 HEAD JSON | IOC Open (istasyon sağlayıcı şartlı) | NONE | `NOT_ACQUIRED_TS0_PORTAL_VERIFIED` |
| 15 | `noaa_dart_tsunameter_network` | SEA_LEVEL | https://www.ndbc.noaa.gov/dart.shtml | HTTP 404 (fail-closed; Akdeniz'de 0 şamandıra) | US Public Domain | NONE | `NOT_ACQUIRED_TS0_ENDPOINT_ERROR_FAIL_CLOSED` |
| 16 | `psmsl_tide_gauges` | SEA_LEVEL | https://psmsl.org/data/obtaining/ | HTTP 200 HEAD | Açık bilimsel veri (PSMSL atıflı) | NONE | `NOT_ACQUIRED_TS0_PORTAL_VERIFIED` |
| 17 | `uhslc_sea_level_center` | SEA_LEVEL | https://uhslc.soest.hawaii.edu/data/ | HTTP 200 HEAD | Açık bilimsel veri (UHSLC atıflı) | NONE | `NOT_ACQUIRED_TS0_PORTAL_VERIFIED` |
| 18 | `hgm_tudes_turkish_tide_gauges` | SEA_LEVEL | https://tudes.harita.gov.tr/ | HTTP 200 HEAD (yalnız portal) | Kurumsal kısıtlı (HGM izni gerekli) | INSTITUTIONAL_PROTOCOL | `NOT_ACQUIRED_TS0_LICENSE_REVIEW_REQUIRED` |
| 19 | `copernicus_marine_service` | SEA_LEVEL | https://data.marine.copernicus.eu/products | HTTP 200 HEAD (hesap gerekli) | Copernicus Açık Lisans (kayıt zorunlu) | FREE_ACCOUNT_REQUIRED | `NOT_ACQUIRED_TS0_AUTH_OR_TERMS_REQUIRED` |
| 20 | `openstreetmap_coastal_exposure` | EXPOSURE | https://overpass-api.de/api/status | HTTP 200 TEXT (174 B) | ODbL 1.0 (Share-Alike zorunlu) | NONE | `PARTIAL_PILOT_REUSED_LOCAL` |
| 21 | `worldpop_coastal_population` | EXPOSURE | https://hub.worldpop.org/ | HTTP 200 HEAD | CC-BY-4.0 | NONE | `REUSED_READONLY_FROM_AFET360` (19,56 MiB yerel) |
| 22 | `ghsl_jrc_settlements` | EXPOSURE | https://human-settlement.emergency.copernicus.eu/ | HTTP 200 HEAD | CC-BY-4.0 | NONE | `NOT_ACQUIRED_TS0_PORTAL_VERIFIED` |
| 23 | `esa_worldcover_coastal_roughness` | EXPOSURE | https://esa-worldcover.org/en | TLS_VERIFY_FAILED (portal fail-closed; yerel COG mevcut) | CC-BY-4.0 | NONE | `PARTIAL_PILOT_REUSED_LOCAL` |

Tüm ayrıntılı alanlar (coğrafi kapsam, zamansal kapsam, native çözünürlük, tahmini boyut, bilimsel sınırlamalar ve `is_tsunami_source_eligible_for_acquisition` kapısı) `apps/api/afet360_api/tsunami/source_registry.py` içinde tanımlıdır.
