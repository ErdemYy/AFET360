# AFET360 — DROUGHT-7 Hızlı Gelişen Kuraklık (Flash Drought) Pilotu ve EDDI/SESR Hazırlık Raporu

- **Pilot Durumu:** `PENDING_PROVIDER_QUEUE` (`derived-era5-land-daily-statistics`, Konya Ovası `6x6` pilot 2023 smoke isteği CDS sunucu kuyruğunda >5 dk beklediği için kilitleme yapmadan iptal edildi; `0 B` harici transfer).
- **Ulusal Duvar-Duvara İddia:** `FALSE` (`is_national_wall_to_wall=false`).
- **Resmî Flash Drought Uyarısı:** `FALSE` (`official_flash_drought_warning=false`).
- **Aylık Veri İkamesi:** Yasak (`monthly_substitution_allowed=false`); Ford & Labosier (2017) pentad motoru tam olarak implemente edilip birim testleriyle doğrulandı, ancak gerçek günlük veri eksikliği nedeniyle sıfır sahte olay üretilmiştir.

### EDDI ve SESR Hazırlık Sözleşmeleri
- **EDDI:** `EDDI_NOT_AVAILABLE` — 1991–2025 günlük/pentad tam FAO-56 radyasyon, rüzgâr, nem ve sıcaklık arşivi gerektirir; aylık ikame yasaktır.
- **SESR:** `SESR_NOT_AVAILABLE` — 1991–2025 pentad gerçek ET/PET oranı arşivi gerektirir; DROUGHT-7 150 MiB pilot bütçesi dışındadır.
