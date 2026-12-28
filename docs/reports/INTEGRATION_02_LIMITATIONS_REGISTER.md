# INTEGRATION-02 · Açık sınırlar

| Konu | Durum ve gerekli doğrulama |
|---|---|
| INTEGRATION-01R | Sabit `689ed62` sürümünün kontrolü yalnız test edilen sözleşmeler ve izole veri kapsamındadır. Tüm parametreli yollar ve arşivler doğrulanmadı. |
| Veri | İlk görsel sürüm temiz PostGIS üzerinde çalıştı. 01R regresyon verisi ayrı, geçici bir veritabanıyla sınırlıdır. Kalıcı bilimsel veri aktarımı yapılmadı. Kalıcı EQ-7R, dolu araştırma arşivleri, gerçek raster ve tüm detay kimlikleri doğrulanmadı. |
| Görsel | Birleşik arayüz için USER_VISUAL_ACCEPTED kaydı 28 Aralık 2026 tarihli `468746b` sürümüne aittir. Piksel düzeyinde otomatik eşdeğerlik ölçülmedi. |
| Erişilebilirlik | Klavye ve responsive testleri tüm ekran okuyucu ve cihaz kombinasyonlarını kapsamaz. WebGL ve vektör servisi yokken harita kısıtlıdır. |
| Yerelleştirme | Ortak dil ve tema araştırma ekranlarına uygulanır. Kaynakların teknik kodları ve özgün İngilizce kapsam metinleri korunur. Sistem ekranı kendi düzenindedir. |
| Bellek | Kısa tur ölçümü uzun süreli bellek davranışını kanıtlamaz. |
| Bilimsel | MODEL_NOT_TRAINED, NOT_MODEL_READY ve NOT_CALIBRATED sınırlamaları geçerlidir. Eksik gözlem sıfır riske dönüştürülmez. Yangın edinimi ayrıdır. Tahmin, resmî uyarı, doğrulanmış nedensellik, birleşik risk puanı veya yeni bilimsel doğrulama yoktur. |
| Graphify | Yeni worktree içinde kapsamı doğrulanmış graf yoktu. Git ve dosya denetimi kullanıldı. Faz kabulü bulunmadığından graf üretilmedi. |
