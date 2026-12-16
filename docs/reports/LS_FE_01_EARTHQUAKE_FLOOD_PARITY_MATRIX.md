# LS-FE-01 Deprem ve Flood tasarım karşılaştırması

| Alan | Karşılaştırma | Sonuç |
| --- | --- | --- |
| Başlık ve marka | Deprem PR #7 ve Flood PR #13 araştırma kabuğu | 1440 px başlık 66 px, ekran başlığı 48,96 px |
| Gezinme | Masaüstü yan gezinme, dar ekranda açılır liste, etkin öğe ve Escape ile odak | 320 px İngilizce başlık düzeltildi. Modül gezinmesi açılır listede |
| Tema ve tipografi | Koyu ve açık yüzey paleti, ortak tercih anahtarı, sistem yazı tipi, sayısal hizalama | 1440, 768, 390, 320 px tarayıcı karşılaştırması |
| Paneller ve tablolar | Araştırma paneli, durum etiketi, kaydırılabilir erişilebilir tablo, detay açılımı | Flood desenleri Heyelan CSS kapsamına aktarıldı |
| Harita, lejant, seçim | MapLibre, Türkiye görünümü ve paneller, erişilebilir liste üzerinden geometri seçimi | PostGIS yokken referans noktaları ve nötr altlık doğrulanabilir. Canlı olay geometrileri açık |
| Filtreler | Etiketli seçimler, sayfalama, boş ve hata durumları | İl ve epizot sorgu parametresi. Katalog türüne uygun kaynak veya tetikleyici filtresi |
| Grafik | Tema renkleri, özet sayıları ve saatlik tablo alternatifi | Epizot dağılımı gerçek metadata. Dolu saatlik seri fixture |
| Erişilebilirlik | Odak, içerik atlama, azaltılmış hareket, dar ekranda gezinme | Tam WCAG AA denetimi yapılmadı |
| Kullanıcı kabulü | Erdem’in 16 Aralık 2026 tarihli yerel frontend incelemesi | USER_VISUAL_ACCEPTED |
| Bilimsel ve teknik durum | Canlı veri, model doğrulaması ve tam WCAG AA denetimi | REVIEW_REQUIRED_WITH_LIMITATIONS |

## Ortak tasarım referansları

[Deprem PR #7](https://github.com/ErdemYy/AFET360/pull/7), [Flood PR #13](https://github.com/ErdemYy/AFET360/pull/13) ve [Heyelan PR #25](https://github.com/ErdemYy/AFET360/pull/25), gelecekteki afet frontend modülleri için bağlayıcı tasarım referanslarıdır. Gezinme, yerleşim, tipografi, tema tokenları, kartlar, tablolar, grafikler, harita kontrolleri, denetim panelleri, TR/EN yerelleştirme ve farklı ekran genişliklerindeki davranış için [ortak tasarım sistemi](../FRONTEND_DESIGN_SYSTEM.md) geçerlidir.
