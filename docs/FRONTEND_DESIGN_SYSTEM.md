# AFET360 çalışma alanı tasarım sistemi

CSS kapsamı `.workspace` ile sınırlı. Koyu tema lacivert arka plan, koyu katman yüzeyi ve açık metin kullanır. Açık tema beyaz panel ve mavi-gri kenarlıkla ayrılır. Seçim vurgusu her temada turkuaz, eksik bilimsel bağlam kehribar, gerçek hata durumları teknik göstergeyle ayrılır.

Tipografi, kurulu sistem sans-serif ailesi ve sayısal alanlarda yerel monospace kullanır. Herhangi bir dış font dosyası indirilmez. Türkçe karakterler sistem fontlarıyla desteklenir. SVG kontrolleri tek Lucide ailesinden, marka logosu yeni bir vektörden gelir. Panel başlığı 15 px, çalışma alanı metni 13 px ve metadata 11–12 px hedeflenir. [Lucide lisansı](https://lucide.dev/license)

Odak halkası, erişilebilir kontrol adı, yerel dialog odak döngüsü, Escape, listeden klavye seçimi, tercih veya işletim sistemi üzerinden hareket azaltma ve küçük ekranda çekmece kullanılır. Ölçek, koordinat, zaman dilimi ve atıf haritada görülebilir.

## Afet modülleri arasında tasarım tutarlılığı

Yeni afet araştırma modüllerinin bağlayıcı görsel referansı dondurulmuş [Earthquake PR #7](https://github.com/ErdemYy/AFET360/pull/7) arayüzüdür. Başlık ve gezinme, renk tokenları, tipografi ve aralık ölçeği, panel ve tablo düzeni, harita kontrolleri, grafik erişilebilirliği, TR/EN, açık/koyu/sistem temaları ve breakpoint davranışları aynı sözleşmeyi izler. Afete özgü bilimsel içerik ve işlevler ilgili modülde tanımlanır.

Ortak bileşenlere öncelik verilir. Bir referans bileşeni henüz taban dalda yoksa yalnız gereken parça taşınır ve kapsamı yeni modüle sınırlandırılır. Kabul sırasında referansla aynı viewport ve temayı kullanın, her modül için ayrı tasarım tutarlılığı matrisi kaydedin. [İlk uygulama](reports/FL_FE_01_EARTHQUAKE_PARITY_MATRIX.md)
