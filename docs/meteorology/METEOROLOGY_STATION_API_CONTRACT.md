# AFET360 — Meteoroloji İstasyon ve Gözlem API Sözleşmesi (MET-1)

**Base Path:** `/api/v1/meteorology` · **Erişim:** Salt okunur (`GET`).

| Endpoint | Parametreler | Amaç | Bilimsel Korumalar |
| --- | --- | --- | --- |
| `GET /stations` | `province_id`, `source_dataset_id`, `bbox`, `limit<=200`, `offset` | Ulusal istasyon metadata sicili (NOAA GHCN-Daily & ISD) | PostGIS `ST_Intersects`, `5000ms` timeout |
| `GET /stations/statistics` | — | Kaynak bazlı kayıt sayısı ve aday alias özeti | `confirmed_independent_physical_station_count=null` |
| `GET /stations/{station_id}` | `station_id` | Tekil istasyon detayı, WMO/ICAO/USAF-WBAN, tarihçe | `404` yoksa |
| `GET /stations/{station_id}/coverage` | `station_id` | Değişken bazlı `1991–2020` klimatoloji hazırlığı | `baseline_frozen=false` |
| `GET /stations/{station_id}/observations` | `variable_id`, `start`, `end`, `include_synthetic=false`, `limit`, `offset` | Normalize istasyon gözlem serisi | Maks. `366` gün pencere; varsayılan sentetik hariç |
| `GET /observations/coverage` | — | Canlı DB kaynak × değişken × gerçek/sentetik kapsamı | `homogenization_applied=false` |
| `GET /data-quality` | — | Kalite/karantina özet kayıtları | `extreme_outliers_auto_deleted=false` |
