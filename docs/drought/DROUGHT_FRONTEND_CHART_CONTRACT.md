# AFET360 — Kuraklık Frontend Grafik Sözleşmesi

- **Zaman Serileri:** SPI/SPEI/SSMI/SRI (`1991–2020` referans ve `2021–2025` değerlendirme görsel olarak ayrılır; `NaN` boşlukları çizgiyle kapatılmaz).
- **Epizot Çizelgesi:** `CONFIRMED`, `LEFT_CENSORED`, `RIGHT_CENSORED`, `INTERRUPTED_BY_MISSING_DATA` ayrı rozetlerle gösterilir.
- **Tarımsal Anomaliler:** Ulusal World Bank tahıl serisi (`1991–2024`) açıkça `NATIONAL_SERIES_NOT_PROVINCE` etiketi taşır.
- **Tahmin Doğrulama Grafikleri:** Yalnız gerçek persisted metrikler çizilir; eksik SEAS5.1 ensemble serisinden sahte grafik üretilmez; `calibrated_probability=null` iken kalibre eğri çizilmez.
