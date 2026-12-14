# AFET360 — Bilimsel Doğrulama ve Veri Sızıntısı Önleme Protokolü

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**Literatür Dayanağı:** Roberts vd. (2017, `FL-REF-05`); Meyer vd. (2019, `FL-REF-06`); Ploton vd. (2020, `FL-REF-07`); Gupta vd. (2009, `FL-REF-41`); Gneiting & Raftery (2007, `FL-REF-42`).

---

## 1. Göreve Özgü Değerlendirme Metrikleri

| Görev | Zorunlu Birincil Metrikler | İkincil / Tanısal Metrikler |
| --- | --- | --- |
| **Sınıflandırma / Duyarlılık** | **PR-AUC** (sınıf dengesizliği nedeniyle birincil), **Brier Score**, **ECE** (Expected Calibration Error) | ROC-AUC, Precision, Recall, F1 (seçili eşikte), Reliability Diagram |
| **Taşkın Yayılımı Segmentasyonu** | **IoU** (Jaccard), **CSI** (Critical Success Index), **Dice** | POD (Probability of Detection), FAR (False Alarm Ratio), Bias |
| **Hidrolojik Debi Öngörüsü** | **KGE** (Kling–Gupta Efficiency), **NSE** (Nash–Sutcliffe Efficiency), **RMSE / MAE** | Pik debi hatası (%), Pik zamanlama hatası (saat/gün), Hacim yanlılığı (%) |
| **Olasılıksal / Topluluk Öngörü** | **CRPS** & **CRPSS** (Skill Score vs. klimatoloji/kalıcılık), **Brier Skill Score (BSS)** | Tahmin aralığı kapsaması (PICP %50/%90), Keskinlik (Sharpness), Eşik aşım güvenilirliği |

---

## 2. Doğrulama Bölünme (Split) Tasarımı

Hiçbir model yalnızca rastgele bölünme (random split) ile kabul edilmez. Aşağıdaki 5 holdout stratejisi göreve göre zorunludur:

1. **Zamansal Holdout (Temporal Holdout):** Eğitim geçmiş yıllarda (`t <= T_split`), test kesinlikle sonraki yıllarda (`t > T_split`). Zaman serisi ve öngörü görevlerinde zorunlu.
2. **Havza-Düzeyinde Holdout (Leave-Basin-Out / Basin-Aware Spatial CV):** Aynı nehir havzası ve aynı memba-mansap su toplama zinciri asla eğitim ve test arasına bölünmez.
3. **Olay-Düzeyinde Holdout (Event-Level Holdout):** Aynı taşkın olayına ait pikseller veya ardışık günler tamamen eğitimde ya da tamamen testte yer alır.
4. **Görülmemiş Bölge Değerlendirmesi (Unseen-Region Evaluation):** Örneğin Batı Karadeniz + Meriç ile eğitilen modelin Doğu Karadeniz veya Antalya üzerinde test edilmesi (`FL-H7`).
5. **Aşırı Olay Doğrulaması (Extreme-Event Validation):** 11 Ağustos 2021 Bozkurt veya büyük Meriç taşkınları gibi kuyruk olaylarının ayrı raporlanması.

### Altı Rollü Ayrım ve Dondurulmuş Test Kuralı (FL-1 Rafinasyonu)
Model seçim sızıntısını önlemek için doğrulama bölümlendirmesi altı açık role ayrılır (gerektiğinde iç içe / nested CV uygulanır):
1. **Eğitim (`train`)**: Tüm ön-işleme (ölçekleme, eksik değer doldurma, özellik seçimi) **yalnızca eğitim katında (train-only)** fit edilir.
2. **Model Seçimi (`model_selection`)**: Hiperparametre ve mimari seçimi eğitim ve testten ayrı iç/doğrulama katında yapılır.
3. **Kalibrasyon (`calibration`)**: Olasılık kalibrasyonu (Platt/Isotonic/EMOS) model seçiminden ve final testten bağımsızdır.
4. **Eşik Seçimi (`threshold_selection`)**: Karar/uyarı eşikleri final teste bakılmadan belirlenir.
5. **Dondurulmuş Final Test (`frozen_test`)**: Tüm model kararları kilitlendikten sonra yalnızca bir kez değerlendirilir.
6. **Bağımsız Görülmemiş Havza Değerlendirmesi (`unseen_basin_holdout`)**: Pilot 4 (`pilot-04-lower-seyhan`, `holdout_protected=true`) eğitim öncesi dondurulmuş bağımsız test havzasıdır.

---

## 3. Sekiz Kritik Veri Sızıntısı Vektörü ve Engelleme Kuralları

| # | Sızıntı Vektörü | Engelleme Kuralı (Fail-Closed) |
| --- | --- | --- |
| 1 | **Komşu piksel sızıntısı** | Piksel düzeyi rastgele split yasak; en az su toplama alanı (catchment) / havza bloklaması zorunlu |
| 2 | **Örtüşen taşkın olayları** | Aynı olay ID'si ve $\pm 7$ günlük tampon pencere aynı split içinde tutulur |
| 3 | **Paylaşılan su toplama ağı** | Memba ve mansap alt havzaları aynı hidrolojik gruba atanır |
| 4 | **Gelecek yağış verisi** | Özellik zaman penceresi kesinlikle `feature_time <= issue_time` sınırıyla kesilir |
| 5 | **Geriye dönük reanaliz sızıntısı** | ERA5 / ERA5-Land `RETROSPECTIVE` etiketi taşır; gerçek zamanlı tahmin testi (`strict_as_of`) için kullanılmaz |
| 6 | **Gelecek uydu görüntüsü** | Olay sonrası SAR/optik görüntüleri yalnız hedef etiket üretiminde kullanılır, asla tahmin girdisi yapılmaz |
| 7 | **Olay sonrası haritalama ürünleri** | CEMS Rapid Mapping ve GFD yalnız doğrulama/etiket referansıdır, özellik olarak girmez |
| 8 | **Mükerrer olay kayıtları** | Çok kaynaklı katalog birleştirmede mekânsal-zamansal tekilleştirme (deduplication) split öncesinde uygulanır |
