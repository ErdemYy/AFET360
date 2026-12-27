# AFET360 — AVALANCHE-3R Kar Klimatolojisi ve DJF/JFM Yeniden Hesaplama Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av3r_conservative_v2` · **Maske:** `8258` geçerli Türkiye kara hücresi (konservatif alan ağırlıklı)

## 1. Mevsimsel ve Yıllık Özet (1991–2020 Referans vs 2021–2025 Değerlendirme)

- **Gerçek Cross-Year DJF Kışı Tanımı:** Kış yılı `Y` için `Aralık(Y-1) + Ocak(Y) + Şubat(Y)` (30/30 tam referans kışı, 5/5 tam değerlendirme kışı; eksik aylı sezonlar `complete` sayılmaz).
- **Aylık Süre Ağırlıklandırması:** Gün sayısı ağırlıklı (artık yıllar dahil `calendar.monthrange`) ve eşit ay ağırlıklı ortalamalar ayrı ayrı raporlanır.
- **Kısa Dönem Atıf Koruması:** 2021–2025 beş yıllık kısa değerlendirme penceresindeki fark tek başına uzun dönem iklim değişikliği atfı olarak sunulamaz.

| Nicelik | 1991–2020 Referans (mm) | 2021–2025 Değerlendirme (mm) | Fark (%) |
| --- | --- | --- | --- |
| Gerçek DJF Kışı (Gün Ağırlıklı) | `36.868` | `21.207` | `-42.48%` |
| Gerçek DJF Kışı (Eşit Ay Ağırlıklı) | `37.453` | `21.740` | `-41.95%` |
| JFM Kışı (Gün Ağırlıklı) | `50.668` | `31.156` | `-38.51%` |
| JFM Kışı (Eşit Ay Ağırlıklı) | `50.863` | `31.391` | `-38.28%` |
| Yıllık Ortalama SWE (Gün Ağırlıklı) | `16.868` | `9.963` | `-40.94%` |
| Hücre Bazlı Yıllık Maksimumların Ortalaması (`E[max_m SWE_c]`) | `74.318` | `48.008` | `-35.40%` |
| Ulusal Aylık Ortalama SWE Maksimumu (`max_m E[SWE]`) | `63.586` | `40.993` | `-35.53%` |

## 2. Takvim Ayı Klimatolojisi (1991–2020 vs 2021–2025)

| Ay | Ref SWE (mm) | Eval SWE (mm) | Fark (mm) | Fark (%) | Ref Kar Yağışı `sf` | Ref Kar Erimesi `smlt` |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | 38.177 | 19.135 | -19.042 | -49.88% | 1.335 (41.40 mm/ay) | 0.541 (16.76 mm/ay) |
| 02 | 57.632 | 38.642 | -18.990 | -32.95% | 1.257 (35.61 mm/ay) | 0.846 (23.93 mm/ay) |
| 03 | 56.781 | 36.395 | -20.386 | -35.90% | 0.905 (28.06 mm/ay) | 1.325 (41.06 mm/ay) |
| 04 | 28.400 | 16.839 | -11.560 | -40.71% | 0.332 (9.95 mm/ay) | 1.542 (46.26 mm/ay) |
| 05 | 3.928 | 0.701 | -3.227 | -82.15% | 0.037 (1.14 mm/ay) | 0.420 (13.02 mm/ay) |
| 06 | 0.050 | 0.001 | -0.049 | N/A | 0.001 (0.02 mm/ay) | 0.009 (0.28 mm/ay) |
| 07 | 0.000 | 0.000 | +0.000 | N/A | 0.000 (0.00 mm/ay) | 0.000 (0.00 mm/ay) |
| 08 | 0.000 | 0.000 | +0.000 | N/A | 0.000 (0.00 mm/ay) | 0.000 (0.00 mm/ay) |
| 09 | 0.004 | 0.003 | -0.002 | N/A | 0.003 (0.08 mm/ay) | 0.002 (0.07 mm/ay) |
| 10 | 0.160 | 0.111 | -0.049 | -30.35% | 0.065 (2.01 mm/ay) | 0.039 (1.22 mm/ay) |
| 11 | 3.118 | 1.632 | -1.486 | -47.65% | 0.457 (13.70 mm/ay) | 0.227 (6.80 mm/ay) |
| 12 | 16.504 | 8.008 | -8.497 | -51.48% | 1.024 (31.75 mm/ay) | 0.420 (13.03 mm/ay) |
