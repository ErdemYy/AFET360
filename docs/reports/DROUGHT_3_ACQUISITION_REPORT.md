# AFET360 — DROUGHT-3 Kontrollü Grup B Veri Edinimi Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Edinim Scripti:** `scripts/drought_dr3_group_b_acquisition.py`  
**Transfer Defteri:** `.local/research/drought/dr3/drought3_transfer_ledger.json` (önceki MET-3 / DR1 / DR2 / DR2R defterlerine dokunulmadı: `previous_ledgers_untouched = true`)  
**Durum:** `VERIFIED_COMPLETE` (17/17 paket doğrulandı)

---

## 1. Bütçe ve Donanım Uyumu

| Metrik | İzin Verilen Üst Sınır | Gerçek Ölçüm | Durum |
|---|---|---|---|
| İlk Smoke Kapısı (`smoke_group_b_2024_07`) | `<= 50 MiB` (`52.428.800 B`) | `358.350 B` (`0,34 MiB`) | `PASS` |
| Toplam Yeni Dış Transfer (DROUGHT-3) | `<= 250 MiB` (`262.144.000 B`) | **`108.459.299 B`** (**`103,43 MiB`**) | `PASS` |
| Kalan Kullanılmamış Bütçe | — | `153.684.701 B` (`146,57 MiB`) | `PASS` |
| Başarısız / Retry Transfer | `0` hedef | `0 B` | `PASS` |
| Eşzamanlı CDS İsteği | `1` (kilitle zorunlu) | `1` (`.cds_dr3.lock` doğrulandı) | `PASS` |
| TLS Doğrulaması | Açık (kapatılamaz) | Açık | `PASS` |
| Grid Parmak İzi Uyumu | `e5a640e5e1ae77e3...612b0bda` | 17/17 paket birebir eşleşti | `PASS` |

---

## 2. Yeniden Kullanılan vs Yeni Edinilen Değişkenler

- **Yeniden Kullanılanlar (`0 B` yeni transfer):**
  - `total_precipitation` (`tp`): DROUGHT-2R V2 onarılmış 444 aylık kanonik yağış arşivi (`ERA5_LAND_MONTHLY_PRCP_1991_2020_V2`).
  - `2m_temperature` (`t2m`): DROUGHT-1 Grup A 444 aylık arşiv (`1989–2025`).
- **Yeni Edinilen 9 Grup B Değişkeni (`reanalysis-era5-land-monthly-means`, `0,10°` Türkiye BBOX, `1989–2025`, 444 ay):**
  - **Durum (State / Instantaneous) Değişkenleri (4):** `d2m` (K), `sp` (Pa), `u10` (m/s), `v10` (m/s) — 5 paket.
  - **Birikimli Akı (Accumulated Flux) Değişkenleri (5):** `ssrd` (J/m²), `ssr` (J/m²), `str` (J/m²), `e` (m su eşdeğeri), `pev` (m) — 11 paket (ECMWF known-issue 2022-09..2024-02 aralığı `00:00` UTC ürününden ayrı 3 paket olarak çekildi).

---

## 3. Doğrulanmış 17 Grup B Paket Envanteri

