# AFET360 — AVALANCHE-8 12 Boyutlu Bilimsel Model Hazırlık Matrisi

**Tarih:** 27 Aralık 2026 · **Kural:** Birleşik tek yüzdeyle model hazırlığı iddia edilmez (`composite_percentage_prohibited = true`).

| Bilimsel Ürün | Kaynak Erişimi | Gerçek Edinim | Coğrafi Destek | Zamansal Destek | Label Hazırlığı | Negatif Hazırlığı | Özellik | Leakage | Fit | Doğrulama | Kalibrasyon | Operasyonel |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **1. PRA Modeli (AV-4R)** | Kısmi Açık | 19/118 DEM | `%14,48` | Statik+Makro Kar | `0` Poligon | `0` Negatif | `%14,48`'de Hazır | Spatial Block Protokolü | `NOT_READY` | `NOT_VALIDATED` | `NOT_CALIBRATED` | `RESEARCH_CANDIDATE_ONLY` |
| **2. Meteorolojik Tetikleyici (AV-5R)** | ERA5 Açık / MGM Engelli | 6 Hücre, 4.320s | 6 Pilot (75 il eksik) | Retrospektif Epizot | `0` Doğal Tetikleyici | `0` Negatif | Proxy (`HN=NULL`) | Strict-as-of FAIL (ERA5) | `NOT_READY` | `NOT_VALIDATED` | `NOT_CALIBRATED` | `NOT_OPERATIONAL` |
| **3. Kar Paketi & Örtüsü (AV-3R)** | Uydu Açık / Profil Engelli | 36 Sahne + 444a ERA5 | 6 Pilot Optik / Kaba ERA5 | 2 Sezon Optik | `0` Yer Profili | Uygulanmaz | Optik Var / Stratigrafi Yok | Protokol Tanımlı | `NOT_READY` | `NOT_VALIDATED` | `NOT_CALIBRATED` | `NOT_OPERATIONAL` |
| **4. Geometrik Yayılım (AV-6R V2)** | DEM Açık / AvaFrame Bekler | 643 PRA / 2.572 Zarf | `%0,0886` AOI | Statik Senaryo | `0` Ayak İzi | Uygulanmaz | Yalnız Geometrik | Leave-Massif-Out | `NOT_READY` | `NOT_VALIDATED` | `FOREIGN_REF_UNCal` | `NOT_OFFICIAL_HAZARD` |
| **5. Mekânsal Maruziyet (AV-7R V2)** | OSM+WP Açık / Kısıtlı Engelli | 6 OSM + WP 2020 | `%0,1718` Sorgu (71 il eksik) | 2020–2026 Retrospektif | `0` Kırılganlık Eğrisi | Uygulanmaz | OSM Tamlık Bilinmiyor | Retrospektif Overlay | Uygulanmaz | Geometri QA PASS / Etki Yok | `NOT_CALIBRATED` | `EXPOSURE_OVERLAY_ONLY` |
| **6. Gelecek Olasılıksal Tahmin** | Kısmi NWP / MGM-AFAD Engelli | `0` Prospektif | `NOT_READY` | `0` Prospektif Sezon | `0` Uygun Etiket | `0` Negatif | Yüksek İrtifa/Profil Eksik | Strict-as-of Sözleşmesi | `MODEL_NOT_TRAINED` | `NOT_AVAILABLE` | `NOT_CALIBRATED` | `FORECAST_ACTIVE_FALSE` |
