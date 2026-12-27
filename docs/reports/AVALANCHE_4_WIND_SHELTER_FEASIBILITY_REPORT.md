# AFET360 — AVALANCHE-4 Rüzgâr Korunaklılığı (Winstral Sx) Fizibilite ve Senaryo Raporu

**Tarih:** 27 Aralık 2026 · **`is_current_wind_loading=false`** · **Durum:** `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY`

## 1. Yöntem ve Sınır Koşulları

- **Literatür:** Winstral, Elder & Davis (2002), *J. Hydrometeorol.*, DOI `10.1175/1525-7541(2002)003<0524:SSMOWR>2.0.CO;2`.
- **Parametreler:** Arama mesafesi `d_max = 300 m`, azimut sektörü `±15°` (3 ışın ortalaması), 4 statik referans rüzgâr yönü (`W 270°`, `NW 315°`, `N 0°`, `SW 225°`), DEM sınır piksellerinde tam arama desteği yoksa `NaN`.
- **Bilimsel Sınır:** Meteorolojik rüzgâr yön/hız verisi olmadan üretilen bu senaryolar **statik topografik korunaklılık indeksidir**; gerçek güncel rüzgârla kar yüklenmesi (`wind loading`) değildir (AV-5 kapsamı).

| Pilot | Pafta | Referans Yön | Ortalama Sx (°) | P95 Sx (°) | Korunaklı Oran (`Sx > 0`) | Durum |
| --- | --- | --- | --- | --- | --- | --- |
| `van_bahcesaray` | `N38E042` | `W_270` (270.0°) | `7.689` | `33.46` | `0.6632` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `van_bahcesaray` | `N38E042` | `NW_315` (315.0°) | `9.439` | `33.617` | `0.6974` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `van_bahcesaray` | `N38E042` | `N_000` (0.0°) | `11.402` | `35.464` | `0.7189` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `van_bahcesaray` | `N38E042` | `SW_225` (225.0°) | `4.352` | `36.341` | `0.5582` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `bayburt_uzengili` | `N40E040` | `W_270` (270.0°) | `6.283` | `27.231` | `0.6761` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `bayburt_uzengili` | `N40E040` | `NW_315` (315.0°) | `7.718` | `27.411` | `0.6988` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `bayburt_uzengili` | `N40E040` | `N_000` (0.0°) | `9.289` | `28.799` | `0.7189` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `bayburt_uzengili` | `N40E040` | `SW_225` (225.0°) | `3.427` | `30.47` | `0.5461` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `rize_kackar` | `N40E041` | `W_270` (270.0°) | `9.008` | `38.334` | `0.6556` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `rize_kackar` | `N40E041` | `NW_315` (315.0°) | `7.232` | `36.389` | `0.6212` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `rize_kackar` | `N40E041` | `N_000` (0.0°) | `8.221` | `35.185` | `0.6439` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `rize_kackar` | `N40E041` | `SW_225` (225.0°) | `9.362` | `39.183` | `0.6672` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `erzurum_palandoken` | `N39E041` | `W_270` (270.0°) | `3.241` | `25.338` | `0.5565` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `erzurum_palandoken` | `N39E041` | `NW_315` (315.0°) | `0.399` | `22.691` | `0.4024` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `erzurum_palandoken` | `N39E041` | `N_000` (0.0°) | `1.382` | `23.017` | `0.4466` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `erzurum_palandoken` | `N39E041` | `SW_225` (225.0°) | `6.719` | `25.668` | `0.8114` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `hakkari_cilo` | `N37E043` | `W_270` (270.0°) | `4.342` | `43.343` | `0.5546` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `hakkari_cilo` | `N37E043` | `NW_315` (315.0°) | `7.846` | `42.992` | `0.6063` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `hakkari_cilo` | `N37E043` | `N_000` (0.0°) | `12.792` | `46.471` | `0.6997` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `hakkari_cilo` | `N37E043` | `SW_225` (225.0°) | `1.724` | `43.699` | `0.5005` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `toroslar_aladaglar` | `N37E035` | `W_270` (270.0°) | `3.493` | `35.83` | `0.5531` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `toroslar_aladaglar` | `N37E035` | `NW_315` (315.0°) | `4.828` | `35.762` | `0.586` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `toroslar_aladaglar` | `N37E035` | `N_000` (0.0°) | `9.257` | `38.763` | `0.7007` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
| `toroslar_aladaglar` | `N37E035` | `SW_225` (225.0°) | `4.755` | `41.39` | `0.5651` | `STATIC_TOPOGRAPHIC_SHELTER_SCENARIO_ONLY` |
