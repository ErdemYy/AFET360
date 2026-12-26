# AFET360 — AVALANCHE-1 DEM Bilimsel Kalite Kontrol Raporu (`AVALANCHE_1_DEM_QUALITY_REPORT`)

**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`  
**Yatay CRS:** `EPSG:4326` (WGS84) · **Düşey Datum:** `EGM2008` (yatay ve düşey referans ayrık korunur)  
**Yüzey Modeli Niteliği:** Copernicus GLO-30 bir **DSM**'dir (orman örtüsü ve yapıları içerir; çıplak zemin DTM değildir).  
**Nodata Koruması:** Hiçbir nodata pikseli `0 m` yükseltiye dönüştürülmemiştir (`NaN` korunur).  
**Mükerrer Pafta:** `0`

## 1. 19 Copernicus DEM GLO-30 Paftası Kalite Tablosu

| Pafta | Köken | Şekil | Ortalama Piksel | Geçerli Oran | Min / Maks Yükselti | SHA-256 |
| --- | --- | --- | --- | --- | --- | --- |
| `N36E027` | `REUSED_PHASE3C_MUGLA` | `3600×3600` | `24.89×30.82 m` | `100.00%` | `-3.63` / `1215.35` m | `667232bf9107b94a...` |
| `N36E028` | `REUSED_PHASE3C_MUGLA` | `3600×3600` | `24.89×30.82 m` | `100.00%` | `-4.42` / `1460.94` m | `e143475bc1f94374...` |
| `N36E029` | `REUSED_PHASE3C_MUGLA` | `3600×3600` | `24.89×30.82 m` | `100.00%` | `-3.29` / `3012.71` m | `cc432c13d001bba3...` |
| `N37E027` | `REUSED_PHASE3C_MUGLA` | `3600×3600` | `24.56×30.83 m` | `100.00%` | `-4.53` / `1714.18` m | `3aecaa74d2db4489...` |
| `N37E028` | `REUSED_PHASE3C_MUGLA` | `3600×3600` | `24.56×30.83 m` | `100.00%` | `-3.21` / `2300.28` m | `908bf3631240ebeb...` |
| `N37E029` | `REUSED_PHASE3C_MUGLA` | `3600×3600` | `24.56×30.83 m` | `100.00%` | `143.31` / `2523.41` m | `2d87a3e2509d1a43...` |
| `N37E035` | `NEWLY_ACQUIRED_AV1` | `3600×3600` | `24.56×30.83 m` | `100.00%` | `15.2` / `3700.39` m | `75eaf216345f5aaf...` |
| `N37E043` | `NEWLY_ACQUIRED_AV1` | `3600×3600` | `24.56×30.83 m` | `100.00%` | `538.0` / `4052.34` m | `f86a3661d4cd25aa...` |
| `N37E044` | `NEWLY_ACQUIRED_AV1` | `3600×3600` | `24.56×30.83 m` | `100.00%` | `631.54` / `4063.59` m | `026d1ea35f0ac431...` |
| `N38E041` | `NEWLY_ACQUIRED_AV1` | `3600×3600` | `24.23×30.83 m` | `100.00%` | `525.0` / `2970.33` m | `ac9306dde5e72666...` |
| `N38E042` | `NEWLY_ACQUIRED_AV1` | `3600×3600` | `24.23×30.83 m` | `100.00%` | `666.33` / `4045.01` m | `74b3fb58327b1956...` |
| `N38E043` | `NEWLY_ACQUIRED_AV1` | `3600×3600` | `24.23×30.83 m` | `100.00%` | `1481.23` / `3681.02` m | `dd8d48f8f6122a5d...` |
| `N39E040` | `NEWLY_ACQUIRED_AV1` | `3600×3600` | `23.89×30.84 m` | `100.00%` | `986.5` / `3287.48` m | `c72e983388122a2a...` |
| `N39E041` | `NEWLY_ACQUIRED_AV1` | `3600×3600` | `23.89×30.84 m` | `100.00%` | `1268.0` / `3192.52` m | `b06fd84aa5845f56...` |
| `N39E042` | `NEWLY_ACQUIRED_AV1` | `3600×3600` | `23.89×30.84 m` | `100.00%` | `1430.24` / `3429.45` m | `69f20d4f612df150...` |
| `N40E040` | `REUSED_LS3_RIZE` | `3600×3600` | `23.55×30.85 m` | `100.00%` | `-1.46` / `3538.99` m | `bee0e1aa32a70d8f...` |
| `N40E041` | `NEWLY_ACQUIRED_AV1` | `3600×3600` | `23.55×30.85 m` | `100.00%` | `338.14` / `3921.08` m | `38031d259371c569...` |
| `N41E040` | `REUSED_LS3_RIZE` | `3600×3600` | `23.19×30.85 m` | `100.00%` | `-5.19` / `1508.25` m | `4e142281772f6888...` |
| `N41E041` | `NEWLY_ACQUIRED_AV1` | `3600×3600` | `23.19×30.85 m` | `100.00%` | `-3.63` / `3360.9` m | `ce33e6ee64445477...` |

## 2. Pafta Sınırı (Tile Seam) Süreklilik QA (`21` Komşu Çift)

- **Ortalama Mutlak Sınır Farkı:** `4.448 m`
- **Maksimum Sınır Farkı:** `78.045 m` (dik uçurum / vadi duvarı komşu piksel gradyanı kaynaklı)

| Komşu Çift | Yön | Örnek | Ortalama |Δz| | P95 |Δz| | Maks |Δz| |
| --- | --- | --- | --- | --- | --- |
| `N36E027_E_N36E028` | `EAST_WEST` | `3600` | `1.689 m` | `8.306 m` | `23.241 m` |
| `N36E027_N_N37E027` | `NORTH_SOUTH` | `3600` | `3.041 m` | `13.796 m` | `37.583 m` |
| `N36E028_E_N36E029` | `EAST_WEST` | `3600` | `1.686 m` | `10.233 m` | `26.846 m` |
| `N36E028_N_N37E028` | `NORTH_SOUTH` | `3600` | `4.9 m` | `16.725 m` | `38.817 m` |
| `N36E029_N_N37E029` | `NORTH_SOUTH` | `3600` | `4.656 m` | `14.108 m` | `37.058 m` |
| `N37E027_E_N37E028` | `EAST_WEST` | `3600` | `4.045 m` | `11.965 m` | `27.847 m` |
| `N37E028_E_N37E029` | `EAST_WEST` | `3600` | `3.67 m` | `13.344 m` | `33.629 m` |
| `N37E043_E_N37E044` | `EAST_WEST` | `3600` | `7.426 m` | `22.532 m` | `78.045 m` |
| `N37E043_N_N38E043` | `NORTH_SOUTH` | `3600` | `7.139 m` | `17.507 m` | `38.522 m` |
| `N38E041_E_N38E042` | `EAST_WEST` | `3600` | `5.078 m` | `15.026 m` | `27.164 m` |
| `N38E041_N_N39E041` | `NORTH_SOUTH` | `3600` | `3.895 m` | `12.059 m` | `28.226 m` |
| `N38E042_E_N38E043` | `EAST_WEST` | `3600` | `2.066 m` | `10.628 m` | `19.734 m` |
| `N38E042_N_N39E042` | `NORTH_SOUTH` | `3600` | `2.867 m` | `9.923 m` | `18.665 m` |
| `N39E040_E_N39E041` | `EAST_WEST` | `3600` | `2.836 m` | `8.767 m` | `17.315 m` |
| `N39E040_N_N40E040` | `NORTH_SOUTH` | `3600` | `5.655 m` | `14.992 m` | `22.658 m` |
| `N39E041_E_N39E042` | `EAST_WEST` | `3600` | `2.582 m` | `8.44 m` | `15.458 m` |
| `N39E041_N_N40E041` | `NORTH_SOUTH` | `3600` | `1.541 m` | `6.856 m` | `28.249 m` |
| `N40E040_E_N40E041` | `EAST_WEST` | `3600` | `6.993 m` | `16.814 m` | `47.13 m` |
| `N40E040_N_N41E040` | `NORTH_SOUTH` | `3600` | `6.821 m` | `21.854 m` | `38.669 m` |
| `N40E041_N_N41E041` | `NORTH_SOUTH` | `3600` | `13.254 m` | `27.159 m` | `44.151 m` |
| `N41E040_E_N41E041` | `EAST_WEST` | `3600` | `1.56 m` | `11.065 m` | `41.712 m` |
