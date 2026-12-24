# AFET360 — DROUGHT-3 ET0 Girdi Hazırlık Matrisi Raporu

**Faz:** DROUGHT-3  
**Tarih:** 2026-12-24  
**Grid Kapsamı:** ERA5-Land `0,10°` native grid (`8.613` Türkiye ile kesişen hücre; grid fingerprint `e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda`)  
**Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`

---

## 1. Bağımsız Değişken Bazlı 444 Aylık Veri Kapsamı (1989–2025)

Her yeni Grup B değişkeninin geçerli kara maskesi, Grup A'daki `8.258` sayısı varsayılmadan bağımsız olarak denetlenmiştir:

| Değişken | Kaynak Grubu | Birim | 444 Aylık Tam Geçerli Hücre / 8.613 | Dışlanan Hücre | Durum |
|---|---|---|---:|---:|---|
| `tp_repaired` | DROUGHT-2R V2 (426 orijinal + 18 `00:00` UTC) | mm/ay | 8.258 | 355 | `VERIFIED_REUSED` |
| `t2m` | DROUGHT-1 Grup A | K → °C | 8.258 | 355 | `VERIFIED_REUSED` |
| `d2m` | DROUGHT-3 Grup B (State) | K → °C | 8.258 | 355 | `VERIFIED_ACQUIRED` |
| `sp` | DROUGHT-3 Grup B (State) | Pa → kPa | 8.258 | 355 | `VERIFIED_ACQUIRED` |
| `u10` | DROUGHT-3 Grup B (State) | m/s | 8.258 | 355 | `VERIFIED_ACQUIRED` |
| `v10` | DROUGHT-3 Grup B (State) | m/s | 8.258 | 355 | `VERIFIED_ACQUIRED` |
| `ssrd` | DROUGHT-3 Grup B (Accum, 18 ay `00:00` UTC) | J/m² → MJ/m²/gün | 8.258 | 355 | `VERIFIED_ACQUIRED` |
| `ssr` | DROUGHT-3 Grup B (Accum, 18 ay `00:00` UTC) | J/m² → MJ/m²/gün | 8.258 | 355 | `VERIFIED_ACQUIRED` |
| `str` | DROUGHT-3 Grup B (Accum, 18 ay `00:00` UTC) | J/m² → MJ/m²/gün | 8.258 | 355 | `VERIFIED_ACQUIRED` |
| `e` | DROUGHT-3 Grup B (Accum, 18 ay `00:00` UTC) | m → mm/ay (işaret çevrilmiş) | 8.258 | 355 | `VERIFIED_ACQUIRED` |
| `pev` | DROUGHT-3 Grup B (Accum, 18 ay `00:00` UTC) | m → mm/ay (işaret çevrilmiş) | 8.258 | 355 | `VERIFIED_ACQUIRED` |
| **Ortak Kesişim (11 Değişken)** | — | — | **8.258** | **355** | **`JOINT_MASK_VERIFIED`** |

---

## 2. ET0 / PET Yöntem Bazlı Girdi Hazırlık Matrisi

| Yöntem Kimliği | Gerekli Girdiler | Mevcut Durum | Hazırlık Statüsü |
|---|---|---|---|
| `fao56_pm_daily_standard_v1.0` | Günlük $T_{\max}, T_{\min}, e_a, u_2, R_s$ | MET-3 günlük ERA5 `0/105` (yalnızca 3/3 smoke mevcut); ulusal günlük arşiv yok | **`INSUFFICIENT_INPUTS`** |
| `fao56_pm_monthly_approx_era5l_v1.0` | Aylık $T_{2m}, d_{2m}, sp, u_{10}, v_{10}, ssrd, str$ | 11/11 değişken 444 ay / 8.258 hücre tam; ancak aylık ortalama $T_{2m}$, $d_{2m}$ ve vektör rüzgâr normu $\sqrt{\bar{u}^2+\bar{v}^2}$ yaklaşıklığı içerir | **`APPROXIMATE_METHOD`** |
| `era5l_provider_open_water_pev_v1.0` | ERA5-Land `pev` (ID `228251`) | 444 ay / 8.258 hücre tam (`2022-09..2024-02` `00:00` UTC temiz) | **`READY_RESEARCH`** (`pev ≠ FAO-56 ET0`) |
| `thornthwaite_1948_exploratory_v1.0` | Aylık $T_{2m}$ + enlem (gün uzunluğu) | 444 ay / 8.258 hücre tam (yalnız sıcaklık, keşifsel) | **`APPROXIMATE_METHOD`** (`EXPLORATORY`) |
| `hargreaves_samani_1985_v1.0` | Aylık ortalama günlük $T_{\max}, T_{\min}$ | Aylık ortalama $T_{\max}/T_{\min}$ ulusal ölçekte yok (aylık uç değer ile karıştırılamaz) | **`INSUFFICIENT_INPUTS`** |

> [!WARNING]
> Eksik girdiler hiçbir yöntem için "tamamlandı" kabul edilmemiştir. Günlük FAO-56 ve Hargreaves–Samani ulusal ölçekte `INSUFFICIENT_INPUTS` olarak korunmaktadır.
