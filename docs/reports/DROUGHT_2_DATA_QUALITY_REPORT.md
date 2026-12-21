# DROUGHT-2 — Veri Kalitesi, Sızıntı ve Yazılım/Bilimsel QA Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Veri Bütünlüğü ve Sızıntı Denetimi
- **Girdi SHA-256 Parity:** 5 adet Grup A ERA5-Land NetCDF arşivi (`1989–2025`, 444 ay) `0 B` ek transferle salt okunur yüklendi; tüm dosya özetleri DROUGHT-1R manifestiyle eşleşti.
- **Eksik Veri & Negatif Yağış:** Eksik aylar hiçbir koşulda `0` ile doldurulmaz; negatif yağış olayı `0` olarak doğrulandı; 355 maskeli hücre (`284` kıyı + `71` iç su/kara) otomatik dışlandı.
- **Warm-up / Reference / Evaluation Ayrımı:**
  - `1989–1990` (`WARMUP_CONTEXT_ONLY`): yalnız kayan pencere (özellikle SPI-24) için öncül bağlam; SPI değeri üretilmez.
  - `1991–2020` (`IN_SAMPLE_CLIMATOLOGY`): 12 takvim ayına özgü Gamma parametre fitting dönemi.
  - `2021–2025` (`OUT_OF_REFERENCE_APPLICATION`): dondurulmuş parametrelerin sızıntısız uygulanması (fit, kuantil veya eşik ayarına girmez).

## 2. Yazılım Doğrulaması vs Bilimsel Doğrulama Ayrımı
- **Yazılım Testleri (`PASS`):**
  - `pytest tests/drought/`: **18/18 PASS** (tüm sentetik analitik testler `is_synthetic=true`).
  - `ruff format` / `ruff check`: **0 hata**.
  - `mypy` (13 kaynak dosya): **0 hata**.
  - Vektörleştirilmiş ↔ skaler SPI motoru iç tutarlılığı: 2.520 SPI değerinde maks fark `1,2e-7`.
  - GitHub CI (`dr_0003_meteorological_drought` recovery + güvenlik dahil): `50628199854` **SUCCESS**.
- **Çalıştırılmayan / Açık Bilimsel Kontroller (`NOT_RUN` / `NOT_ACQUIRED`):**
  - Harici referans paketle (SciPy) SPI kıyaslaması: `NOT_RUN` (`.venv`'de SciPy kurulu değil).
  - CHIRPS v2.0 / GPCC v2022 çapraz doğrulama: `NOT_ACQUIRED` (2023 ERA5-Land kuraklık sinyali bağımsız doğrulanmadı).
  - Graphify graf güncellemesi: `NOT_RUN` (kapsam doğrulanmadı).
