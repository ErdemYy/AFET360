# AFET360 KuraklÄ±k ModÃ¼lÃ¼ â€” Referans Baseline ve SPI/SPEI Yeterlilik ProtokolÃ¼

**Kod ReferansÄ±:** `apps/api/afet360_api/drought/contracts.py` (`evaluate_spi_adequacy`, `evaluate_spei_adequacy`, `validate_fitting_vs_evaluation_separation`)

## 1. GÃ¼ncel Baseline Durumu

- **`baseline_frozen = false`** (ERA5 1991â€“2020 ulusal Ã¼retimi `0/105`, smoke `2/3`).
- **GHCN-Daily 59 TÃ¼rkiye Ä°stasyonu:** MET-3R bulgusu **`0/59` strict WMO PRCP baseline yeterliliÄŸi** aynen korunur; yeni kanÄ±t olmadan yeterli ilan edilmez.
- **SonuÃ§:** StandartlaÅŸtÄ±rÄ±lmÄ±ÅŸ ulusal SPI/SPEI Ã¼retimi DROUGHT-0'da kapalÄ±dÄ±r (`computation_allowed = false`).

## 2. SPI ve SPEI Yeterlilik KapÄ±larÄ±

1. **Takvim YÄ±lÄ± SayÄ±sÄ± Tek BaÅŸÄ±na Yeterli DeÄŸildir:** Hem toplam ayrÄ±k baseline yÄ±lÄ± (`>= 30`) hem de her takvim ayÄ±na Ã¶zgÃ¼ geÃ§erli Ã¶rnek sayÄ±sÄ± (`min_calendar_month_samples >= 30`) ayrÄ± ayrÄ± doÄŸrulanÄ±r.
2. **Eksik Ay KorumasÄ±:** `missing_month_fraction > 0.05` durumunda hesaplama kapanÄ±r.
3. **SÄ±fÄ±r YaÄŸÄ±ÅŸ OlasÄ±lÄ±ÄŸÄ± (SPI):** Akdeniz/Ä°Ã§ Anadolu yaz aylarÄ±nda `zero_precip_fraction > 0.50` olduÄŸunda alt kuyruk tanÄ±mlanabilirliÄŸi bozulduÄŸundan SPI kapÄ±sÄ± kapanÄ±r; dÃ¼ÅŸÃ¼k sÄ±fÄ±r oranlarÄ±nda karma olasÄ±lÄ±k `H(x) = q + (1-q)G(x)` zorunludur.
4. **PET Provenance ve Negatif Su Dengesi (SPEI):** `pet_method_provenance` (Ã¶r. `fao56_penman_monteith_v1`) zorunludur ve daÄŸÄ±lÄ±m negatif `D = P - ET0` deÄŸerlerini desteklemelidir (3-parametreli Log-Logistic).
5. **Fitting vs Evaluation AyrÄ±mÄ±:** `validate_fitting_vs_evaluation_separation()` fitting dÃ¶nemi (Ã¶r. `1991â€“2020`) ile evaluation dÃ¶nemi (Ã¶r. `2021â€“2025`) arasÄ±nda en ufak Ã¶rtÃ¼ÅŸme varsa sÄ±zÄ±ntÄ± hatasÄ± verir.
6. **Sentetik Test AyrÄ±mÄ±:** TÃ¼m birim/analitik doÄŸrulama Ã¶rnekleri `is_synthetic = true` ile etiketlenir.


## DROUGHT-2 Kontrollü Ürün Bazlı Freeze Kaydı (21 Aralık 2026)
- **Dondurulan Tek Ürün Kapsamı:** `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` (8.258 uygun Türkiye kara hücresi, 355 hariç hücre, 1989–1990 warm-up, 1991–2020 reference, 2021–2025 evaluation, `parameter_artifact_sha256=64cb25d7f421ecc3981a1277a85bb8fc4e01e2bfcd48064d2a181b43c618eb0f`).
- **Korunan Sınırlar:** `global_system_baseline_frozen=false`, `met3_daily_era5_merged=false`; diğer ürünler/değişkenler donmamıştır.


## DROUGHT-2R Baseline Revision V2 (21 Aralık 2026)
- Aktif ürün-bazlı araştırma baseline: ERA5_LAND_MONTHLY_PRCP_1991_2020_V2 (fitted_parameter_artifact_sha256=5e6394bf6d03e16ca5155d6c89766b697df8b23bcb395fadcacb39810075720a).
- Önceki V1 kaydı SUPERSEDED_BY_DATA_REPAIR; global_system_baseline_frozen=false ve met3_daily_era5_merged=false korunur.
