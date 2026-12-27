# AFET360 — AVALANCHE-5 Donma-Çözülme (`0 °C` Geçişi ve Derece-Saat) Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Yöntem

- Yalnızca ardışık 1 saatlik kesintisiz adımlar arasında `0 °C` geçişleri (`freeze_to_thaw`, `thaw_to_freeze`), pozitif derece-saat (`PDH`), negatif derece-saat (`NDH`), sıcak dönem (`T > 0 °C`) ve kesintisiz donma dönemi (`T < 0 °C`) süreleri hesaplanmıştır. Eksik zaman adımlarında sahte geçiş üretilmez.

## 2. Pilot × Epizot Donma-Çözülme Geçiş Sayıları

| Pilot | `ep_2020_02_winter_storm` | `ep_2022_03_peak_snow_warming` | `ep_2024_02_winter_control` |
| --- | ---: | ---: | ---: |
| `toroslar_aladaglar` | 4 | 0 | **12** |
| `bayburt_uzengili` | 4 | 0 | **8** |
| `rize_kackar` | 2 | 0 | **8** |
| `erzurum_palandoken` | 0 | 0 | **8** |
| `van_bahcesaray` | 0 | 0 | 2 |
| `hakkari_cilo` | 0 | 0 | 0 |

2022 Mart epizodunda tüm pilotlar sürekli sıfırın altında soğuk rejimde kaldığından `0` donma-çözülme geçişi gözlenmiştir; buna karşın 2024 Şubat kontrol epizodunda Aladağlar (`12`), Bayburt (`8`), Kaçkarlar (`8`) ve Palandöken (`8`) aktif günlük `0 °C` salınımı göstermiştir.
