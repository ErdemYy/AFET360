# AFET360 — AVALANCHE-4 Eğim ve Bulanık Üyelik (Fuzzy Membership) Raporu

**Tarih:** 27 Aralık 2026 · **Yöntem Sürümü:** `av4.pra_susceptibility.v1` · **`is_calibrated_probability=false`**

## 1. Sürümlü Eğim Filtreleri ve Bulanık Üyelik Fonksiyonları

İkili eğim filtresi ile `[0, 1]` aralığındaki bulanık üyelik değeri ayrı tutulur; bulanık üyelik skoru kalibre olay olasılığı değildir.

| Parametre Seti | Sınıf | İkili Eğim Aralığı | Bulanık Trapez (`low0 / low1 / high1 / high0`) | Kalibrasyon Statüsü |
| --- | --- | --- | --- | --- |
| `slope_broad_25_60_v1` | `BROAD` | `25.0°–60.0°` | `22.0° / 28.0° / 48.0° / 62.0°` | `RESEARCH_PARAMETER_SET_NOT_CALIBRATED` |
| `slope_standard_28_55_v1` | `STANDARD` | `28.0°–55.0°` | `25.0° / 30.0° / 45.0° / 60.0°` | `RESEARCH_PARAMETER_SET_NOT_CALIBRATED` |
| `slope_core_30_50_v1` | `CORE` | `30.0°–50.0°` | `28.0° / 32.0° / 43.0° / 52.0°` | `RESEARCH_PARAMETER_SET_NOT_CALIBRATED` |
