# AFET360 — MODEL-03D-ACQ-01: EWDS Erişim ve Yetkilendirme Raporu

- **Tarih:** 1 Ocak 2027
- **Dal / PR / Checkpoint:** `antigravity/model02-multihazard-kaggle-training` · PR #74 · `657fe4ca060e270df91c89a97ea15914a5454e26`
- **Kimlik Doğrulama Kaynağı:** Yalnızca `C:\Users\Erdem\.ewdsapirc` *(mevcut `.cdsapirc` ve aktif PowerShell ERA5 `run-loop` süreci değiştirilmedi; API anahtarı hiçbir loga, rapora veya Git'e yazılmadı)*

---

## 1. 0 B Yetkilendirme ve Katalog Doğrulama Sonucu

| Kontrol | Uç Nokta | HTTP Durum | Sonuç |
| --- | --- | :-: | --- |
| EWDS Yetkilendirme (`PRIVATE-TOKEN`) | `https://ewds.climate.copernicus.eu/api/retrieve/v1/jobs?limit=5` | **`200`** | **AUTHORIZED** (`0` mevcut EWDS işi) |
| Katalog Erişimi | `.../catalogue/v1/collections/cems-glofas-historical` | **`200`** | `DOI: 10.24381/cds.a4fdd6b9` |
| `version_5_0` Kısıt Şeması | `constraints_*.json` (`24` `version_5_0` bloğu) | **`200`** | `timespan=["time_mean"]` zorunlu; `1980–2025` (`46` tam yıl; `1979` yalnız `version_4_0`'da) |

---

## 2. Şema Doğrulaması (`cems-glofas-historical` · `version_5_0`)

- **Desteklenen Yıllar (`average_river_discharge_in_the_last_24_hours`):** `1980..2026` (`1980–2025` = `46` tam yıl; `has_1979 = False`).
- **Zorunlu Parametreler:** `system_version=["version_5_0"]`, `hydrological_model=["lisflood"]`, `product_type=["consolidated"]`, `timespan=["time_mean"]`, `variable=["average_river_discharge_in_the_last_24_hours"]`, `area=[44.0, 23.0, 34.0, 48.0]`, `data_format="netcdf"`, `download_format="zip"`.
- **İlave Hidrolojik Değişkenler (Ayrı Bütçe Gerektirir):** `runoff_water_equivalent` (`time_mean`), `snow_depth_water_equivalent` (`instantaneous`), `soil_wetness_index` (`instantaneous`).
