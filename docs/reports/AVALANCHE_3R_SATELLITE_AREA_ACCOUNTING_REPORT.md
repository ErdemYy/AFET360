# AFET360 — AVALANCHE-3R Uydu AOI Alan Muhasebesi QA Raporu

**Tarih:** 27 Aralık 2026 · **Yeniden İşlenen Sahne:** `36 / 36` · **Yöntem:** `CONSERVATIVE_PIXEL_AOI_INTERSECTION`

## 1. Önce / Sonra Alan Bütünlüğü

- **AV-3 (Önce):** `32 / 36` sahnede okunan BBox raster pencere pikselleri doğrudan AOI alanı sayıldığı ve `min/max` kırpma uygulandığı için `valid_observation_area_km2` veya sınıf toplamı hedef AOI alanını aşmıştır.
- **AV-3R (Sonra):** **`0 / 36`** taşma! Hedef AOI geometrisi, raster pencere alanı, konservatif kesişim ayak izi ve geçerli gözlem alanı kesin olarak ayrılmıştır. Sessiz `min/max` kırpma kaldırılmıştır (`SnowAreaAccountingContract` tüm eşitlik ve eşitsizlikleri zorunlu kılar).
- **Piksel-Merkez Yaklaşım Hatası:** Konservatif piksel–AOI poligon kesişimine kıyasla standart piksel-merkez rasterizasyonunun maksimum mutlak alan hatası **`2.0221%`** olarak ölçülmüştür.

## 2. Tüm 36 Gerçek Optik Sahne Alan Muhasebesi

