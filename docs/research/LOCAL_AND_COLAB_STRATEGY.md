# Yerel bilgisayar ve Colab çalışma planı

Salt okunur tespit, 24 Kasım 2026. Windows 11, AMD Ryzen 7 7735HS, 8 çekirdek ve 16 mantıksal işlemci, 15,25 GiB RAM, C: yaklaşık 305 GiB boş. `nvidia-smi` NVIDIA GeForce RTX 4050 Laptop GPU için **6141 MiB VRAM** bildirdi. Eğitim performansı ölçülmedi. Aşağıdaki bütçeler ilk deneme üst sınırlarıdır.

| İş | İlk bütçe | Ortam ve yedek |
| --- | --- | --- |
| Parquet/GeoParquet, EDA, grid/feature agregasyonu | 2–4 thread, 2–4 GiB RSS, muhafazakâr disk 20 GiB pilot | Yerel CPU, AOI/tarih ve sütun pushdown. Bellek aşarsa sezon böl. |
| Seasonal, FWI, Logistic Regression | 2–4 thread, <4 GiB RSS | Yerel CPU, parquet partitions ve sınırlı grid. |
| Random Forest | 4 thread, <6 GiB RSS, tek eğitim | Yerel CPU, derinlik/düğüm/örnek sınırı. |
| XGBoost/LightGBM | 4 thread, <6 GiB RSS | Yerel CPU hist, quantile/early-stop. Tek iş. |
| Temporal CNN, GRU/LSTM | 4–6 GiB VRAM aday, küçük batch, <8 GiB host RSS | Yerel GPU ancak başlangıç profili ve yeterli veri. CPU/microbatch alternatifi. |
| ConvLSTM, transformer, uydu patch işleme | Önce 4–6 GiB VRAM küçük patch, daha büyük GPU ve 8–12 GiB host RAM ihtiyacı ölçüm sonrası | Lisans ve aktarım izinliyse Colab/kurum GPU, yoksa küçük patch/chunk veya deney atlanır. |

Colab GPU tipi ve süre garanti edilmez. Çıktıları düzenli izinli storage checkpoint, yeniden başlatılabilir config ve digest ile sakla. Hassas veya yeniden dağıtımı kısıtlı kaynaklar yerel kalır. Kurum hesabı ve lisans izni olmadan sağlayıcıya veri aktarma. Ürün backend entegrasyonu önce küçük yerel CPU modeli ve latency ölçümü. [Colab kaynak sınırları](https://research.google.com/colaboratory/faq.html)

Gelecekte `ml/{datasets,features,training,evaluation,experiments,notebooks,artifacts,configs}`. Notebook planı sırayla `01_data_exploration.ipynb`, `02_feature_engineering.ipynb`, `03_baseline_models.ipynb`, `04_tree_based_models.ipynb`, `05_temporal_models.ipynb`, `06_model_calibration.ipynb`, `07_spatiotemporal_validation.ipynb`, `08_model_export.ipynb`. Skript ve notebook aynı Python modülü/split config'i çağırır. Notebook gösterir, script test edilebilir ve manifest üretir. Artifact, ham veri ve ağırlık Git dışında. [Standart](REPRODUCIBILITY_STANDARD.md)
