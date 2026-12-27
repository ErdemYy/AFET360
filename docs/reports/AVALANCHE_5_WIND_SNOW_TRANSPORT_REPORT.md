# AFET360 — AVALANCHE-5 Rüzgârla Kar Taşınımı Bağlamı (Winstral Sx) Raporu

**Tarih:** 27 Aralık 2026 · **Statü:** `ACTUAL_WIND_LOADING_NOT_VALIDATED` (`actual_wind_loading_validated = false`)

## 1. AV-4R Statik Winstral `Sx` Azimut Eşleşmesi ve Fail-Closed Koruma

- AV-4R aşamasında hesaplanan 4 statik `Sx` azimutu (`N_000`, `SW_225`, `W_270`, `NW_315`) meteorolojik `wind-from` yönüyle açısal fark kapısına (`<= 22,5°`) tabi tutulmuştur.
- 4 statik azimut asla tam `360°` fiziksel destek olarak sunulmamaktadır (`ONLY_4_STATIC_AZIMUTHS_AVAILABLE_NOT_FULL_360_COVERAGE`).
- `18` pilot-epizodun **`9`'unda** baskın rüzgâr yönü (G/GGD `162°–198°` veya KKD `30°`) desteklenen 4 `Sx` azimutunun `> 22,5°` dışında kaldığından fail-closed **`SX_AZIMUTH_UNSUPPORTED_FOR_WIND_DIRECTION`** (`score = NULL`) döndürülmüştür.

## 2. Desteklenen `9 / 18` Pilot-Epizot Sonuçları (`WIND_SNOW_TRANSPORT_ENVIRONMENT_RESEARCH_INDICATOR`)

- `erzurum_palandoken` (`2020-02`): `0,6050` · (`2024-02`): `0,4149`
- `toroslar_aladaglar` (`2020-02`): `0,5903` · (`2022-03`): `0,2756`
- `rize_kackar` (`2020-02`): `0,5029` · (`2022-03`): `0,4631`
- `bayburt_uzengili` (`2022-03`): `0,4772`
- `hakkari_cilo` (`2020-02`): `0,3897` · (`2024-02`): `0,2519`

Bu göstergeler kesinlikle kar kütlesi taşınımı, kar birikim derinliği veya gerçek wind slab kalınlığı değildir (`is_snow_mass_transport_or_slab_thickness = false`).
