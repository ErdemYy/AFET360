# AFET360 — MET-7 Tipi (Blizzard) ve Kar Savrulması Araştırma Raporu

**Tarih:** 2026-12-16 | **Motor:** `evaluate_blizzard_evidence()` (`met7.blizzard_policy.v1`)

## 1. Kanıt Sınıfları ve Bilimsel Sınırlar
Tipi sınıflandırması beş ayrı kanıt düzeyini korur: `OBSERVED_DRIFTING_SNOW`, `OBSERVED_BLOWING_SNOW`, `BLIZZARD_FAVORABLE_CONDITIONS`, `BLIZZARD_CANDIDATE` ve `VERIFIED_BLIZZARD` ($\ge 15,6$ m/s rüzgâr + kar/kar savrulması + $\le 400$ m görüş + $\ge 3$ saat kesintisiz süre kanıtı).
- **Yasak Çıkarım:** Yalnızca kuvvetli rüzgâr ve düşük sıcaklık üzerinden tipi üretilmez (`NO_BLIZZARD_EVIDENCE`).
- **Resmî Eşik Ayrımı:** Araştırma eşikleri resmî MGM tipi uyarısı değildir (`is_official_mgm_threshold = false`).

## 2. 7 ISD İstasyonu / 14 İstasyon-Yılı Gerçek Sonucu
- Gözlenen kar savrulması / sürüklenmesi (`MW 36–39`): **`0` rapor**.
- `BLIZZARD_CANDIDATE` / `VERIFIED_BLIZZARD`: **`0` aday**.
- Mevcut seyrek 7 istasyonluk 2023–2024 arşivinden Türkiye geneli sürekli tipi süresi veya olasılığı üretilmemiştir.
