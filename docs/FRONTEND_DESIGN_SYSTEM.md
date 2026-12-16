# AFET360 çalışma alanı tasarım sistemi

CSS kapsamı `.workspace` ile sınırlı. Koyu tema lacivert arka plan, koyu katman yüzeyi ve açık metin kullanır. Açık tema beyaz panel ve mavi-gri kenarlıkla ayrılır. Seçim vurgusu her temada turkuaz, eksik bilimsel bağlam kehribar, gerçek hata durumları teknik göstergeyle ayrılır.

Tipografi, kurulu sistem sans-serif ailesi ve sayısal alanlarda yerel monospace kullanır. Herhangi bir dış font dosyası indirilmez. Türkçe karakterler sistem fontlarıyla desteklenir. SVG kontrolleri tek Lucide ailesinden, marka logosu yeni bir vektörden gelir. Panel başlığı 15 px, çalışma alanı metni 13 px ve metadata 11–12 px hedeflenir. [Lucide lisansı](https://lucide.dev/license)

Odak halkası, erişilebilir kontrol adı, yerel dialog odak döngüsü, Escape, listeden klavye seçimi, tercih veya işletim sistemi üzerinden hareket azaltma ve küçük ekranda çekmece kullanılır. Ölçek, koordinat, zaman dilimi ve atıf haritada görülebilir.

## Heyelan araştırma alanı

Heyelan ekranları Flood PR #13 üzerinden aktarılan başlık, gezinme, panel, tablo, durum ve tema stillerini kendi CSS kapsamında kullanır. Ortak MapLibre görünümü, marka, alan listesi ve tercih okuma davranışı kullanılır. 380 px ve altında marka ve tercih kontrolleri başlıkta, modül rotaları açılır gezinmede yer alır.
