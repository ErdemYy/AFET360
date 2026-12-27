# AFET360 — AVALANCHE-5 Kar Depolama Durumu ve Değişim Raporu

**Tarih:** 27 Aralık 2026 · **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

## 1. Durum Değişkenleri ile Akı Değişkenlerinin Ayrımı

`compute_snow_storage_context()` şu nicelikleri birbirinden ayrı hesaplar:
- **Durumlar (State):** `SWE` (`mm`), fiziksel kar kalınlığı (`sde`, `cm`), kar yoğunluğu (`rsn`, `kg/m³`).
- **24 Saatlik Durum Değişimleri:** `ΔSWE_24H` (`mm`), `Δsde_24H` (`cm`).
- **Akılar (Flux):** Deaccumulate `SF_WE_24H` (`mm WE`) ve `SMLT_24H` (`mm WE`).

`swe_increase_is_not_pure_snowfall = true` ve `depth_decrease_includes_settling_and_redistribution = true` bayrakları korunmuştur; kar kalınlığı azalması yalnızca erime olarak yorumlanmamaktadır.

## 2. Pilot Bazlı Maksimum SWE, Fiziksel Kar Kalınlığı ve Ortalama Yoğunluk

| Pilot | `2020-02` SWE / SDE / RSN | `2022-03` SWE / SDE / RSN | `2024-02` SWE / SDE / RSN |
| --- | --- | --- | --- |
| `van_bahcesaray` | 226,06 mm / 124,61 cm / 187,4 kg/m³ | **404,58 mm / 162,79 cm / 244,0 kg/m³** | 338,96 mm / 137,60 cm / 253,5 kg/m³ |
| `bayburt_uzengili` | 79,77 mm / 52,73 cm / 155,1 kg/m³ | 206,20 mm / 109,08 cm / 187,4 kg/m³ | 162,31 mm / 76,86 cm / 221,3 kg/m³ |
| `rize_kackar` | 315,85 mm / 172,85 cm / 196,0 kg/m³ | **570,59 mm / 254,40 cm / 234,1 kg/m³** | **603,79 mm / 248,44 cm / 269,9 kg/m³** |
| `erzurum_palandoken` | 109,72 mm / 67,09 cm / 169,3 kg/m³ | 249,85 mm / 122,56 cm / 198,2 kg/m³ | 194,86 mm / 82,81 cm / 237,3 kg/m³ |
| `hakkari_cilo` | 318,28 mm / 174,61 cm / 184,4 kg/m³ | **613,56 mm / 224,51 cm / 271,2 kg/m³** | 499,09 mm / 189,75 cm / 273,7 kg/m³ |
| `toroslar_aladaglar` | 249,56 mm / 108,20 cm / 232,8 kg/m³ | 340,80 mm / 122,56 cm / 279,0 kg/m³ | 20,24 mm / 13,38 cm / 157,4 kg/m³ |
