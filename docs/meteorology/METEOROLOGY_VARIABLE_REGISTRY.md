# AFET360 — Meteorolojik Değişken Sicili (MET-0)

**Sürüm:** `met0.variables.v1`  
**Kod Karşılığı:** `apps/api/afet360_api/meteorology/variable_registry.py` (`27` fiziksel değişken, `GET /api/v1/meteorology/variables`).  
**Birim Doğrulama:** `apps/api/afet360_api/meteorology/contracts.py` (`kelvin_to_celsius`, `celsius_to_kelvin`, `kmh_to_ms`, `ms_to_kmh`, `mm_per_s_to_mm_per_h`, `mm_per_h_to_mm_per_s`, `meters_to_millimeters`, `deaccumulate_era5_land_hourly`).

---

## 1. Birim ve Birikim Semantiği Kuralları

1. Bir üründe mevcut olmayan değişken uydurulmaz (ör. ERA5-Land içinde `cape`, `wind_gust_10m` veya `mean_sea_level_pressure` yoktur; standart ERA5 single-levels içinde `visibility` yoktur).
2. Eksik değer (`null`) asla `0` ile doldurulmaz. LS-4 Doğu Karadeniz probunda Open-Meteo `models=era5_land` yağış serisinin `0/864` (`null`) döndüğü bu kural sayesinde yakalanmıştır.
3. **CDS ERA5-Land `00:00→01:00 UTC` Kümülatif Sıfırlama:** CDS ERA5-Land NetCDF dosyalarında `tp` ve `ssrd` 00:00 UTC'de sıfırlanarak gün içi birikimli metre cinsinden saklanır; saatlik yağış (`mm`) için ardışık fark (`deaccumulate_era5_land_hourly`) zorunludur.
4. **Sıcaklık:** `K → °C` (`T_C = T_K - 273,15`, alt sınır `0 K` / `-273,15 °C`).
5. **Rüzgâr:** `km/h → m/s` (`÷ 3,6`), negatif hız reddedilir; rüzgâr yönü yalnız dairesel istatistikle işlenir.
6. **Yağış Hızı ve Derinliği:** `mm/s → mm/h` (`× 3.600`), `m → mm` (`× 1.000`).

---

## 2. 27 Değişkenli Tam Sicil Tablosu

