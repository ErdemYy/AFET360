# AFET360 çalışma alanı tasarım sistemi

CSS kapsamı `.workspace` ile sınırlı. Koyu tema lacivert arka plan, koyu katman yüzeyi ve açık metin kullanır. Açık tema beyaz panel ve mavi-gri kenarlıkla ayrılır. Seçim vurgusu her temada turkuaz, eksik bilimsel bağlam kehribar, gerçek hata durumları teknik göstergeyle ayrılır.

Tipografi, kurulu sistem sans-serif ailesi ve sayısal alanlarda yerel monospace kullanır. Herhangi bir dış font dosyası indirilmez. Türkçe karakterler sistem fontlarıyla desteklenir. SVG kontrolleri tek Lucide ailesinden, marka logosu yeni bir vektörden gelir. Panel başlığı 15 px, çalışma alanı metni 13 px ve metadata 11–12 px hedeflenir. [Lucide lisansı](https://lucide.dev/license)

Odak halkası, erişilebilir kontrol adı, yerel dialog odak döngüsü, Escape, listeden klavye seçimi, tercih veya işletim sistemi üzerinden hareket azaltma ve küçük ekranda çekmece kullanılır. Ölçek, koordinat, zaman dilimi ve atıf haritada görülebilir.

## Ortak tasarım referansları · 27 Aralık 2026

Deprem PR #7, Sel PR #13, Heyelan PR #25, Meteoroloji PR #30, Kuraklık PR #44 ve Çığ PR #54 sonraki frontend geliştirmeleri için bağlayıcı ortak tasarım referanslarıdır. Yeni ekranlarda gezinme, harita kontrolleri, grafikler, mobil yerleşim ve eksik veri gösterimi bu altı modülle tutarlı olmalıdır. Çığ modülünün 12 ekranı için görsel kabul `USER_VISUAL_ACCEPTED`.
