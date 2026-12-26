# AFET360 çalışma alanı tasarım sistemi

Ana harita stilleri `.workspace`, araştırma ekranları kendi modül sınıflarıyla sınırlandırılır. Kuraklık ekranları `.drought` kullanır. Koyu tema lacivert arka plan, koyu katman yüzeyi ve açık metin kullanır. Açık tema beyaz panel ve mavi-gri kenarlıkla ayrılır. Seçim vurgusu her temada turkuaz, eksik bilimsel bağlam kehribar, gerçek hata durumları teknik göstergeyle ayrılır.

Tipografi, kurulu sistem sans-serif ailesi ve sayısal alanlarda yerel monospace kullanır. Herhangi bir dış font dosyası indirilmez. Türkçe karakterler sistem fontlarıyla desteklenir. SVG kontrolleri tek Lucide ailesinden, marka logosu yeni bir vektörden gelir. Panel başlığı 15 px, çalışma alanı metni 13 px ve metadata 11–12 px hedeflenir. [Lucide lisansı](https://lucide.dev/license)

Odak halkası, erişilebilir kontrol adı, yerel dialog odak döngüsü, Escape, listeden klavye seçimi, tercih veya işletim sistemi üzerinden hareket azaltma ve küçük ekranda çekmece kullanılır. Ölçek, koordinat, zaman dilimi ve atıf haritada görülebilir.

## Sonraki afet modülleri için bağlayıcı ortak tasarım referansları

Deprem, Sel, Heyelan, Meteoroloji ve Kuraklık ekranları birlikte esas alınır. Yeni modüllerde ana harita bağlantısı, yan menü, mobil çekmece, kartlar, filtreler, tablolar, grafikler ve harita kontrolleri bu ekranlarla tutarlı olmalıdır. TR/EN tercihleri, açık ve koyu tema, klavye odağı, şiddet renkleri ve veri durumu göstergeleri korunur. Bilimsel sınırlar her modülün kendi veri sözleşmesine göre görünür tutulur.

| Modül ve PR | Görsel referans commit’i |
|---|---|
| [Deprem #7](https://github.com/ErdemYy/AFET360/pull/7) | `0b73b711016fd99483de24836abb0ea8c3161784` |
| [Sel #13](https://github.com/ErdemYy/AFET360/pull/13) | `77f5d85378033de4301f37698abc9d542a2d1814` |
| [Heyelan #25](https://github.com/ErdemYy/AFET360/pull/25) | `e5b079a640feb6311c76dfbcde05b865a3ee0aa5` |
| [Meteoroloji #30](https://github.com/ErdemYy/AFET360/pull/30) | `6abc1ff624cb47ed8703390b6c58eb9ce49d541c` |
| [Kuraklık #44](https://github.com/ErdemYy/AFET360/pull/44) | `bc3edd54e2915ad757201b6be1c660c1644a6cc1` |

Kuraklık için `USER_VISUAL_ACCEPTED` mevcut 12 ekranı kapsar. Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS` olarak sürer.
