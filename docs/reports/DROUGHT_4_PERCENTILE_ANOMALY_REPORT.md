# AFET360 — DROUGHT-4 Toprak Nemi Anomalileri, Yüzdelikler ve Şiddet Alan Oranları Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Resmî İlan Sınırı:** Araştırma yüzdelik eşikleri (`<P20`, `<P10`, `<P5`) resmî MGM kuraklık sınıfları değildir (`thresholds_not_official_mgm = true`).  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Aralık 2025 Kök Bölgesi (`0–100 cm`) Şiddet Alan Oranları

| Pencere | Geçerli Veri Alanı (`km²`) | `< P20` (Orta Düşük Nem) Alan % | `< P10` (Şiddetli Düşük Nem) Alan % | `< P5` (Aşırı Düşük Nem) Alan % |
|---|---:|---:|---:|---:|
| **SSMI-1** | `768.576,28` | `%48,73` | `%25,23` | `%14,95` |
| **SSMI-3** | `768.576,28` | `%52,74` | `%30,00` | `%21,78` |
| **SSMI-6** | `768.576,28` | **`%72,63`** | **`%50,32`** | **`%39,18`** |
| **SSMI-12** | `768.576,28` | `%65,23` | `%37,23` | `%26,32` |

- **Eksik Veri Sınıfı:** Yetersiz veri içeren 355 kıyı/maskeli ve 33 sabit serili hücre (`UNCLASSIFIED_INSUFFICIENT_DATA`) normal nem olarak kodlanmaz.
- **Yüzde Anomali Koruması:** Referans ortalaması sıfıra yakın (`< 1e-3 m³/m³`) olan durumlarda yüzde anomali `NULL` tutulur.
- **Yöntem Ayrımı:** Klasik Z-score (`soil_moisture_standardized_zscore_v1.0`) ile ampirik normal-score SSMI (`ssmi_empirical_gringorten_normal_score_v1.0`) ayrı yöntem kimlikleriyle saklanır.
