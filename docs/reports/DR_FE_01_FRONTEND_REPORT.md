# DR-FE-01 · Türkiye Kuraklık Araştırmaları

**REVIEW_REQUIRED_WITH_LIMITATIONS** · [Draft PR #44](https://github.com/ErdemYy/AFET360/pull/44) · [Yerel önizleme](http://127.0.0.1:3310/drought)

Taban PR #42, `6c1da32158be8e572ec5b27b49e1dfc577dc53ec`, Full CI 51944762041 başarılı. İzole PostGIS 17 üzerinde dr_0010_forecast_verification doğrulandı. Backend değişikliği 0, migration değişikliği 0. Kalıcı kullanıcı veritabanı kullanılmadı. Artifact aktarımı yapılmadı.

Kullanıcı [PR #44](https://github.com/ErdemYy/AFET360/pull/44) kapsamındaki 12 ekranı görsel olarak inceledi ve kabul etti. Görsel durum **`USER_VISUAL_ACCEPTED`**, bilimsel ve teknik durum **`REVIEW_REQUIRED_WITH_LIMITATIONS`**. Görsel kabul sürümü `bc3edd54e2915ad757201b6be1c660c1644a6cc1` · [Full CI 51949309713](https://github.com/ErdemYy/AFET360/actions/runs/51949309713) `SUCCESS`. Belgelerin güncellendiği son commit ve Full CI sonucu [PR kontrollerinde](https://github.com/ErdemYy/AFET360/pull/44/checks) izlenir.

## Uygulama ve kontroller

- Ana haritaya bağlı [12 ekran](DR_FE_01_ACCEPTANCE_MATRIX.md), iki dil ve iki tema. Bilimsel sınırlar, model ve tahmin durumu her ekranda gösterilir.
- [190 GET](DR_FE_01_API_PARITY_MATRIX.md) için isim ve parametre sözleşmesi, yalnız seçili görünümün istekleri, iptal, 30 saniyelik 32 girdili önbellek, sayfalama, 400 ms gecikmeli sınırlı grid sorgusu, isteğe bağlı atlas yükleme. Kaynak, referans, sürüm, geçerlilik, kalite ve belirsizlik bilgileri API sağladığı ölçüde kayıt ve yöntem ayrıntılarındadır.
- Yerel TypeScript, ESLint ve Next.js production build geçti. Vitest 15/15, Playwright 4/4 geçti. Bunlara ana harita, 3B arazi, sistem bağlantısı ve kesinti testleri dahildir. [Referans regresyonu](DR_FE_01_CROSS_HAZARD_DESIGN_PARITY_REPORT.md) 52/52. [Görsel QA](DR_FE_01_VISUAL_QA_REPORT.md) 240 yerleşim, 24 yerel görüntü.
- Graphify NOT_RUN. İzole worktree’de kapsamı doğrulanmış graf yok. Yerel Full, Integration ve Security kapıları ayrıca çalıştırılmadı. GitHub Full sonucu ayrı izlenir.

## Bilimsel sınırlar ve kabul

Bilimsel doğrulama NOT_RUN. Gerçek veritabanı testinde yalnız boş depolama ve statik metadata görüldü. Dolu seri yalnız izole test fixture’ıdır. Altı varsayılan sorgu 503 veriyor. İl geometrisi ve raster yok. Havza geometrisi ile grid noktalarının dolu gerçek veride doğrulaması bekliyor. Resmî veya operasyonel ilan, eğitilmiş model, kalibrasyon, canlı tahmin ve zarar tahmini sunulmaz.

Görsel kabul kaydı yalnızca belgelere işlendi. Frontend, backend ve migration kaynakları değişmedi. PR taslak olarak korundu. Main’e birleştirme ve sonraki faza geçiş yapılmadı.

Ek kontrolde temiz kurulumun uygulama rolünde 10 uydu ve bitki tablosu için SELECT eksikliği saptandı. Yalnız geçici önizleme DB’sine okuma izni verilince yedi bitki paneli yanıt verdi. Ayrıntılar [API matrisinde](DR_FE_01_API_PARITY_MATRIX.md).
