# AFET360 — LS-4 Mekânsal-Zamansal Araştırma ve Deprem Tetikleyici Hazırlık Raporu

**Tarih:** 2026-12-16  
**Aşama:** LS-4 — Spatiotemporal Analysis & Cross-Hazard Earthquake Trigger Preparation  
**İstatistiksel Statü:** `EXPLORATORY_NOT_VALIDATED` (Pseudo-replication koruması aktif)

---

## 1. Epizot Bazlı Mekânsal-Zamansal Dağılım (Zenodo 15017591 — `10.206` Footprint / `8` Epizot)

| Epizot | İl | Footprint | Pay (%) | Medyan Alan (m²) | IQR [P25–P75] (m²) | Maks Alan (m²) | Toplam Alan (m²) |
|---|---|---:|---:|---:|---|---:|---:|
| `Dogankent_2020` | Giresun | **`5.957`** | **`%58,37`** | `182,4` | `87,6 – 413,1` | `38.776,1` | `2.310.573,9` |
| `Hopa_2015` | Artvin | `1.367` | `%13,39` | `398,0` | `216,8 – 714,2` | `11.041,2` | `864.048,5` |
| `Kaptanpasa_2017` | Rize | `1.142` | `%11,19` | `178,0` | `77,3 – 387,4` | `4.252,1` | `364.867,3` |
| `Besikduzu_2016` | Trabzon | `719` | `%7,04` | `455,3` | `249,5 – 851,4` | `34.877,6` | `570.502,2` |
| `Persembe` (`2016`) | Ordu | `633` | `%6,20` | `332,8` | `199,8 – 618,7` | `11.045,7` | `363.329,4` |
| `Of` (`2020`) | Trabzon | `295` | `%2,89` | `691,7` | `470,5 – 1.127,9` | `9.981,9` | `310.123,5` |
| `Kaptanpasa_2015` | Rize | `67` | `%0,66` | `481,1` | `275,0 – 798,9` | `2.439,7` | `44.598,2` |
| `Hopa_2012` | Artvin | `26` | `%0,25` | `974,6` | `691,1 – 1.404,0` | `32.343,4` | `61.320,2` |

- **Epizot-dengeli özetler:** Epizot başına medyan footprint sayısı **`676,0`** (min `26`, maks `5.957`). `Dogankent_2020` tek başına toplam poligonların `%58,37`'sini oluşturduğundan footprint-ağırlıklı analizler tek bir fırtınaya aşırı bağımlıdır.
- **Pseudo-replication yasağı:** `10.206` poligon yalnızca **`8` bağımsız yağış epizodunu** (`5` tarih-doğrulanmış) temsil eder. Bağımlı poligonlar üzerinde klasik bağımsız örneklem p-değeri hesaplanmamıştır.
- **Yoğunluk ≠ Olasılık:** Açık haritalama kapsam poligonu (`mapping coverage`) bulunmadığından betimleyici yoğunluk fiziksel heyelan olasılığı olarak sunulamaz.

---

## 2. Deprem Tetikleyicisi Çapraz Afet Hazırlığı (Earthquake PR #7 Uyumlu)

- `EarthquakeTriggerCandidateContract` sözleşmesi Earthquake PR #7 şemasıyla salt okunur uyumlu olarak tanımlandı (`earthquake_event_id`, `magnitude`, `magnitude_type`, `event_timestamp_utc`, `epicentral_distance_km`, `hypocentral_distance_km`, `shaking_intensity_provenance`, `ground_motion_available=False`, `causal_claim_allowed=False`).
- Kahramanmaraş eş-sismik heyelan envanterleri **`LICENSE_REVIEW_REQUIRED`** durumunda korunmuştur; ham veri indirilmemiş, sahte `PGA/PGV` üretilmemiş ve eş-sismik model eğitilmemiştir.
