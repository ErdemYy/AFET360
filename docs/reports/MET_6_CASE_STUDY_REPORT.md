# AFET360 — MET-6 Gerçek Türkiye Vaka Çalışmaları ve İstasyon Eşleştirme Raporu

**Tarih:** 2026-12-16 | **Sınıf:** 4 × `METEOROLOGICAL_EXTREME_CASE` *(hiçbiri doğrulanmış hortum veya dolu olayı olarak etiketlenmemiştir; `negative_label_count = 0`)*

## 1. 4 Gerçek Vaka Özeti (Open-Meteo 12 Basınç Seviyesi + GHCN/ISD Çapası)

| Vaka | Çapa Gözlem (MET-1 / MET-5R) | Model Rakım (m) | Dışlanan Yeraltı Seviye | Maks. CAPE (J/kg) / CIN | Maks. 0–6 km AGL Shear vs 10m–500hPa Proxy (m/s) | 0–1 km Shear / 0–3 km SRH (m²/s²) | Donma Seviyesi AGL (m) |
|---|---|---:|---:|---|---|---|---|
| **1. Giresun (2023-09-03)** | GHCN `TUM00017034`: **156,0 mm/24h** | 1,0 | 0 | 440,0 / 23,0 (`03Z`) | **12,42** vs 12,69 (`13Z`) | 7,18 m/s / 67,7 (24/24h) | 4.256 – 4.493 |
| **2. Edirne (2023-11-04..05)** | ISD `17050099999`: **10,6 mm/24h + 15,4 m/s gust (`15Z`)** | 65,0 | 42 | 1.000,0 / 18,0 (`12Z`) | **38,09** vs 36,36 (`05/23Z`) | 24,89 m/s / 432,75 (48/48h) | 2.579 – 3.945 |
| **3. Çankırı (2023-07-27)** | ISD `17080099999`: **24,7 m/s gust (`15Z`)** | 738,0 | 93 | 1.280,0 / 287,0 (`20Z`) | **25,89** vs 24,77 (`16Z`) | 14,81 m/s / 120,52 *(yalnız 3/24h!)* | 3.596 – 3.933 |
| **4. Kütahya (2024-11-26)** | ISD `17155099999`: **100,0 mm/24h (`06Z`)** | 974,0 | 96 | 0,0 / 0,0 | **33,62** vs 29,01 (`00Z`) | 13,30 m/s / 195,52 (24/24h) | 34,9 – 234,1 |

## 2. Bilimsel Yorum ve İstasyon Eşleştirme Sınırı
- Aynı vaka içindeki 24–48 saatlik profil dilimleri birbirinden bağımsız meteorolojik olaylar değildir.
- Noktasal ISD istasyon ölçümü ile model grid hücresi farklı mekânsal desteğe sahiptir; bu karşılaştırma bağımsız operasyonel tahmin doğrulaması değildir.
- 4 vaka üzerinden Türkiye geneli doğrulanmış sınıflandırma eşiği üretilemez.
