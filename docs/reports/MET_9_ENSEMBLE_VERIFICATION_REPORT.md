# AFET360 — MET-9 Tam 31/31 Üyeli GEFS Ensemble Doğrulama Raporu

**Model:** NOAA GEFS `0.50°` (`noaa-gefs-pds`, `pgrb2ap5`, `gec00` + `gep01..gep30`)  
**Kapsam:** 8 mevsimsel katmanlı 2023–2024 günü (00Z, `f024`, `TMP 2m`), `FULL_ROSTER` (**31/31 üye**, `248/248` çözümlenen mesaj), `n = 20` kesin eşleşen istasyon-gün çifti  
**Kalibrasyon Durumu:** `NOT_CALIBRATED` | **Strict As-Of:** `false`

## 1. CRPS ve Spread–Skill Sonuçları

| Metrik | Değer | Bilimsel Açıklama |
|--------|-------|-------------------|
| `roster_scope` | `FULL_ROSTER` (`31/31`) | Eksik üye yok; sentetik üye üretilmedi |
| **Mean Empirical CRPS** | **`1,614 °C`** | Exact $O(M \log M)$ kapalı form |
| **Mean Fair CRPS** | **`1,607 °C`** | Sonlu üye sayısı düzeltmeli CRPS |
| **RMSE of Ensemble Mean** | **`2,262 °C`** | 31 üye ortalamasının noktasal istasyon RMSE'si |
| **RMS Ensemble Spread (`ddof=1`)** | **`0,468 °C`** | 24h vadedeki ham üye yayılımı |
| **Spread / Skill Oranı** | **`0,207`** | Belirgin **under-dispersion** (yayılım yetersizliği) |

## 2. Talagrand Rank Histogram (32 Kutu, `DETERMINISTIC_MIDRANK_SPLIT`)

- Beklenen tekdüze kutu sayısı: `20 / 32 = 0,625`
- **Kenar Kutular Oranı (`edge_bin_fraction`):** **`0,600`** (`kutu 0 = 3,0`, `kutu 31 = 9,0`; tekdüze beklenti `2/32 = 0,0625`'in ~9,6 katı!).
- **Tanı:** U-şekilli ve sağ kenara yığılı rank histogramı, 0,50° grid–istasyon rakım/temsiliyet farkı ile birlikte ham GEFS 24h dağılımının **under-dispersed** olduğunu bağımsız olarak teyit etmektedir.

## 3. Brier Score, BSS ve Reliability Diagram (Küçük Örneklem Uyarısı)

- `T2m < 0 °C` (`n=20`, `base_rate = 0,05`) ve `T2m >= 20 °C` (`n=20`): Ham Brier Score = `0,000` (20 örnekli küçük pilot; `calibration_claim_allowed = false`).
- **BSS = `NULL`:** MET-3 ERA5 klimatolojisi `baseline_frozen = false` olduğundan bağımsız klimatoloji olasılığı sağlanamamış ve BSS bilinçli olarak `NULL` bırakılmıştır.
- **Mekânsal FSS:** 7 noktasal istasyon ızgaralı FSS desteklemediğinden `NOT_AVAILABLE_INSUFFICIENT_SPATIAL_REFERENCE` döndürür (motor sentetik 2B ızgaralarda `FSS = 1,0` ile doğrulanmıştır).
