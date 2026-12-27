# AFET360 — AVALANCHE-4 Fiziksel Arazi Özellikleri (VRM, Openness, Eğrilik, Relief) Raporu

**Tarih:** 27 Aralık 2026 · **Değerlendirilen DEM Paftası:** `19` (`11` AV-1R kalıcı + `8` pencereli yeniden türetim)

## 1. Fiziksel Tanımlar ve Ayrımlar

- **VRM (Vector Ruggedness Measure — Sappington et al., 2007):** 3B birim yüzey normal vektörlerinin $3\times 3$ komşuluktaki saçılımı ($1 - |R|/n \in [0, 1]$). Düz yüzeyde normal $(0,0,1)$ tanımlıdır; sınır/nodata pikselleri `NaN` korunur. **TRI ile eşdeğer değildir.**
- **Terrain Openness (Yokoyama et al., 2002):** 8 azimut yönünde pozitif topografik açıklık (derece), $r=3$ piksel.
- **Eğrilik (Zevenbergen & Thorne, 1987):** AV-1R işaret sözleşmesi (`m^-1`), düz yüzeyde `NaN` (sıfırla doldurulmaz); Copernicus DSM kaynaklı orman/yapı etkileri belgelenmiştir.

| Pafta | Özellik | Birim | Komşuluk | Geçerli Piksel | Ortalama | P50 | P95 | Durum |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `N36E027` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `2240127` | `0.001139` | `0.0` | `0.007086` | `COMPUTED_VERIFIED` |
| `N36E027` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `2240127` | `89.564` | `90.0` | `90.0` | `COMPUTED_VERIFIED` |
| `N36E028` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `3797980` | `0.002305` | `0.0` | `0.013777` | `COMPUTED_VERIFIED` |
| `N36E028` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `3797980` | `89.186` | `90.0` | `90.907` | `COMPUTED_VERIFIED` |
| `N36E029` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `9385025` | `0.00417` | `0.001284` | `0.018104` | `COMPUTED_VERIFIED` |
| `N36E029` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `9385025` | `88.294` | `89.636` | `92.91` | `COMPUTED_VERIFIED` |
| `N37E027` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `9080153` | `0.003306` | `0.000463` | `0.015483` | `COMPUTED_VERIFIED` |
| `N37E027` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `9080153` | `88.616` | `89.887` | `92.412` | `COMPUTED_VERIFIED` |
| `N37E028` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `12773222` | `0.005802` | `0.002677` | `0.022634` | `COMPUTED_VERIFIED` |
| `N37E028` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `12773222` | `87.72` | `88.76` | `93.469` | `COMPUTED_VERIFIED` |
| `N37E029` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `12627663` | `0.003528` | `0.0011` | `0.015368` | `COMPUTED_VERIFIED` |
| `N37E029` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `12627663` | `88.374` | `89.322` | `92.543` | `COMPUTED_VERIFIED` |
| `N37E035` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `12747566` | `0.006156` | `0.002623` | `0.024832` | `COMPUTED_VERIFIED` |
| `N37E035` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `12747566` | `87.731` | `88.847` | `93.748` | `COMPUTED_VERIFIED` |
| `N37E043` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `12930959` | `0.008185` | `0.004084` | `0.030407` | `COMPUTED_VERIFIED` |
| `N37E043` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `12930959` | `87.215` | `87.531` | `94.788` | `COMPUTED_VERIFIED` |
| `N37E044` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `12923030` | `0.007342` | `0.003564` | `0.028168` | `COMPUTED_VERIFIED` |
| `N37E044` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `12923030` | `87.44` | `88.179` | `94.34` | `COMPUTED_VERIFIED` |
| `N38E041` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `12871270` | `0.006635` | `0.00288` | `0.026627` | `COMPUTED_VERIFIED` |
| `N38E041` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `12871270` | `87.624` | `88.629` | `93.873` | `COMPUTED_VERIFIED` |
| `N38E042` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `10328163` | `0.004506` | `0.001143` | `0.020885` | `COMPUTED_VERIFIED` |
| `N38E042` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `10328163` | `88.306` | `89.566` | `93.052` | `COMPUTED_VERIFIED` |
| `N38E043` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `10493064` | `0.002862` | `0.000648` | `0.013278` | `COMPUTED_VERIFIED` |
| `N38E043` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `10493064` | `88.697` | `89.637` | `92.284` | `COMPUTED_VERIFIED` |
| `N39E040` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `12892687` | `0.005177` | `0.002142` | `0.021028` | `COMPUTED_VERIFIED` |
| `N39E040` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `12892687` | `87.938` | `88.67` | `93.374` | `COMPUTED_VERIFIED` |
| `N39E041` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `12825335` | `0.002568` | `0.000879` | `0.010737` | `COMPUTED_VERIFIED` |
| `N39E041` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `12825335` | `88.627` | `89.235` | `92.231` | `COMPUTED_VERIFIED` |
| `N39E042` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `12886240` | `0.00236` | `0.000572` | `0.010722` | `COMPUTED_VERIFIED` |
| `N39E042` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `12886240` | `88.757` | `89.417` | `92.035` | `COMPUTED_VERIFIED` |
| `N40E040` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `12662947` | `0.006837` | `0.002949` | `0.027442` | `COMPUTED_VERIFIED` |
| `N40E040` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `12662947` | `87.56` | `88.394` | `94.057` | `COMPUTED_VERIFIED` |
| `N40E041` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `12921675` | `0.007976` | `0.0033` | `0.032981` | `COMPUTED_VERIFIED` |
| `N40E041` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `12921675` | `87.359` | `88.34` | `94.44` | `COMPUTED_VERIFIED` |
| `N41E040` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `801695` | `0.000803` | `0.0` | `0.003005` | `COMPUTED_VERIFIED` |
| `N41E040` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `801695` | `89.758` | `90.0` | `90.0` | `COMPUTED_VERIFIED` |
| `N41E041` | `vrm_3d_normals` | `dimensionless_0_1` | `3x3_3d_unit_normal_dispersion` | `7276345` | `0.005755` | `0.001063` | `0.027359` | `COMPUTED_VERIFIED` |
| `N41E041` | `terrain_openness_positive` | `degrees` | `8_azimuth_radius_3px` | `7276345` | `88.125` | `90.0` | `93.672` | `COMPUTED_VERIFIED` |
