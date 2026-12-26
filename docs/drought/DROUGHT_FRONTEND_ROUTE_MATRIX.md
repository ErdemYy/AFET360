# AFET360 — Kuraklık Frontend Rota Matrisi (12 Rota Adayı)

| # | Rota | Ekran | Ana API Endpoint'leri | Gerçek Kapsam / Sınır |
|---|---|---|---|---|
| 1 | `/drought` | Genel Bakış | `/overview`, `/compound/status`, `/impacts/data-quality` | Metadata + DB state |
| 2 | `/drought/atlas` | Türkiye Kuraklık Atlası | `/geography/provinces`, `/geography/basins`, `/compound/map/layers` | 81 il & 115 HydroBASINS L6 (25 SYGM değil) |
| 3 | `/drought/meteorological` | SPI & Meteorolojik | `/spi/baselines`, `/spi/timeseries`, `/spi/provinces` | SPI-1..24 V2 (ECMWF 00:00 onarılmış) |
| 4 | `/drought/evapotranspiration` | ET0, SPEI & Su Dengesi | `/et0/methods`, `/spei/baselines`, `/spei/timeseries` | SPEI-1..24 V2 (FAO-56 aylık yakl.) |
| 5 | `/drought/soil-moisture` | Toprak Nemi & SSMI | `/soil-moisture/ssmi/baselines`, `/soil-moisture/provinces` | Kök bölgesi 0–100 cm SSMI V2 |
| 6 | `/drought/vegetation` | Uydu & Bitki Stresi | `/vegetation/sources`, `/vegetation/vhi` | Yalnız 5 MODIS pilot bölgesi (`2001–2020`) |
| 7 | `/drought/hydrological` | SRI, Akış, Kar & Su | `/hydrological/sri/timeseries`, `/hydrological/snow/drought`, `/hydrological/surface-water` | SRI V3 + JRC 5 ROI (baraj hacmi yok) |
| 8 | `/drought/compound` | Bileşik Kuraklık | `/compound/state`, `/compound/provinces`, `/compound/sensitivity` | 1991–2025 420 ay, sessiz reweight yok |
| 9 | `/drought/flash-drought` | Hızlı Gelişen Kuraklık | `/compound/flash/pilot-regions`, `/compound/flash/events`, `/compound/flash/eddi-sesr-readiness` | `PENDING_PROVIDER_QUEUE` · EDDI/SESR yok |
| 10 | `/drought/impacts` | Tarihsel, Tarım & Ekonomi | `/impacts/events`, `/impacts/agriculture/anomalies`, `/impacts/economic` | Ulusal WB tahıl (81 il TÜİK yok), zarar `NULL` |
| 11 | `/drought/forecasts` | Tahmin & Doğrulama | `/forecasts/sources`, `/forecasts/verification/deterministic`, `/forecasts/calibration-readiness` | SEAS5.1 `NOT_ACQUIRED`, `NOT_CALIBRATED` |
| 12 | `/drought/readiness` | Kaynaklar & Model Hazırlık | `/sources`, `/impacts/model-readiness`, `/forecasts/strict-as-of` | `MODEL_NOT_TRAINED`, `NOT_MODEL_READY` |
