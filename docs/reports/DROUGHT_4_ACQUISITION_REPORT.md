# AFET360 — DROUGHT-4 Kontrollü Toprak Nemi Veri Edinimi Raporu

**Faz:** DROUGHT-4  
**Tarih:** 2026-12-24  
**Edinim Scripti:** `scripts/drought_dr4_soil_moisture_acquisition.py`  
**Transfer Defteri:** `.local/research/drought/dr4/drought4_transfer_ledger.json` (`previous_ledgers_untouched = true`)  
**Durum:** `VERIFIED_COMPLETE` (6/6 ERA5-Land Grup C paketi doğrulandı; ESA CCI pilotu `BLOCKED_TERMS_OR_ACCESS`, SMAP `AUTH_REQUIRED`)

---

## 1. Transfer Bütçesi Uyumu

| Metrik | Üst Sınır | Gerçek Ölçüm | Durum |
|---|---|---|---|
| İlk Smoke Kapısı (`smoke_group_c_2024_07`) | `<= 20 MiB` (`20.971.520 B`) | `183.970 B` (`0,18 MiB`) | `PASS` |
| ERA5-Land Grup C Alt Bütçesi | `<= 100 MiB` (`104.857.600 B`) | `49.521.960 B` (`47,23 MiB`) | `PASS` |
| ESA CCI / SMAP Alt Bütçesi | `<= 35 MiB` (`36.700.160 B`) | `0 B` (`BLOCKED_TERMS_OR_ACCESS` / `AUTH_REQUIRED`) | `PASS` |
| Toplam Yeni Dış Transfer (DROUGHT-4) | `<= 150 MiB` (`157.286.400 B`) | **`49.521.960 B`** (**`47,23 MiB`**) | `PASS` |
| Kalan Kullanılmamış Bütçe | — | `107.764.440 B` (`102,77 MiB`) | `PASS` |
| Başarısız / Retry Transfer | `0` hedef | `0 B` | `PASS` |

---

## 2. Doğrulanmış 6 ERA5-Land Grup C Paketi (`swvl1`, `swvl2`, `swvl3`, `swvl4`, `stl1`, `snowc`)

| Asset ID | Dönem | Boyut (B) | SHA-256 (ilk 16) | Durum |
|---|---|---:|---|---|
| `smoke_group_c_2024_07` | `2024-07..2024-07` | 183.970 | `c81cf9609e66a26a` | `VERIFIED_COMPLETE` |
| `group_c_soil_1989_1990_warmup` | `1989-01..1990-12` | 2.730.172 | `98a8ebc6a0509935` | `VERIFIED_COMPLETE` |
| `group_c_soil_1991_2000_ref1` | `1991-01..2000-12` | 13.302.481 | `9823e3dc7bf52eb9` | `VERIFIED_COMPLETE` |
| `group_c_soil_2001_2010_ref2` | `2001-01..2010-12` | 13.326.703 | `0e11fa0006b6c7c7` | `VERIFIED_COMPLETE` |
| `group_c_soil_2011_2020_ref3` | `2011-01..2020-12` | 13.256.594 | `6e343fc74841f6be` | `VERIFIED_COMPLETE` |
| `group_c_soil_2021_2025_eval` | `2021-01..2025-12` | 6.722.040 | `c7ea64427683df3f` | `VERIFIED_COMPLETE` |

- Tüm 6 paket aynı Türkiye `0,10°` grid fingerprint (`e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda`) ve CF NetCDF bütünlüğünü sağlamıştır.
