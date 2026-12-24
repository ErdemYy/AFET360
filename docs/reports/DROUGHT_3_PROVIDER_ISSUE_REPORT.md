# AFET360 — DROUGHT-3 Sağlayıcı Bilinen Hata (ECMWF Known-Issue) Koruma Raporu

**Faz:** DROUGHT-3  
**Kapsanan Olay Kimliği:** `DR2_ERA5L_ACCUMULATION_202209_202402`  
**Durum:** `PREVENTED_AT_ACQUISITION_AND_VERIFIED`

---

## 1. ECMWF Resmî Bilinen Hata Kapsamı

ECMWF resmî duyurusu (Forum #2370 ve ERA5-Land CKB dokümantasyonu) uyarınca `reanalysis-era5-land-monthly-means` veri kümesindeki `monthly_averaged_reanalysis` ürününün **2022-09 ile 2024-02 (dahil, 18 takvim ayı)** aralığındaki tüm **birikimli (accumulated)** değişkenleri hatalı değerler içermektedir.

### DROUGHT-3 Değişken Ayrımı

| Değişken Grubu | Değişkenler | Etkilenme Durumu (`2022-09..2024-02`) | Uygulanan Ürün Politikası |
|---|---|---|---|
| **Durum (Instantaneous / State)** | `d2m`, `sp`, `u10`, `v10`, (`t2m` Grup A) | **Etkilenmiyor** | `monthly_averaged_reanalysis` (tüm 444 ay) |
| **Birikimli Akı (Accumulated Flux)** | `ssrd`, `ssr`, `str`, `e`, `pev` (ve V2 `tp`) | **ETKİLENİYOR (18 ay)** | `2022-09..2024-02` aralığı **doğrudan** `monthly_averaged_reanalysis_by_hour_of_day` (`time='00:00'` UTC) ürününden edinildi; hatalı akış hiç indirilmedi. |

---

## 2. Doğrulanmış 18 Aylık Temiz 00:00 UTC Paket Kanıtları

1. `group_b_accum_2022_09_12_00utc_clean` (`2022-09..2022-12`, 4 ay, `671.265 B`, SHA-256 `2d0b85fc847b73cec4ba928944163ad70b8bd0cb0e65f164ae5dbc7de16d6774`) — `VERIFIED_COMPLETE`.
2. `group_b_accum_2023_01_12_00utc_clean` (`2023-01..2023-12`, 12 ay, `1.891.697 B`, SHA-256 `1c39bfe6949b1dcade61ede74d03ccdf4e24cae53ad8afa0e3e7beb7f48aa371`) — `VERIFIED_COMPLETE`.
3. `group_b_accum_2024_01_02_00utc_clean` (`2024-01..2024-02`, 2 ay, `371.525 B`, SHA-256 `e56ce4fe631864675145c42679eedcced6c793062bf6110ce814ab3aca9e89c3`) — `VERIFIED_COMPLETE`.

- Toplam benzersiz onarımlı/temiz akı ayı: **18/18** (`2022-09..2024-02`).
- Grid parmak izi uyumu: `e5a640e5e1ae77e385e4ea8736c7feb2a21c16dfbbd12401cd63638f612b0bda` (17/17 paket birebir).

---

## 3. İşaret ve Birim Semantiği Doğrulaması

- **`e` (Total evaporation) ve `pev` (Potential evaporation):** NetCDF öznitelikleri ve smoke QA ile değerlerin negatif (yukarı akı = buharlaşma) olduğu doğrulandı (`smoke_group_b_2024_07`: `e` ortalama `-0,002146 m/gün`, `pev` ortalama `-0,009947 m/gün`). Dönüşüm: `mm/ay = (-raw_m_per_day) * 1000 * days_in_month` (artık yıllar dâhil).
- **`ssrd`, `ssr`, `str` (Radyasyon):** NetCDF birimi `J m**-2` (24-saatlik ortalama günlük birikim). Dönüşüm: `MJ m**-2 day**-1 = raw_J_m2 / 1e6`. `str` negatif (yukarı net uzun dalga kaybı).
- **Fail-Closed Koruması:** `apps/api/afet360_api/drought/source_issues.py` modülündeki `check_known_provider_issues()` fonksiyonu bilinmeyen ürün tipi (`UNKNOWN_PRODUCT_TYPE_BLOCKED`), bilinmeyen değişken takma adı (`UNKNOWN_VARIABLE_ALIAS_BLOCKED`) ve kanıtsız onarım beyanlarını (`UNVERIFIED_REPAIR_EVIDENCE_BLOCKED`) reddeder.
