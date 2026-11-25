# Araştırma coğrafyası API sözleşmesi

Yerel `/api/v1/geospatial` öneki altında GET uçları bulunur. `status`, üretim yokken `NOT_GENERATED`, katalog mevcutken `GRID_AVAILABLE` döner. `GRID_AVAILABLE` geometrik veri hazırlığıdır. API kapsam, bilimsel uygunluk ve veri örnekleme durumunu ayrıca verir.

| Yol | İçerik | Filtre |
| --- | --- | --- |
| `/status` | AOI, grid ve ilişki sayısı, UNKNOWN kapsam, as-of false | — |
| `/reference-boundaries` | Pilot referans FeatureCollection | limit, offset |
| `/aois`, `/aois/{aoi_id}` | AOI FeatureCollection veya tek Feature | listede limit, offset |
| `/grids`, `/grids/{grid_id}` | Manifest, checksum, oluşturulma zamanı | listede resolution 5000 veya 10000, aoi_id, limit, offset |
| `/grids/{grid_id}/cells` | AOI ile kesilmiş WGS84 geometriler | bbox, limit, offset |
| `/grids/{grid_id}/cells/{cell_id}` | Kesilmiş geometri, tam kare, merkez, temsil noktası, parent, alan ve oran | — |
| `/grids/{grid_id}/cells/{cell_id}/summary` | Tespit, örnek, olay ve revizyon sayıları, zaman aralığı ve kapsam | — |
| `/lookup` | Noktanın deterministik hücresi veya OUTSIDE_AOI/BOUNDARY_TIE | grid_id, longitude, latitude |
| `/layers` | Statik geometriler, kaynak noktaları ve veri durumu metadata'sı | grid_id |
| `/layers/{layer_id}/features` | Nokta FeatureCollection, kaynak ve eşleştirme metadata'sı | grid_id, start, end, bbox, limit, offset, opsiyonel mesafe filtresi |

Kaynak layer kimlikleri `weather-live`, `weather-historical`, `firms-historical`, `firms-live`, `usgs` değerleridir. Katman listesinde her iki grid, kaynak sayısı, mod, son geçerli zaman, lisans, atıf ve filtreler yer alır. Availability, hücre özetine bağlanır. Kapsama katmanı UNKNOWN bağlamı taşır. Provider ve lisans, önceden tanımlı layer ile eşleşmelidir.

Bbox sırası west,south,east,north, eksen aralığı WGS84 ve üst sınır 25 derece² / eksen başına 10 derecedir. Zaman aralığı timezone içeren ISO 8601 `start` ve `end` ile en çok 366 gündür. Nokta gözlemleri için pencere başlangıcı dahil ve sonu hariçtir. Mesafe filtresi üçlü `longitude,latitude,radius_m` gerektirir ve pilot sorgu bölgesinde en çok 50 km'dir. En yakın sonuçlar WGS84 elipsoit mesafesine göre sıralanır. Weather request-returned mesafesi UTM'de ayrı hesaplanır.

Sayfa üst sınırı 100, offset üst sınırı 10.000 ve SQL statement timeout 1,5 saniyedir. GeoJSON ve Feature gövdesinde 1 MiB sınırı vardır. Geçersiz giriş 422, bilinmeyen kimlik 404, boş sonuç FeatureCollection ve sınırı aşan gövde 413 döner. DB hataları redakte 503 ile bildirilir. WGS84 Point'ler iki boyutludur. Deprem derinliği üçüncü koordinat olarak gönderilmez. Geometri/tile yükleme, veri edinimi veya üretimi için API yazma ucu bulunmaz. [RFC 7946](https://www.rfc-editor.org/rfc/rfc7946)
