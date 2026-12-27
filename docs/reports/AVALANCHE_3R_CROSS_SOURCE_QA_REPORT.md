# AFET360 — AVALANCHE-3R MODIS ve Çapraz Kaynak QA Raporu

**Tarih:** 27 Aralık 2026 · **Bağımsız Saha Doğruluğu:** `FALSE` (`is_ground_truth_accuracy=false`)

## 1. Fiziksel Eşdeğer Olmama ve Destek Korumaları

- MODIS `NDSI_Snow_Cover` (0–100) kalibre edilmiş fraksiyonel kar örtüsü (FSC) değildir; bu nedenle MODIS NDSI ile Sentinel-2 ikili kar örtüsü oranı arasındaki karşılaştırmalar **`NON_EQUIVALENT_EXPLORATORY_COMPARISON`** olarak sınıflandırılmış, konvansiyonel `bias` ve `mae` değerleri eşdeğer doğrulama metriği olarak üretilmemiştir (`NULL`).
- Her kaba MODIS 500 m hücresi içinde AOI kesişimindeki Sentinel-2 20 m pikselleri için toplam kesişen destek, geçerli optik destek, karlı destek, karsız destek ve bulut/eksik destek ayrı hesaplanmıştır.
- Aynı gün etiketi aynı gözlem zamanı anlamına gelmez (`same_day_equals_same_time=false`); sensörlerin gerçek edinim zamanları korunur.

## 2. MODIS Terra vs Sentinel-2 L2A Ortak Destek Kar/Karsız Uyumu

| Pilot | Tarih | Sınıf | Ortak Geçerli MODIS Hücresi | Bias | MAE | Kategorik Uyum | Cohen Kappa | S2 Geçerli / Toplam Piksel |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `bayburt_uzengili` | `2024-08-29` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `550` | `None` | `None` | `1.0` | `None` | `268783/278381` |
| `bayburt_uzengili` | `2024-02-11` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `322` | `None` | `None` | `0.9969` | `0.0` | `262511/278381` |
| `erzurum_palandoken` | `2024-08-29` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `43` | `None` | `None` | `1.0` | `None` | `6262/6392` |
| `erzurum_palandoken` | `2024-02-11` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `91` | `None` | `None` | `0.7912` | `0.0` | `279435/285450` |
| `hakkari_cilo` | `2024-08-23` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `206` | `None` | `None` | `0.9806` | `0.0` | `87772/95998` |
| `hakkari_cilo` | `2024-03-11` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `212` | `None` | `None` | `1.0` | `None` | `92635/95998` |
| `rize_kackar` | `2024-08-21` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `430` | `None` | `None` | `1.0` | `None` | `210697/276773` |
| `rize_kackar` | `2024-02-26` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `537` | `None` | `None` | `1.0` | `None` | `257199/276773` |
| `toroslar_aladaglar` | `2024-08-17` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `576` | `None` | `None` | `1.0` | `None` | `286327/291577` |
| `toroslar_aladaglar` | `2024-02-24` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `124` | `None` | `None` | `0.9919` | `0.7961` | `78685/89465` |
| `van_bahcesaray` | `2024-08-23` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `308` | `None` | `None` | `1.0` | `None` | `284257/290392` |
| `van_bahcesaray` | `2024-02-20` | `NON_EQUIVALENT_EXPLORATORY_COMPARISON` | `160` | `None` | `None` | `0.9313` | `0.0` | `211785/217658` |
