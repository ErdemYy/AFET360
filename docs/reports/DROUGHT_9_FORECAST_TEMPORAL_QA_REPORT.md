# AFET360 — DROUGHT-9 Tahmin Zamansal ve Birim QA Raporu

- **Kontroller:** `map_lead_month_to_valid_ym()` artık yıl ve ay gün sayısı doğrulaması; `convert_seasonal_precip_rate_to_monthly_mm()` (`m s-1` -> `mm/month`); sıcaklık `K -> °C`; mükerrer/eksik/beklenmeyen üye reddi; `observed_data_cutoff` sonrası gözlem reddi (sıfır gelecek sızıntısı).
