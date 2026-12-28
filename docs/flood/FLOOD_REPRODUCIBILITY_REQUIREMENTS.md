# AFET360 — Sel ve Taşkın Tekrarlanabilirlik Çerçevesi

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**Bağlı Standartlar:** [Tekrarlanabilirlik Standardı](../research/REPRODUCIBILITY_STANDARD.md) · [Dataset Manifest Spec](../DATASET_MANIFEST_SPEC.md)

---

## 1. Altı Zorunlu Tekrarlanabilirlik Sütunu

1. **Veri ve Kaynak Sabitleme:** İndirilen her ham veya alt-kümelenmiş dosya (COG, NetCDF, GRIB2, Parquet, GeoJSON) değişmez SHA-256 özeti, kaynak URL'si, sürüm etiketi, erişim zamanı (UTC) ve lisans kaydıyla `.local/research/flood/manifests/` altında kaydedilir (Git ve Graphify dışındadır).
2. **Ortam ve Bağımlılık Kilitleme:** Python `3.12` + `uv.lock`, Node `24` + `pnpm-lock.yaml`, GDAL/PROJ/PostGIS sürümleri her deney manifestine yazılır.
3. **Deterministik Rasgelelik:** Tüm veri bölünmeleri, bootstrap (1000 tekrar) ve ML eğitimleri sabit tohum (`seed = 42` veya açıkça kayıtlı tohum listesi) ve deterministik sıralama ile yürütülür.
4. **Kod ve Yapılandırma İzlenebilirliği:** Her deney çıktısı çalıştırıldığı exact Git commit SHA'sını, çalışma ağacının temizlik durumunu (`dirty: false`) ve tam hiperparametre/özellik konfigürasyon JSON'unu içerir.
5. **Çevrimdışı Yeniden Üretim (Offline Replay):** Bir kez indirilen ve manifestlenen pilot veri seti üzerinde tüm özellik çıkarımı, model eğitimi, kalibrasyon ve değerlendirme metrikleri internet bağlantısı olmadan bit-düzeyinde (veya belgelenmiş kayan-nokta toleransı `<= 1e-6` içinde) yeniden üretilebilir olmalıdır.
6. **Bilimsel Doğrulama vs. Yazılım Testi Ayrımı:**
   - **Yazılım Testleri (`pytest`, `vitest`, `playwright`):** Şema, CRS, sızıntı önleme, idempotency, güvenlik ve API sözleşmelerini sentetik/fixture verilerle doğrular.
   - **Bilimsel Doğrulama (FL-4..FL-7):** Gerçek gözlem ve tarihsel olaylar üzerinde PR-AUC, IoU, KGE, NSE, CRPS ve ECE metriklerini ayrı raporlar; yazılım testinin geçmesi bilimsel doğrulama yerine geçmez.
