# Phase 3B harita başlangıç hazırlığı

Phase 3B için ayrı kullanıcı onayı beklenir. Haritanın sözleşmesi AOI, primary 10 km ve sensitivity 5 km GeoJSON'u, hücre ayrıntısı, nokta lookup, meteoroloji örnekleri, tarihsel/canlı FIRMS, izinli USGS ve veri bulunurluğu bilgisidir. Layer metadata, görünür kaynak atfı ve lisans bağlantılarını taşır. Tarihsel FIRMS için gözlem zamanı ve mod gösterilir. Hava örneklenmemiş alanlarda NOT_SAMPLED, doğrulanmamış uydu kapsamı UNKNOWN ve as-of uygunluğu false gösterilir. [Geospatial API](GEOSPATIAL_API.md) · [Araştırma geometrisi](GEOSPATIAL_ARCHITECTURE.md)

Katman renkleri, etkileşim, animasyon, erişilebilirlik, basemap stili ve MapLibre entegrasyonu Phase 3B'nin ürün kapsamıdır. MapLibre GL JS görüntüleme kütüphanesidir. Vektör/raster tile servisi, stil, yazı tipleri ve DEM/terrain şartları ayrı değerlendirilir. [MapLibre GL JS](https://maplibre.org/maplibre-gl-js/docs/)

