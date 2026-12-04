# AFET360 · EQ-FI kabul matrisi

`ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS` · 4 Aralık 2026 · [Kullanıcı görsel kabulü ve kapanış](EQ_FI_CLOSURE_REPORT.md).

| Yetenek | Backend | Frontend | Gerçek çıktı | Semantik | Güvenlik | Duyarlı düzen | Erişilebilirlik | Edge QA | Regresyon | Performans | Belgelenmiş sınır |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Atlas tam katalog, filtre, keyset | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | Sayfa 100 kayıt, tarayıcı 1.500 kayıt. |
| Atlas UTC histogram ve oynatma | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | Grafik tam filtreli kapsama, oynatma yüklenen olaylara dayanır. |
| Atlas yoğunluk, MVT ve 3B | PASS | PASS | PASS | PASS | PASS | PASS | PARTIAL | PASS | PASS | PARTIAL | Fare harita etkileşimi ve tablolar mevcut. Karo cap’leri ve Muğla DSM sınırı geçerli. |
| Tinti–Mulargia ve zamansal Mc | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PARTIAL | Karşılaştırma eş kohort gerektirir. Muğla v1 için kayıt bulunmayan durum korunur. |
| Yaklaşık HDBSCAN, üye/gürültü ve iki null model | PASS | PASS | PASS | PASS | PASS | PASS | PARTIAL | PASS | PASS | PARTIAL | 250 üyelik sayfaları. Tam/yaklaşık benchmark 2.000 olay içindir. EQ-H3 kısmi destek. |
| Artçı üyeleri ve gözlenen seri | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PARTIAL | Altı saatlik seri 14 gün, diğer seriler 90 gün. |
| Holdout, STAI, ortak NHPP ve duyarlılık | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PARTIAL | Parametrik STAI/Reasenberg fizibilite, Denizli yetersiz, süperkritik ETAS reddi. |
| ESHM20 ürün matrisi ve sayısal eğriler | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PARTIAL | Yerli düğüm, kaynak olasılığı ve kayıtlı Poisson türevleri ayrı. |
| ESHM20 PNG ve nokta örnekleme | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PARTIAL | NoData şeffaf ve örnekleme `null`; canlı PNG z4–11. |
| SA[1.00s] raster | BLOCKED | PASS | BLOCKED | PASS | PASS | PASS | PASS | PASS | PASS | NOT_RUN | Kaynak engeli metinle açıklanır. SA[1.00s] eğrileri açık. |
| ASB14 GMM ve PSHA ayrımı | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | NOT_RUN | İki örnekleyici ve bir fail-closed senaryo. |
| Kaynak kökeni, haklar, Genel Bakış ve Yetenekler | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PASS | PARTIAL | FK/manifest doğrulaması. ISC yerel ve kamuya sunum fail-closed. |

Tarayıcı kapsamı Edge, altı viewport ve iki temada temsilî incelemedir. Klavye ve otomatik tarama ile gerçek ekran okuyucu ve fiziksel mobil cihaz denetimi ayrı değerlendirilir. EQ-FI için bağımsız bilimsel doğrulama `NOT_RUN`. Performans sütununda PARTIAL, sınırlı yerel örneklem veya ölçülmeyen alt etkileşim gösterir. [Teslim](EQ_FI_REPORT.md) · [Performans](../earthquake/EARTHQUAKE_FINAL_FRONTEND_PERFORMANCE.md)
