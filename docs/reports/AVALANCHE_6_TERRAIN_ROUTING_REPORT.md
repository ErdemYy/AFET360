# AFET360 — AVALANCHE-6 Topoğrafik Hareket Güzergâhı (DEM Routing) Raporu

**Tarih:** 27 Aralık 2026 · **Algoritma:** `D8_STEEPEST_DESCENT_METRIC_WGS84` · **DEM:** Copernicus GLO-30 (`30 m`, `0 B` yeni indirme)

## 1. Yönlendirme Tasarımı ve Sınır Korumaları

- Her PRA poligonu içinde geçerli en yüksek DEM pikseli başlangıç noktası seçilir ve gerçek 30 m DEM üzerinde WGS84 metrik adım mesafeleri (`dx_m`, `dy_m`, diyagonal $\sqrt{dx^2+dy^2}$) ile en dik iniş (D8) yönlendirmesi yapılır.
- Basit dairesel buffer veya düz çizgi kestirimi **kesinlikle kullanılmaz**.
- Her adımda kümülatif yatay mesafe (`distance_m`), düşey yükseklik kaybı (`vertical_drop_m`), yerel eğim (`local_slope_deg`) ve ulaşım açısı (`travel_angle_deg = atan2(H, L)`) hesaplanır.
- **Fail-closed sonlandırma:** Eksik DEM pikselinde `INSUFFICIENT_TERRAIN_SUPPORT`, DEM/AOI kenarında `BOUNDARY_CENSORED`, hedef ulaşım açısında `TRAVEL_ANGLE_ARREST` veya vadi tabanında `LOCAL_MINIMUM_OR_FLAT_ARREST` döndürülür.

## 2. 6 Pilot Bölge Gerçek Yönlendirme Sonuçları

| Pilot | İl | PRA Toplam (`İç / Sınır`) | Üretilen Güzergâh | Geçerli Geometri | Güzergâh Kenar Sansürü | β-Noktası Bulunan |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `van_bahcesaray` | `TR-65` | `150` (`119 / 31`) | `150` | `150/150` | `0` | `146` |
| `bayburt_uzengili` | `TR-69` | `196` (`171 / 25`) | `196` | `196/196` | `0` | `186` |
| `rize_kackar` | `TR-53` | `52` (`36 / 16`) | `52` | `52/52` | `0` | `49` |
| `erzurum_palandoken` | `TR-25` | `139` (`133 / 6`) | `139` | `139/139` | `0` | `133` |
| `hakkari_cilo` | `TR-30` | `25` (`14 / 11`) | `25` | `25/25` | `1` | `25` |
| `toroslar_aladaglar` | `TR-51` | `81` (`62 / 19`) | `81` | `81/81` | `0` | `77` |
| **Toplam** | **6 Pilot** | **`643` (`535 / 108`)** | **`643`** | **`643/643`** | **`1`** | **`616`** |
