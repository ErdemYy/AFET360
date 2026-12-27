# AFET360 — AVALANCHE-5 Zaman, Birim ve ERA5-Land Deaccumulation QA Raporu

**Tarih:** 27 Aralık 2026 · **Sözleşme:** `met0r.era5_land_daily_reset.v1` · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Gerçek Saatlik NetCDF Zaman ve Birim Denetimi

Edinilen tüm `4` ERA5-Land NetCDF arşivi (`18` pilot-epizot, toplam `4.320` saatlik adım) `validate_hourly_series_qa()` ve MET-0R `deaccumulate_era5_land_hourly()` sözleşmesinden geçirildi:

- **Zaman damgası bütünlüğü:** Tüm `18 / 18` pilot-epizotta `qa_status = PASS`, `duplicate_count = 0`, `missing_hour_count = 0`, `irregular_interval_count = 0`, `is_monotonic_increasing = true`, `completeness_ratio = 1,0`.
- **CF birimleri ve ölçekleme:** `t2m`/`d2m` (`K` → `°C`), `u10`/`v10` (`m s**-1`), `tp`/`sf`/`sd`/`sde`/`smlt` (`m` → `mm` veya `cm`), `rsn` (`kg m**-3`), `snowc` (`%`), `sp` (`Pa`). Birim uyuşmazlığı fail-closed `ValueError` üretir.

## 2. ERA5-Land Birikimli Değişken Deaccumulation (`tp`, `sf`, `smlt`)

- MET-0R sözleşmesi doğrudan yeniden kullanılmıştır (`apps/api/afet360_api/meteorology/contracts.py`):
  - `01:00 UTC` yeni günlük birikim penceresinin ilk saatidir.
  - `00:00 UTC` bir önceki günün toplam birikimini içerir ve `23:00 UTC` öncülünden çıkarılır.
  - İlk zaman adımı (`00:00 UTC`, 1. gün) için öncül bulunmadığından `MISSING_PREDECESSOR` (`value_mm = None`) üretilmiştir (`18` pilot-epizot × `1` = `18` başlangıç adımı; `4.302 / 4.320` geçerli deaccumulate adım).
  - Negatif delta anomalisi sayısı: **`0`**; kümülatif seri asla doğrudan toplanmamıştır.
