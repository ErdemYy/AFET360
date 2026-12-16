# AFET360 — MET-3 `1991–2020` Baseline ve `2021–2025` Değerlendirme Raporları (Özet)

**Baseline Hedefi:** `1991-01-01` — `2020-12-31` (`10.958` gün; `baseline_frozen=false`).  
**Değerlendirme Hedefi:** `2021-01-01` — `2025-12-31` (`1.826` gün; baseline eşik fitting'inden kesinlikle izole).

## 1. ERA5 Ulusal Baseline Durumu
- **Durum:** `PARTIAL` (yalnız `smoke_tmax_2024_07.nc` — 31 gün, 35 Ankara bbox hücresi doğrulandı; 30 yıllık `1991–2020` ulusal ERA5 arşivi ECMWF CDS kuyruk kısıtları nedeniyle henüz indirilmemiştir).
- `ERA5_REANALYSIS_CLIMATOLOGY` ile `STATION_OBSERVED_CLIMATOLOGY` sözleşme ve DB düzeyinde ayrılmıştır.

## 2. İstasyon Bazlı `1991–2020` Baseline Durumu
- 59 Türkiye GHCN-Daily istasyonunun tamamı değerlendirilmiş, `9/177` seri WMO-No. 1203 uygunluğunu sağlamıştır.
- 2021–2025 verilerinin baseline yüzdelik hesabına sızması `assert_no_evaluation_leakage_in_baseline()` ile engellenmiştir.
