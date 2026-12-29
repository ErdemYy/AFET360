# AFET360 — MODEL-00 Kaynak ve Lisans Boşluğu Raporu

**Tarih:** 29 Aralık 2026  
**Politika:** Fail-closed lisans allowlist (`APPROVED_OPEN`, `RESEARCH_ONLY`). Engelli, ücretli, yeniden dağıtımı yasak veya kimlik doğrulaması bekleyen hiçbir kaynak atlatılmaz.

---

## 1. Kısıtlı / Engelli Kurumsal ve Uluslararası Kaynaklar

| Kaynak | İlgili Afetler | Mevcut Durum | Engel / Lisans Nedeni | Etkilenen Ürünler | Yasal / Teknik Çözüm Yolu |
| --- | --- | --- | --- | --- | --- |
| **AFAD (Deprem / TABB / Heyelan / Çığ)** | Deprem, Heyelan, Çığ, Sel | `LICENSE_OR_ACCESS_BLOCKED` | Kalıcı saklama, yeniden dağıtım ve API kullanım protokolü açık değil | `EQ-P1/P6`, `LS-P2`, `AV-P2/P4`, `FL-P1` | Resmî akademik/kurumsal veri paylaşım protokolü; açık uluslararası alternatiflerle araştırma |
| **KOERI / RETMC** | Deprem, Tsunami | `LICENSE_OR_ACCESS_BLOCKED` | Katalog/SEEDLink/erken uyarı yeniden dağıtım kısıtı | `EQ-P1/P6`, `TS-P4` | Yalnız resmî bağlantı referansı; araştırma için USGS/EMSC/ISC/IOC |
| **MGM (İstasyon, Radar, Şiddetli Hava, Kar)** | Meteoroloji, Sel, Heyelan, Çığ, Orman Yangını | `LICENSE_OR_ACCESS_BLOCKED` | Açık makine-okunur ham API yok; toplu PDF özetleri olay tablosu değildir | `MET-P1..P5`, `AV-P3`, `LS-P3` | Ulusal araştırma için ERA5/ERA5-Land + NOAA GHCN/ISD + GFS/GEFS; resmî uyarı ayrı |
| **DSİ & SYGM** | Sel ve Taşkın, Kuraklık | `LICENSE_OR_ACCESS_BLOCKED` | Akım gözlem istasyonları, baraj verisi ve resmî 25 havza geometrisi açık API'de değil | `FL-P2/P3/P4`, `DR-P4` | Araştırma için HydroBASINS + GloFAS v4 reanalysis + JRC GSW |
| **DFO Global Flood Records** | Sel ve Taşkın | `QUARANTINE_LICENSE` (`61` TR kaydı) | `LICENSE_REVIEW_REQUIRED` — yeniden dağıtım / kullanım çelişkisi | `FL-P1` | Karantinada tutulur; yerine CEMS Rapid Mapping (CC-BY-4.0) + açık uydu izleri |
| **MTA (1:25.000 Jeoloji / Diri Fay / Heyelan)** | Heyelan, Deprem | `PURCHASE_REQUIRED` | Ücretli/tescilli veri | `LS-P1/P2`, `EQ-P3` | Açık alternatif: GEM GAF-DB (`CC-BY-SA-4.0`), GLiM açık litoloji |
| **OGM (Orman Yangını Envanteri / Yanıcı Madde)** | Orman Yangını | `LICENSE_OR_ACCESS_BLOCKED` | Resmî yer-doğrulamalı yangın poligonları açık API'de değil | `WF-P1/P2/P3` | Araştırma için NASA VIIRS + CORINE/WorldCover + EFFIS |
| **ESWD (European Severe Weather Database)** | Meteoroloji | `LICENSE_OR_ACCESS_BLOCKED` | Ticari/araştırma kullanım izni ve akademik anlaşma gerektirir | `MET-P3` | Akademik araştırma başvurusu yapılana kadar fail-closed |
| **CAMS ADS (Atmosferik Toz / Aerosol)** | Meteoroloji | `AUTH_REQUIRED` (`METADATA_ONLY`) | Ayrı ADS API kimlik doğrulaması ve kullanıcı onayı gerekir | `MET-P4` | Kullanıcı onayıyla ücretsiz CAMS ADS hesabı |
| **NASA FIRMS (`MAP_KEY`)** | Orman Yangını | `AUTH_REQUIRED` | Kullanıcı onaylı `MAP_KEY` gerektirir | `WF-P3` | Kullanıcı açık onayıyla salt okunur canlı izleme |
| **TÜİK (81 İl Tarım Verimi)** | Kuraklık | `NOT_ACQUIRED` | Açık web tabloları mevcut; standart API/CSV derlemesi yapılmadı | `DR-P4` | Kullanıcı onayıyla açık TÜİK il tahıl tabloları derlemesi |
| **Kıyı LiDAR DTM & Ulusal Dikey Datum Ağı** | Tsunami, Sel | `PHYSICAL_INPUTS_INSUFFICIENT` | HGM/kurumsal veri; açık küresel veride yok | `TS-P3`, `FL-P3` | Açık kaynakla üretilemez; kurumsal iş birliği olmadan `BLOCKED` kalır |

---

## 2. Açık ve Doğrulanmış Lisanslı Kaynaklar (Güvenle Kullanılabilir)

- **Copernicus CDS (ERA5 / ERA5-Land / C3S SEAS5):** `CC-BY-4.0` / Copernicus License — ulusal kuraklık ve meteorolojinin temel direği.
- **Copernicus DEM GLO-30 & ESA WorldCover:** Copernicus Open License / `CC-BY-4.0`.
- **NOAA (GHCN-Daily, ISD, GFS, GEFS, NCEI Tsunami):** US Public Domain.
- **USGS ComCat, NASA MODIS C6.1, NASA VIIRS, WorldPop, Open-Meteo (CC-BY-4.0), HydroSHEDS, GEM GAF-DB (CC-BY-SA-4.0), EFEHR ESHM20 (CC-BY-4.0), GEBCO, EMODnet (CC-BY-4.0), UNESCO IOC SLSMF, Zenodo 15017591 (CC-BY-4.0), World Bank WDI (CC-BY-4.0), CEMS Rapid Mapping (CC-BY-4.0).**
