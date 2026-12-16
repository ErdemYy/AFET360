# AFET360 — MET-4 Sıcak Hava Dalgası ve Bileşik Gündüz/Gece Sıcaklığı Araştırma Raporu

**Tarih:** 2026-12-16  
**Değerlendirme Dönemi:** `2021-01-01` — `2025-12-31` (baz-dışı değerlendirme; `1991–2020` Hyndman-Fan R8 eşikleri).

## 1. Tanım Duyarlılığı Karşılaştırması (2021–2025)

| Tanım ID | Eşik Türü | Min Süre | Uygun İstasyon | Toplam Epizot | Maks Süre (gün) | Pik `Tmax` (°C) |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `hw_tx90p_3d` | Yerel Takvim-Günü `TX > TX90p` | `3` | `20 / 59` | **`398`** | `14` | `45,2` |
| `hw_tx90p_5d` | Yerel Takvim-Günü `TX > TX90p` | `5` | `20 / 59` | **`133`** | `14` | `45,1` |
| `hw_tx90p_6d` | Yerel Takvim-Günü `TX > TX90p` | `6` | `20 / 59` | **`85`** | `14` | `45,1` |
| `hw_abs35c_3d` | Sabit Mutlak `TX >= 35,0 °C` | `3` | Tüm 59 (gözlenen) | **`513`** | `69` | `46,8` |

## 2. Öne Çıkan İstasyonlar (`2021–2025`, Yerel Yüzdelik vs Sabit `35 °C`)

| İstasyon | Ad | `hw_tx90p_3d` | `hw_tx90p_5d` | `hw_tx90p_6d` | `hw_abs35c_3d` | Gözlem |
| :--- | :--- | ---: | ---: | ---: | ---: | :--- |
| `TUM00017234` | AYDIN | `52` | `26` | `16` | `35` | Ege vadisi yüksek frekans |
| `TUM00017292` | MUGLA | `42` | `18` | `11` | `27` | Güneybatı Anadolu |
| `TU000017375` | FINIKE | `35` | `13` | `10` | `18` | Akdeniz kıyı kuşağı |
| `TUM00017084` | CORUM | `34` | `10` | `7` | `6` | İç Anadolu'da yerel anomali vs sabit eşik farkı |
| `TUM00017070` | BOLU | `32` | `7` | `4` | `2` | Serin iklimde sabit `35 °C` yerel sıcak dalgalarını kaçırır |
| `TUM00017188` | USAK | `25` | `5` | `3` | `7` | İç Ege rakım etkisi |

## 3. Gece Sıcaklığı (`TR`) ve Bileşik Gündüz/Gece Sıcaklığı

- **En Yüksek Tropikal Gece (`TR`, `TN > 20,0 °C`, 2021–2025 toplamı):** Mersin (`694`), İskenderun (`680`), Şanlıurfa (`600`), Finike (`540`), Siirt (`526`).
- **Bileşik Gündüz/Gece Epizotları (`19` çift-uygun istasyon, aynı takvim günü zorunlu):**
  - `compound_tx90p_tn90p_3d`: **79** epizot (`TX > TX90p` VE `TN > TN90p`).
  - `compound_tx90p_tr20_3d`: **37** epizot (`TX > TX90p` VE `TN > 20,0 °C`).
- **Bilimsel Uyarı:** Tropikal gece ve bileşik sıcaklık sayıları sağlık vakası, morbidite veya ölüm riski olarak sunulmaz (`health_impact_or_mortality_claim=false`). Eksik günler epizot sürekliliğini bozar ve asla sıcak gün sayılmaz.
