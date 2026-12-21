# DROUGHT-2R — ERA5-Land 18 Aylık Kontrollü Onarım (00:00 UTC) Raporu

- **Durum:** `VERIFIED_COMPLETE` (`18/18` etkilenen ay onarıldı)
- **Ayrı Onarım Transfer Defteri:** `734.959 B` (`0,70 MiB` <= `50 MiB` üst sınır; `0 B` başarısız/retry baytı; `51.693.841 B` kalan bütçe). DROUGHT-1 (`500 MiB`), DROUGHT-2 (`150 MiB`) ve MET-3 (`1,25 GiB`) defterlerine dokunulmadı.
- **Orijinal Arşiv Korunumu:** 5 adet orijinal Grup A arşivi salt okunur korundu, üzerine yazılmadı; yalnız 18 ay sanal kanonik manifestte (`drought2r_canonical_444m_manifest.json`) değiştirildi, diğer `426` ay dokunulmadan korundu.

## 1. İndirilen ve Doğrulanan Onarım Paketleri (`monthly_averaged_reanalysis_by_hour_of_day`, `time=00:00`)

| Asset ID | Dönem | Boyut (B) | SHA-256 (İlk 16) | Grid Parity | QA |
| --- | --- | ---: | --- | --- | --- |
| `smoke_control_2022_08_00utc` | 2022-08 (kontrol) | 56.218 | doğrulandı | `PASS` | `max_abs_diff=0.0 mm` |
| `smoke_affected_2023_01_00utc` | 2023-01 (smoke) | 57.210 | doğrulandı | `PASS` | `+20.35 mm` (+100.15%) |
| `era5l_tp_00utc_repair_2022_09_12` | 2022-09..12 (4 ay) | 144.227 | `f15646beebbbaa6b` | `PASS` | `VERIFIED_COMPLETE` |
| `era5l_tp_00utc_repair_2023_01_12` | 2023-01..12 (12 ay) | 388.754 | `0ec5c280f39659f1` | `PASS` | `VERIFIED_COMPLETE` |
| `era5l_tp_00utc_repair_2024_01_02` | 2024-01..02 (2 ay) | 88.550 | `7110eb3feec63455` | `PASS` | `VERIFIED_COMPLETE` |

## 2. 18 Aylık BBOX Ortalama Yağış Öncesi/Sonrası (mm/ay)

| Ay | Eski (mm) | Onarılmış 00 UTC (mm) | Fark (mm) | Göreli Fark (%) | Grid Min/Maks Fark (mm) |
| --- | ---: | ---: | ---: | ---: | --- |
| 2022-09 | 13,35 | 25,00 | +11,65 | +87,31% | +0,02 / +187,21 |
| 2022-10 | 20,14 | 40,02 | +19,88 | +98,70% | +0,14 / +233,70 |
| 2022-11 | 27,63 | 53,75 | +26,12 | +94,53% | +2,26 / +116,98 |
| 2022-12 | 17,58 | 34,00 | +16,41 | +93,35% | +1,14 / +103,75 |
| 2023-01 | 20,32 | 40,67 | +20,35 | +100,15% | +2,12 / +135,35 |
| 2023-02 | 30,66 | 58,74 | +28,09 | +91,63% | +1,61 / +162,60 |
| 2023-03 | 61,31 | 117,12 | +55,81 | +91,03% | +8,52 / +147,49 |
| 2023-04 | 56,73 | 109,26 | +52,53 | +92,60% | +3,62 / +175,56 |
| 2023-05 | 44,03 | 85,16 | +41,13 | +93,41% | +0,90 / +206,51 |
| 2023-06 | 37,38 | 71,31 | +33,94 | +90,80% | +0,03 / +217,80 |
| 2023-07 | 11,94 | 22,81 | +10,88 | +91,08% | +0,02 / +133,62 |
| 2023-08 | 5,79 | 11,08 | +5,29 | +91,32% | +0,01 / +99,69 |
| 2023-09 | 12,14 | 23,57 | +11,44 | +94,24% | +0,01 / +90,37 |
| 2023-10 | 20,68 | 38,20 | +17,53 | +84,79% | +0,28 / +159,90 |
| 2023-11 | 58,40 | 113,48 | +55,09 | +94,33% | +2,01 / +240,28 |
| 2023-12 | 40,85 | 77,14 | +36,29 | +88,83% | +6,06 / +124,83 |
| 2024-01 | 53,08 | 102,98 | +49,90 | +94,01% | +8,16 / +178,65 |
| 2024-02 | 24,94 | 48,73 | +23,79 | +95,37% | +2,99 / +115,25 |
