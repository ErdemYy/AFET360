# AFET360 — AVALANCHE-5 Analitik Sayısal Doğrulama Raporu

**Tarih:** 27 Aralık 2026 · **Test Paketi:** `tests/avalanche/test_av5_dynamic_triggers.py` · **Sonuç:** `66 / 66 PASS`

## 1. Sentetik Analitik Birim Test Kapsamı (Gerçek Afet Gözlemi Değildir)

| Doğrulama Senaryosu | Beklenen Davranış | Sonuç |
| --- | --- | --- |
| Tam `24/48/72` saatlik kar yağışı serisi | Kesin `24/48/72 mm WE`, `hn24_cm = NULL`, `fixed_10_to_1_slr_used = false` | `PASS` |
| Eksik saat | `MEASUREMENT_SUPPORT_INSUFFICIENT`, `NULL` | `PASS` |
| Mükerrer zaman damgası | `FAIL_TEMPORAL_INTEGRITY`, `duplicate_count = 1` | `PASS` |
| ERA5-Land `01:00 UTC` günlük sıfırlama | MET-0R sözleşmesiyle kesin saatlik fark (`mm WE`) | `PASS` |
| Negatif birikim deltası | Fail-closed `ValueError: Non-monotonic` | `PASS` |
| Birim uyuşmazlığı (`m` vs `mm`) | Fail-closed `ValueError: Unit mismatch` | `PASS` |
| Sakin rüzgâr (`< 0,5 m/s`) | `is_calm = true`, `wind_dir_from_deg = NULL` | `PASS` |
| Dairesel yön geçişi (`355°` & `5°`) | Dairesel ortalama `~0°` (asla `180°` değil) | `PASS` |
| `Sx` yön uyuşmazlığı (`90°` Doğu rüzgârı) | `SX_AZIMUTH_UNSUPPORTED_FOR_WIND_DIRECTION`, `score = NULL` | `PASS` |
| `0 °C` sıcaklık geçişi & `ΔT24` | Kesin `zero_c_crossing_count = 1`, `ΔT24 = +8,0 °C` | `PASS` |
| Rain-on-Snow pozitif, `SWE=0`, eksik `SWE`, negatif proxy | Sırasıyla `True`, `NO_SNOW_PACK_PRESENT`, `INSUFFICIENT_INPUTS`, `PHYSICAL_INCONSISTENCY_NEGATIVE_RAIN_PROXY` | `PASS` |
| Bileşik eksiklik | `COMPOUND_UNASSESSED_MISSING_COMPONENTS`, sıfır sessiz ağırlık dağıtımı | `PASS` |
| Strict-as-of sızıntısı | `strict_as_of_eligible = false`, `temporal_leakage_detected = true` | `PASS` |

Bağımsız yüksek irtifa doğrulama gözlemi bulunmadığından kesin tahmin doğruluk metriği (`ROC-AUC`, `accuracy`, `F1`) üretilmemiştir.
