# Bilimsel kabul metrikleri

Faz 0 eşikleri adaydır ve ilk sonuç görülmeden Phase 4 deney kaydında onaylanır. Hiçbir satır gerçekleşmiş başarı değildir.

| Kapı | Aday ölçüm |
| --- | --- |
| Veri | Ufuk başına kilitli testte en az 30 bağımsız pozitif olay kümesi, 2 mevsimsel dönem ve 3 coğrafi blok. Test dilimlerinin her biri için kapsama raporu. Yetersizlik INSUFFICIENT_DATA. |
| Leakage | As-of zaman ve split kontrollerinde sıfır ihlal. Tüm özellikler kaynak sürümüne bağlı. |
| Ayrım ve olasılık | Ufuk başına en güçlü uygun baseline'a karşı PR-AUC farkının blok bootstrap %95 alt sınırı > 0 ve Brier baseline'dan kötü değil. ROC-AUC, Brier, reliability diagram ve ECE (bin tanımı, örnek sayısı) birlikte. |
| Eşik | Validasyonda kilitlenen eşikte Precision, Recall, F1, False Alarm Rate = FP/(FP+TN), ayrıca günlük yanlış alarm yükü. Operatör kapasitesi bilinmeden saha eşiği önerilmez. |
| Zaman ve fiziksel çıktı | Detection lead time, ilk geçerli ihraç zamanı ile ilk doğrulanan tespit arasındaki fark. Uyarısız olay payı ayrıca. MAE/RMSE yalnız sürekli, birim uyumlu çıktılarda (ör. günlük debi ve sıcaklık). |
| Belirsizlik ve tekrar | Bloklu belirsizlik, bölge/ufuk tablosu ve model kartı tamamlanır. Aynı manifest, seed ve çevre ile tolerans belgelenerek ikinci çalıştırma. |

Olasılık yayını için kalibrasyon kanıtı ve uygun metrikler gerekir. Başarısız ufuk için geçerli bilimsel koşullarda açıkça etiketlenen endeks veya uygun boş durum sunulur. Türkiye kapsamına geçiş için bağımsız bölgelerde dış geçerleme ve kaynak kapsama/lisans kabulü gerekir. Operasyonel uyarı ayrı Phase 10/13 kapısıdır.
