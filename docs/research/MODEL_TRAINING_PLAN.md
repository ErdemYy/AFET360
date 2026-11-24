# Model eğitim planı

**Hedef** Muğla nominal 10 km grid, günlük UTC issue, 24/48/72 saatlik yeni gözlenebilir VIIRS kümesi. 5 km yalnız veri destek/duyarlılık deneyi. Train exposure ve label mask ön koşulu. `dataset_version` ve `label_version` henüz aday.

| Sıra | Model | Kullanım ve seçim |
| --- | --- | --- |
| 1 | Seasonal climatology / historical frequency / persistence | Eğitimde ay veya yıl-günü ve grid grubu. Az örnek hücrelerde shrinkage. Persistence yalnız önceki erişilebilir tehlike skoruna anlamlı. Mevcut devam eden yangın tespiti yeni küme hedefi için uygun referans sayılmaz. |
| 2 | FWI | Meteoroloji tehlike endeksi. Aynı NWP/lead ve warm-up. Olasılık kıyasına validation eğitimli sigmoid/isotonic; skor ranking ayrı. |
| 3 | Logistic Regression | Standardize ve düzenlileştir. Ağırlıklandırma yalnız eğitimde. Ayrı kalibrasyon split'i. |
| 4 | Random Forest | Uzamsal statik girdilere overfit kontrolü, min leaf ve derinlik, permutation importance blok kontrollü. |
| 5 | XGBoost / LightGBM | Sabit tuning bütçesi, early stopping iç validation. Cpu profilini ve calibration farkını raporla. |
| 6 | Temporal CNN, GRU/LSTM | Diziler ve yeterli olay/sezon varsa. Padding mask, seed tekrarı ve önceki ufuk kesimi. |
| 7 | ConvLSTM, Temporal Transformer | Geniş güvenilir gözlem ve grid patch, daha basit model üstünde gerekçeli. Yetersizlikte atla. |

Hiperparametreler nested split'te. Eşik ve kalibratör farklı calibration satırlarından. En iyi model seçimi AP, Brier, false alarm/kaçırma, kapsama, tolerans aralığı ve kaynak bütçesinin birlikte değerlendirilmesine bağlı. Eksik değer, imputation, class weights ve feature selection yalnız training fit. Tüm kaynakları ortak destek üzerinde kıyasla. RF/boosting SHAP, logistic katsayı ve permutation açıklamalarını örnek/bağlamla sun. Açıklama nedensellik iddiası doğurmaz. [Yerel ve Colab](LOCAL_AND_COLAB_STRATEGY.md) · [Deneyler](EXPERIMENT_PROTOCOL.md)
