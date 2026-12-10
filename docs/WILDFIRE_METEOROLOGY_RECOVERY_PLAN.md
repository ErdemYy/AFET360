# AFET360 — Meteoroloji Kurtarma ve Optimizasyon Planı (Open-Meteo ERA5 & CDS ERA5-Land)

**Faz:** `WF-4A-PARALLEL-ACQUISITION-AUDIT`  
**Tarih:** 6 Aralık 2026  
**Durum:** Planlama Tamamlandı — **Üretim Devamı `NOT_STARTED` (Kullanıcı Onayı Bekler)**

---

## 1. İki Kaynağın Bilimsel ve Teknik Ayrımı

Open-Meteo Historical Weather (`era5`) ve Copernicus CDS `reanalysis-era5-land` **asla aynı veri edinim ürünü olarak sayılmaz** ve ayrı `SourceDataset`/`SourceRevision` kayıtları olarak korunur:

| Özellik | Open-Meteo Archive (`era5`) | Copernicus CDS (`reanalysis-era5-land`) |
| --- | --- | --- |
| **Upstream Ürün** | ECMWF ERA5 Single Levels | ECMWF ERA5-Land |
| **Mekânsal Çözünürlük** | `0,25°` (~28 km, 47 native Muğla noktası) | `0,1°` (~9 km, `18×30 = 540` nokta: `332` kara + `208` deniz NaN) |
| **Zamansal Çözünürlük** | Saatlik UTC (`00:00..23:00`) | Saatlik UTC (`00:00..23:00`) |
| **İşleme / İnterpolasyon** | Open-Meteo sunucu tarafı DEM lapse-rate ayarlamalı (`1,9264 °C` pilot farkı ampirik kanıtlı) | Ham ECMWF NetCDF-4/HDF5, interpolasyonsuz native 0,1° kara gridi |
| **Yağış / Radyasyon Semantiği** | Önceki saat toplamı (birikimli değil) | **Günlük kümülatif birikim, `01:00 UTC`'de sıfırlanır** (`deaccumulate_era5_land_daily_reset` zorunlu) |
| **Birimler** | `°C`, `%`, `mm`, `hPa`, `km/h`→`m/s`, `m³/m³`, `W/m²` | `K`→`°C`, `m`→`mm`, `m s⁻¹`, `J m⁻²`→`MJ/m²`, `m³ m⁻³` |
| **Feature Contract Rolü** | 2018–2025 eksiksiz 0,25° atmosferik taban + `surface_pressure` + `wind_gusts_10m` | 0,1° yüksek çözünürlüklü kara meteorolojisi + 2 katmanlı toprak nemi (`swvl1`, `swvl2`) + `stl1` |
| **`as_of_eligible`** | `false` (retrospektif reanaliz) | `false` (retrospektif reanaliz) |

---

## 2. Güncel Checkpoint ve Bütünlük Denetimi

### 2.1 Open-Meteo ERA5 (`era5_checkpoint.json`)
- **Tamamlanan:** `37/40` batch (`2018–2024` 7 tam yıl + `2025` `batch0`, `batch1`). Toplam `3.059.496` saatlik satır / `33.654.456` skaler, `%100` tamlık, `0` bozuk dosya, `0` mükerrer.
- **Kalan:** Yalnızca **`3` batch**: `era5:2025:batch2`, `era5:2025:batch3`, `era5:2025:batch4`.
- **Son Hata:** `era5:2025:batch2` → `HTTP 429 hourly/minute quota reached` (`2026-11-28T14:26:13Z`).
- **Kalan Maliyet:** `~3,2 MiB` sıkıştırılmış disk (`~16,9 MiB` ham JSON), **`~1–2 dakika`** aktif süre.

### 2.2 CDS ERA5-Land (`cds_era5_land_monthly_checkpoint.json`)
- **Tamamlanan ve Doğrulanan (`10/96` ay):** `2018-01`, `2018-02`, `2018-03`, `2018-04`, `2018-05`, `2018-06`, `2018-07`, `2018-08`, `2020-02`, `2021-07`. Toplam `46,90 MiB` (`50` adet `.nc` dosyası), `0` eksik, `0` bozuk, `0` mükerrer.
- **Kısmi / Kuyrukta İşaretli (`1` ay):** `2018-09` (`status = QUEUED`, `var_groups_completed = 3/5`). Diskte `g1_temp_dew.nc` (`1,11 MiB`), `g2_wind.nc` (`1,37 MiB`), `g3_precip_rad.nc` (`0,71 MiB`) mevcut; **`g4_soil_t_w1.nc` ve `g5_soil_w2.nc` eksik**.
- **CDS Sunucu Kuyruğu Probu (6 Aralık 2026):** `GET /retrieve/v1/jobs?limit=30` → `HTTP 200`, `30/30` iş `successful`, **`0` aktif/kuyrukta/başarısız iş**. 28 Kasım'daki eski işlerin sunucu indirme önbelleği dolduğundan `2018-09` için yalnızca eksik `g4` ve `g5` yeniden istenecek; diskteki `g1..g3` korunacaktır.
- **Özet Dosyası Drift'i:** `cds_era5_land_monthly_summary.json` eski kaldığından (`1` ay gösterir) kurtarma sonrası otomatik yeniden üretilecektir.
- **Kalan Kapsam:** `86` ay (`2018-09` kalan 2 grup + `85` tam ay). Birincil 2021–2025 ML dönemi için **`59` ay** (`2021-07` hariç), 2018–2020 bağlam dönemi için **`27` ay** (`2018-09..2020-12`, `2020-02` hariç).

