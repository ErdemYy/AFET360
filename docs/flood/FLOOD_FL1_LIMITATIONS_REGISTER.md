# AFET360 — FL-1 Bilimsel ve Teknik Sınırlamalar Sicili

**Tarih:** 14 Aralık 2026

| Kod | Sınırlama | Etki / Açıklama |
| --- | --- | --- |
| `FL1-LIM-01` | **Resmî SYGM 25 havza dijital poligonları yok** | Yalnız resmî metadata (`OFFICIAL_METADATA_ONLY`) mevcut; mekânsal katmanda `HydroBASINS v1c` (`ALTERNATIVE_GEOMETRY_AVAILABLE`) ve yaklaşık crosswalk kullanıldı. |
| `FL1-LIM-02` | **81 il sınırları açık, resmî kadastro değil** | `geoBoundaries gbOpen TUR ADM1` (CC BY-SA 2.0, `NON_AUTHORITATIVE_OPEN`) kullanıldı; HGM resmî sayısal kadastrosu yerine geçmez. |
| `FL1-LIM-03` | **HydroSHEDS akademik/araştırma lisans sınırı** | HydroBASINS v1c ve HydroRIVERS v10 akademik/araştırma için uygundur; ticari yeniden dağıtım için ek lisans incelemesi gerekir. |
| `FL1-LIM-04` | **MERIT Hydro kullanılmadı (HTTP-only & CC BY-NC)** | Güvenlik ve lisans kuralları gereği FL-1'de indirilmedi. |
| `FL1-LIM-05` | **GLO-30 bir DSM'dir ve ulusal tam 105 pafta indirilmedi** | Yalnız 4 pilot bölge işlendi; DSM kanopi/bina yüksekliği içerir, nehir batimetrisi ve köprü/menfez kesiti yoktur. |
| `FL1-LIM-06` | **HAND ve TWI taşkın olasılığı veya derinliği değildir** | Yalnız topoğrafik göstergelerdir; kenar piksellerinde (`hand_unresolved_cells`) pencere sınır etkisi bulunur. |
| `FL1-LIM-07` | **Yerel Docker daemon kapalı** | PostGIS migration `fl_0001_flood_geography` GitHub Actions CI PostgreSQL'de doğrulanmıştır; yerel Docker daemon başlatılmadığı için yerel restart kalıcılık testi çalıştırılmamıştır (`G11: PARTIAL`). |
| `FL1-LIM-08` | **Tahmin/duyarlılık/olay yetenekleri kapalı** | `historical_flood_catalog`, `flood_susceptibility_model`, `hydrological_discharge_forecast` ve `hydraulic_2d_inundation_scenarios` FL-1'de `NOT_AVAILABLE` olarak fail-closed durumdadır. |