| Aday | Erişim ve kota | Atıf, önbellek ve dağıtım |
| --- | --- | --- |
| OSMF raster ve vektör | Açık uçlar, ortak ve sınırlı kapasite, SLA yok, ağır kullanım engellenebilir | Görünür atıf, geçerli Referer/istemci kimliği, HTTP önbellek talimatları ve toplu indirme sınırları uygulanır. [Raster politikası](https://operations.osmfoundation.org/policies/tiles/) · [Vektör politikası](https://operations.osmfoundation.org/policies/vector/) |
| OpenFreeMap vektör | Hizmetin yayımladığı şartlarda API anahtarı ve ilan edilmiş istek kotası yok, public instance veya self-host | OpenFreeMap, OpenMapTiles ve OpenStreetMap atıfları. Önbellek ve yeniden dağıtım için self-host veri ve servis şartları başlangıçta ayrıca doğrulanır. [OpenFreeMap](https://openfreemap.org/) |
| MapTiler Cloud | API anahtarı ve plan bazlı kota. Muğla pilot bütçesi Phase 3B'de kontrol edilir | Planın atıf, güvenli anahtar, cache, proxy ile dağıtım ve çevrimdışı kullanım koşulları uygulanır. [Anahtar ayarları](https://docs.maptiler.com/guides/developer/credentials/api-key/) · [Planlar](https://www.maptiler.com/cloud/pricing/) |
| Self-host | Veri ve altyapı boyutu, güncelleme sıklığı ve kapasite ekip tercihine bağlı | Vektör şeması, stil, font, OSM kaynak verisi ve olası terrain varlıklarının lisansları envantere alınır. Paylaşım, cache ve atıf politikaları kaynak bazında uygulanır. [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) |

Phase 3A'da adayların dokümantasyonu incelendi. Tile isteği, yeni anahtar, abonelik, cache veya arayüz değişikliği yok. Phase 3C için raster/DEM ihtiyacı açık kalır. [Risk kaydı](RISK_REGISTER.md)

## Phase 3C başlangıç hazırlığı (DEM, raster ve topografya)

Phase 3C henüz başlatılmamıştır (**NOT_STARTED**). Bu bölüm yalnızca sonraki faz için teknik hazırlık değerlendirmesidir; DEM indirme, raster işleme, yeni migration, terrain tile üretimi veya uydu altlığı entegrasyonu bu aşamada yapılmaz. Gerçek sağlayıcı erişim ve lisans koşulları edinim öncesinde güncel resmî belgelerden yeniden doğrulanmalıdır.

| Başlık | Hazırlık değerlendirmesi ve hedef sınır |
| --- | --- |
| **Copernicus DEM ve alternatifler** | Birincil aday: **Copernicus DEM GLO-30** (~30 m, küresel statik DSM, TanDEM-X 2011–2015 edinimleri). Alternatifler: **Copernicus DEM GLO-90** (~90 m, hafif pilot fallback), **NASA SRTM / NASADEM** (~30 m, ABD kamu malı ancak 2000 tarihli ve boşluk dolgulu), kurumsal yazılı izinle **HGM** ulusal DEM. DSM (yüzey) ile DTM (arazi) farkı bilimsel sınırlarda açıkça belgelenir. |
| **Erişim, lisans ve hesap** | Copernicus DEM GLO-30 açık lisansa ve zorunlu ESA/Airbus/Copernicus atfına tabidir. CDSE kataloğu üzerinden ücretsiz hesap ve OAuth/S3 kimlik bilgisi gerekebilir; alternatif olarak kamuya açık S3 aynaları değerlendirilirse aktarım, atıf ve ticari/akademik koşullar edinimden önce doğrulanır. |
| **Sınırlı Muğla AOI edinimi** | Ulusal veya küresel indirme yapılmaz. Yalnızca Muğla araştırma AOI v1 sınır kutusu (`27.11°–29.80°E, 36.23°–37.61°N`, küçük kenar tamponuyla) ile kesişen 1°×1° DEM paftaları (yaklaşık 6–9 pafta) kontrollü komutla edinilir. |
| **CRS, çözünürlük ve vertical datum** | Ham GLO-30 paftaları coğrafi `EPSG:4326` (yatay) ve **EGM2008** geoid (dikey) datumundadır. Yükseklik, eğim ve bakı hesaplamaları metrik bozulmayı önlemek için Muğla pilot CRS'i **`EPSG:32635`** (UTM 35N) üzerine kontrollü yeniden projeksiyonla (ör. 30 m piksel, bilinear/cubic resampling kaydıyla) yapılır. Yatay CRS ve dikey datum (`EGM2008` vs `WGS84` elipsoit) manifestte zorunlu alandır. |
| **NoData yönetimi** | Deniz, kıyı ve sensör boşlukları açık NoData değeri ve geçerli piksel maskesiyle korunur. Eksik pikseller sessizce `0 m` olarak doldurulmaz; grid özetlerinde `valid_pixel_fraction` raporlanır. |
| **Checksum ve provenance** | Her ham pafta ve türetilmiş raster için değişmez **SHA-256** checksum hesaplanır. `SourceDataset`, `SourceRevision` ve `ProvenanceRecord` zinciri; kaynak sürümü, GDAL/rasterio/PROJ sürümü, resampling yöntemi ve işlem parametrelerini kaydeder. |
| **GeoTIFF ve COG stratejisi** | Türetilmiş Muğla DEM, eğim ve bakı katmanları yerel **Cloud Optimized GeoTIFF (COG)** (iç bloklama/tiling, overview piramitleri, kayıpsız `DEFLATE`/`ZSTD` sıkıştırma) olarak üretilir; ham arşiv ve COG dosyaları Git ve Graphify kapsamı dışında tutulur. |
| **Yükseklik, eğim ve bakı** | `EPSG:32635` metrik grid üzerinde Horn/Zevenbergen-Thorne algoritmasıyla eğim (derece/yüzde) ve bakı (0°–360° azimut, düz alanlarda ayrı `FLAT`/tanımsız kodu) hesaplanır. Bakı için doğrusal ortalama yerine dairesel istatistik (`sin`/`cos` bileşenleri) kullanılır. |
| **10 km ve 5 km grid özetleri** | Phase 3A'daki deterministik 229 (10 km primary) ve 813 (5 km sensitivity) hücreleri için bölgesel istatistikler (min, maks, ortalama, medyan, standart sapma yükseklik; ortalama/maks eğim; dairesel baskın bakı; `valid_pixel_fraction`) üretilir ve sürümlü tablo/migration ile saklanır. |
| **Geospatial API hazırlığı** | Mevcut salt okunur `/api/v1/geospatial/*` sözleşmesine uyumlu olarak raster manifest/metadata uç noktası ve grid hücre detayına isteğe bağlı topografik özet alanları eklenir. Büyük ham raster byte'ları doğrudan JSON/DB satırına gömülmez. |
| **Saklama, performans ve disk sınırları** | Ham ve COG dosyaları yerel `.local/` veya yapılandırılmış yerel obje deposunda kalır; PostgreSQL yalnızca metadata, dosya/obje referansı, SHA-256 ve hücre özetlerini tutar. Muğla AOI bütçesi toplam ~50–300 MB düzeyinde kalır; pencereli (chunked) okuma ile 15 GiB RAM ve 20 GiB pilot disk sınırına uyulur. |
| **İzole test fixture'ları** | Birim ve entegrasyon testleri dış ağa çıkmadan küçük sentetik GeoTIFF/COG fixture'ları (bilinen düzlem, sabit eğimli rampa, NoData delikli yüzey) üzerinde deterministik yükseklik/eğim/bakı ve grid agregasyonu doğrular. |
| **Gelecek MapLibre terrain entegrasyonu** | MapLibre 3D arazi kabartması (Terrain-RGB / Terrarium tile üretimi), gölgelendirme (hillshade) ve eşyükselti görselleştirmesi, backend DEM/COG ve grid özetleri kabul edildikten sonra görsel katman olarak planlanır. |

### Phase 3C ajan görev paylaşımı önerisi

- **Antigravity ile geliştirilebilecek backend/bilimsel bölümler:** Copernicus DEM lisans/erişim probu, sınırlı Muğla pafta edinim CLI'ı, SHA-256 manifest ve provenance zinciri, GDAL/rasterio tabanlı `EPSG:32635` COG üretim hattı, yükseklik/eğim/bakı ve 10 km / 5 km grid topografik özet hesaplama motoru, yeni Alembic migration (onay sonrası `0010_*`), salt okunur Geospatial/Terrain API genişletmesi, izole sentetik GeoTIFF testleri ve güvenlik/performans kapıları.
- **Codex'e bırakılması gereken görsel/frontend bölümler:** MapLibre 3D terrain/hillshade/contour stil entegrasyonu, sağ inceleme panelinde topografik profil/eğim-bakı görsel bileşenleri, katman opaklık/lejand tasarım uyumu ve kapsamlı görsel QA.
