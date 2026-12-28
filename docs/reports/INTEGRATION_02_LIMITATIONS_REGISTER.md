# INTEGRATION-02 · Açık sınırlar

| Konu | Durum ve gerekli doğrulama |
|---|---|
| INTEGRATION-01R | İlk QA sırasında #66 HEAD değişmemişti. Yayımlanmamış çalışma ağacı çalıştırılmadı. Sabit checkpoint ile API ve tarayıcı regresyonu gereklidir. |
| Veri | Temiz PostGIS üzerinde göçlerin sağladığı kayıtlar ve API metadata'sı kullanıldı. Kalıcı EQ-7R, dolu araştırma arşivleri, gerçek raster ve tüm detay kimlikleri doğrulanmadı. |
| Görsel | Eski modül onayları birleşik navigasyonu kapsamaz. Kullanıcı incelemesi açık. Piksel düzeyinde otomatik eşdeğerlik ölçülmedi. |
| Erişilebilirlik | Klavye ve responsive testleri tüm ekran okuyucu ve cihaz kombinasyonlarını kapsamaz. WebGL ve vektör servisi yokken harita kısıtlıdır. |
| Yerelleştirme | Ortak dil ve tema araştırma ekranlarına uygulanır. Kaynakların teknik kodları ve özgün İngilizce kapsam metinleri korunur. Sistem ekranı kendi düzenindedir. |
| Bellek | Kısa tur ölçümü uzun süreli bellek davranışını kanıtlamaz. |
| Bilimsel | MODEL_NOT_TRAINED, NOT_MODEL_READY ve NOT_CALIBRATED sınırlamaları geçerlidir. Eksik gözlem sıfır riske dönüştürülmez. Yangın edinimi ayrıdır. Tahmin, resmî uyarı, doğrulanmış nedensellik, birleşik risk puanı veya yeni bilimsel doğrulama yoktur. |
| Graphify | Yeni worktree içinde kapsamı doğrulanmış graf yoktu. Git ve dosya denetimi kullanıldı. Faz kabulü bulunmadığından graf üretilmedi. |