| Değişken ID | Fiziksel Tanım | Ham Birim | Normalize Birim | Birikim Semantiği | Düşey Seviye | Kaynak Modeller | Geçerli Aralık | Bilimsel Kullanım |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `temperature_2m` | 2 m hava sıcaklığı | `K` / `°C` | `°C` | `INSTANTANEOUS` | 2 m | ERA5, ERA5-Land, IFS, GFS, ICON, ISD | `[-90, 65]` | Isıl temel, don, lapse-rate |
| `daily_tmax` | Günlük maksimum 2 m sıcaklık | `°C` / `K` | `°C` | `DAILY_AGGREGATE` | 2 m | ERA5, ERA5-Land, GHCN-D | `[-70, 65]` | `TXx`, `TX90p`, `WSDI`, sıcak dalga |
| `daily_tmin` | Günlük minimum 2 m sıcaklık | `°C` / `K` | `°C` | `DAILY_AGGREGATE` | 2 m | ERA5, ERA5-Land, GHCN-D | `[-90, 50]` | `TNn`, `TN10p`, `CSDI`, `FD`, `TR` |
| `relative_humidity_2m` | 2 m bağıl nem | `%` | `%` | `INSTANTANEOUS` | 2 m | GFS, ICON, Open-Meteo, ERA5 türev | `[0, 100]` | Heat Index, yangın kuruluğu, sis |
| `dew_point_2m` | 2 m çiy noktası sıcaklığı | `K` / `°C` | `°C` | `INSTANTANEOUS` | 2 m | ERA5, ERA5-Land, IFS, ICON, ISD | `[-100, 45]` | Nem tanılaması, sis/don, VPD |
| `surface_pressure` | Yüzey basıncı | `Pa` / `hPa` | `hPa` | `INSTANTANEOUS` | Yüzey | ERA5, ERA5-Land, IFS, GFS | `[500, 1085]` | Termodinamik dönüşümler |
| `mean_sea_level_pressure` | Deniz seviyesi basıncı | `Pa` / `hPa` | `hPa` | `INSTANTANEOUS` | MSL | ERA5, IFS, GFS, ICON, ISD | `[870, 1085]` | Sinoptik fırtına ve siklon takibi |
| `precipitation` | Toplam sıvı eşdeğeri yağış | `m` / `mm` / `kg m-2 s-1` | `mm` | `PRECEDING_HOUR_SUM` | Yüzey | ERA5, ERA5-Land, IFS, GFS, IMERG, GHCN-D | `[0, 500]` | `Rx1day`, `Rx5day`, `R95p`, Flood/Landslide |
| `snowfall` | Sıvı eşdeğeri kar yağışı | `m we` / `cm` | `mm_we` | `PRECEDING_HOUR_SUM` | Yüzey | ERA5, ERA5-Land, IFS, Open-Meteo | `[0, 300]` | Yoğun kar, tipi, çığ arayüzü |
| `snow_depth` | Yer kar örtüsü kalınlığı | `m` / `mm` | `m` | `INSTANTANEOUS` | Kar örtüsü | ERA5-Land, GFS, GHCN-D | `[0, 15]` | Kar anomalisi, tipi malzemesi |
| `snow_water_equivalent` | Kar örtüsü su eşdeğeri (SWE) | `m we` / `kg m-2` | `kg m-2` | `INSTANTANEOUS` | Kar örtüsü | ERA5, ERA5-Land, GFS | `[0, 5000]` | Kar erimesi sel/heyelan arayüzü |
| `wind_u_10m` | 10 m doğu bileşeni (U) | `m/s` | `m/s` | `INSTANTANEOUS` | 10 m | ERA5, ERA5-Land, IFS, GFS | `[-120, 120]` | Vektör rüzgâr ortalaması |
| `wind_v_10m` | 10 m kuzey bileşeni (V) | `m/s` | `m/s` | `INSTANTANEOUS` | 10 m | ERA5, ERA5-Land, IFS, GFS | `[-120, 120]` | Lodos/Poyraz sinoptik analizi |
| `wind_speed_10m` | 10 m skaler rüzgâr hızı | `m/s` / `km/h` | `m/s` | `INSTANTANEOUS` | 10 m | ERA5, IFS, GFS, ICON, ISD | `[0, 120]` | Şiddetli rüzgâr, tipi, yangın yayılımı |
| `wind_direction_10m` | 10 m rüzgâr yönü (kuzeyden) | `°` | `°` | `INSTANTANEOUS` | 10 m | Open-Meteo, ISD, U/V türev | `[0, 360]` | Orografik rüzgâr rejimleri |
| `wind_gust_10m` | 10 m rüzgâr hamlesi | `m/s` / `km/h` | `m/s` | `PRECEDING_HOUR_MAX` | 10 m | ERA5, IFS, GFS, ICON, Open-Meteo | `[0, 150]` | Şiddetli rüzgâr aşımı |
| `soil_moisture` | Hacimsel toprak nemi | `m³/m³` | `m³/m³` | `INSTANTANEOUS` | Üst katman | ERA5, ERA5-Land, ICON, GFS | `[0, 1]` | Sel/heyelan ön nemliliği, kuraklık |
| `cape` | Konvektif potansiyel enerji | `J/kg` | `J/kg` | `INSTANTANEOUS` | Sütun | ERA5, IFS, GFS, Open-Meteo | `[0, 10000]` | Konvektif kararsızlık ortamı |
| `cin` | Konvektif engel | `J/kg` | `J/kg` | `INSTANTANEOUS` | Sütun | ERA5, GFS, IFS | `[-2000, 2000]` | Konveksiyon başlama bariyeri |
| `lifted_index` | Kaldırma indeksi (500 hPa) | `K` / `°C` | `K` | `INSTANTANEOUS` | Yüzey–500 hPa | GFS, Open-Meteo, ERA5 PL | `[-25, 40]` | Ek termodinamik kararsızlık |
| `vertical_wind_shear_0_6km` | 0–6 km düşey rüzgâr kayması | `m/s` | `m/s` | `INSTANTANEOUS` | 10 m–500 hPa | ERA5 PL / GFS / IFS türev | `[0, 100]` | Konvektif fırtına organizasyonu |
| `freezing_level_height` | 0 °C izoterm yüksekliği | `m` | `m` | `INSTANTANEOUS` | 0 °C seviyesi | ERA5, GFS, Open-Meteo | `[0, 8000]` | Dolu erime ve kar sınırı |
| `convective_precipitation` | Konvektif yağış bileşeni | `m` / `mm` | `mm` | `PRECEDING_HOUR_SUM` | Yüzey | ERA5, IFS, GFS | `[0, 400]` | Konvektif / stratiform ayrımı |
| `visibility` | Yatay görüş mesafesi | `m` | `m` | `INSTANTANEOUS` | Yüzey | GFS, ISD, Open-Meteo | `[0, 100000]` | Sis, tipi ve toz görüş kriteri |
| `cloud_cover` | Toplam bulutluluk | `0–1` / `%` | `%` | `INSTANTANEOUS` | Sütun | ERA5, IFS, GFS, ICON, MTG | `[0, 100]` | Radyatif don ve konveksiyon bağlamı |
| `aerosol_optical_depth` | 550 nm aerosol optik derinliği | Boyutsuz | Boyutsuz | `INSTANTANEOUS` | Sütun | CAMS, MODIS Atmosphere | `[0, 10]` | Atmosferik bulanıklık / toz |
| `dust_concentration` | Mineral toz kütle derişimi | `µg/m³` / `kg/m³` | `µg/m³` | `INSTANTANEOUS` | Yüzey / katman | Copernicus CAMS | `[0, 20000]` | Sahra/Arabistan toz taşınımı |


## 3. MET-0R Değişken Bütünlüğü Güncellemesi (28 Değişken)
- Önceki `vertical_wind_shear_0_6km` iki ayrı değişkene ayrılmıştır:
  1. **`bulk_shear_10m_500hpa_proxy`:** 10 m – 500 hPa basınç seviyesi proxy'si (500 hPa sabit 6 km AGL değildir).
  2. **`vertical_wind_shear_0_6km_agl`:** Gerçek 0–6 km AGL kayması (3B jeopotansiyel yükseklik + arazi yüksekliği + düşey interpolasyon gerektirir; şu an doğrudan mevcut değildir).
- Her değişken için fiziksel imkânsızlık sınırı ile istatistiksel aşırı değer ayrımı (`qc_extreme_outlier_policy`) tanımlanmıştır; gerçek ekstrem değerler otomatik silinmez.