---

## 3. CDS İsteklerinin Neden Yavaş Olduğu ve Optimizasyon Planı

### 3.1 Ölçülmüş Darboğaz Kök Nedeni
- 10 tamamlanmış ayda ölçülen süre: ortalama **`1.007,7 s/ay` (`16,8 dk/ay`)**, aralık `10,8–24,0 dk/ay`.
- Doğrulama (NetCDF/HDF5 okuma + `00:00→01:00 UTC` birikim kontrolü): yalnızca **`0,17–0,46 s/ay`**.
- İndirme boyutu: yalnızca **`4,69 MiB/ay`**.
- **Sonuç:** Sürenin **>%99'u CDS sunucu kuyruğu beklemesidir.** `cds_client.py` her ay için 5 değişken grubunu (`g1..g5`, CDS v2'nin ~2.000 öğelik maliyet sınırı nedeniyle) **tamamen seri (1'er 1'er)** gönderdiği için ayda 5 ayrı kuyruk döngüsü beklenmiştir.

### 3.2 Bilimsel Kaliteyi Koruyan Optimizasyonlar
| Optimizasyon | Uygulanabilirlik | Beklenen Etki | Bilimsel Koruma |
| --- | --- | --- | --- |
| **1. Sınırlı Eşzamanlılık (`3–4` paralel CDS isteği)** | **YÜKSEK (Birincil)** | Süreyi **`3×–4×` azaltır** (`~24 sa` → **`~6–8 sa`**; 2021–2025 için **`~4–5,5 sa`**). | 9 değişken, 0,1° saatlik çözünürlük, `00:00→01:00 UTC` sıfırlama ve atomik doğrulama %100 korunur. |
| **2. Dönem Önceliklendirmesi (Önce 2021–2025)** | **YÜKSEK** | Birincil 5 yıllık ML dönemi (`59` ay) ilk `~4–5,5` saatte biter; 2018–2020 (`27` ay) ikinci dalgada tamamlanır. | Veri kaybı yok, yalnızca sıra iyileştirmesi. |
| **3. `2018-09` Kısmi Grup Kurtarma** | **YÜKSEK** | Mevcut `g1..g3` (3,19 MiB) tekrar indirilmez; yalnızca `g4` ve `g5` çekilip 5 dosya birlikte doğrulanır. | `g1..g3` HDF5 bütünlüğü doğrulama adımında yeniden teyit edilir. |
| **4. Daha Küçük AOI / Daha Az Değişken** | **ÖNERİLMEZ** | İhmal edilebilir hız (kuyruk süresi alan boyutuna değil, CDS MARS şerit erişimine bağlıdır). | `[37.8, 27.0, 36.1, 29.9]` buffer ve 9 zorunlu değişken korunur. |
| **5. GRIB vs NetCDF Formatı** | **DÜŞÜK** | CDS ERA5-Land aylık dosyaları zaten ~1 MiB/grup; mevcut `h5py` NetCDF-4 doğrulama hattı `0,3 s/ay` ile çok hızlı. | Mevcut doğrulanmış NetCDF-4 şeması korunur. |

### 3.3 Zorunlu Değişken Sözleşmesi (Değiştirilmez)
- **CDS ERA5-Land (9 değişken):** `2m_temperature`, `2m_dewpoint_temperature`, `10m_u_component_of_wind`, `10m_v_component_of_wind`, `total_precipitation`, `surface_solar_radiation_downwards`, `soil_temperature_level_1`, `volumetric_soil_water_layer_1`, `volumetric_soil_water_layer_2`.
- **Open-Meteo ERA5 (11 değişken):** `temperature_2m`, `relative_humidity_2m`, `dew_point_2m`, `precipitation`, `surface_pressure`, `wind_speed_10m`, `wind_direction_10m`, `wind_gusts_10m`, `soil_moisture_0_to_7cm`, `soil_temperature_0_to_7cm`, `shortwave_radiation`.

---

## 4. Önerilen Çalıştırma Sırası (Kullanıcı Onayı Sonrası)

1. **Adım 1 (Yerel, ~1–2 dk):** Open-Meteo kalan 3 batch (`2025:batch2..4`) tamamlanır → 2018–2025 Open-Meteo arşivi **`40/40` (%100)** kapanır.
2. **Adım 2 (Yerel, 3–4 iş parçacığı, ~5 dk):** `2018-09` eksik `g4`+`g5` tamamlanıp doğrulanır → `11/96` ay.
3. **Adım 3 (Yerel, 3–4 iş parçacığı, ~4–5,5 sa):** `2021–2025` kalan `59` ay tamamlanır (`~277 MiB`).
4. **Adım 4 (Yerel, 3–4 iş parçacığı, ~2–2,5 sa):** `2018-10..2020-12` kalan `26` ay tamamlanır (`~122 MiB`) → **`96/96` (%100)**.
