# AFET360 — AVALANCHE-5 → AVALANCHE-5R Önce / Sonra Bilimsel Sonuç Karşılaştırma Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av5.v1` → `av5r.v2r` · **Yeni Dış Transfer:** `0 B`

## 1. Kök Nedenler (Sonuçların Değişme Nedenleri)

AV-5R yeniden hesaplamasında sonuçların değişmesi gizlenmemiş, üç bilimsel kök neden ile doğrulanmıştır:
1. **Eş zamanlı (co-temporal) saatlik değerlendirme:** AV-5 dönem maksimum rüzgârı + dönem ortalama yönü + 240s ortalama SWE + farklı saatlerdeki maksimum `SF_WE_24H`/`ΔT_24H` değerlerini birleştiriyordu. AV-5R yalnızca aynı `valid_time_utc` saatindeki gözlemleri birleştirdiğinden, şişirilmiş bileşik skorlar gerçekçi biçimde düşmüş (örn. `erzurum_palandoken` 2020-02: `0,3604 → 0,1972`; `toroslar_aladaglar` 2020-02: `0,5360 → 0,2096`), buna karşın dönem ortalama yönü yüzünden AV-5'te yanlışlıkla `SX_AZIMUTH_UNSUPPORTED` kalan 9 epizotta desteklenen saatler (53–142 saat/epizot) doğru şekilde hesaplanmıştır.
2. **Gerçek pilot coğrafi merkezleri (`PILOT_REGIONS` bbox):** Manuel yaklaşık `PILOT_CENTERS_LATLON` yerine gerçek pilot sınırları kullanılınca 4 pilotun merkez native hücresi güncellenmiştir (`bayburt_uzengili` `40.20N→40.50N`, `erzurum_palandoken` `39.80N,41.20E→39.90N,41.30E`, `rize_kackar` `40.90N,41.10E→40.80N,41.20E`, `toroslar_aladaglar` `37.90N,35.10E→37.80N,35.20E`). Bu nedenle `toroslar_aladaglar` 2020-02 RoS uygun saat sayısı `3 → 4` saat (`1` bağımsız ardışık epizot) olmuştur.
3. **Tam çok-hücreli PRA–grid crosswalk:** Tek hücre/pilot yerine tüm 26 kesişen native `0,1°` hücre ile kesişim hesaplandığından ilişki sayısı `528 → 2.169` (`723` benzersiz mekânsal ilişki, `643/643` PRA) olmuştur.

## 2. 18 Pilot-Epizot Önce / Sonra Karşılaştırma Tablosu

| Pilot | Epizot | Rüzgâr-Kar Skoru (`AV-5 → AV-5R`) | RoS Saat (`AV-5 → AV-5R`, Epizot) | Bileşik Skor (`AV-5 → AV-5R`, Eş Zamanlı Saat) | Crosswalk (`AV-5 → AV-5R`) |
| --- | --- | --- | --- | --- | --- |
| `bayburt_uzengili` | `ep_2020_02_winter_storm` | `None → 0,4905` (`71h`) | `0 → 0` (`0`) | `None → 0,2644` (`80h`) | `0 → 212` |
| `erzurum_palandoken` | `ep_2020_02_winter_storm` | `0,6050 → 0,3854` (`160h`) | `0 → 0` (`0`) | `0,3604 → 0,1972` (`163h`) | `18 → 157` |
| `hakkari_cilo` | `ep_2020_02_winter_storm` | `0,3897 → 0,3897` (`106h`) | `0 → 0` (`0`) | `0,4253 → 0,3279` (`153h`) | `21 → 34` |
| `rize_kackar` | `ep_2020_02_winter_storm` | `0,5029 → 0,4915` (`119h`) | `0 → 0` (`0`) | `0,4213 → 0,2507` (`140h`) | `14 → 57` |
| `toroslar_aladaglar` | `ep_2020_02_winter_storm` | `0,5903 → 0,4285` (`99h`) | `3 → 4` (`1`) | `0,5360 → 0,2096` (`121h`) | `4 → 90` |
| `van_bahcesaray` | `ep_2020_02_winter_storm` | `None → 0,4925` (`58h`) | `0 → 0` (`0`) | `None → 0,3386` (`76h`) | `119 → 173` |
| `bayburt_uzengili` | `ep_2022_03_peak_snow_warming` | `0,4772 → 0,4407` (`146h`) | `0 → 0` (`0`) | `0,2912 → 0,2113` (`157h`) | `0 → 212` |
| `erzurum_palandoken` | `ep_2022_03_peak_snow_warming` | `None → 0,3274` (`95h`) | `0 → 0` (`0`) | `None → 0,1637` (`101h`) | `18 → 157` |
| `hakkari_cilo` | `ep_2022_03_peak_snow_warming` | `None → 0,3897` (`59h`) | `0 → 0` (`0`) | `None → 0,2434` (`107h`) | `21 → 34` |
| `rize_kackar` | `ep_2022_03_peak_snow_warming` | `0,4631 → 0,4331` (`147h`) | `0 → 0` (`0`) | `0,2881 → 0,2357` (`172h`) | `14 → 57` |
| `toroslar_aladaglar` | `ep_2022_03_peak_snow_warming` | `0,2756 → 0,2369` (`200h`) | `0 → 0` (`0`) | `0,1703 → 0,1261` (`211h`) | `4 → 90` |
| `van_bahcesaray` | `ep_2022_03_peak_snow_warming` | `None → 0,4247` (`66h`) | `0 → 0` (`0`) | `None → 0,2716` (`91h`) | `119 → 173` |
| `bayburt_uzengili` | `ep_2024_02_winter_control` | `None → 0,4504` (`59h`) | `0 → 0` (`0`) | `None → 0,3497` (`64h`) | `0 → 212` |
| `erzurum_palandoken` | `ep_2024_02_winter_control` | `0,4149 → 0,3718` (`182h`) | `0 → 0` (`0`) | `0,2812 → 0,1632` (`195h`) | `18 → 157` |
| `hakkari_cilo` | `ep_2024_02_winter_control` | `0,2519 → 0,2182` (`169h`) | `0 → 0` (`0`) | `0,1622 → 0,1193` (`204h`) | `21 → 34` |
| `rize_kackar` | `ep_2024_02_winter_control` | `None → 0,4915` (`142h`) | `0 → 0` (`0`) | `None → 0,4027` (`165h`) | `14 → 57` |
| `toroslar_aladaglar` | `ep_2024_02_winter_control` | `None → 0,1902` (`93h`) | `0 → 0` (`0`) | `None → 0,1507` (`137h`) | `4 → 90` |
| `van_bahcesaray` | `ep_2024_02_winter_control` | `None → 0,2234` (`53h`) | `0 → 0` (`0`) | `None → 0,1171` (`64h`) | `119 → 173` |

## 3. Artifact SHA-256 Özeti

- `av5r_dynamic_triggers_summary.json`: `3573b1fcd695288dcfc7651acf59132cb89f004e5b4dce2e29525065b0cbc1bb`
- `av5r_full_pra_weather_crosswalk.json`: `bdb845a4d1748b21736fa2fa8f86194685f6b1a556b8f10e37eb2e5ccfd8a8cf`
- `av5r_artifact_manifest.json`: `7b4a59fa44c3b40cbecd44218a09bc6fdc3b537025e7a38e862b67a22207f9fb`