| Özet ID | Sensör | Hedef AOI (km²) | Raster Pencere (km²) | Konservatif Footprint (km²) | Piksel-Merkez (km²) | Piksel-Merkez Hata (%) | Korunum |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `av3r_cov_s2_bayburt_uzengili_2024-08-29` | SENTINEL_2_L2A | 112.972 | 116.482 | 112.968 | 112.974 | +0.005% | `PASS` |
| `av3r_cov_modis_terra_bayburt_uzengili_2024-08-29` | MODIS_TERRA_MOD10A1_061 | 112.972 | 170.209 | 111.086 | 113.043 | +1.762% | `PASS` |
| `av3r_cov_modis_aqua_bayburt_uzengili_2024-08-29` | MODIS_AQUA_MYD10A1_061 | 112.972 | 170.209 | 111.086 | 113.043 | +1.762% | `PASS` |
| `av3r_cov_s2_bayburt_uzengili_2024-02-11` | SENTINEL_2_L2A | 112.972 | 116.482 | 112.968 | 112.974 | +0.005% | `PASS` |
| `av3r_cov_modis_terra_bayburt_uzengili_2024-02-11` | MODIS_TERRA_MOD10A1_061 | 112.972 | 170.209 | 111.086 | 113.043 | +1.762% | `PASS` |
| `av3r_cov_modis_aqua_bayburt_uzengili_2024-02-11` | MODIS_AQUA_MYD10A1_061 | 112.972 | 170.209 | 111.086 | 113.043 | +1.762% | `PASS` |
| `av3r_cov_s2_erzurum_palandoken_2024-08-29` | SENTINEL_2_L2A | 114.026 | 119.945 | 2.533 | 2.531 | -0.087% | `PASS` |
| `av3r_cov_modis_terra_erzurum_palandoken_2024-08-29` | MODIS_TERRA_MOD10A1_061 | 114.026 | 170.184 | 113.941 | 114.316 | +0.328% | `PASS` |
| `av3r_cov_modis_aqua_erzurum_palandoken_2024-08-29` | MODIS_AQUA_MYD10A1_061 | 114.026 | 170.184 | 113.941 | 114.316 | +0.328% | `PASS` |
| `av3r_cov_s2_erzurum_palandoken_2024-02-11` | SENTINEL_2_L2A | 114.026 | 119.945 | 114.026 | 114.026 | +0.000% | `PASS` |
| `av3r_cov_modis_terra_erzurum_palandoken_2024-02-11` | MODIS_TERRA_MOD10A1_061 | 114.026 | 170.184 | 113.941 | 114.316 | +0.328% | `PASS` |
| `av3r_cov_modis_aqua_erzurum_palandoken_2024-02-11` | MODIS_AQUA_MYD10A1_061 | 114.026 | 170.184 | 113.941 | 114.316 | +0.328% | `PASS` |
| `av3r_cov_s2_hakkari_cilo_2024-08-23` | SENTINEL_2_L2A | 117.784 | 40.120 | 38.942 | 38.940 | -0.004% | `PASS` |
| `av3r_cov_modis_terra_hakkari_cilo_2024-08-23` | MODIS_TERRA_MOD10A1_061 | 117.784 | 175.247 | 115.818 | 118.120 | +1.987% | `PASS` |
| `av3r_cov_modis_aqua_hakkari_cilo_2024-08-23` | MODIS_AQUA_MYD10A1_061 | 117.784 | 175.247 | 115.818 | 118.120 | +1.987% | `PASS` |
| `av3r_cov_s2_hakkari_cilo_2024-03-11` | SENTINEL_2_L2A | 117.784 | 40.120 | 38.942 | 38.940 | -0.004% | `PASS` |
| `av3r_cov_modis_terra_hakkari_cilo_2024-03-11` | MODIS_TERRA_MOD10A1_061 | 117.784 | 175.247 | 115.818 | 118.120 | +1.987% | `PASS` |
| `av3r_cov_modis_aqua_hakkari_cilo_2024-03-11` | MODIS_AQUA_MYD10A1_061 | 117.784 | 175.247 | 115.818 | 118.120 | +1.987% | `PASS` |
| `av3r_cov_s2_rize_kackar_2024-08-21` | SENTINEL_2_L2A | 112.390 | 118.142 | 112.390 | 112.390 | -0.000% | `PASS` |
| `av3r_cov_modis_terra_rize_kackar_2024-08-21` | MODIS_TERRA_MOD10A1_061 | 112.390 | 170.223 | 110.390 | 112.622 | +2.022% | `PASS` |
| `av3r_cov_modis_aqua_rize_kackar_2024-08-21` | MODIS_AQUA_MYD10A1_061 | 112.390 | 170.223 | 110.390 | 112.622 | +2.022% | `PASS` |
| `av3r_cov_s2_rize_kackar_2024-02-26` | SENTINEL_2_L2A | 112.390 | 118.142 | 112.390 | 112.390 | -0.000% | `PASS` |
| `av3r_cov_modis_terra_rize_kackar_2024-02-26` | MODIS_TERRA_MOD10A1_061 | 112.390 | 170.223 | 110.390 | 112.622 | +2.022% | `PASS` |
| `av3r_cov_modis_aqua_rize_kackar_2024-02-26` | MODIS_AQUA_MYD10A1_061 | 112.390 | 170.223 | 110.390 | 112.622 | +2.022% | `PASS` |
| `av3r_cov_s2_toroslar_aladaglar_2024-08-17` | SENTINEL_2_L2A | 117.271 | 122.688 | 117.268 | 117.268 | +0.000% | `PASS` |
| `av3r_cov_modis_terra_toroslar_aladaglar_2024-08-17` | MODIS_TERRA_MOD10A1_061 | 117.271 | 164.950 | 116.292 | 117.269 | +0.840% | `PASS` |
| `av3r_cov_modis_aqua_toroslar_aladaglar_2024-08-17` | MODIS_AQUA_MYD10A1_061 | 117.271 | 164.950 | 116.292 | 117.269 | +0.840% | `PASS` |
| `av3r_cov_s2_toroslar_aladaglar_2024-02-24` | SENTINEL_2_L2A | 117.271 | 37.867 | 35.607 | 35.606 | -0.004% | `PASS` |
| `av3r_cov_modis_terra_toroslar_aladaglar_2024-02-24` | MODIS_TERRA_MOD10A1_061 | 117.271 | 164.950 | 116.292 | 117.269 | +0.840% | `PASS` |
| `av3r_cov_modis_aqua_toroslar_aladaglar_2024-02-24` | MODIS_AQUA_MYD10A1_061 | 117.271 | 164.950 | 116.292 | 117.269 | +0.840% | `PASS` |
| `av3r_cov_s2_van_bahcesaray_2024-08-23` | SENTINEL_2_L2A | 116.801 | 122.231 | 116.788 | 116.786 | -0.002% | `PASS` |
| `av3r_cov_modis_terra_van_bahcesaray_2024-08-23` | MODIS_TERRA_MOD10A1_061 | 116.801 | 175.272 | 115.827 | 116.633 | +0.696% | `PASS` |
| `av3r_cov_modis_aqua_van_bahcesaray_2024-08-23` | MODIS_AQUA_MYD10A1_061 | 116.801 | 175.272 | 115.827 | 116.633 | +0.696% | `PASS` |
| `av3r_cov_s2_van_bahcesaray_2024-02-20` | SENTINEL_2_L2A | 116.801 | 91.163 | 87.604 | 87.603 | -0.002% | `PASS` |
| `av3r_cov_modis_terra_van_bahcesaray_2024-02-20` | MODIS_TERRA_MOD10A1_061 | 116.801 | 175.272 | 115.827 | 116.633 | +0.696% | `PASS` |
| `av3r_cov_modis_aqua_van_bahcesaray_2024-02-20` | MODIS_AQUA_MYD10A1_061 | 116.801 | 175.272 | 115.827 | 116.633 | +0.696% | `PASS` |
