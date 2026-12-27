# AV-FE-01 · Ortak tasarım ve regresyon kapsamı

| Kaynak | İncelenen yapı | Uygulama |
|---|---|---|
| Deprem #7 · 0b73b71 | Ana çalışma alanı, başlık ve araştırma etiketi | Aynı eq kabuğu ve hiyerarşi |
| Sel #13 · 77f5d85 | ui.tsx üst menü ve mobil düğme | Menü, odak ve Escape |
| Heyelan #25 · e5b079a | ui.tsx araştırma navigasyonu | Sol menü, ana haritaya dönüş |
| Meteoroloji #30 · 6abc1ff | workspace.tsx ekran seçimi ve araştırma panelleri | Veri seçici, tablo ve bilimsel açıklama |
| Kuraklık #44 · 4f0e07e | research-shell.css, workspace.tsx, atlas.tsx ve ana harita bağlantısı | Kapsamlı sınıf adları çığ modülüne uyarlandı. Ortak MapView, BrandMark ve tercih deposu kullanıldı. |

Beş PR başı GitHub ile doğrulandı. Referanslar Git nesnelerinden okundu. Bağımsız afet dalları birleştirilmedi. AV-9 ana haritasındaki altı mod korundu ve yedinci bağlantı eklendi. Mevcut afetlerin dosyalarında değişiklik yok. Ana haritada beş genişlik kontrolü ve çığ bağlantısından geçiş testi yapıldı. Diğer dalların çalışan görünümleri ve kendi regresyon paketleri test edilmedi. Kullanıcı renk, tipografi, harita ve mobil tablo karşılaştırmasını incelemeli.
