# AFET360 — CDS ERA5-Land Sınırlı Paralel Yürütme Protokolü (`pkg-01b`)

**Modül:** `apps/api/afet360_api/wildfire/cds_client.py`  
**Tarih:** 6 Aralık 2026

## 1. Önceliklendirme ve Paralellik Kuralları
- **Öncelik Sırası (`prioritized_era5_land_monthly_chunks`):**
  1. Kısmi ay `2018-09` (yalnız eksik `g4`+`g5` — **pilotta tamamlandı**, `11/96` doğrulandı).
  2. Birincil ML dönemi `2021-01 .. 2025-12` (`59` kalan ay, `2021-07` atlanır).
  3. Bağlam dönemi `2018-10 .. 2020-12` (`26` kalan ay, `2020-02` atlanır).
- **Sınırlı Eşzamanlılık:** `max_workers` alt sınır `1`, üst sınır `4`. Pilot `2` işçiyle doğrulandı (`382,89 s`, `71,09 MiB` RSS); üretim `3` işçiyle başlatıldı.
- **Eşzamanlı Yazıcı Güvenliği:** Her işçi ayrı `cdsapi.Client` örneğiyle `.nc.tmp → .nc` atomik dosya yazar; `cds_era5_land_monthly_checkpoint.json` yalnızca tek bir `threading.Lock()` altında atomik güncellenir.
- **Kaynak & Durdurma Koruması:** Her ay öncesi boş RAM (`min_free_ram_gib = 0,75 GiB`), transfer üst sınırı (`1 GiB`), süre sınırı (`12 sa`) ve `STOP_REQUESTED` kontrol edilir.

## 2. Korunan Bilimsel Sözleşme
- 9 değişken (`t2m`, `d2m`, `u10`, `v10`, `tp`, `ssrd`, `stl1`, `swvl1`, `swvl2`), `0,1°` saatlik UTC, `area_nwse = [37.8, 27.0, 36.1, 29.9]`.
- Her ay 5 grup tamamlandığında `validate_era5_land_monthly_netcdf()` ile `00:00 → 01:00 UTC` `ssrd`/`tp` sıfırlaması ve SHA-256 doğrulanır; `as_of_eligible = False` korunur.
