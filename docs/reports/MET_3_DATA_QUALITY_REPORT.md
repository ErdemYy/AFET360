# AFET360 — MET-3 Veri Kalitesi ve Doğrulama Raporu

## 1. Gerçek vs Sentetik Doğrulama Ayrımı
| Doğrulama Katmanı | Kapsam | Sonuç |
| :--- | :--- | :--- |
| **Sentetik Sayısal ETCCDI Doğrulaması** | Sabit sıcaklık, eşitlik sınırları (`0 °C`, `20 °C`), artık yıl, eksik günün CDD/Rx5day kesmesi, 7-gün vs 5-gün WSDI, 2021–2025 sızıntı engeli | **PASS** (`pytest`) |
| **Gerçek CDS Smoke Testi** | `smoke_tmax_2024_07.nc` (`27.686 B`, SHA-256, `0,25°` grid uyumu, `0` NaN) | **PARTIAL** (`1/3` chunk; `tmin` ECMWF kuyruğunda) |
| **Gerçek 59 İstasyon GHCN-Daily** | 59/59 istasyon (`71,76 MiB`), `177` seri WMO-No.1203 (`9/177`) vs AFET360 (`0/177`) + 2024 ETCCDI | **PASS** |
| **35 Yıllık Ulusal ERA5 Arşivi** | `1991–2020` + `2021–2025` (105 yıllık chunk) | **NOT_COMPLETED / PARTIAL** |
| **İzole PostGIS + `met_0003` Migration** | 9 yeni tablo, `afet360_app` SELECT-only, recovery | **CI doğrulaması** |
