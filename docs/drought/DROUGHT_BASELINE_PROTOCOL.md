# AFET360 Kuraklık Modülü — Referans Baseline ve SPI/SPEI Yeterlilik Protokolü

**Kod Referansı:** `apps/api/afet360_api/drought/contracts.py` (`evaluate_spi_adequacy`, `evaluate_spei_adequacy`, `validate_fitting_vs_evaluation_separation`)

## 1. Güncel Baseline Durumu

- **`baseline_frozen = false`** (ERA5 1991–2020 ulusal üretimi `0/105`, smoke `2/3`).
- **GHCN-Daily 59 Türkiye İstasyonu:** MET-3R bulgusu **`0/59` strict WMO PRCP baseline yeterliliği** aynen korunur; yeni kanıt olmadan yeterli ilan edilmez.
- **Sonuç:** Standartlaştırılmış ulusal SPI/SPEI üretimi DROUGHT-0'da kapalıdır (`computation_allowed = false`).

## 2. SPI ve SPEI Yeterlilik Kapıları

1. **Takvim Yılı Sayısı Tek Başına Yeterli Değildir:** Hem toplam ayrık baseline yılı (`>= 30`) hem de her takvim ayına özgü geçerli örnek sayısı (`min_calendar_month_samples >= 30`) ayrı ayrı doğrulanır.
2. **Eksik Ay Koruması:** `missing_month_fraction > 0.05` durumunda hesaplama kapanır.
3. **Sıfır Yağış Olasılığı (SPI):** Akdeniz/İç Anadolu yaz aylarında `zero_precip_fraction > 0.50` olduğunda alt kuyruk tanımlanabilirliği bozulduğundan SPI kapısı kapanır; düşük sıfır oranlarında karma olasılık `H(x) = q + (1-q)G(x)` zorunludur.
4. **PET Provenance ve Negatif Su Dengesi (SPEI):** `pet_method_provenance` (ör. `fao56_penman_monteith_v1`) zorunludur ve dağılım negatif `D = P - ET0` değerlerini desteklemelidir (3-parametreli Log-Logistic).
5. **Fitting vs Evaluation Ayrımı:** `validate_fitting_vs_evaluation_separation()` fitting dönemi (ör. `1991–2020`) ile evaluation dönemi (ör. `2021–2025`) arasında en ufak örtüşme varsa sızıntı hatası verir.
6. **Sentetik Test Ayrımı:** Tüm birim/analitik doğrulama örnekleri `is_synthetic = true` ile etiketlenir.


## DROUGHT-2 Kontroll� �r�n Bazl� Freeze Kayd� (21 Aral�k 2026)
- **Dondurulan Tek �r�n Kapsam�:** `ERA5_LAND_MONTHLY_PRCP_1991_2020_V1` (8.258 uygun T�rkiye kara h�cresi, 355 hari� h�cre, 1989�1990 warm-up, 1991�2020 reference, 2021�2025 evaluation, `parameter_artifact_sha256=64cb25d7f421ecc3981a1277a85bb8fc4e01e2bfcd48064d2a181b43c618eb0f`).
- **Korunan S�n�rlar:** `global_system_baseline_frozen=false`, `met3_daily_era5_merged=false`; di�er �r�nler/de�i�kenler donmam��t�r.


## DROUGHT-2R Baseline Revision V2 (21 Aral�k 2026)
- Aktif �r�n-bazl� ara�t�rma baseline: ERA5_LAND_MONTHLY_PRCP_1991_2020_V2 (fitted_parameter_artifact_sha256=5e6394bf6d03e16ca5155d6c89766b697df8b23bcb395fadcacb39810075720a).
- �nceki V1 kayd� SUPERSEDED_BY_DATA_REPAIR; global_system_baseline_frozen=false ve met3_daily_era5_merged=false korunur.
