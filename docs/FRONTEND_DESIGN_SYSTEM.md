# AFET360 çalışma alanı tasarım sistemi

CSS kapsamı `.workspace` ile sınırlı. Koyu tema lacivert arka plan, koyu katman yüzeyi ve açık metin kullanır. Açık tema beyaz panel ve mavi-gri kenarlıkla ayrılır. Seçim vurgusu her temada turkuaz, eksik bilimsel bağlam kehribar, gerçek hata durumları teknik göstergeyle ayrılır.

Tipografi, kurulu sistem sans-serif ailesi ve sayısal alanlarda yerel monospace kullanır. Herhangi bir dış font dosyası indirilmez. Türkçe karakterler sistem fontlarıyla desteklenir. SVG kontrolleri tek Lucide ailesinden, marka logosu yeni bir vektörden gelir. Panel başlığı 15 px, çalışma alanı metni 13 px ve metadata 11–12 px hedeflenir. [Lucide lisansı](https://lucide.dev/license)

Odak halkası, erişilebilir kontrol adı, yerel dialog odak döngüsü, Escape, listeden klavye seçimi, tercih veya işletim sistemi üzerinden hareket azaltma ve küçük ekranda çekmece kullanılır. Ölçek, koordinat, zaman dilimi ve atıf haritada görülebilir.

## Bağlayıcı ortak tasarım referansları

Earthquake PR #7, Flood PR #13, Landslide PR #25, Meteorology PR #30, Drought PR #44, Avalanche PR #54 ve Tsunami PR #65.

Ortak navigasyon, harita kontrolleri, tipografi, renkler, kartlar, veri tabloları, bilimsel durumlar, mobil düzen ve TR/EN tema davranışlarında bu yedi modül esas alınır.

Görsel kabul `USER_VISUAL_ACCEPTED`. Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS`. Proje sahibi PR #64 tabanındaki [PR #65](https://github.com/ErdemYy/AFET360/pull/65) için 12 ekranın tamamını görsel olarak onayladı. Kabul edilen sürüm `67b4189d2370b94f895cd1f82040973b8478316b`, [Full CI 52303405743](https://github.com/ErdemYy/AFET360/actions/runs/52303405743) 19/19 PASS.

## INTEGRATION-02 · Birleşik görsel referans

Proje sahibi 28 Aralık 2026 tarihinde [PR #67](https://github.com/ErdemYy/AFET360/pull/67) üzerindeki birleşik arayüzü görsel olarak kabul etti (**USER_VISUAL_ACCEPTED**). Görsel kabul HEAD’i `468746b89e12e06c48a39b3094c77d0cf441e18a`. Aynı SHA için [Full CI 52335665976](https://github.com/ErdemYy/AFET360/actions/runs/52335665976) **SUCCESS**, 19/19 kalite kontrolü geçti. Playwright sonuçları 23 geçti, 33 atlandı.

Kabul Türkiye ana haritasını, 81 il referansını, ortak navigasyonu, yedi modülü ve 68 afet ekranının mevcut tasarımını kapsar. Bilimsel ve teknik durum **REVIEW_REQUIRED_WITH_LIMITATIONS** olarak kalır. Ana haritadaki Afetler menüsü, ulusal referans ile Muğla pilotunun ayrımı, modül içi araçlar, grafikler, filtreler, TR/EN ve tema davranışı korunur. [Görsel inceleme](reports/INTEGRATION_02_VISUAL_QA_REPORT.md)
