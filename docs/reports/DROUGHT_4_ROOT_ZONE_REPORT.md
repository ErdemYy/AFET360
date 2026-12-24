# AFET360 — DROUGHT-4 Kök Bölgesi (0–100 cm) Toprak Nemi Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Yöntem Kimliği:** `era5l_root_zone_0_100cm_thickness_weighted_v1.0`  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Kalınlık Ağırlıklı Kök Bölgesi Formülü ve Korumalar

$$\theta_{\text{rz}} = 0{,}07\,\text{swvl1} + 0{,}21\,\text{swvl2} + 0{,}72\,\text{swvl3} \quad [\text{m}^3/\text{m}^3]$$

$$W_{\text{rz}} = 70\,\text{swvl1} + 210\,\text{swvl2} + 720\,\text{swvl3} \quad [\text{mm toplam toprak suyu}]$$

- **Basit Ortalama Yasağı:** 3 katmanın basit aritmetik ortalaması yerine gerçek katman kalınlıkları (`70`, `210`, `720 mm`) kullanılmıştır.
- **L4 Dışlaması:** `l4_excluded = true` (`swvl4` 100–289 cm derin katmandır, 0–100 cm kök bölgesine dâhil edilmez).
- **Eksik Katman Koruması:** `missing_layer_renormalized = false`; L1/L2/L3 katmanlarından herhangi biri eksikse kök bölgesi kesinlikle `NaN` (`NULL`) olur.
- **PAW Ayrımı:** `is_plant_available_water = false`; $W_{\text{rz}}$ toplam toprak suyu eşdeğeridir, bitki tarafından kullanılabilir su (PAW/RAW) değildir.

---

## 2. Ulusal 0–100 cm Kök Bölgesi Toplam Toprak Suyu Özeti (8.258 Geçerli Kara Hücresi)

| Dönem / Yıl | Hacimsel Ortalama (`m³/m³`) | Toplam Su Eşdeğeri (mm) | 1991–2020 Normaline Fark (mm) |
|---|---:|---:|---:|
| **1991–2020 Referans Normal** | `0,2777` | **`277,68`** | `0,00` |
| **2021–2025 Değerlendirme Ort.** | `0,2657` | **`265,69`** | `-11,99` |
| **2023 (Onarılmış Islak Yıl)** | `0,2754` | **`275,40`** | `-2,28` |
| **2025** | `0,2569` | **`256,94`** | **`-20,74`** |
