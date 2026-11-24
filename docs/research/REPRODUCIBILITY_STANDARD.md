# Yeniden üretilebilirlik standardı

| Artifact | Zorunlu alanlar |
| --- | --- |
| Dataset card | Dataset/version, AOI/grid/CRS, tarih ve destek, lisans ve dağıtım kararı, ürün sürümü, coverage, label tanımı, exclusions, leakage uyarıları, snapshot hash |
| Feature registry manifest | Registry version ve aday girdi listesi, dönüşüm, agregasyon/kapsama, as-of kanıt sınıfı, native/effective çözünürlük, fitted preprocess hash |
| Split manifest | Eğitim/tuning/calibration/test pencereleri, grup/olay anahtarları ve blok polygon/seed, purge, split hash, her dilimde prevalans |
| Run manifest | Deney kodu, commit, bağımlılık lock hash, komut, seed, CPU/GPU/sürüm/RAM, parametre, kaynak snapshot, süre ve artifact hash |
| Model card | Target ve ufuklar, model ve calibration hash, baselines, bağımsız test ve belirsizlik, false-alarm/lead-time, coverage, amaç, bilinen sınırlama ve yayın onayı |
| Prediction ledger | [İhraç, outcome ve version](PROSPECTIVE_VALIDATION.md) bağlantısı, salt eklemeli geçmiş |
| QA | Hesaplanan metrikler/CI, PR ve reliability eğrileri, karışıklık matrisi, ablation ve alt grup/harita ayrımı, ölçüm birimi ve performans bütçesi |

Ham/izinli olmayan kaynaklar dağıtılmaz. Katalog manifesti yeniden edinim talimatı ve hash kullanır. Notebook'lar ortak kodu çağırır, son model seçimi yalnız script ve config ile bağımsız yeniden üretilebilir. Fixed seeds girdi sıralaması, Python/NumPy/estimator/torch ve train worker düzeyinde. GPU deterministik olmayan işlemler ve toleranslar kayıtlı. Araştırma ekranı için sınıf dengesi, importance/SHAP, calibration ve performans haritaları model kartının sürümlü görünümleridir. Bu aşamada ekran ve eğitim işi oluşturulmadı.

Kontrol edilen ikinci çalıştırma, raw hash erişimi sağlandığında aynı split/seed ve toleransla tekrar. Lisanslı veya gizli veri erişimi için maskeli özet ve yeniden erişim adımı. [Geliştirme protokolü](../DEVELOPMENT_PROTOCOL.md)
