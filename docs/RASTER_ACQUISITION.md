# Kontrollü raster edinimi

Muğla DEM edinimi, `science.aoi_manifests` içindeki onaylı Muğla research AOI v1 geometrisinin gerçek WGS84 sınırlarından hesaplanır (`27.118267°–29.793205°E`, `36.235046°–37.601755°N`, +0,02° kenar tamponu). Sabit koordinat hardcode edilmez ve Türkiye/küresel arşiv indirilmez.

## Edinim planı ve bütçeler

- **İndeks doğrulama:** Resmi `tileList.txt` üzerinden Muğla AOI ile kesişen **6 adet** 1° × 1° pafta belirlenir (`N36_E027`, `N36_E028`, `N36_E029`, `N37_E027`, `N37_E028`, `N37_E029`).
- **Kaynak limitleri:** Pafta başına en fazla `128 MiB`, pilot toplam indirme tavanı `1 GiB`, toplam disk tavanı `20 GiB`, işlem öncesi minimum boş disk `2 GiB`, 10° × 10° pilot bounding-box üst sınırı.
- **Gerçek Muğla ölçümü:** 6 pafta toplam `175.105.454 B` (~167,0 MiB).

## Güvenli streaming indirme (`afet360_api.terrain.download`)

- Yalnızca HTTPS ve izin listesinde (`copernicus-dem-30m.s3.amazonaws.com`) olan sunucular kabul edilir; yönlendirme (`follow_redirects=False`) ve gömülü URL kimlik bilgileri reddedilir.
- TLS sertifika doğrulaması zorunludur (`verify=True`).
- Yanıt `Content-Type` ve ilk 4 bayt TIFF imzası (`II*\0`, `MM\0*`, `II+\0`, `MM\0+`) doğrulanır; HTML hata sayfaları GeoTIFF olarak saklanmaz.
- İndirme `.local/terrain/temporary/*.part.<n>` dosyasına akar, `Content-Length` ve SHA-256 doğrulandıktan sonra `.local/terrain/raw/` altına atomik olarak taşınır.
- Ham dosyalar `validate_raster_file` ile sürücü, bant, boyut, CRS (`EPSG:4326`), NoData, NaN/Inf ve geçerli piksel sayısı yönünden doğrulanır; 0 m deniz seviyesi ve negatif yükseklikler geçerli değer olarak korunur.
