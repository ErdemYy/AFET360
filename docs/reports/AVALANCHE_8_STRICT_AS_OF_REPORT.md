# AFET360 — AVALANCHE-8 Strict-as-of Zamansal Zarf Raporu

**Tarih:** 27 Aralık 2026 · **Revizyon:** `av8.model_verification.v1`

## 1. 9 Alanlı Zamansal Zarf Sözleşmesi (`AvalancheStrictAsOfEnvelope`)

Önceki MET ve DROUGHT strict-as-of sözleşmeleri yeniden kullanılarak şu 9 alan zorunlu tutulmuştur:
`observation_time_utc`, `event_time_utc`, `forecast_initialization_time_utc`, `valid_time_utc`, `publication_time_utc`, `revision_available_time_utc`, `retrieval_time_utc`, `information_cutoff_time_utc`, `data_vintage_id`.

## 2. Gerçek AV-5R / ERA5-Land Denetim Sonucu

- **Denetlenen Kaynak:** `era5_land_hourly_reanalysis` (`av5r_era5_land_hourly_pilots`)
- **Sonuç:** `strict_as_of_eligible = false` · **`RETROSPECTIVE_RESEARCH_ONLY`**
- **Ret Gerekçeleri:** `RETROSPECTIVE_REANALYSIS_NOT_PRE_EVENT_FORECAST`, `PUBLISHED_AFTER_INFORMATION_CUTOFF`.
- `retrieval_time_utc` hiçbir koşulda `publication_time_utc` yerine ikame edilmez; pre-cutoff NWP sentetik testi `STRICT_AS_OF_ELIGIBLE` PASS vermiştir.
