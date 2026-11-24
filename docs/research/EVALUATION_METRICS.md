# Değerlendirme metrikleri

| Soru | Ölçüt | Yorum |
| --- | --- | --- |
| Nadir pozitifleri sıralıyor mu? | PR-AUC/AP, ROC-AUC | PR eğrisi tanımı ve AP integrasyonu belirtilir, yaygınlık null çizgisi. ROC-AUC tek başına yeterli değil. |
| Alarm ve kaçırma dengesi | Precision TP/(TP+FP), Recall/POD TP/(TP+FN), F1, CSI TP/(TP+FP+FN) | Önceden kilitli eşik, ufuk ve sezon, tanımsız paydalarda NA |
| Yanlış alarm nasıl ölçülür? | FAR = FP/(TP+FP), FPR = FP/(FP+TN) | FAR uyarıların, FPR gerçek negatiflerin içindeki yanlışı gösterir. İkisi ve günlük alarm yükü ayrı. |
| Olasılık güvenilir mi? | Brier, log loss, Brier Skill Score = 1−BS/BS_ref, reliability ve ECE | Uygun skor, baseline training-only. Log loss için clipping önceden belirlenir. Bin sayısı, örnek ve belirsizlik birlikte. |
| Zamanında mı? | Warning Lead Time = first detection acquisition time − first eligible forecast issue time | Eşiği ve kilitli cluster match kuralı gerekir. Uydu tespiti ölçümüdür, tutuşma zamanı değildir. Medyan/quantile ve uyarısız olaylar. |
| Kaçınma işe yarıyor mu? | Risk–coverage, prediction coverage, alt grup kapsamı | Coverage = tahmin verilen / önceden tanımlı uygun evren. Operasyon yükü için bütün talep evreni ayrıca. Risk yanlış karar/proper loss, eşit kapsama kıyası. |
| Transfer ne kaybettiriyor? | Spatial Generalization Gap = dış alan metrik − karşılaştırılabilir iç metrik | Metrik yönü, prevalans ve bağımsız blok aralığı belirtilir. |
| Çalıştırılabilir mi? | Inference p50/p95, peak RSS, model artifact boyutu | Donanım, model yükleme dahil/hariç, batch, thread ve warm-up kaydı. |

ROC/PR ve kalibrasyon ufuklara göre, hem deterministik coverage eşiği hem de sabit kabul edilen destek üstünde. F1 ve CSI için eşik yalnız validasyon/kalibrasyonda. Hipotezler için paired block CI ve etki büyüklüğü. Birincil H1/H2/H3/H5 ve ufuk ailesi için istatistiksel düzeltme ön kayıtta belirlenir (ör. Holm, ikincil keşifsel sonuç işareti). Yüksek Accuracy bilimsel yayın kapısı değildir. [Saito ve Rehmsmeier](https://doi.org/10.1371/journal.pone.0118432) · [Aday eşikler](ACCEPTANCE_METRICS.md)
