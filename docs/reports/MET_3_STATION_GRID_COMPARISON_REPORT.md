# AFET360 — MET-3 İstasyon — Reanalysis Karşılaştırma Raporu

- **Korunan MET-1 2024 Karşılaştırması:** 7 istasyonluk ERA5–ISD 2024 kıyaslaması (`ERA5 - ISD`: Burdur `-2,115 °C`, Ardahan `+1,704 °C` / RMSE `3,367 °C`, Edirne `+0,038 °C`) korunmaktadır.
- **MET-3 Motoru:** `compute_station_reanalysis_metrics()` Bias, MAE, RMSE, MedAE, P90 farkı ve bütünlük oranını hesaplar; `is_independent_forecast_validation=False` zorunludur (ERA5 sinoptik istasyon gözlemlerini asimile eder; noktasal istasyon vs `0,25°` ızgara desteği ve gün-sınırı belirsizliği korunur).
- **Ulusal 35 Yıllık ERA5–GHCN Kıyaslaması:** 35 yıllık ERA5 ulusal çekimi ECMWF CDS koruma kuyruğunda beklediği için `PARTIAL / PENDING_ERA5_ACQUISITION` durumundadır.
