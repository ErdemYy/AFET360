# AFET360 — DROUGHT-10 Ortak Canlı Veri Entegrasyon Planı (Sözleşme — Aktif Değil)

- **Durum:** `CONTRACT_ONLY_NOT_ACTIVE` (`live_downloader=false`, `scheduler_active=false`, `forecast_active=false`).
- **Ortak Kaynak Mimarisi:** Copernicus C3S SEAS5.1 (aylık, 13. gün 12 UTC), ECMWF Open Data / NOAA GFS-GEFS (6 saatlik, MET-8R ile ortak), NASA GPM IMERG (günlük), MODIS/Sentinel bitki stresi (8–16 günlük), GloFAS (günlük/mevsimsel), MGM & DSİ (resmî periyodik).
- **Çapraz Afet Yeniden Kullanımı:** Meteorolojik ham akışlar Wildfire, Flood, Landslide ve Drought arasında tek merkezî ingestion katmanından paylaşılır; tekrarlı indirme yapılmaz.
