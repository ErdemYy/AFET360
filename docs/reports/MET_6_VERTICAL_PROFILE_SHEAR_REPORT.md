# AFET360 — MET-6 Dikey Profil, Rüzgâr Kesmesi (Shear), Donma Seviyesi ve SRH Raporu

**Tarih:** 2026-12-16 | **Motor:** `convective_environments.py`

## 1. Jeopotansiyel ve Yeraltı Basınç Seviyelerinin Dışlanması
- Jeopotansiyel ($\Phi$, $\text{m}^2/\text{s}^2$) ile jeopotansiyel yükseklik ($Z = \Phi / 9.80665$, m MSL) ayrılır.
- `normalize_pressure_level_profile()` her basınç seviyesi için `height_agl_m = geopotential_height_msl_m - terrain_elevation_m` hesaplar ve `height_agl_m < 0` veya `pressure_hpa > surface_pressure_hpa` olan yeraltı seviyelerini kesin olarak dışlar.
- **Gerçek Türkiye Kanıtı (4 Vaka Pilotu):**
  - Giresun (`1 m MSL`): **0** yeraltı seviyesi dışlandı.
  - Edirne (`65 m MSL`, alçak basınç geçişi): **42** seviye-saat dışlandı.
  - Çankırı (`738 m MSL` yayla): **93** seviye-saat dışlandı.
  - Kütahya (`974 m MSL` yayla): **96** seviye-saat dışlandı (her saatte 4 seviye yeraltı!).

## 2. Gerçek AGL Shear vs `10m–500hPa` Proxy Farkı
- `vertical_wind_shear_0_6km_agl` ve `vertical_wind_shear_0_1km_agl` (`is_true_agl_shear = True`) ile `bulk_shear_10m_500hpa_proxy` (`is_true_agl_shear = False`) kesin olarak ayrılmıştır.
- Kütahya (`974 m MSL`) vakasında gerçek `0–6 km AGL` shear **33,62 m/s** iken `10m–500hPa` proxy **29,01 m/s** çıkmıştır (**4,61 m/s fark**) — 500 hPa seviyesinin yüksek Anadolu platosunda 6 km AGL'nin altında kalmasının doğrudan fiziksel kanıtıdır.

## 3. Donma Seviyesi ($0\,^\circ\text{C}$) ve SRH Çözünürlük Kapısı
- `compute_freezing_level_analysis()` 5 durumu ayırır: `SINGLE_CROSSING`, `MULTIPLE_CROSSINGS`, `SURFACE_BELOW_FREEZING`, `NO_FREEZING_CROSSING`, `MISSING_VERTICAL_SUPPORT` (`is_wet_bulb_zero = False`, `is_hail_size_predictor = False`).
- `compute_srh_analysis()` Bunkers et al. (2000) sağa sapan fırtına hareketi ile `0–1 km` ve `0–3 km` AGL SRH hesaplar ancak 0–6 km içinde en az 8 yerüstü rüzgâr seviyesi şartı arar: Çankırı yaylasında yeraltı seviyelerinin dışlanması nedeniyle 24 saatin **21'inde** SRH dürüstçe `INSUFFICIENT_VERTICAL_RESOLUTION` döndürmüş, yalnızca 3 saatte hesaplanmıştır. Sentetik yoğun hodograf üzerinde matematiksel pozitif SRH doğrulaması birim testlerle kanıtlanmıştır.
