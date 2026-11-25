# Phase 2D deprem kataloğu kabulü

25 Kasım 2026 · OpenAI Codex · ACCEPTED / CLOSED

| Kapı | Sonuç | Kanıt |
| --- | --- | --- |
| AFAD erişim | PASS | Var olan TLS/SNI doğrulamalı gateway probu HTTP 200, 317 bayt, bir şema kaydı. Erişim metadata'sı kaydedildi. |
| Hak matrisi | PASS | AFAD kalıcı saklama, işleme ve yeniden dağıtım yetkisi doğrulanamadı. Gerçek katalog saklama ve sunum kapalı. USGS pilotu USGS kaynaklı NEIC ürününe, atfa ve sağlayıcı doğrulamasına kısıtlı. |
| USGS sınırlı edinim | PASS | Tek HTTPS istek, HTTP 200, 1.212 bayt, bir olay ve bir revizyon. Muğla istek kutusu, 20 Temmuz 2017 22:25–22:40 UTC, büyüklük alt sınırı 5, sonuç sınırı 5, 64 KiB üst sınır. |
| Katalog ve zaman | PASS | Sağlayıcı ve olay ID birlikte ele alınır. Değişen olay ayrı revizyon olur. UTC oluş, update ve retrieval ayrıdır. Yayın ve erişilebilirlik kanıtları bilinmiyor. Derinlik km ayrı property, WGS84 nokta sırası lon/lat. |
| Doğrulama | PASS | 49 hedefli test, revision/replay/rollback ve hak kapısı, yerel detay/revizyon HTTP 200, yanlış limit HTTP 422. `0007_earthquake_catalog` head ve sıfır drift. |
| Otomasyon ve koruma | PASS | Tek seferlik yerel kuyruğa alınan leased iş. Sürekli schedule kapalı. Önceki volume, Open-Meteo ve FIRMS korunuyor. |

AFAD servisinin belgelenen gateway'i JSON, zaman/alan filtresi ve en çok son 1.000 olayı destekler. Provider kota değeri teyit edilmediği için tek çağrı yapıldı. Önceki TLS hatasının kök nedeni açık. USGS FDSN GeoJSON UTC epoch ms, limit ve coğrafi pencere, farklı büyüklük türleri ve katkı ağı taşır. Yayımlanma, yatay/dikey veya büyüklük belirsizliği yalnız sağlayıcı sunarsa kullanılır. Sınırlı sorgudan kaybolan olay otomatik silinmez. [AFAD Event Service](https://deprem.afad.gov.tr/event-service) · [USGS FDSN](https://earthquake.usgs.gov/fdsnws/event/1/) · [ComCat](https://www.usgs.gov/programs/earthquake-hazards/anss-comprehensive-earthquake-catalog-comcat-documentation)

USGS'nin kendi ürettiği veriyi yerel edinim, saklama ve normalizasyon için kullandık. API yalnız izinli USGS kaydını atıfla sunar. AFAD, erişim kanıtı ve sentetik ayrıştırma testiyle sınırlıdır. AFAD sağlayıcı kaydı API içeriğine açılmadı. [USGS veri lisansı](https://www.usgs.gov/data-management/data-licensing)

Salt okunur yollar `/api/v1/earthquakes/status`, `/sources`, `/events`, `/events/{event_id}`, `/events/{event_id}/revisions`. Katalog gelecekteki deprem, erken uyarı, GMPE veya sarsıntı çıktısı üretmez.
