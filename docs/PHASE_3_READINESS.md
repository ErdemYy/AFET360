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
