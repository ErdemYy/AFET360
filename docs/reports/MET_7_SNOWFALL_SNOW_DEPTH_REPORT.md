# AFET360 — MET-7 Kar Yağışı ve Kar Derinliği (GHCN-Daily) Araştırma Raporu

**Tarih:** 2026-12-16 | **Motor:** `winter_hazards.py` (`met7.snow_research_policy.v1`) | **Ek Dış Transfer:** `0 B`

## 1. 59 GHCN-Daily İstasyon Arşivinde Gerçek Kapsam (1991–2025)
- **Günlük Yeni Kar Yağışı (`SNOW`):** **`0 / 59` istasyon** (`0` satır -> `NOT_AVAILABLE` / `NULL`). Kar verisi bulunmayan istasyonlar **asla kar yağmayan istasyon** olarak sınıflandırılmaz ve eksik günler sıfırla doldurulmaz.
- **Kar Örtüsü Derinliği (`SNWD`):** **`43 / 59` benzersiz istasyon** (`27.490` temiz + `312` QC bayraklı reddedilen kayıt: `W=176, G=83, M=24, O=17, I=12`).
  - **1991–2020 Referans Dönemi (Baseline):** `42/59` istasyon, `18.644` geçerli kayıt, `18.644` kar örtülü gün ($\ge 1$ cm), maksimum **`136,9 cm`** (`TUM00017099` Ağrı, `2016-01-25`), medyan `7,1 cm`.
  - **2021–2025 Değerlendirme Dönemi (Evaluation):** `40/59` istasyon, `8.846` geçerli kayıt, `4.254` kar örtülü gün ($\ge 1$ cm), maksimum **`119,9 cm`** (`TU000017170` Van, `2022-03-20`), medyan `0,0 cm`.
- **En Yüksek SNWD Kaydedilen 5 İstasyon:** `TUM00017099` (`136,9 cm`), `TU000017170` (`130,0 cm`), `TUM00017096` (`119,1 cm`), `TUM00017234` (`115,1 cm`), `TUM00017204` (`115,1 cm`).

## 2. Fiziksel ve Zamansal Sınırlar
- GHCN-Daily ham birimi `mm`'dir; `cm`'ye dönüştürülür. `SNOW` asla SWE veya sıvı yağış olarak sunulmaz.
- Ardışık 1 günlük `SNWD` değişimleri (`3.477` artış, `9.207` azalış; maks. 1 günlük artış `118,9 cm` — `TU000017170`, `2022-03-20`) sıkışma, erime, taşınım ve ölçüm etkilerini içerdiğinden **yeni kar yağışı veya SWE değildir**.
- Sürüm kontrollü araştırma eşikleri (`5, 10, 20, 30 cm`) resmî MGM uyarısı değildir. MET-5R yıl-geçişli kış sezonu (`DJF`, `NDJFM`, `HYDRO`, sınır yılları `PARTIAL_BOUNDARY`) korunmuştur.
