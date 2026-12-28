# Deprem araştırma arayüzünün tasarım sistemi

AFET360 marka işareti, mevcut Inter/Segoe UI sistem font dizisi ve Lucide ikonları kullanılır. Büyük başlık ile kanonik üye sayısı ilk okuma sırasını belirler. Katalog, tamlık, yöntem ve kaynak ayrımı çizgi, boşluk ve başlıklarla kurulur. Sayılar eş haneli biçimlenir. Teknik kimliklerde Cascadia Mono/Consolas kullanılır.

| Katman | Koyu | Açık | Kullanım |
| --- | --- | --- | --- |
| Taban | `#0b141d` | `#f3f6f7` | Çalışma alanı |
| Panel | `#111e2a` | `#ffffff` | Katalog ve bilimsel bağlam |
| Metin | `#eff4f8` | `#132635` | Metin ve kanonik sayı |
| Etkin kapsam | `#68e0d4` | `#006c67` | Seçili navigasyon, odak ve AOI çizgisi |
| Araştırma | `#aacbff` | `#224f85` | Araştırma ve metadata durumu |
| Yöntem doğrulaması | `#8be5bb` | `#176442` | Doğrulanmış yöntem ve açık kaynak |
| Kısıt / belirsizlik | `#ffd18f` | `#835013` | Bilimsel sınır ve kaynak engeli |
| Büyüklük | `#dbbdf9` | `#713499` | Mc ölçüsü |
| Derinlik | `#8dceff` | `#1c6392` | Gelecekteki derinlik görselleştirmesi için ayrılmış |

Durum etiketleri yazılıdır. Engelli kaynaklarda kilit ikonu, doğrulanmış yöntemlerde durum metni, AOI seçiminde çizgi ve açıklama bulunur. Mobil düzen başlık ve ana kataloğu öne alır, bilimsel bağlamı kataloğun hemen ardından dizer. Planlanan alanların açıklaması mobilde kapalı başlar. Kısa renk geçişleri, sistemin ve platformun azaltılmış hareket tercihlerine uyar. Yerel kontrast ve klavye testinin kapsamı teslim raporundadır.

[Görsel kurallar](../../apps/web/app/earthquake/earthquake.css) · [Arayüz bileşenleri](../../apps/web/app/earthquake/panels.tsx) · [TR/EN metinleri](../../apps/web/app/earthquake/strings.ts) · [Tarayıcı testleri](../../apps/web/e2e/earthquake.spec.ts)
