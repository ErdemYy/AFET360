# AFET360 çalışma alanı tasarım sistemi

Ana harita temel CSS’i `.workspace` kapsamındadır. Araştırma modülleri ortak görsel kuralları kendi CSS kapsamlarında uygular. Koyu tema lacivert arka plan, koyu katman yüzeyi ve açık metin kullanır. Açık tema beyaz panel ve mavi-gri kenarlıkla ayrılır. Seçim vurgusu her temada turkuaz, eksik bilimsel bağlam kehribar, gerçek hata durumları teknik göstergeyle ayrılır.

Tipografi, kurulu sistem sans-serif ailesi ve sayısal alanlarda yerel monospace kullanır. Herhangi bir dış font dosyası indirilmez. Türkçe karakterler sistem fontlarıyla desteklenir. SVG kontrolleri tek Lucide ailesinden, marka logosu yeni bir vektörden gelir. Panel başlığı 15 px, çalışma alanı metni 13 px ve metadata 11–12 px hedeflenir. [Lucide lisansı](https://lucide.dev/license)

Odak halkası, erişilebilir kontrol adı, yerel dialog odak döngüsü, Escape, listeden klavye seçimi, tercih veya işletim sistemi üzerinden hareket azaltma ve küçük ekranda çekmece kullanılır. Ölçek, koordinat, zaman dilimi ve atıf haritada görülebilir.

## Bağlayıcı ortak tasarım referansları

| Modül | Referans | Sonraki modüllere aktarılan örüntüler |
| --- | --- | --- |
| Deprem | [PR #7](https://github.com/ErdemYy/AFET360/pull/7) | Araştırma sayfası başlığı, yan gezinme ve bilimsel denetim paneli |
| Flood | [PR #13](https://github.com/ErdemYy/AFET360/pull/13) | Ana harita afet menüsü, küçük ekranda gezinme, filtre ve tablo düzeni |
| Heyelan | [PR #25](https://github.com/ErdemYy/AFET360/pull/25) | Atlas katmanları, il seçimi, harita lejandı, ayrıntı paneli ve kaynak izlenebilirliği |
| Meteoroloji | [Taslak PR #30](https://github.com/ErdemYy/AFET360/pull/30) · `c3b22db7fc424b18954697021dc8a388fdcbd482` · [Full CI 49997265104](https://github.com/ErdemYy/AFET360/actions/runs/49997265104) (SUCCESS, 19/19) | 12 araştırma ekranı, istasyon atlası, veri kapsamı ve açık bilimsel durum göstergeleri |

Sonraki AFET360 modülleri bu dört referansın başlık, gezinme, tema, tipografi, kart, filtre, tablo, grafik, harita ve responsive davranış örüntülerini uygular. Türkçe ve İngilizce tercihi, klavye odağı, grafik tablo alternatifi ve veri kaynaklarının görünürlüğü ortak gerekliliklerdir. Araştırma durumları, eksik veri ve servis kesintisi görsel olarak ayırt edilir. Meteoroloji’nin görsel durumu `USER_VISUAL_ACCEPTED`, bilimsel ve teknik durumu `REVIEW_REQUIRED_WITH_LIMITATIONS`. [Meteoroloji tasarım uyumu](reports/MET_FE_01_CROSS_HAZARD_DESIGN_PARITY_REPORT.md)
