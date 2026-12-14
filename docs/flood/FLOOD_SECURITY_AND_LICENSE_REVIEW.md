# AFET360 — Sel ve Taşkın Güvenlik ve Lisans İncelemesi

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**Bağlı Politika:** [Güvenlik Modeli](../SECURITY_MODEL.md) · [Güvenlik Denetimi](../SECURITY_AUDIT.md) · [Kalite Kapıları](../QUALITY_GATES.md)

---

## 1. Tehdit Modeli ve Güvenlik Kontrolleri

| # | Risk Alanı | Sel Modülüne Özgü Tehdit | Zorunlu Önlem (Fail-Closed) |
| --- | --- | --- | --- |
| 1 | **SSRF ve Harici URL İzin Listesi** | STAC/COG veya WCS URL'lerinin iç ağa yönlendirilmesi | Yalnızca onaylı sağlayıcı alan adları (host allowlist), özel IP/metadata engeli, yönlendirmelerde host doğrulaması |
| 2 | **TLS Doğrulaması** | AFAD, ECMWF ve GRDC'de ölçülen sertifika zinciri hataları; MERIT Hydro'nun HTTP-only olması | `verify=True` asla kapatılmaz; sertifika hatası veren veya HTTP-only kaynaklar otomatik üretime alınmaz, açık engel olarak raporlanır |
| 3 | **Sır ve Kimlik Yönetimi** | CDS, EWDS, Earthdata, CDSE API anahtarlarının Git veya Graphify'a sızması | Yalnızca `.env` / yerel kullanıcı profili; Gitleaks zorunlu kapısı; loglarda tam redaction |
| 4 | **Kısıtlı Kurumsal Veriler** | MGM, DSİ, AFAD, GRDC verilerinin izinsiz kazınması veya paylaşılması | Scraping ve kimlik atlatma kesinlikle yasak; yalnız kurumsal protokolle ve yerel karantinada işleme |
| 5 | **Arşiv / ZIP Yol Aşımı & Sıkıştırma Bombası** | CEMS/HydroSHEDS ZIP/tar paketlerinde `../` path traversal veya aşırı genişleyen sıkıştırma | Çıkarmadan önce her üyenin normalize yol kontrolü ve toplam açılmış boyut üst sınırı (hard cap <= 2 GiB) |
| 6 | **Güvensiz Raster / Coğrafi Dosya İşleme** | Zararlı GDAL VRT, aşırı boyutlu GeoTIFF veya bozuk Shapefile ile bellek tükenmesi | GDAL ağ/VRT zinciri kısıtlı (`GDAL_DISABLE_READDIR_ON_OPEN=EMPTY_DIR`), piksel/boyut üst sınırı, SHA-256 doğrulama |
| 7 | **Veritabanı Sorgu ve Kaynak Tüketimi** | Tüm Türkiye'yi kapsayan sınırsız `bbox` veya MVT sorgusu | Maksimum `bbox` alanı, `limit <= 200`, PostgreSQL `statement_timeout`, `afet360_app` yalnız `SELECT` |
| 8 | **Veri Zehirlenmesi ve Köken Sahteciliği** | Değiştirilmiş manifest veya sahte olay/etiket kaydı | İndirilen her dosyada SHA-256 özeti, değişmez (append-only) `ProvenanceRecord`, karantina doğrulama kapısı |

---

## 2. Lisans ve Yeniden Dağıtım Matrisi

| Lisans Sınıfı | İlgili Veri Setleri | Akademik Araştırma | Yeniden Dağıtım / Kamusal Yayın |
| --- | --- | --- | --- |
| **Public Domain / NASA Open** | NOAA GFS, GPM IMERG, CHIRPS | İzinli | İzinli (atıfla) |
| **CC BY 4.0 / Copernicus Open** | ERA5-Land, GloFAS, Sentinel-1/2, GFM, CEMS, JRC GSW, DEM GLO-30, WorldCover, SoilGrids, WorldPop, GHSL, GFD, Open-Meteo | İzinli | Atıfla izinli (kaynak koşullarını koruyarak) |
| **ODbL 1.0 (Share-Alike)** | OpenStreetMap (Geofabrik Türkiye) | İzinli | Türetilmiş veritabanı paylaşımında ODbL uyumu şart |
| **CC BY-NC 4.0 / Akademik Kısıtlı** | **MERIT Hydro / MERIT DEM**, **HydroSHEDS** | İzinli | **TİCARİ KULLANIM YASAK / YENİDEN DAĞITIM İNCELEMESİ GEREKLİ** |
| **Kurumsal / Kapalı** | **DSİ AGİ, MGM, AFAD TABB, GRDC** | Protokole tabi | **YASAK (açık kurumsal izin olmadan)** |

---

## 3. Bilinen Önceden Mevcut Bağımlılık Güvenliği Notu (`main` Tabanı)

Bu izole dal `main` (`01c7b99b243de47cac9e4471cf4b19e30781a492`) üzerinden açılmıştır. `main` dalındaki `pnpm-workspace.yaml` dosyası henüz `PR #6` (`1e1ebc86`) içinde kapatılan `cross-spawn@7.0.6` ve `minimatch@11.0.9` (`apps/web` `devDependencies` / `eslint` zinciri) override'larını içermemektedir.

FL-0 kuralı gereği (Bölüm 21 ve 24):
- Ortak bağımlılık dosyalarına (`package.json`, `pnpm-workspace.yaml`, `pnpm-lock.yaml`) açık onay olmadan dokunulmamıştır.
- `pnpm-audit` bulgusu önceden mevcut taban hatası (preexisting baseline finding) olarak açıkça raporlanır ve sessizce atlanmaz.
