# AFET360 · EQ-FI teslim raporu

4 Aralık 2026 · **EQ-FI `REVIEW_REQUIRED`** · **EQ-BE4 `ACCEPTED / CLOSED — DOCUMENTED_LIMITATIONS`** · **EQ-9 `NOT_STARTED`**

EQ-BE4 kapanışı `accbafb` commit’inde kaydedildi. Backend referansı `81086e704056a029a1162bd1cfdc755a90a06680`. Bilimsel uygulama, kalıcı kayıt ve migrasyon kapsamıyla yapılan Git karşılaştırması fark göstermedi. [EQ-BE4 kapanışı](EQ_BE4_CLOSURE_REPORT.md)

## Kullanıcıya açık sonuçlar

- **Atlas.** Gerçek sunucu filtreleri ve keyset cursor. Tam filtrelenmiş sayı, yüklenen sayfa ve harita görünümü ayrı. Tam kapsamlı UTC histogram, yoğunluk, kotalı yerel MVT ve doğrulanmış Muğla 3B DSM.
- **Sismisite ve kümelendirme.** Üç geri kazanılmış sismisite çalışması, Tinti–Mulargia ve zamansal Mc. Tam/yaklaşık HDBSCAN, gerçek üye ve gürültü geometrisi, küme ayrıntısı ve ayrı fay null modelleri.
- **Artçı.** Beş kalıcı kohort, dört fiziksel ana şok, Sisam v2’de 186 uygun olay. Gerçek üyelik, gözlenen oran ve eğitim uyumu, retrospektif holdout, STAI tanısı, ayrı ortak NHPP bandı ve duyarlılık. Denizli yetersiz örneklem, STAI düzeltmesi ve Reasenberg fizibilite, reddedilen ETAS sonuçları korunur.
- **Tehlike ve yer hareketi.** 252 sayısal ESHM20 eğrisi, sekiz COG, gerçek PNG ve hücre örneği. SA[1.00s] haritası engelli, eğrileri seçilebilir. Üç ASB14 senaryosu ayrı bölümde.
- **Kaynak, Genel Bakış ve Bilimsel Yetenekler.** Gerçek FK/manifest kökeni, kaynak hakları ve canlı envanter. EQ-H1–H5 statüleri korunur. Dondurulmuş 82 GET envanterinden 19 yeni yol ve üç mevcut okuma genişlemesi arayüz kapsamına alındı. [Teknik entegrasyon](../earthquake/EARTHQUAKE_FINAL_FRONTEND_INTEGRATION.md)

## Doğrulama

| Kontrol | Sonuç |
| --- | --- |
| Yerel Quick | 10/10. 102 seçili Pytest, başlangıçta 31/31 Vitest, Ruff, Mypy, TypeScript, ESLint ve sözleşme testleri. Son yerel Vitest 34/34. |
| Yerel Security | 4/4. Gitleaks, uv, pnpm dependency audit ve actionlint. |
| Üretim build | PASS. İzole Next.js üretim çıktısı ile çalıştırıldı. |
| Edge üretim regresyonu | 32/32. 28 önceki regresyon, 4 yeni canlı entegrasyon kontrolü. Kullanıcı arayüzü testleri canlı ve kontrollü fixture durumları içerir. Yeni API testleri kalıcı çalışma zamanı verisiyle yürütüldü. |
| Axe | 16 Edge sayfa/tema/dil durumu. WCAG 2/2.1 A ve AA kurallarında 0 otomatik ihlal. |
| Duyarlı düzen | Önce/sonra 64’er yüzey × koşul ölçümü. Altı viewport, 1440 ve 390 genişliklerinde iki tema. Taranan örneklerde yatay belge taşması veya JavaScript sayfa hatası kaydedilmedi. |
| Yerel kalıcı PostGIS | `afet360_eq_runtime`, `afet360_eq_runtime_pgdata`, `eq_be4_advanced_scientific`. Backend restart teslim kanıtı 34/34 tablo ve 17/17 içerik özeti. |
| Karşılaştırma ve ölçümler | [Kabul matrisi](EQ_FI_ACCEPTANCE_MATRIX.md) · [Frontend performansı](../earthquake/EARTHQUAKE_FINAL_FRONTEND_PERFORMANCE.md) |

Yerel Full/Integration, migration drift ve backup-restore tekrarının ortamı ayrı kalite veritabanı gerektirir. Bu kontroller GitHub kalite koşularının izole veritabanı kapsamına bırakıldı. Yerel gerçek Narrator ve fiziksel cihaz testi `NOT_RUN`. Bilimsel sonuçlara bağımsız geçerleme iddiası eklenmedi.

Görsel kanıtlar `.local/eq-fi-review/before/` ve `.local/eq-fi-review/after/` altında kalır. Her aşamada 32 temsili görüntü, sonra ek olarak 15 ürün/etkileşim görüntüsü alındı. Önceki 65 tasarım referansının SHA-256 denetiminde değişiklik veya kayıp görülmedi. Kullanıcı incelemesi için frontend 3021, API 18087 ve mevcut PostGIS 55439 adreslerinde çalışır. Main merge ve public deployment uygulanmadı. [EQ-9 fizibilitesi](../earthquake/EQ_9_FEASIBILITY.md)
