# Deney planı

| Deney | Karşılaştırma | Kilit ve çıktı |
| --- | --- | --- |
| E0 | Arşiv örtüşmesi, gözlem kapsaması, eksik özellik ve prevalans | AOI, grid, etiket ve split manifesti |
| E1 | Prevalans, FWI, Logistic Regression | Aynı evren ve ufuklarda ilk ölçüm |
| E2 | Random Forest ve XGBoost veya LightGBM | Sabit CPU bütçesi ve eğitim içi tuning. Meteoroloji/coğrafya ablasyonu |
| E3 | Kalibrasyon ve yürürlükteki koşu verisiyle ileri zaman testi | Eşik, güven aralığı, hata analizi ve model kartı |
| E4 | Zamansal derin öğrenme | Yeterli bağımsız olay, tahmin arşivi ve klasik yöntem karşısında gerekçe varsa Phase 12 |

Deney anahtarı girdi ve split hash'leri, sürüm, seed, değişken grubu ve zaman ufkunu kapsar. Test bir kez açılır. Yeniden model seçimi gerekiyorsa yeni tutulmuş dönem gerekir. [Kabul metrikleri](ACCEPTANCE_METRICS.md)
