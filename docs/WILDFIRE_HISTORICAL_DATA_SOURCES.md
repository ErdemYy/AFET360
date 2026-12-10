# AFET360 — Orman Yangını Tarihsel Veri Kaynakları, Lisans ve Kimlik Bilgisi Yönetişimi

- **İnceleme ve Doğrulama Tarihi:** 26 Kasım 2026
- **Kapsam:** Phase 4A çok yıllı orman yangını araştırma veri kaynakları (erişim doğrulaması ile lisans/saklama uygunluğu ayrı tutulur; HTTP 200 tek başına bilimsel saklama veya yeniden dağıtım izni değildir)

## 1. Kaynak ve Lisans Envanteri

| Kaynak / Ürün | Product ID & Sürüm | Erişim Yöntemi | Mekânsal & Zamansal Kapsam | Çözünürlük & Birimler | Lisans & Atıf | Saklama / İşleme / Dağıtım | Kimlik & Kota | Phase 4A Durumu |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **NASA FIRMS VIIRS Standard** | `VIIRS_SNPP_SP`, `VIIRS_NOAA20_SP`, `VIIRS_NOAA21_SP` (Collection 2) | Area CSV API (`MAP_KEY`) | Muğla güvenli bbox `27.1,36.2,29.8,37.65`; SNPP 2012-01+, NOAA-20 2018-04+, NOAA-21 2023-03+ (2026-08-31'e kadar) | 375 m nadir; K, MW, km, UTC | NASA EOSDIS Open Data Policy; NASA LANCE FIRMS atfı | Yerel araştırma saklama ve işleme izinli; ham arşivler Git dışı | Ücretsiz `MAP_KEY` (yerel `.env` mevcut); 5.000 transaction / 10 dk | **GERÇEK EDİNİLDİ** (2018–2025) |
| **NASA CMR / LAADS & LP DAAC** | `VNP03IMG` (v2), `VJ103IMG` (v2.1), `VJ203IMG` (v2.1), `CLDMSK_L2_VIIRS_*` (v1/v2), `VNP14IMG`/`VJ114IMG`/`VJ214IMG` (002) | CMR Public JSON (metadata) + Earthdata Cloud HTTPS (piksel) | Muğla swath geçişleri; 2022-06-22 ve 2024-06-22 pilotları | 375 m I-band / 750 m M-band; NetCDF-4 | NASA EOSDIS Open Data Policy | Metadata saklama izinli; piksel NetCDF indirme **Earthdata Login** ister | CMR: kimliksiz; Piksel: ücretsiz **NASA Earthdata Login** gerekli | Metadata: **GERÇEK EDİNİLDİ**; Piksel: **`BLOCKED_USER_ACTION`** |
| **Copernicus EFFIS** | `ms:modis.ba.poly` (WFS 1.0.0) | Kamu OGC WFS HTTPS | Avrupa/Akdeniz/Muğla yanmış alan poligonları | Poligon (ha, WGS84, UTC tarih) | AB Copernicus CC BY 4.0 | Bağımsız çapraz kontrol için izinli; bulut maskesi yerine kullanılmaz | Kimliksiz kamu WFS | **GERÇEK EDİNİLDİ** (156 poligon pilotu) |
| **Open-Meteo ERA5 Reanalysis** | `archive-api:era5` (ECMWF ERA5 0,25°) | Open-Meteo Archive HTTPS JSON | Muğla benzersiz 0,25° native grid noktaları; 2018–2025 saatlik UTC | 0,25° (~28 km), saatlik; °C, %, mm, hPa, km/h→m/s, m³/m³, W/m² | Veri CC BY 4.0; ücretsiz barındırılan servis ticari olmayan araştırma | Yerel araştırma saklama ve işleme izinli; ham arşiv Git dışı | Ücretsiz ticari olmayan; <10.000 çağrı/gün | **GERÇEK EDİNİLDİ** (2018–2025) |
| **Copernicus CDS ERA5 / ERA5-Land** | `reanalysis-era5-single-levels`, `reanalysis-era5-land` | CDS API (kişisel PAT + ürün koşulu kabulü) | Küresel; ERA5 0,25° (1940+), ERA5-Land 0,1° (1950+) | Saatlik NetCDF/GRIB | C3S ERA5 CC BY 4.0 | Doğrudan NetCDF erişimi CDS hesabı gerektirir | Ücretsiz **Copernicus CDS** hesabı + PAT gerekli | **`BLOCKED_USER_ACTION`** (alternatif Open-Meteo ERA5 ile çözüldü) |
| **Open-Meteo Historical Forecast & Previous Runs** | `historical-forecast-api`, `previous-runs-api` | HTTPS JSON | Muğla merkez pilotu; HF 2021–2025, PR 2024–2025 (24/48/72s) | ~9–13 km nominal, saatlik UTC | Veri CC BY 4.0; ücretsiz ticari olmayan | Pilot saklama izinli; `as_of_eligible=false` (yayın zamanı kanıtı yok) | Ücretsiz ticari olmayan; <10.000 çağrı/gün | **GERÇEK PİLOT EDİNİLDİ** (as-of kanıtı yok) |
| **ESA WorldCover 2021** | `ESA_WorldCover_10m_2021_v200` (`N36E027`) | AWS Open Data S3 anonim HTTPS COG | 3°×3° pafta (`36N–39N, 27E–30E`) — Muğla %100 kapsamı; referans yıl 2021 | 10 m kaynak → 20 m `EPSG:32635` nearest-neighbor; uint8 sınıflar | **CC BY 4.0** (ESA WorldCover consortium) | Yerel saklama, işleme ve atıfla kullanım izinli; ham raster Git dışı | Kimliksiz anonim HTTPS | **GERÇEK EDİNİLDİ** (93,39 MiB COG + 1.042 hücre özeti + kara/deniz maskesi) |
| **NASA VIIRS/MODIS NDVI/EVI** | `VNP13A1` (002, 500 m, 16g), `MOD13Q1` (061, 250 m, 16g) | CMR Public JSON + LP DAAC HTTPS | Muğla `h20v05` paftası; 2000+/2012+ | 250–500 m, 16 günlük bileşik HDF5/HDF4 | NASA EOSDIS Open Data Policy | Metadata izinli; piksel indirme Earthdata Login ister | Ücretsiz **NASA Earthdata Login** gerekli | Metadata: **FİZİBİLİTE DOĞRULANDI**; Piksel: **`BLOCKED_USER_ACTION`** |
| **Copernicus DEM GLO-30** | Phase 3C kabul edilmiş 6 pafta + 4 COG | Yerel kabul edilmiş varlık | Muğla AOI v1, `EPSG:32635`, 30 m DSM (`EGM2008`, 2011–2015) | 30 m; 1.042 grid özeti | Copernicus DEM GLO-30 açık lisans | Phase 3C'de doğrulandı ve korundu | Anonim (mevcut) | **KORUNDU (Phase 3C)** |

## 2. Kullanıcı Hesap ve Kimlik Bilgisi Gereksinimleri (Türkçe Rehber)

> **Güvenlik uyarısı:** Parola, API anahtarı veya bearer token bilgisini **asla sohbet penceresine yapıştırmayın** ve Git'e eklemeyin. Tüm kimlik bilgileri yalnızca yerel `.env` dosyasında saklanır.

### A. NASA Earthdata Login (Piksel Düzeyi VIIRS Bulut/Yangın Maskesi ve NDVI/EVI İçin)
- **Resmî kayıt bağlantısı:** https://urs.earthdata.nasa.gov/users/new
- **Hesabın amacı:** NASA LAADS DAAC ve LP DAAC korumalı bulut uç noktalarından (`HTTP 302 -> urs.earthdata.nasa.gov`) piksel düzeyi NetCDF/HDF5 granüllerinin indirilmesi.
- **Gerekli ürünler:** `CLDMSK_L2_VIIRS_SNPP`, `CLDMSK_L2_VIIRS_NOAA20`, `CLDMSK_L2_VIIRS_NOAA21`, `VNP03IMG`/`VJ103IMG`/`VJ203IMG`, `VNP14IMG`/`VJ114IMG`/`VJ214IMG`, `VNP13A1`/`MOD13Q1`.
- **Ücretsiz erişim koşulu:** Akademik ve araştırma amaçlı tamamen ücretsizdir.
- **Gerekli kullanıcı işlemi:** Hesap oluşturulduktan sonra profil sayfasında *"Generate Token"* bölümünden bir Earthdata Bearer Token üretilir ve LAADS/LP DAAC uygulama yetkilendirmesi onaylanır.
- **Güvenli saklama yöntemi:** Üretilen token yalnızca yerel `.env` dosyasındaki `NASA_EARTHDATA_TOKEN=` satırına yazılır.

### B. Copernicus Climate Data Store — CDS (İsteğe Bağlı: Doğrudan 0,1° ERA5-Land NetCDF İçin)
- **Resmî kayıt bağlantısı:** https://cds.climate.copernicus.eu/
- **Hesabın amacı:** Open-Meteo ERA5 (0,25°) arşivine ek olarak, daha ince 0,1° (~9 km) karasal çözünürlükte tüm değişkenleri (yağış, rüzgâr, basınç, güneş radyasyonu dahil) içeren doğrudan `reanalysis-era5-land` NetCDF indirmesi.
- **Gerekli ürünler:** `reanalysis-era5-land` (ve gerekirse `reanalysis-era5-single-levels`).
- **Ücretsiz erişim koşulu:** Copernicus C3S kullanıcı hesabı ve veri seti lisans koşulu (CC BY 4.0) onayı ile ücretsizdir.
- **Gerekli kullanıcı işlemi:** Hesap açılır, ilgili veri setinin sayfasında *"Terms of Use"* kabul edilir ve kişisel erişim token'ı (PAT) alınır.
- **Güvenli saklama yöntemi:** Token yalnızca yerel `.env` dosyasındaki `COPERNICUS_CDS_TOKEN=` alanına veya yerel `~/.cdsapirc` dosyasına yazılır (Git ve Graphify dışıdır).

### C. Mevcut NASA FIRMS `MAP_KEY`
- Yerel `.env` içinde yapılandırılmıştır (`configured=True`). Hiçbir log, manifest veya raporda açık anahtar yer almaz; tüm URL'ler `/[REDACTED]/` ile maskelenir.
