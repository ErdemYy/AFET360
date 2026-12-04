# AFET360 · EQ-9 nihai kabul matrisi

4 Aralık 2026 · **ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS** · **LOCAL_RESEARCH_READY · FROZEN**. [Kapanış](EQ_9_CLOSURE_REPORT.md)

| Kapı | Durum | Kanıt ve sınır |
| --- | --- | --- |
| EQ-FI görsel kapanışı | PASS | Kullanıcı onayı kaydedildi. [Kapanış](EQ_FI_CLOSURE_REPORT.md) |
| Sekiz araştırma yüzeyi | PASS | Yerel Edge 9/9 hedefli test. Bilimsel Yetenekler Genel Bakış içindeki bölüm. Önceki 32/32 regresyon kanıtı yeniden kullanıldı. |
| Gerçek envanter ve lineage | PASS | 82 GET sözleşme yöntem eşliği, üç snapshot ve FK/manifest bağları, canlı envanter ve toplu SQL okuması. |
| Atlas, sismisite ve kümelendirme | PASS | Kesin sayı/keyset/UTC/yoğunluk/MVT/DSM, seçili gerçek çalışma ve yöntemlerin teknik smoke’u. |
| Artçı ve ESHM20/GMM | PASS | Kalıcı seri/holdout ve ileri çalışma toplamları, klavye Omori, gerçek PNG ve hücre, SA[1.00s] ve GMM ayrımı. |
| Kısıtlı veya eksik araştırma ürünü | BLOCKED / PARTIAL | SA[1.00s] raster engelli. STAI/Reasenberg fizibilite, Denizli örneklem ve reddedilen ETAS kayıtları korunur. |
| Backend ve kalıcılık | PASS | Dondurma farkı sıfır. 34/34 tablo sayımı ve 17/17 içerik SHA-256 canlı salt okunur tekrarında eşit. |
| Yerel güvenlik ve kaynak hakları | PASS | Loopback, same-origin, GET, izinli binary, no-store, kısıtlı veri ve negatif BFF sözleşmesi. Bu statü yerel çalışma zamanı için. |
| Erişilebilirlik | PARTIAL | Önceki 16 Axe ve altı viewport kullanıldı. Hedefli klavye smoke geçti. Harita erişimi kısmi. |
| Fiziksel cihaz, gerçek ekran okuyucu | NOT_RUN | Donanım ve ayrı ekran okuyucu denetimi bu fazda yürütülmedi. |
| Bağımsız bilimsel doğrulama | NOT_RUN | Mevcut EQ-H1–H5 statüleri korunur. |
| Performans | PARTIAL | Önceki 358 ms filtre ve 76 ms MVT medyanları. EQ-9 performans tekrarı NOT_RUN. |
| Platform tercihleri ve gezinme | PASS | Ana Harita → Deprem → Ana Harita, EN ve açık tema korunarak geçti. |
| Wildfire birleşim hazırlığı | PARTIAL | Anlık dal, Alembic ve ortak dosya incelemesi tamam. Gerçek birleşim ve wildfire bilimsel doğrulaması ayrı süreç. |
| Public production | NOT_AUTHORIZED | Yayın kapısı, haklar, ISC izolasyonu, ayrı yetkilendirme ve testler gerekli. |
| Yerel Full/Integration, ayrı restore | NOT_RUN | Önceki ve nihai commit CI sonuçları ayrı değerlendirilir. Yerel tekrar yerine canlı hedefli kontroller. |

[Nihai rapor](EQ_9_REPORT.md) · [Envanter](../earthquake/EARTHQUAKE_FINAL_MODULE_INVENTORY.md) · [Kısıt sicili](../earthquake/EARTHQUAKE_FINAL_LIMITATIONS_REGISTER.md)
