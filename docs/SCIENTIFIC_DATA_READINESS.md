# Phase 4 bilimsel veri hazırlığı

Bu matris teknik erişim, hak, zaman ve kapsama kapılarını ayırır. Pilot seriler eğitim veya validasyon için hazır ilan edilmedi.

| Kaynak | Erişim, hak ve şema | Pilot örnek ve tarihsel kapsam | As-of, etiket ve feature uygunluğu | Kalan iş |
| --- | --- | --- | --- | --- |
| FIRMS NRT | Erişim ve altı ürün kartı doğrulandı. NASA EOSDIS atfı. | Üç geçerli boş canlı makbuz. Suomi-NPP yeni teslim almıyor. | Bilinmeyen swath/bulut. Negatif etiket yok. As-of false. | NOAA-20/21 sürüm geçmişi ve coverage ürünü. |
| FIRMS Standard | CSV ve Standard ürün ayrımı. | NOAA-20, 138 tarihsel termal tespit. | Kümeleme ve kalite filtresi aday. Yangın olayı sayısı ve tutuşma etiketi üretilmez. | NRT/Standard supersession, swath ve bulut doğrulaması. |
| Open-Meteo Forecast | Kontrollü ticari olmayan kullanım, CC BY 4.0 veri atfı. | 3 canlı nokta, 1.314 değer. | Koşu/yayın zamanı bilinmiyor. | 30 Kasım 2026 native grid sonrasında koordinat, model ve birim regresyonu. |
| Historical Forecast | Dar arşiv erişimi ve iki değişken şeması doğrulandı. | Bir gün, bir nokta, 48 değer. | Birleştirilmiş seri. Retrospektif, as-of false. | Kanıtlı koşu metadata'sı ve mekânsal kapsama. |
| Previous Runs / Single Runs | Resmî belgeler mevcut. | Bu pilotta alınmadı. Arşiv kapsamı model bazlı. | Sabit lead-time ve UTC başlangıçlı koşu ayrı. Yayın kanıtı gerekir. | Kaynak koşu, yayın, 24/48/72 saat eşleştirmesi. |
| ERA5 reanaliz | 2 değişken şeması. CC BY 4.0 veri atfı ve upstream atıf incelemesi. | Bir gün, bir nokta, 48 değer. | Retrospektif açıklayıcı aday. Strict as-of kapalı. | Reanaliz ve tahmin benchmark'larının ayrılması. |
| VIIRS swath / cloud mask | Ürün ve hesap seçimi açık. | Edinim yok. | Etiket için kapsama bilinmiyor. | L2 geçiş, valid fraction ve bulut eşiği. |
| Muğla idari sınırı / research AOI | ODbL aday geometri doğrulandı. Resmî sınır onayı açık. | Yerel WGS84 referans. | Üretim veya gözlem maskesi olarak seçilmedi. | Kaynak, aktarım hakkı ve AOI onayı. |
| 10 km ana grid / 5 km duyarlılık | Phase 3A bileşenleri. | Üretilmedi. | Etiket ve feature hizalama bekliyor. | Yerel UTM orijini, metadata ve sınır duyarlılığı. |
| DEM / land cover | DEM kaynak şartları belgeli. Örtü ürün seçimi ve hak incelemesi açık. | Edinim yok. | Feature uygunluğu ölçülmedi. | Küçük izinli sahne, sürüm, CRS ve NoData. |
| EFFIS/FWI | Sağlayıcı kanıtı ve değişken uygunluğu incelemede. | Edinim yok. | FWI için gerekli değişken ve vade doğrulanmalı. | Model/kaynak sürümü, birim, araştırma hedefi ve meteorolojik coverage. |

İleride split, zaman ve coğrafya bazlı holdout ve 24/48/72 saat ufuklarını korumalıdır. Aynı yangın kümesi farklı split'lere dağılmaz. 10 km ana ve 5 km duyarlılık analizleri ayrı değerlendirilir. Geç gelen revizyonlar önceki kesime eklenmez. [Etiket protokolü](research/LABELING_PROTOCOL.md) · [Forecast-time](research/FORECAST_TIME_INTEGRITY.md) · [Fizibilite ölçütleri](research/ACCEPTANCE_METRICS.md)
