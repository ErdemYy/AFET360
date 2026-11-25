# DEM kaynak ve lisans politikası

## Birincil kaynak: Copernicus DEM GLO-30 Public

| Özellik | Doğrulanmış değer |
| --- | --- |
| Sağlayıcı / ID | `copernicus_dem` (ESA / Copernicus Programme, AWS Open Data dağıtımı) |
| Ürün kimliği ve sürümü | `COP-DEM_GLO-30-DGED` · `GLO-30-Public-COG-v1` |
| Yüzey sınıfı | **DSM** (Digital Surface Model — bitki örtüsü ve yapıları içerebilir; çıplak arazi DTM değildir) |
| Mekânsal çözünürlük | 1 yay-saniyesi (~30 m nominal; enleme bağlı doğu-batı piksel aralığı değişir; 0–50° enlemde 3600 × 3600 piksel COG) |
| Yatay CRS / Dikey datum | `EPSG:4326` (WGS84) · **EGM2008** ortometrik yükseklik (`EPSG:3855`) |
| Ana edinim dönemi | 2011–2015 (TanDEM-X görevi; sonraki arazi değişikliklerini yansıtmaz) |
| Erişim yöntemi ve kimlik | Anonim kamu HTTPS (`https://copernicus-dem-30m.s3.amazonaws.com/`, resmi `tileList.txt` ve `readme.html`); AWS hesabı veya API anahtarı gerekmez |
| Lisans ve atıf | Copernicus DEM GLO-30 kamu lisansı (`https://spacedata.copernicus.eu/documents/20126/0/CSCDI_License_Terms.pdf`); yerel işleme ve türev analiz izinli; kamu yeniden dağıtımında atıf ve lisans şartları zorunludur |
| Zorunlu atıf metni | `© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. Accessed from AWS Open Data (https://registry.opendata.aws/copernicus-dem/).` |

OpenStreetMap ODbL 1.0 lisansı (Muğla AOI referansı) ile Copernicus DEM lisansı ayrı tutulur; bir kaynağın lisansı diğerine uygulanmaz.

## Alternatif kaynak politikası

Birincil GLO-30 erişimi engellenirse değerlendirme sırası: (1) Copernicus GLO-90 (~90 m DSM, EGM2008), (2) NASADEM (~30 m, EGM96/SRTM tabanlı), (3) NASA SRTM (~30 m, 2000 dönemi), (4) yazılı izinli HGM ulusal DEM. Alternatif kaynak kullanıldığında çözünürlük, dikey datum ve DSM/DTM farkı ayrı `raster_datasets` sürümüyle kaydedilir; GLO-90 hiçbir zaman 30 m DEM olarak etiketlenmez. Muğla pilotunda birincil GLO-30 erişimi doğrudan doğrulandığı için fallback gerekmemiştir.
