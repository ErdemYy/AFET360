# AFET360 — MET-4 Soğuk Hava Dalgası, Don (`FD`) ve Buz Günü (`ID`) Araştırma Raporu

**Tarih:** 2026-12-16  
**Değerlendirme Dönemi:** `2021-01-01` — `2025-12-31` (`1991–2020` Hyndman-Fan R8 `TN10p` eşikleri).

## 1. Soğuk Hava Dalgası Tanım Karşılaştırması (2021–2025)

| Tanım ID | Eşik Türü | Min Süre | Uygun İstasyon | Toplam Epizot | Maks Süre (gün) | Minimum `Tmin` (°C) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `cw_tn10p_3d` | Yerel Takvim-Günü `TN < TN10p` | `3` | `24 / 59` | **`211`** | `8` | `-31,3` |
| `cw_tn10p_5d` | Yerel Takvim-Günü `TN < TN10p` | `5` | `24 / 59` | **`42`** | `8` | `-12,2` |
| `cw_tn10p_6d` | Yerel Takvim-Günü `TN < TN10p` | `6` | `24 / 59` | **`17`** | `8` | `-11,7` |
| `cw_abs0c_3d` | Sabit Mutlak `TN < 0,0 °C` | `3` | Tüm 59 (gözlenen) | **`1.300`** | `37` | `-34,5` |

- **Yıl Sınırını Aşan (Cross-Year) Soğuk Epizotlar:** `ALLOW_CROSS_YEAR_ASSIGN_START_YEAR` politikasıyla **`44`** adet Aralık–Ocak yıl sınırını aşan soğuk epizot tespit edilmiştir. Bu fiziksel süreklilik, yıl-sınırlı `CSDI` indeksinden açıkça ayrılır.

## 2. Öne Çıkan İstasyonlar (`cw_tn10p_3d` & Don/Buz Günleri, 2021–2025)

- **En Yüksek `cw_tn10p_3d` Epizot Sayısı:** Uşak (`57`), Erzincan (`26`), Elazığ (`16`), Van (`14`), Bolu (`13`), Muğla (`12`).
- **En Yüksek Don Günü (`FD`, `TN < 0,0 °C`) / Buz Günü (`ID`, `TX < 0,0 °C`) Toplamları (2021–2025):**
  - Kars (`TUM00017098`): `528 FD` / `88 ID`
  - Erzurum (`TUM00017096`): `480 FD` / `21 ID`
  - Uşak (`TUM00017188`): `426 FD` / `6 ID`
  - Van (`TU000017170`): `417 FD` / `4 ID`
  - Erzincan (`TUM00017092`): `409 FD` / `26 ID`

## 3. Bilimsel Sınırlar
- `FD` (`TN < 0,0 °C`) ve `ID` (`TX < 0,0 °C`) kesin eşitsizliktir (`0,0 °C` don/buz günü sayılmaz).
- 2 metre hava sıcaklığı ölçümlerinden doğrudan bitki yüzeyi donu veya tarımsal ürün hasarı çıkarılmaz (`surface_crop_damage_claim=false`).
- İlkbahar son donu / sonbahar ilk donu tarihleri iklim bölgesi ve rakıma bağlı sezon sınırlarına tabidir.
