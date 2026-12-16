# AFET360 — MET-5 Ekstrem Değer Teorisi (GEV / GPD) Yeterlilik Raporu

**Tarih:** 2026-12-16  
**Politika:** Bilimsel yeterlilik kapısı (`>=24` tam/homojenize yıl veya GPD için ek olarak `>=30` bağımsız declustered aşım) geçilmeden 10/50/100 yıllık dönüş düzeyi (return level) hesaplanmaz (`return_levels_computed=false`).

## 1. Gerçek Veri Yeterlilik Değerlendirmesi
| Veri Kaynağı | Değişken | Yöntem | Gerçek Kapsam | Kapı Sonucu | Dönüş Düzeyi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **NOAA GHCN-Daily (59 istasyon)** | Günlük `PRCP` | `GEV_BLOCK_MAXIMA` | `0/59` strict WMO PRCP baz + homojenizasyon yok | **`INSUFFICIENT_DATA / NOT_VALIDATED`** | **Üretilmedi (`false`)** |
| **NOAA ISD Pilot (7 istasyon)** | `wind_speed_10m` / `wind_gust_10m` | `GEV_BLOCK_MAXIMA` | Yalnız `2` yıl (`2023–2024`) | **`INSUFFICIENT_DATA`** | **Üretilmedi (`false`)** |
| **Sentetik Test Fixture** | Sentetik yağış | `GPD_PEAKS_OVER_THRESHOLD` | `30` tam yıl, `50` aşım | `ADEQUATE_SYNTHETIC_ONLY` | Yalnız birim test kapısı |
