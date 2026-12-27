# AFET360 — Çığ Araştırma Modülü Fiziksel Değişken Sicili (`AVALANCHE_VARIABLE_REGISTRY`)

**Sürüm:** `av0.foundation.v1` · **Toplam Kayıtlı Değişken:** `24` · **Kritik Kural:** Aylık SWE (`ERA5-Land`), günlük kar tabakası kararlılığı ve stratigrafi ölçümü olarak **kullanılamaz** (`monthly_swe_valid_as_daily_stability=false`).

| `variable_id` | Kategori | Birim | Mekânsal Destek | Zamansal Çözünürlük | Eşdeğer Olmama Koruyucusu (`non_equivalence_guard`) |
| --- | --- | --- | --- | --- | --- |
| `terrain_elevation_m` | TERRAIN | `m` | 30 m GLO-30 | Statik | DSM orman/bina yüksekliğini içerir; çıplak arazi DTM'i değildir. |
| `terrain_slope_deg` | TERRAIN | `deg` | 30 m raster | Statik | 30 m eğim mikro-dışbükeylikleri yumuşatır; tek başına çığ kopmasını kanıtlamaz. |
| `terrain_aspect_deg` | TERRAIN | `deg` | 30 m raster | Statik | Rüzgâr yönü ve kar mevcudiyeti olmadan rüzgâr altı yüklemeyi kanıtlamaz. |
| `terrain_profile_plan_curvature` | TERRAIN | `m-1` | 30 m raster | Statik | Çözünürlüğe bağımlıdır; 10 m altı sırt kornişlerini yakalayamaz. |
| `terrain_roughness_tri` | TERRAIN | `m` | 30 m raster | Statik | Metre altı kaya ankrajı veya kar yüzeyi pürüzlülüğü değildir. |
| `forest_canopy_presence` | TERRAIN | `class_code` | 10 m WorldCover | Yıllık statik | Ağaç sınıfı (10), kapalılık yüzdesi veya tescilli koruma ormanı değildir. |
| `snow_cover_fraction_ndsi` | REMOTE_SENSING | `0..1` | 20–500 m optik | Günlük / 5 gün | Kar örtüsü alanı kar derinliği, SWE veya kararlılık değildir. |
| `snow_depth_hs_cm` | SNOWPACK | `cm` | İstasyon / grid | Günlük / saatlik | Toplam kar derinliği (`HS`/`SNWD`), yeni kar (`HN`) veya yoğunluksuz SWE değildir. |
| `snow_water_equivalent_mm` | SNOWPACK | `mm` | Kar yastığı / grid | Günlük / aylık | **Aylık ERA5-Land SWE (~9 km) yalnız klimatolojik bağlamdır; ASLA günlük kararlılık değildir.** |
| `snow_density_kg_m3` | SNOWPACK | `kg m-3` | Profil / reanaliz | Günlük / aylık | Yığın yoğunluğu zayıf katman–tabaka yoğunluk profili değildir; ölçülmeden sabit varsayılamaz. |
| `new_snow_hn24_cm` | METEOROLOGY | `cm` | İstasyon / NWP | 24 saat | `HN24`, `HS` değildir; Türkiye GHCN `SNOW` 0/59 olduğu için `NULL` kalır. |
| `new_snow_hn72_cm` | METEOROLOGY | `cm` | İstasyon / NWP | 72 saat | Fırtına yüklemesi tek başına zayıf katman ve eğim olmadan kopmayı kanıtlamaz. |
| `snowfall_water_equivalent_mm` | METEOROLOGY | `mm` | Reanaliz / tartılı ölçer | Saatlik / günlük | Toplam yağış (`tp`), faz ayrımı olmadan katı yağış (`sf`) sayılamaz. |
| `wind_speed_10m_ms` | METEOROLOGY | `m s-1` | İstasyon / reanaliz | Saatlik | Vadi/havaalanı rüzgârı yüksek sırt rüzgârı veya doğrulanmış wind slab değildir. |
| `wind_direction_10m_deg` | METEOROLOGY | `deg` | İstasyon / reanaliz | Saatlik | Kaba grid rüzgâr yönü yerel sırt kanalizasyonunu temsil etmez. |
| `air_temperature_2m_c` | METEOROLOGY | `degC` | İstasyon / reanaliz | Saatlik / günlük | Yüksek irtifa çıkarımı için lapse-rate belirsizliği zorunludur. |
| `temperature_24h_change_c` | METEOROLOGY | `degC` | İstasyon / reanaliz | 24 saat | Hızlı ısınma zorlama göstergesidir; doğrudan kar sıvı su içeriği ölçümü değildir. |
| `freeze_thaw_zero_crossing_flag` | METEOROLOGY | `boolean` | İstasyon / reanaliz | Günlük | Günlük `Tmax>0 & Tmin<0` koşulu saatlik döngü sayısı veya kabuk kalınlığı değildir. |
| `rain_on_snow_liquid_mm` | METEOROLOGY | `mm` | İstasyon / reanaliz | Saatlik / günlük | Faz kanıtı yoksa durum `PRECIP_ON_SNOW_PHASE_UNKNOWN` olarak kalmalıdır. |
| `snowpack_stability_index` | SNOWPACK | `boyutsuz` | 1B fizik / profil | Saatlik / günlük | Aylık SWE, kaba reanaliz veya eğimden uydurulamaz (AV-0'da mevcut değildir). |
| `sar_backscatter_ratio_db` | REMOTE_SENSING | `dB` | 10–20 m SAR | 6–12 gün | Layover/gölge maskesi zorunludur; hatasız olay doğrusu değildir. |
| `avalanche_runout_flow_height_m` | DYNAMICS | `m` | 5–30 m DEM ağı | Senaryo | Yerel kalibrasyon olmadan mühendislik sertifikasyonu değildir. |
| `avalanche_impact_pressure_kpa` | DYNAMICS | `kPa` | 5–30 m DEM ağı | Senaryo | Yalnız araştırma duyarlılık kestirimidir; resmî tehlike bölgesi basıncı değildir. |
| `exposed_buildings_and_road_km` | EXPOSURE | `adet/km` | Vektör çakışma | Statik maruziyet | Mekânsal çakışma can kaybı tahmini veya yapısal dayanım kanıtı değildir. |


## AVALANCHE-1 Topografik ve Arazi Örtüsü Türetim Güncellemesi (26 Aralık 2026)

- `av1.terrain_engine.horn1981_zt1987_riley1999.v1` motoruyla WGS84 jeodezik `dx_m(lat)`/`dy_m(lat)` desteği kullanılarak 8 katman (`elevation_m`, `slope_deg`, `aspect_deg` [düz alanda `NULL`], `profile_curvature_m_inv`, `plan_curvature_m_inv`, `tri_m`, `local_relief_m`, `validity_mask`) 19 GLO-30 paftasında üretilmiştir.
- ESA WorldCover 2021 v200 kategorik sınıfları (`10..100`) bilinear interpolasyon kullanılmadan korunmuştur.


## AVALANCHE-3 Kar Gözlem Değişkenleri ve Birim Doğrulaması (27 Aralık 2026)

- `sd` (ERA5-Land, `GRIB_shortName=sd`, NetCDF `units="m of water equivalent"`): Kar Su Eşdeğeri (SWE, `1 m w.e. = 1000 mm = 1000 kg/m²`), fiziksel kalınlık DEĞİLDİR.
- `sde` (ERA5-Land, `GRIB_shortName=sde`, NetCDF `units="m"`): Fiziksel kar kalınlığı (m).
- `rsn` (ERA5-Land, `GRIB_shortName=rsn`, NetCDF `units="kg m**-3"`): Yığın kar yoğunluğu (sabit varsayılmaz).
- `sf` & `smlt` (ERA5-Land, `units="m of water equivalent"`, 2022-09..2024-02 `00:00` UTC onarımlı): Birikimli kar yağışı ve kar erimesi akıları.
- MODIS `NDSI_Snow_Cover` (`0..100` + QA kodları `200/201/211/237/239/250/254/255`, native `463,31 m`): Doğrudan FSC veya SWE değildir.
- Sentinel-2 L2A `NDSI = (B03 - B11) / (B03 + B11)` (`20 m` SWIR hizalı, `scale=1e-4`, `offset=-0.1000`, `PB 05.10`, `SCL` maskeli): Literatür eşik duyarlılığı `0.20/0.30/0.40/0.50`.
- `SNOWPACK_STRATIGRAPHY`, `SNOWPACK_STABILITY`, `WEAK_LAYER_OBSERVATION`, `AVALANCHE_DEBRIS_DETECTION_CANDIDATE`: `NOT_AVAILABLE` (`snowpack_stability_validated=false`, `weak_layer_observed=false`).
