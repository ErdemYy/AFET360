# AFET360 — Mevcut Modül Verilerinin ve Kodunun Yeniden Kullanım Envanteri

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**Yöntem:** Mevcut `main` (`01c7b99b`), `AFET360` (Wildfire WF-4A) ve `AFET360-Earthquake` (EQ-9) sözleşmelerinin **salt okunur** denetimi. Hiçbir mevcut veri seti kopyalanmamış ve hiçbir mevcut arşiv değiştirilmemiştir.

---

## 1. Yeniden Kullanım Sınıflandırma Matrisi

| Varlık / Bileşen | Kaynak Modül | Yeniden Kullanım Sınıfı | Ayrıntılı Teknik Değerlendirme |
| --- | --- | --- | --- |
| `afet360_api.science` (`SourceDataset`, `SourceRevision`, `ProvenanceRecord`, `IngestionRecord`, `ObservationCoverage`, `UtcTime`) | Core Platform (`main`) | **DOĞRUDAN YENİDEN KULLANILABİLİR KOD** | Tüm AFET360 modülleri için ortak köken, zaman bütünlüğü ve append-only lineage altyapısı. |
| `afet360_api.operational` (`ProviderHttpClient`, SSRF/allowlist, job queue, readiness) | Core Platform (`main`) | **DOĞRUDAN YENİDEN KULLANILABİLİR KOD** | Harici sağlayıcı erişimi, TLS doğrulaması, hız sınırı ve idempotent kuyruk desenleri. |
| `afet360_api.terrain` (`download.py`, `processing.py`, `sampling.py`, `zonal.py`) | Phase 3C (`main`) | **DOĞRUDAN YENİDEN KULLANILABİLİR KOD (ÇÖZÜNÜRLÜK/CRS GENİŞLETMESİYLE)** | Copernicus DEM GLO-30 indirme, COG doğrulama, eğim/bakı türetme mantığı doğrudan uyarlanabilir; ancak `EPSG:32635` (Muğla) sabitliği 4 UTM dilimi + `EPSG:3035` destekleyecek biçimde genelleştirilmelidir. |
| `afet360_api.wildfire` (`cds_client.py`, `gfs_pilot.py`, `manifests.py`, `package_runner.py`) | Wildfire PR #6 (ayrı dal) | **GELECEKTE ORTAKLAŞTIRILACAK KOD DESENİ** | CDS 5-grup maliyet sınırı, GFS `.idx` byte-range okuma, SHA-256 manifest ve checkpoint desenleri mükemmeldir; ancak PR #6 henüz `main`'e birleşmediğinden FL-0'da kopyalanmaz, ortak tasarım kuralı olarak referans alınır. |
| **Muğla Copernicus DEM GLO-30 (6 pafta, 30 m)** | Phase 3C (`.local/terrain/`) | **YALNIZ ÖRTÜŞEN BÖLGEDE YENİDEN KULLANILABİLİR** | Yalnız Batı Akdeniz / Muğla pilot alt havzasında geçerlidir. Ulusal kapsam için ek ~99 pafta gerekir. |
| **Muğla ESA WorldCover 2021 (`N36E027`, 10 m)** | Wildfire WF-4A | **YALNIZ ÖRTÜŞEN BÖLGEDE YENİDEN KULLANILABİLİR** | Yalnız Muğla çevresini kapsar; Türkiye geneli için ~18 pafta gerekir. |
| **Muğla CDS ERA5-Land (2021–2025, 73 ay)** | Wildfire WF-4A | **YALNIZ ÖRTÜŞEN BÖLGEDE + EKSİK DEĞİŞKEN** | Muğla bbox ile sınırlıdır; taşkın için kritik `surface_runoff`, `sub_surface_runoff` ve `snowmelt` değişkenleri ile tüm Türkiye kapsamı ayrıca edinilmelidir. |
| **Muğla Open-Meteo ERA5 & NOAA GFS (`pkg-01/02`)** | Wildfire WF-4A | **YENİ COĞRAFİ KAPSAM GEREKTİRİR** | Muğla 47 native pikseli / 96 GFS hücresiyle sınırlıdır; ulusal havza kapsamı sunmaz. |
| **Muğla VIIRS Termal / NDVI (`VNP13A1`) / EFFIS** | Wildfire WF-4A | **TAŞKIN ARAŞTIRMASI İÇİN UYGUN DEĞİL (VNP13A1 opsiyonel)** | Termal yangın noktaları ve yanmış alan poligonları taşkın modeli için birincil girdi değildir (yalnız gelecekte Modül 09 zincirleme yangın-sonrası ani sel araştırmasında kullanılabilir). |
| **Muğla 10 km / 5 km Grid (`EPSG:32635`)** | Phase 3A (`main`) | **ÇÖZÜNÜRLÜK VE GEOMETRİ DEĞİŞİKLİĞİ GEREKTİRİR** | Taşkın modellemesi 10 km kare grid yerine hidrolojik havza/alt havza + 30–90 m arazi/akış ağına dayanmalıdır. |
| **Earthquake Katalog / ESHM20 (EQ-9)** | Earthquake PR #7 | **TAŞKIN İÇİN UYGUN DEĞİL (MİMARİ REFERANS)** | Veri doğrudan kullanılmaz; ancak EQ-0..EQ-9'un izole modül, sözleşme ve Codex handoff mimarisi örnek alınır. |

---

## 2. Gelecekteki Ortak Veri Katmanı Mimarisi (Erken Refactoring Yapmadan)

Mevcut yangın ve deprem modüllerine **dokunmadan**, gelecekteki platform entegrasyon fazında (Modül 01–03 birleştirilirken) aşağıdaki ortak paketlerin çıkarılması önerilir:
- `afet360_api.shared.meteorology`: CDS ERA5-Land, Open-Meteo ve NOAA GFS byte-range istemcilerinin tek ulusal önbellekte paylaşılması.
- `afet360_api.shared.terrain`: Copernicus DEM GLO-30 ve ESA WorldCover 2021 ulusal COG kataloğu.
- `afet360_api.shared.provenance`: Mevcut `afet360_api.science` manifest ve köken motorunun tüm 10 afet modülünde ortak kullanımı.

> **Sınır:** Bölgesel Muğla arşivi hiçbir zaman "ulusal erişilebilirlik" olarak sunulmaz; worktree'ler arasında büyük veri kopyalaması yapılmaz.
