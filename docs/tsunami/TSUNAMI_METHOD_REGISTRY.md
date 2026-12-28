# AFET360 — Tsunami Fiziksel Model ve Sayısal Yöntem Kayıt Defteri (`TSUNAMI_METHOD_REGISTRY.md`)

**Kod Karşılığı:** `apps/api/afet360_api/tsunami/method_registry.py` (`13` bilimsel yöntem ve çözücü kaydı)
**TSUNAMI-0 Uygulama Durumu:** **Sıfır simülasyon çalıştırıldı** (`DESIGN_ONLY_TS0_NOT_EXECUTED` / `EVALUATED_EXTERNAL_SOLVER_NOT_INSTALLED`).
**Bilimsel Kural:** Basitleştirilmiş batimetri seyahat süresi hesabı (`c = sqrt(gH)`) hiçbir zaman gerçek kıyı ulaşma zamanı tahmini veya resmî erken uyarı olarak sunulamaz.

| # | method_id | Kategori | Temel Literatür | Lisans / Kullanılabilirlik | Türkiye Doğrulama Gereksinimi | Mevcut Durum |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `okada_elastic_dislocation` | SOURCE_DEFORMATION | Okada (1985, 1992) BSSA | Açık analitik denklem (BSD-3/MIT) | 2020 Samos & 2017 Bodrum GNSS/InSAR doğrulaması | `DESIGN_ONLY_TS0_NOT_EXECUTED` |
| 2 | `seafloor_deformation_composite` | SOURCE_DEFORMATION | Tanioka & Satake (1996) GRL | Açık analitik denklem | Marmara çukurları dik batimetrik yamaç duyarlılığı | `DESIGN_ONLY_TS0_NOT_EXECUTED` |
| 3 | `initial_sea_surface_displacement_kajiura` | SOURCE_DEFORMATION | Kajiura (1963); Glimsdal et al. (2013) | Açık matematiksel filtre | Derin Marmara/Doğu Akdeniz filtre karşılaştırması | `DESIGN_ONLY_TS0_NOT_EXECUTED` |
| 4 | `linear_shallow_water_equations` | WAVE_PROPAGATION | Pedlosky (1987); IOC Manual 35 | Açık PDE sistemi | Açık havza yayılım kıyaslaması (kıyı su basması yok) | `DESIGN_ONLY_TS0_NOT_EXECUTED` |
| 5 | `nonlinear_shallow_water_equations` | WAVE_PROPAGATION | Liu et al. (1998); LeVeque et al. (2011) | Açık PDE sistemi | NTHMP + 2020 Sığacık/Seferihisar & 2017 Bodrum saha verisi | `DESIGN_ONLY_TS0_NOT_EXECUTED` |
| 6 | `bathymetry_travel_time_approximation` | TRAVEL_TIME | Wessel (2009) TTT | Açık kinematik algoritma | 2020 Samos & 2017 Bodrum mareograf ilk varış hatası (erken uyarı DEĞİL) | `DESIGN_ONLY_TS0_NOT_EXECUTED` |
| 7 | `finite_difference_and_finite_volume` | NUMERICAL | Imamura (1996); LeVeque (2002) | Açık sayısal yöntemler | Kütle korunumu ve lake-at-rest kararlılık testi | `DESIGN_ONLY_TS0_NOT_EXECUTED` |
| 8 | `wetting_and_drying_schemes` | NUMERICAL | Lynett et al. (2002); George (2011) | Açık sayısal şemalar | Kesintisiz batimetri-DEM datum birleşimi + Sığacık testi | `DESIGN_ONLY_TS0_NOT_EXECUTED` |
| 9 | `coastal_grid_nesting_and_amr` | NUMERICAL | Berger et al. (2011) AWR | GeoClaw AMR (BSD-3) / COMCOT | Ege adaları ve Boğazlarda yapay yansıma kontrolü | `DESIGN_ONLY_TS0_NOT_EXECUTED` |
| 10 | `solver_comcot` | OPEN_SOURCE_SOLVER | Wang (2009); Liu et al. (1998) | Akademik Fortran (fork lisansı denetlenmeli) | NTHMP + Türk kıyı vaka geri simülasyonları | `EVALUATED_EXTERNAL_SOLVER_NOT_INSTALLED` |
| 11 | `solver_geoclaw` | OPEN_SOURCE_SOLVER | Berger et al. (2011); LeVeque et al. (2011) | **BSD-3-Clause** (öncelikli açık kaynak aday) | NTHMP + 2020 Samos & 2017 Bodrum doğrulaması | `EVALUATED_EXTERNAL_SOLVER_NOT_INSTALLED` |
| 12 | `solver_tsunawi` | OPEN_SOURCE_SOLVER | Harig et al. (2008) Ocean Dyn. | AWI araştırma yazılımı (lisans/erişim teyidi şart) | Ege takımada yapılandırılmamış ağ yakınsama testi | `EVALUATED_EXTERNAL_SOLVER_NOT_INSTALLED` |
| 13 | `solver_most` | OPEN_SOURCE_SOLVER | Titov & Synolakis (1998); Titov et al. (2016) | NOAA/PMEL (genel açık PyPI paketi değil) | Yalnız bilimsel literatür referansı | `EVALUATED_EXTERNAL_SOLVER_NOT_INSTALLED` |

Her yöntemin gerekli girdileri, fiziksel varsayımları, sayısal kararlılık (CFL/kuru eşik/iyi dengeli şema) gereksinimleri ve donanım bütçesi `method_registry.py` ile `/api/v1/tsunami/methods` üzerinden salt okunur sunulur.
