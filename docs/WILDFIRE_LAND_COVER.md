# AFET360 — Phase 4A.4 Arazi Örtüsü, Kara/Deniz Maskesi, NDVI/EVI ve Topografya

- **Tarih:** 26 Kasım 2026
- **Analiz CRS:** `EPSG:32635` · **AOI:** Muğla Research AOI v1 (`229` primary 10 km + `813` sensitivity 5 km hücre)

## 1. ESA WorldCover 2021 `v200` Gerçek Edinimi

- **Kaynak ürün:** `ESA_WorldCover_10m_2021_v200` (`N36E027` 3°×3° COG paftası — `36°N–39°N, 27°E–30°E`, Muğla AOI v1'i %100 kapsar).
- **Lisans & Atıf:** **CC BY 4.0** — *© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium.*
- **Erişim & Doğrulama:** AWS Open Data public S3 üzerinden anonim HTTPS streaming indirme (`93,39 MiB`), TIFF magic-byte (`II*\x00`) ve SHA-256 doğrulaması.
- **Kategorik Yeniden Örnekleme Kuralı:** Arazi örtüsü sınıf kodları (`10..100`, `0=NoData`) kesinlikle **en yakın komşu (`Resampling.nearest`)** ile `EPSG:32635` (20 m) analiz ızgarasına dönüştürülmüştür; bilinear/cubic enterpolasyon kesinlikle kullanılmamıştır.
- **Üretilen bağımsız sürümlü varlıklar (Git ve Graphify dışı `.local/research/wildfire/`):**
  - Ham pafta: `.local/research/wildfire/raw/worldcover/ESA_WorldCover_10m_2021_v200_N36E027_Map.tif`
  - İşlenmiş raster: `.local/research/wildfire/processed/land_cover/worldcover_2021_v200_mugla_32635.tif`
  - Grid istatistikleri: `.local/research/wildfire/processed/land_cover/worldcover_2021_grid_summaries.json` (**229 primary + 813 sensitivity = 1.042 hücre**; `is_training_feature_matrix: false`)
  - Değişmez manifestler: `.local/research/wildfire/manifests/esa_worldcover_2021_manifest.json` ve `land_sea_mask_candidate_manifest.json`

## 2. Arazi Örtüsü Sınıfları ve Bilimsel Sınırlar

- Korunan resmî WorldCover lejandı: `10` Orman/Ağaç örtüsü (`forest`), `20` Çalılık (`shrubland`), `30` Otlak (`grassland`), `40` Tarım (`cropland`), `50` Yapılaşma (`built_up`), `60` Çıplak/seyrek (`bare_ground`), `70` Kar/buz (`snow_ice`), `80` Kalıcı su (`water`), `90` Sulak alan (`wetland`), `95` Mangrov (`mangroves`), `100` Yosun/liken (`moss_lichen`).
- **Bilimsel sınırlar:**
  - Arazi örtüsü yüzdeleri doğrudan **fiziksel yakıt yükü** veya **yakıt nemi** değildir; kaynakta bulunmayan yakıt modeli sınıfları uydurulmaz.
  - **Zamansal uygunluk:** 2021 referans yılına ait (Ekim 2022 yayını) WorldCover haritası, **2018–2021 dönemleri için `as_of_eligible` özellik olarak kullanılamaz** (ör. 2021 büyük Muğla yangınlarının sonrası örtüyü yansıtabilir). Bu kısıtlama manifestte ve protokolde kilitlidir.
  - Üretilen özetler bağımsız arazi örtüsü istatistiğidir; nihai eğitim feature matrix değildir.

## 3. Ayrı Sürümlü Kara/Deniz Maskesi Adayı (`v1.0-worldcover-2021`)

- **Amaç:** Muğla AOI v1 kıyı/deniz hücrelerini şeffaf biçimde ayırt etmek; mevcut AOI ve 229/813 grid hücreleri yeniden oluşturulmaz.
- **Kodlama:** `1 = Kara` (geçerli su-dışı WorldCover sınıfı), `2 = Kalıcı su (sınıf 80)`, `0 = NoData / sınıflandırılmamış`.
- **Kritik kural:** Geçerli olmayan / NoData pikseller (`4.741.845` piksel) **asla su olarak sınıflandırılmaz**.
- **Gerçek piksel dağılımı (Muğla `EPSG:32635` kırpım):**
  - Toplam piksel: `103.933.458`
  - Kara pikseli (`1`): `64.220.789`
  - Kalıcı su pikseli (`2`, sınıf 80): `34.970.824`
  - NoData (`0`): `4.741.845`
  - SHA-256: `eb5dd49fcc2415a98f72a0efc582711f5e1cb43175a0b33557075bca86caab29`

## 4. NDVI / EVI Fizibilitesi (Phase 4A.4)

- NASA CMR üzerinden Haziran 2022 Muğla (`h20v05` paftası) için doğrulanan ürünler:
  - **`VNP13A1` (Suomi-NPP VIIRS, v002):** 500 m, 16 günlük bileşik, Haziran 2022'de 5 granül (~59–60 MiB/granül).
  - **`MOD13Q1` (Terra MODIS, v061):** 250 m, 16 günlük bileşik, Haziran 2022'de 3 granül (~134–138 MiB/granül).
- **Durum:** Katalog/metadata erişimi doğrulandı; piksel düzeyi HDF5/HDF4 indirmesi ücretsiz NASA Earthdata Login bekler (`BLOCKED_USER_ACTION`).
- **Sızıntı kuralı:** 16 günlük bileşik ürünler, tüm pencere bitmeden (`composite_end_time + publication_latency <= forecast_issue_time`) geçmiş tahmin özelliği olarak kullanılamaz.

## 5. Korunan Topografik Veriler (Phase 3C)

- Phase 3C'de kabul edilen **6 ham Copernicus DEM GLO-30 paftası**, **4 bilimsel COG (`EPSG:32635`, 30 m)** ve **1.042 grid topografik özeti** (229 primary + 813 sensitivity) değiştirilmeden korunmuştur.
- Gelecekteki Phase 4B için kullanılabilir alanlar: `elev_mean_m`, `elev_median_m`, `elev_range_m`, `slope_mean_deg`, `slope_p90_deg`, `aspect_mean_sin`, `aspect_mean_cos`, `aspect_mean_resultant_length`, `valid_elevation_fraction`.
- **Korunan sınırlar:** DSM (bitki/yapı içerir, DTM değildir), `EGM2008` dikey datum, 2011–2015 TanDEM-X edinim dönemi; `hillshade` kesinlikle güneş radyasyonu özelliği olarak kullanılmaz.
