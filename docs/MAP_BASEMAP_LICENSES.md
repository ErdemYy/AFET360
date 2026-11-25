# Harita altlığı ve lisanslar

25 Kasım 2026 incelemesi. Uygulama OpenFreeMap public instance Fiord ve Positron stillerini tarayıcıdan yükler. Renkler çalışma alanına göre uyarlanır. OpenFreeMap, OpenMapTiles ve © OpenStreetMap contributors atfı görünür. TileJSON, tile, font, sprite ve stil kaynak istekleri `tiles.openfreemap.org` ile sınırlıdır. [OpenFreeMap entegrasyon kılavuzu](https://openfreemap.org/quick_start/)

| Alan | Kullanım |
| --- | --- |
| Ücret, kota, erişim | Public yönlendirme ücretsiz, API anahtarı gerektirmiyor, ilan edilmiş istek kotası veya SLA yok. Araştırma ve ticari gösterime izin var. |
| Önbellek | Tarayıcı HTTP cache kurallarını uygular. Uygulama kalıcı tile cache veya toplama işlemi yapmaz. |
| Çevrimdışı | Sağlayıcı sınırı kullanıcı başlatmalı indirme başına 3.000 tile, 50 MB, en çok 4 paralel istek ve tanımlı User-Agent. Uygulama çevrimdışı indirme sunmaz. |
| Dağıtım | OSM veri tabanı ODbL, OpenMapTiles şeması ve stil bileşenleri kendi lisanslarına tabi. Karo, sprite ve glifler paketlenmez veya yeniden dağıtılmaz. |
| Stil ve simge | OpenFreeMap stil deposu MIT. Fiord ve Positron upstream kodu BSD-3, tasarımları CC BY 4.0. Maki simgeleri CC0, diğer simge kaynakları lisans envanterinde listeleniyor. Natural Earth küçük ölçek bağlamı kamu malı. |
| Font | Sağlayıcının Noto Sans glifleri SIL OFL 1.1. Uygulama ayrı glif paketi dağıtmaz. |
| Uydu | Bu incelemede uygulama için lisansı ve erişimi doğrulanmış ücret gerektirmeyen uydu altlığı seçilmedi. |
| Kesinti | Nötr renkli yerel MapLibre stili kullanılır, gerçek API geometrileri korunur. |

[Hizmet şartları](https://openfreemap.org/tos/) · [Sağlayıcı SSS](https://openfreemap.org/) · [Stil ve varlık lisansları](https://github.com/hyperknot/openfreemap-styles/blob/main/LICENSE.md) · [Fiord lisansı](https://github.com/openmaptiles/fiord-color-gl-style/blob/master/LICENSE.md) · [OSM ODbL ve atıf](https://www.openstreetmap.org/copyright) · [MapLibre GL JS](https://github.com/maplibre/maplibre-gl-js)
