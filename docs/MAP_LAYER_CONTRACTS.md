# Harita katmanı sözleşmeleri

| Katman | Kaynak | Görsel ve zaman anlamı |
| --- | --- | --- |
| Pilot ve AOI | `geospatial/reference-boundaries`, `geospatial/aois` | ODbL 1.0 araştırma geometrisi. API bounds ile ilk kamera. |
| Araştırma grid | `geospatial/grids`, `.../cells`, `.../summary` | 10 km primary veya 5 km sensitivity. Geometri WGS84, analiz EPSG:32635. |
| VIIRS | `firms-historical`, `firms-live`, `wildfire/observations` | Turuncu termal anomali. Tarihsel Standard ve canlı ürün ayrı. Edinim zamanı, FRP, Kelvin ve güven sınıfı detayda. |
| Open-Meteo | `weather-live`, `weather-historical`, `weather/forecasts/.../hourly` | Dönen örnek dolu, istenen örnek çevre çizgili nokta ve kesik bağlantı. Tahmin, tarihsel tahmin ve reanaliz ayrı. |
| USGS | `usgs`, `earthquakes/events`, `.../revisions` | Mor katalog episantrı ve ayrı revizyon kimliği. |
| Örneklenmemiş | Grid ve eşleşen meteoroloji hücreleri | Nötr katman. Seçilen ürünün katalog örnekleme mevcudiyetini ifade eder. |
| Gözlem kapsamı | `geospatial/status`, hücre özeti ve FIRMS | UNKNOWN. Uydu geçişi ve bulut kanıtı mevcut değil. |

GeoJSON sayfası 100 kayıtla başlar. HTTP 413 sonrası aynı offset daha küçük sayfayla denenir. ID'ler tekilleşir ve kısmi sonuç belirtilir. Tarih filtresi UTC başlangıç dahil, bitiş hariç ve en çok 366 gündür. Filtre yokken kaynak başına son geçerlilik zamanını içeren en çok 366 günlük pencere kullanılır. Katalog sayısıyla ayrışma kısmi sonuç olarak işaretlenir. Görünüm filtresi seçildiğinde bbox pilot kapsamına kırpılır. Açık kaynak atıfları harita ve kayıt metadata'sında gösterilir.
