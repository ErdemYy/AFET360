# AV-FE-01 · Türkiye çığ araştırmaları

Proje sahibi 27 Aralık 2026 tarihinde PR #54 kapsamındaki 12 çığ araştırma ekranını görsel olarak onayladı (`USER_VISUAL_ACCEPTED`). Bilimsel ve teknik durum `REVIEW_REQUIRED_WITH_LIMITATIONS` olarak kaldı.

Görsel kabul HEAD’i `31e9232619c1bc6a1e78675549ba8ff7510dc16f` için [Full CI 52137436163](https://github.com/ErdemYy/AFET360/actions/runs/52137436163) 19/19 PASS ile tamamlandı.

Geometri sunmayan katmanlar `METADATA_ONLY` olarak kalır. Bilimsel doğrulama eksikleri sürüyor. `MODEL_NOT_TRAINED`, `NOT_MODEL_READY` ve `NOT_CALIBRATED` durumları korunuyor.

[İnceleme matrisi](AV_FE_01_ACCEPTANCE_MATRIX.md) · [API paritesi](AV_FE_01_API_PARITY_MATRIX.md) · [Görsel QA](AV_FE_01_VISUAL_QA_REPORT.md) · [Modüller arası tasarım](AV_FE_01_CROSS_HAZARD_DESIGN_PARITY_REPORT.md)

## Başlangıç ve izolasyon

Yerel main ve başlangıçtaki origin/main 01c7b99b243de47cac9e4471cf4b19e30781a492. Teslim kontrolünde GitHub main 1a2b3a344c71867eded1cab7c7607051b7efb142. #52 69512f507656a2a5fd9bf4de5ccb738fa5c4043d (52130568224 başarılı), #53 4167f9ebf00f963adbd51c4abee3fcfc800a15d9 (52132446830 başarılı). Yeni dal codex/avalanche-av-fe-01-research-workspace doğrudan #53 üzerinden AFET360-Avalanche-Frontend çalışma ağacında açıldı. Hedef antigravity/avalanche-av9-final-backend-review. Main birleştirmesi, bilimsel motor, backend API ve migration değişikliği sıfır.

PostGIS 17-3.6 yalnız loopback üzerinde geçici afet360_test_avfe01 veritabanında çalıştı. av_0009_model_verification ve avalanche şemasında 104 tablo doğrulandı. Uygulama afet360_app rolüyle okuyor. Kalıcı DB ve kaynak arşivlere yazılmadı. Yeni bilimsel veri indirme, model eğitimi ve canlı sağlayıcı başlatma yapılmadı.

## Veri ve sözleşme

- Çalışan FastAPI OpenAPI şemasında yalnız GET olan 138 yol bulundu. Aynı sayıdaki istemci izin listesi sentetik ve eski sürüm seçicilerini kabul etmez. Kullanıcı ekranları ihtiyaç duydukları alt kümeyi çağırır. Ayrıntı içeren yedi yolun her biri bir gerçek kimlikle HTTP 200 döndürdü.
- İlk AV-9 ve AV-2R aktarımında sekiz aktif artifact doğrulandı. 131 parametresiz sorgunun 23’ü dolu, 108’i boştu. Hepsi HTTP 200 döndürdü.
- Ek AV-1R, AV-3R, AV-5R ve kısmi AV-4R sonrasında 85 dolu, 45 boş ve terrain/coverage için bir HTTP 503 gözlendi. geography/coverage ulusal DEM özetini sunuyor. İki istek ayrı gösteriliyor. Geçersiz limit ve 20° × 15° sınırını aşan runout bbox sorguları 422 döndürdü.
- AV-4R doğrudan aktarımı iki uyumsuzluk nedeniyle başarısız oldu. Yalnız geçici QA kopyasında total_canonical_events_evaluated değeri total_events_evaluated alanına da verildi. native_support değeri 64 karakteri aşan üç artifact kaydı atlandı. Mevcut importer ile 33/36 artifact kaydı ve 643 özgün aday aktarıldı. Asıl dosya ve importer değiştirilmedi. Bu deneme standart importer uyumluluğu kanıtı sayılmaz.
- QA sırasında gerçek veriden üretilen sayılar ekrana sabit yazılmadı. Playwright istek taklitleri yalnız test kapsamındadır. Önizleme adresi http://127.0.0.1:3191/avalanche ve FastAPI portu 18692. Önizleme için geçici avfe01-pg konteyneri açık bırakıldı. Durdurulunca geçici DB silinir.

## Bilimsel kapsam ve inceleme

Model eğitilmedi ve kalibre edilmedi. Operasyonel tahmin ve resmî uyarı kapalı. Geometrik senaryolar tehlike, tahliye, hasar veya kayıp tahmini sağlamaz. Dokuz akış yalnız sözleşmedir. Yazılım testlerinden bilimsel doğruluk sonucu çıkarılamaz. Tam iç ve AOI sınırı teması için ayrı runout kaydı gerekir. Pafta sınırından bu sonuç türetilmedi. Bazı teknik alan başlıkları ve API durumları İngilizce kalır.

Ortak Graphify raporunun kapsamı da8e5ed, Phase 4A. AV-9 kapsam dışı. Kaynak ve gerçek API ile kontrol edildi. Yeni graf veya harici aktarım yapılmadı. AV-FE-01 kapsamı doğrulanamadığı için Graphify güncellemesi `NOT_RUN`.
