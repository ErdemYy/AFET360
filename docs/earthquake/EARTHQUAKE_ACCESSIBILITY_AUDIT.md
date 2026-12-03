# EQ-8F erişilebilirlik denetimi

Klavye kapsamı sayfa başındaki atlama bağlantısı, ana içeriğin odağı, araştırma menüsü, Escape ile odak dönüşü, doğal seçiciler, grafikte Home/End ile nokta inceleme, tablo açma ve Atlas denetçisini kapsar. Grafik çalışma koşullarına göre hiçbir sayısal çıktı üretmiyorsa boş kapsam metni gösterilir. Yerel araştırma hakkı, bilimsel durum ve etkin sayfa metinle ifade edilir.

Otomasyon kapsamı erişilebilir adlandırma, odak ve ilgili Axe kurallarıdır. Yerel tarayıcı emülasyonu, fiziksel mobil cihaz ve bağımsız WCAG denetiminden ayrı kanıt olarak raporlanır. [Test raporu](../reports/EQ_8F_REPORT.md)

## Çalıştırılan kontroller

- Edge’de iki tema, TR/EN ve sekiz yüzeyden 16 temsilî durum Axe 4.14.1 WCAG A/AA kurallarıyla tarandı. İlk tarama dil düğmesindeki görünen TR/EN metni ile erişilebilir adın uyuşmadığını buldu. Düzeltmeden sonra taranan durumlarda ihlal bulunmadı.
- Gerçek Windows Narrator, Edge’de Türkçe Omori–Utsu figürünü, grafik kaydırıcısının adını ve seçili noktanın değerini duyurdu. Konuşma özeti görsel olarak doğrulandı. Bu kontrol tek grafik akışıyla sınırlı. [Microsoft Narrator konuşma özeti](https://support.microsoft.com/en-us/accessibility/windows/narrator/complete-guide-to-narrator)
- Edge, Chrome/Chromium, Firefox ve WebKit üretim smoke koşuları, tarayıcı başına 16 yüzey/dil/tema kombinasyonunda sayfa, ana içerik ve yatay sayfa taşması kontrolünü tamamladı.
- Fiziksel mobil cihaz ve bağımsız WCAG denetimi **NOT_RUN**.
