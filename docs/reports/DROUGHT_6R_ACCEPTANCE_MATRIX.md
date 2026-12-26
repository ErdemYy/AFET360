# AFET360 — DROUGHT-6R Kabul Matrisi

- **Nihai Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

| Kriter | Sonuç | Kanıt |
|---|---|---|
| Konservatif Türkiye Kesişim Alanı & Hacim | `PASS` | `771,766.61 km²` geçerli kara, V2 hacim `138,880.43 milyon m³/yıl` |
| Manifest SHA-256 & Decoded UTC `valid_time` | `PASS` | 10/10 paket, 444/444 ay, `EXPECTED_GRID_FP` |
| Empirical + Gamma-Zero SRI (5 Pencere + 81 İl + 115 Havza) | `PASS` | `CELL_SRI_AREA_WEIGHTED` vs `AGGREGATED_RUNOFF_SRI` ayrı |
| Gerçek Persisted-Parameter Round-Trip | `PASS` | `max_abs_diffs = 0.0` (10/10 seri) |
| Episode Eksik Veri Kesinti Koruması | `PASS` | `detect_sri_episodes_v2()` |
| Kar Kuraklığı V2 (`tp` + `t2m` + SWE `>= 50mm`) | `PASS` | JFM 2021–2025 |
| JRC GSW Geodezik Eşit-Alan & Parity | `PASS` | 5/5 ROI, `0 B` yeni transfer |
| Yeni Dış Veri Transferi | `PASS (0 B)` | `<= 10 MiB` bütçe içinde |
