# Deprem araştırma arayüzü son tasarım sistemi

- **Temel.** Graphite/navy yüzeyler, teal etkileşim, açık tema eşleri ve mevcut AFET360 işareti. Durum etiketi metinle gösterilir. Grafik renkleri gözlem, büyüklük, derinlik veya sınırlamayı kodlayabilir, deprem risk sınıfını kodlamaz.
- **Başlıklar.** Ortak sayfa ölçeği yaklaşık 30–54 px, bölüm ölçeği 18–24 px. Başlıklar ve uzun iki dilli gezinme etiketleri satıra sığmadığında sarılır. Atlas kendi harita paneli yüksekliğini korur.
- **Paneller.** Bilimsel değer, kapsam ve kullanıcı kararı önce okunur. Kimlik, checksum, ham durum kodu ve kayıt ayrıntısı açılabilir köken alanına taşınır. Model reddi, veri hakkı ve uyarı sınırı görünür kalır.
- **Gezinme ve seçiciler.** Masaüstünde etkin bağlantı, küçük ekranda etkin çalışma alanını taşıyan açılır menü. 44 px ortak seçici yüksekliği, doğal kontrol, klavye odağı ve Escape ile menüden dönüş. Uyumlu veri kesitleri URL üzerinden taşınır.
- **Grafik ve tablo.** Veri noktasını işaretçiyle en yakın gerçek x konumunda veya klavyeyle doğal aralık kontrolünde incele. Nokta etiketi ve seri değerleri erişilebilir değer metnindedir. Aralığın tamamı tabloyla erişilebilir. Kaynak birimi, log dönüşümü ve geçersiz değer sınırı korunur. Yatay kaydırmada satır kimliği görünür kalır.
- **Harita.** Atlas kapsamı yüklenen kayıtlar ve doğrulanmış Muğla DSM pilotudur. MapLibre istemcide dinamik yüklenir. Laboratuvar haritaları kayıtlı verinin ve görünümün kapsamına bağlıdır. Çizim kullanılamazsa olay listesi veya kayıt kapsamı gösterilir.

[Önceki arayüz tasarım sistemi](EARTHQUAKE_FRONTEND_DESIGN_SYSTEM.md) · [Bilimsel grafik sistemi](EARTHQUAKE_SCIENTIFIC_CHART_DESIGN_SYSTEM.md)
