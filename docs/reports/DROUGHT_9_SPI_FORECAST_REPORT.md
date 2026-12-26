# AFET360 — DROUGHT-9 Rolling SPI Tahmin Araştırması Raporu

- **Pencereler:** `SPI-1`, `SPI-3`, `SPI-6`, `SPI-12`.
- **Sızıntı Koruması:** `build_rolling_spi_forecast_inputs()` gözlenen ve tahmin edilen ayları (`observation_month_count`, `forecast_month_count`, `observed_data_cutoff`) ayırır; cutoff sonrası herhangi bir gözlemi `ValueError` ile reddeder.
- **Durum:** `UNCALIBRATED_RESEARCH_FORECAST` (SEAS5.1 hindcast bekleniyor; referans baseline sonuçları aşağıda doğrulanmıştır).
