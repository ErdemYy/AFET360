# DR-FE-01 · Türkiye Kuraklık Araştırmaları

**REVIEW_REQUIRED_WITH_LIMITATIONS** · [Draft PR #44](https://github.com/ErdemYy/AFET360/pull/44) · [Yerel önizleme](http://127.0.0.1:3310/drought)

Taban PR #42, `6c1da32158be8e572ec5b27b49e1dfc577dc53ec`, Full CI 51944762041 başarılı. İzole PostGIS 17 üzerinde dr_0010_forecast_verification doğrulandı. Backend değişikliği 0, migration değişikliği 0. Kalıcı kullanıcı veritabanı kullanılmadı. Artifact aktarımı yapılmadı.

Uygulama commit’i `20a986a4bbb261112700a5cea551bdef2e9d8af8`. Raporları içeren teslim commit’i ve ona ait Full CI sonucu [PR kontrollerinde](https://github.com/ErdemYy/AFET360/pull/44/checks) izlenir. Rapor commit’i kendi hash’ini içeremez. Kesin SHA ve çalışma bağlantısı PR açıklamasına kaydedilir.

## Uygulama ve kontroller

- Ana haritaya bağlı [12 ekran](DR_FE_01_ACCEPTANCE_MATRIX.md), iki dil ve iki tema. Bilimsel sınırlar, model ve tahmin durumu her ekranda gösterilir.
- [190 GET](DR_FE_01_API_PARITY_MATRIX.md) için isim ve parametre sözleşmesi, yalnız seçili görünümün istekleri, iptal, 30 saniyelik 32 girdili önbellek, sayfalama, 400 ms gecikmeli sınırlı grid sorgusu, isteğe bağlı atlas yükleme. Kaynak, referans, sürüm, geçerlilik, kalite ve belirsizlik bilgileri API sağladığı ölçüde kayıt ve yöntem ayrıntılarındadır.
- Yerel TypeScript, ESLint ve Next.js production build geçti. Vitest 15/15, Playwright 4/4 geçti. Bunlara ana harita, 3B arazi, sistem bağlantısı ve kesinti testleri dahildir. [Referans regresyonu](DR_FE_01_CROSS_HAZARD_DESIGN_PARITY_REPORT.md) 52/52. [Görsel QA](DR_FE_01_VISUAL_QA_REPORT.md) 240 yerleşim, 24 yerel görüntü.
- Graphify NOT_RUN. İzole worktree’de kapsamı doğrulanmış graf yok. Yerel Full, Integration ve Security kapıları ayrıca çalıştırılmadı. GitHub Full sonucu ayrı izlenir.

## Bilimsel sınırlar ve kabul

Bilimsel doğrulama NOT_RUN. Gerçek veritabanı testinde yalnız boş depolama ve statik metadata görüldü. Dolu seri yalnız izole test fixture’ıdır. Altı varsayılan sorgu 503 veriyor. İl geometrisi ve raster yok. Havza geometrisi ile grid noktalarının dolu gerçek veride doğrulaması bekliyor. Resmî veya operasyonel ilan, eğitilmiş model, kalibrasyon, canlı tahmin ve zarar tahmini sunulmaz.

Kullanıcı görsel incelemesi ve sınırlamaların kabulü bekleniyor. Main’e birleştirme ve sonraki faza geçiş yapılmadı.

Ek kontrolde temiz kurulumun uygulama rolünde 10 uydu ve bitki tablosu için SELECT eksikliği saptandı. Yalnız geçici önizleme DB’sine okuma izni verilince yedi bitki paneli yanıt verdi. Ayrıntılar [API matrisinde](DR_FE_01_API_PARITY_MATRIX.md).
