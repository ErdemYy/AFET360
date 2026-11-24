# Coğrafi sözleşmeler

GeoJSON WGS84/EPSG:4326 kullanır. Point ve her poligon köşesi `[longitude, latitude]`. Koordinatlar sonlu, longitude [-180,180] ve latitude [-90,90]. Bbox west/south/east/north sırasını izler, eksenleri artar ve antimeridyen sarmalamaz. Poligonlar kapalı, geçerli ve sınırlı sayıda köşe içerir. Boş, kendiyle kesişen ve antimeridyen üzerine bölünmeden taşan halkalar Python doğrulamasından geçmez. PostGIS tip/4326, boşluk, geçerlilik, boyut ve derece sınırını ayrıca denetler.

Point sütunları `geometry(Point,4326)`. Bölge, hücre ve opsiyonel kapsama/olay geometrileri `geometry(MultiPolygon,4326)`. Tek Polygon kayıt sırasında MultiPolygon'a dönüştürülebilir. Hücre ve gözlem konumu için GiST, zaman sorguları için B-tree vardır.

## Muğla pilot grid'i

EPSG:32635 (WGS84 / UTM 35N), Muğla pilotunun beklenen longitude aralığına uygun metre tabanlı yerel projeksiyondur. Hücre orijini metre cinsinden sürümlenir. Hücre alt köşesi orijin + sütun/satır × boyut. Projeksiyonda 10.000 veya 5.000 metre kare oluşturulur ve 4326'ya dönüştürülür. `FULL_CELL` bölgeyle pozitif alan kesişimi olan tam kareyi, `CLIP_TO_REGION` kesişimin çokgen parçasını saklar. Kimlik `UUIDv5(grid_id, "row:column")`; aynı indeksler çözünürlükler arasında farklıdır. Sınır revizyonu bölge üzerinden izlenir. 10 km birincil çalışma, 5 km bağımsız duyarlılık grid'idir.

PostGIS tekrarlanabilir sentetik karelerle SRID, alan ve kesişim test edildi. Gerçek AOI için lisans, sınır kaynağı, checksum, extent ve projeksiyon alanı Phase 2–3'te doğrulanır. Mesafe ve alan için uygun projeksiyon veya jeodezik/geography hesap kullanılır. Geniş Türkiye çalışması ayrı kararla çok bölgeli grid ya da eş-alan CRS seçmeli ve dönüşüm/kenar etkisini ölçmelidir. EPSG:3857 görselleştirme CRS'sidir. [PostGIS ST_Transform](https://postgis.net/docs/ST_Transform.html) · [GeoJSON RFC 7946](https://www.rfc-editor.org/rfc/rfc7946) · [ADR 0007](adr/0007-scientific-persistence.md)
