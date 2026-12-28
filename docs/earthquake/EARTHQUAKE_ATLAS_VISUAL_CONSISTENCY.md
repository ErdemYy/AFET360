# Deprem atlası görsel tutarlılığı

Ana Harita koyu/açık tema ve eski 3B arazi görselleri incelendi. 63 önceki QA ekranı ve 2 referans PNG başlangıç dosya özetleriyle karşılaştırıldı. EQ-8A başlık, koyu/açık palet ve mobil görünüm referans alındı. Yeni atlas görüntüleri farklı yerel dizindedir.

| Ayrıntı | Atlas uygulaması |
| --- | --- |
| Marka, başlık, dil/tema | Genel Bakış ile ortak bileşen |
| Menü | Ortak araştırma navigasyonu, görünür gerçek Atlas rotası |
| Yüzey, font, accent | EQ-8A token’ları |
| Katman paneli, kamera ve lejant | Ana Harita’nın işlevsel yerleşimi ve ortak MapLibre kontrolleri |
| İnceleyici | Masaüstünde yanda. Dar ekranda ayrı alt panel. |
| Mobil | Harita odağı, kompakt zaman çizelgesi, ayrı filtre ve inceleyici |

[Tasarım bileşenleri](../../apps/web/app/earthquake/research-nav.tsx) · [Atlas yerleşimi](../../apps/web/app/earthquake/atlas/atlas.css)
