# AFET360 — MODEL-01 Ortak Cross-Hazard Özellik (Shared Feature) Envanteri

**Tarih:** 29 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01`  
**Kaynak Veri Seti:** Copernicus CDS `derived-era5-single-levels-daily-statistics` (`DOI: 10.24381/cds.4991cf48`, `CC-BY-4.0`)  
**Bilimsel Statü:** `MODEL_NOT_TRAINED` · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false`

---

## 1. Doğal Grid, Kapsam ve Değişken Sınırı

- **Doğal Çözünürlük:** `0,25° × 0,25°` (`EPSG:4326`) — doğal meteorolojik grid çözünürlüğü korunur; yapay downscaling yapılmaz.
- **Türkiye Sınırlayıcı Kutusu (NWSE):** `[42,25, 25,50, 35,75, 45,00]` (`27 × 79 = 2.133` dikdörtgen bbox hücresi; Türkiye ile kesişen **`1.467`** native hücre).
- **Bu Arşivden Doğrudan Elde Edilebilen Yalnızca 3 Değişken:**
  1. `2m_temperature` (`daily_maximum`, `K → °C`)
  2. `2m_temperature` (`daily_minimum`, `K → °C`)
  3. `total_precipitation` (`daily_sum`, `m → mm`)
- **Kesinlikle Uydurulmayacak (Yasaklı Türetim) Değişkenler:** Mevcut günlük `Tmax/Tmin/PRCP` arşivinden **bağıl nem (`RH`)**, **10 m rüzgâr hızı/hamlesi**, **kar su eşdeğeri (`SWE`) / kar derinliği (`HN`)**, **toprak nemi (`swvl1..4`)**, **FAO-56 Penman-Monteith `ET0`** veya **tam Kanada Yangın Hava İndeksi (`FWI/FFMC/DMC/DC/ISI/BUI`)** uydurulmaz.
- **Strict-As-Of ve Reanaliz Sınırı:** ERA5 günlük istatistikleri reanaliz ürünüdür (`reanalysis_is_operational_forecast_input=false`). Operasyonel tahmin girdisi olarak sunulamaz; yalnızca retrospektif klimatoloji ve araştırma özelliği (`t_feature_day <= t_event_day - 1 gün UTC`) olarak kullanılır.
- **Aylık ERA5-Land İzolasyonu:** `DROUGHT-2R/3R/4R/6R/7R` kapsamındaki onarılmış aylık `0,10°` ERA5-Land arşivi (`era5_land_turkiye_spi_v2_repaired_1989_2025.npz`, SHA-256 `2a6ab492c8c35905...`) ile günlük `0,25°` ERA5 arşivi birbirine karıştırılmaz; her ikisinin provenance zinciri ayrı tutulur.

---

## 2. Yeniden Kullanılan Mevcut Mekânsal Crosswalk'lar (`0 B` Ek Transfer)

| Crosswalk Katmanı | Kapsam & Birim | Kaynak Faz | CRS | Kullanım İlkesi |
| --- | --- | --- | --- | --- |
| **81 İl İdari Crosswalk** | `81` il (`geoBoundaries ADM1 TUR`, `780.043,46 km²`) | `MET-1` | `EPSG:4326` / `EPSG:3035` | Konservatif alan ağırlıklı ortalama |
| **Ulusal Havza Crosswalk** | `115` / `239` HydroBASINS EU L6 havza | `FL-1` / `DR-1` | `EPSG:4326` | Havza bazlı öncül yağış & kuraklık bağlamı |
| **Muğla Pilot Izgarası** | `229` (`10 km`) & `813` (`5 km`) hücre | `Phase 3A` | `EPSG:32635` | Orman yangını pilot eşlemesi (`WF-DATASET-R2` sonrası) |
| **Rize Yamaç Birimleri** | `2.332,77 km²` Rize yamaç birimleri | `LS-3` | `EPSG:32637` | Heyelan öncül yağış bağlamı (yükseklik farkı `Δz` ile) |
| **Çığ Pilot PRA Poligonları** | `643` topografik PRA poligonu (`6` dağlık pilot) | `AV-4R` / `AV-5R` | `EPSG:32637/38` | Kış sıcaklık & donma-çözülme meteorolojik bağlamı |

---

## 3. Altı Afet İçin Cross-Hazard Özellik Bağlama Sözleşmesi

| Afet | Bu Arşivden İzinli Araştırma Özellikleri | Bu Arşivden Üretilemeyen (Eksik / Ayrı Kaynak Gereken) | Kesim Kuralı (`feature_cutoff`) |
| --- | --- | --- | --- |
| **Meteoroloji** | `TXx`, `TNn`, `TX90p`, `TN10p`, `DTR`, `Rx1day`, `Rx5day`, `CDD`, `CWD`, `R95p` (ETCCDI) | Rüzgâr hamlesi aşırılıkları, CAPE/shear, görüş/toz (CAMS) | Yıllık/mevsimsel blok; `1991–2020` fit / `2021–2025` eval |
| **Kuraklık** | Günlük yağış (`mm`), pentad yağış toplamı, pentad `Tmax/Tmin` ortalaması, kurak devre süresi | Günlük `swvl1..4`, günlük Penman-Monteith `ET0`, günlük `SWE` | `t_feature <= t_target - 1 pentad`; aylık V2/V3'ten ayrı |
| **Sel ve Taşkın** | Havza ağırlıklı `3/7/15/30` günlük öncül yağış, `Rx1day`, `Rx5day` | Saatlik/alt-günlük yağış şiddeti, nehir debisi (DSİ/GloFAS), toprak doygunluğu | `t_feature_day <= t_flood_onset - 1 gün` |
| **Heyelan** | `1/3/7/15/30` günlük öncül yağış, donma-çözülme göstergesi (`Tmin < 0°C` & `Tmax > 0°C`) | Saatlik I-D şiddeti, boşluk suyu basıncı, toprak nemi | `t_feature_day <= t_event_day - 1 gün` |
| **Çığ** | Günlük `Tmax/Tmin` (`°C`), donma-çözülme döngüsü, soğuk yağış bağlamı (`T < 0°C`) | `SWE`, kar derinliği (`HN`), saatlik rüzgârla kar taşınımı, zayıf katman | `t_feature_day <= t_episode_day - 1 gün` |
| **Orman Yangını** | Günlük `Tmax/Tmin` (`°C`), `7/14/30` günlük öncül yağış, ardışık kurak gün (`CDD`) | Bağıl nem (`RH`), `10 m` rüzgâr, tam `FWI` (`FFMC/DMC/DC/ISI/BUI`) | `t_feature_day <= t_ignition_day - 1 gün` (Muğla pilotu, `WF-R2` sonrası) |
