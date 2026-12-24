# AFET360 — DROUGHT-3 ET0 Fiziksel ve Sayısal Doğrulama Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Durum:** `PASS_WITH_LIMITATIONS`

---

## 1. FAO-56 Örnek 18 Günlük Penman–Monteith Doğrulama Kontrolü

`apps/api/afet360_api/drought/evapotranspiration_spei.py` içindeki `compute_fao56_et0_daily()` fonksiyonu, FAO Irrigation and Drainage Paper 56 (Allen et al. 1998) Örnek 18 girdileriyle çalıştırılmıştır:

| Bileşen | Hesaplanan Değer | Birim | Durum |
|---|---:|---|---|
| Doyma buhar basıncı ($e_s$) | `1,9975` | kPa | `PASS` |
| Gerçek buhar basıncı ($e_a$) | `1,4086` | kPa | `PASS` |
| Buhar basıncı açığı (VPD) | `0,5889` | kPa | `PASS` |
| Eğim ($\Delta$) | `0,12211` | kPa/°C | `PASS` |
| Psikrometrik sabit ($\gamma$) | `0,06658` | kPa/°C | `PASS` |
| 2 m rüzgâr hızı ($u_2$) | `2,0793` | m/s | `PASS` |
| Atmosfer dışı radyasyon ($R_a$) | `41,0884` | MJ/m²/gün | `PASS` |
| Net radyasyon ($R_n$) | `13,2832` | MJ/m²/gün | `PASS` |
| **Günlük referans $ET_0$** | **`3,8805`** | **mm/gün** | **`VALID` (FAO-56 Örnek 18 = `3,9 mm/gün` ile uyumlu)** |

---

## 2. Ulusal 2021–2025 Aylık Yaklaşık ET0 Eğilimi ve Fiziksel Tutarlılık

| Yıl | Ulusal Yıllık Yağış (mm) | Ulusal Yıllık FAO-56 Yakl. ET0 (mm) | 1991–2020 ET0 Normaline Fark (mm) |
|---|---:|---:|---:|
| **1991–2020 Normal** | 702,52 | **757,64** | `0,00` |
| **2021** | 654,23 | 789,22 | `+31,58` |
| **2022** | 633,30 | 776,26 | `+18,62` |
| **2023** | 800,64 | 762,47 | `+4,83` |
| **2024** | 686,83 | 793,72 | `+36,08` |
| **2025** | 547,74 | **810,34** | **`+52,70`** |

- 2021–2025 döneminin tamamında ulusal atmosferik su talebi (`ET0`) 1991–2020 normalinin üzerinde seyretmiş; özellikle 2025'te `+52,70 mm` (`+%6,96`) artışla rekor talep kaydedilmiştir.
- Negatif veya fiziksel olarak tutarsız `ET0` değerleri sessizce maskelenmemiş; birim testlerinde ve ulusal koşuda tüm `8.258` geçerli kara hücresinde sonluluk ve fiziksel tutarlılık doğrulanmıştır.

---

## 3. Sınırlamalar

- Yerel ham MGM tava buharlaşması / istasyon $ET_0$ gözlemleri lisans/erişim kısıtı nedeniyle `NOT_ACQUIRED` durumundadır; bu nedenle istasyon bazlı doğrudan $ET_0$ kalibrasyon doğrulaması yapılmamıştır.
- Aylık yaklaşık FAO-56 çıktısı `APPROXIMATE_METHOD` statüsündedir ve günlük standart FAO-56 (`INSUFFICIENT_INPUTS`) yerine ikame edilmez.
