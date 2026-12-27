# AFET360 — AVALANCHE-3 Ulusal 81 İl Veri Yeterliliği ve Kalite Raporu

**Tarih:** 27 Aralık 2026 · **Tablo:** `avalanche.avalanche_snow_data_quality` (`81` il)

---

| Veri Katmanı | 81 İl Kapsamı | Bilimsel Kalite Statüsü |
| --- | --- | --- |
| **ERA5-Land Aylık Kar Klimatolojisi (`~9 km`)** | `81/81` il | `AVAILABLE_444_MONTHS_9KM_CONTEXT` (makro bağlam; günlük stabilite değil) |
| **AV-1R Copernicus DEM GLO-30 (`30 m`)** | `21/81` il kısmi/tam, `60/81` il `NOT_ACQUIRED_AV1R` | Geçerli türetim desteği il bazında ayrıştırıldı |
| **MODIS Terra/Aqua Pilot (`~500 m`)** | `6/81` il (`PILOT_AOI_ONLY_NOT_WALL_TO_WALL`) | Ulusal wall-to-wall harita değildir |
| **Sentinel-2 L2A NDSI Pilot (`20 m`)** | `6/81` il (`PILOT_AOI_ONLY_NOT_WALL_TO_WALL`) | Ulusal wall-to-wall harita değildir |
| **Sentinel-1 IW GRD Pilot** | `6/81` il (`METADATA_FEASIBILITY_ONLY_NOT_READY`) | `WET_SNOW_PROCESSING_NOT_READY` |
| **MGM Yüksek İrtifa Kar İstasyonları** | `0/81` il | `BLOCKED_PERMISSION_REQUIRED_MGM` |
| **Kar Tabakası Stratigrafisi & Zayıf Katman** | `0/81` il | `NOT_AVAILABLE` (`weak_layer_observed=false`) |

- Tüm 81 ilde `ADMINISTRATIVE_MOUNTAIN_RESEARCH_GROUP` etiketi korunmuştur; tüm illerde eşit veri kalitesi iddiası yapılmaz.
