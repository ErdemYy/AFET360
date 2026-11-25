# Phase 3B tasarım şartnamesi

Harita çalışma alanı 64 px üst menü, esnek harita, yaklaşık 306/405 px masaüstü yan paneller, 64 px zaman kontrolü ve kaynak bağlamı satırından oluşur. Katmanlar solda, veri ve kimlik sağda, kamera kontrolleri harita üzerinde soldadır. 1070 px altında paneller çekmeceye dönüşür. 760 px altında inceleme paneli alttan açılır ve menü yatay kaydırılır.

Açılış görünümü backend'deki Muğla v1 sınırından hesaplanır. Üst gezinme aynı harita örneği üzerinde mod değiştirir ve tarayıcı geçmişine yazılır. Her gözlem modu kendi tarih ve ürün bağlamını korur. Kayıt listeleri klavye ile seçilebilir. Grid kimliği ile arama ve WGS84 enlem, boylam lookup desteklenir.

Görsel değerlendirme yüzey kontrastı, grid okunabilirliği, kaynak renkleri, lejand, tipografi, panel oranları, UTC tarih alanları ve farklı ekran genişliklerinde atıf üzerinden yapılır. [PNG analizi](PHASE_3B_REFERENCE_ANALYSIS.md) · [Tasarım sistemi](FRONTEND_DESIGN_SYSTEM.md)