| Asset ID | Product Type | Dönem | Ay | Boyut (B) | SHA-256 (ilk 16) | Durum |
|---|---|---|---|---:|---|---|
| `smoke_group_b_2024_07` | `monthly_averaged_reanalysis` | `2024-07..2024-07` | 1 | 358.350 | `074e251d51b97031` | `VERIFIED_COMPLETE` |
| `group_b_state_1989_1990_warmup` | `monthly_averaged_reanalysis` | `1989-01..1990-12` | 24 | 2.195.405 | `70cba94191593f43` | `VERIFIED_COMPLETE` |
| `group_b_state_1991_2000_ref1` | `monthly_averaged_reanalysis` | `1991-01..2000-12` | 120 | 10.657.346 | `6e24b75b34f43863` | `VERIFIED_COMPLETE` |
| `group_b_state_2001_2010_ref2` | `monthly_averaged_reanalysis` | `2001-01..2010-12` | 120 | 10.725.311 | `e72a9e2559c53520` | `VERIFIED_COMPLETE` |
| `group_b_state_2011_2020_ref3` | `monthly_averaged_reanalysis` | `2011-01..2020-12` | 120 | 10.714.809 | `eb875964e1b8e9ff` | `VERIFIED_COMPLETE` |
| `group_b_state_2021_2025_eval` | `monthly_averaged_reanalysis` | `2021-01..2025-12` | 60 | 5.392.818 | `6f99af6a09dfb200` | `VERIFIED_COMPLETE` |
| `group_b_accum_1989_1990_warmup` | `monthly_averaged_reanalysis` | `1989-01..1990-12` | 24 | 3.730.423 | `7730582f19fc8922` | `VERIFIED_COMPLETE` |
| `group_b_accum_1991_2000_ref1` | `monthly_averaged_reanalysis` | `1991-01..2000-12` | 120 | 18.355.360 | `d0e1264d170a26f8` | `VERIFIED_COMPLETE` |
| `group_b_accum_2001_2010_ref2` | `monthly_averaged_reanalysis` | `2001-01..2010-12` | 120 | 18.347.007 | `8ebb3337e31a157a` | `VERIFIED_COMPLETE` |
| `group_b_accum_2011_2020_ref3` | `monthly_averaged_reanalysis` | `2011-01..2020-12` | 120 | 18.340.065 | `72dc752fa3561ba1` | `VERIFIED_COMPLETE` |
| `group_b_accum_2021_eval` | `monthly_averaged_reanalysis` | `2021-01..2021-12` | 12 | 1.908.449 | `f1997bb2b6ac92ea` | `VERIFIED_COMPLETE` |
| `group_b_accum_2022_01_08_eval` | `monthly_averaged_reanalysis` | `2022-01..2022-08` | 8 | 1.296.085 | `f44087f21538ba30` | `VERIFIED_COMPLETE` |
| `group_b_accum_2022_09_12_00utc_clean` | `monthly_averaged_reanalysis_by_hour_of_day` (`00:00`) | `2022-09..2022-12` | 4 | 671.265 | `2d0b85fc847b73ce` | `VERIFIED_COMPLETE` |
| `group_b_accum_2023_01_12_00utc_clean` | `monthly_averaged_reanalysis_by_hour_of_day` (`00:00`) | `2023-01..2023-12` | 12 | 1.891.697 | `1c39bfe6949b1dca` | `VERIFIED_COMPLETE` |
| `group_b_accum_2024_01_02_00utc_clean` | `monthly_averaged_reanalysis_by_hour_of_day` (`00:00`) | `2024-01..2024-02` | 2 | 371.525 | `e56ce4fe63186467` | `VERIFIED_COMPLETE` |
| `group_b_accum_2024_03_12_eval` | `monthly_averaged_reanalysis` | `2024-03..2024-12` | 10 | 1.602.910 | `5ad592782ad5b0c9` | `VERIFIED_COMPLETE` |
| `group_b_accum_2025_eval` | `monthly_averaged_reanalysis` | `2025-01..2025-12` | 12 | 1.900.474 | `77338c40590d2f00` | `VERIFIED_COMPLETE` |

- **Toplam:** 17 paket, `108.459.299 B` (`103,43 MiB`), tüm ham `.nc` dosyaları `.local/research/drought/dr3/raw_group_b/` altında (Git ve Graphify dışında) saklanmıştır.
- **Kapsam Dışı Tutulanlar:** Grup C/D, MET-3 günlük 105 paket (`0/105`), CORINE büyük indirme (`FEASIBILITY_ONLY_NOT_ACQUIRED`), CHIRPS/GPCC (`NOT_ACQUIRED`).
