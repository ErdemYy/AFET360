# AFET360 — WF-4B Ön Birleştirme Hazırlık Raporu (`WF_4B_PRE_ASSEMBLY_READINESS_REPORT`)

- **Tarih:** 9 Aralık 2026
- **Faz:** `WF-4B-PRE-ASSEMBLY-READINESS` *(ön hazırlık; gerçek nihai dataset build ve model eğitimi **BAŞLATILMADI**)*
- **Donmuş Özellik Sözleşmesi:** `wf-4b-prep.features.v1` (`46` özellik, `7` grup, `229` primary 10 km / `813` sensitivity 5 km hücre; yeni özellik eklenmedi, sözleşme değiştirilmedi)
- **Üretim Modülü:** `apps/api/afet360_api/wildfire/pre_assembly.py`
- **Ana Staging Manifesti (Git/Graphify Dışı):** `.local/research/wildfire/staging/staging_manifest_v1.json` (`SHA-256: 345c2495cbf69cc1158c7197c620929db26123ce07f224f8b579b0ffcdc55610`)

> **Kritik Etiketleme Sınırı:** Bu fazda üretilen tüm staging artefaktları **`is_model_ready_final_dataset = false`** ve **`negative_label_generation_blocked = true`** olarak mühürlenmiştir. Bunlar **model-ready nihai eğitim veri seti değildir**.

---

## 1. Özellik Hazırlık Özeti (`46` Donmuş Özellik)

| Kategori | Sayı | Durum | Açıklama |
| --- | ---: | --- | --- |
| **VIIRS Bağımsız — Doğrudan Staging Hazır** | **`40`** | `READY` (retrospektif staging) | `7` Topografya + `7` Arazi Örtüsü + `2` Takvim + `14` Open-Meteo ERA5 + `3` CDS ERA5-Land + `2` NOAA GFS (arşivli, `strict_as_of=0`) + `5` VNP13A1 NDVI/EVI |
| **VIIRS Bağımsız — Eğitim Split'ine Erteli** | **`1`** | `PARTIAL` *(girdi serisi hazır, klimatoloji fit erteli)* | `vnp13a1_ndvi_seasonal_anomaly` — doğrulama/test sızıntısını önlemek için mevsimsel referans yalnızca kesinleşmiş eğitim split'inde hesaplanacaktır |
| **VIIRS Bağımlı — Bloke** | **`5`** | **`BLOCKED_VIIRS`** | `4` `HISTORICAL_THERMAL` özelliği (geçmiş kapsama bilinmeden `0` tespit ile `NO_OBSERVATION_OPPORTUNITY` ayrılamaz) + `1` `OBSERVATION_COVERAGE` (`viirs_prior_coverage_fraction_7d`) |
| **Toplam** | **`46`** | **`41` VIIRS bağımsız / `5` VIIRS bağımlı** | Nihai etiketleme (`OBSERVED_NEGATIVE`) ayrıca **`BLOCKED_VIIRS`** |

---

## 2. Üretilen Doğrulanmış Staging Artefaktları (`.local/research/wildfire/staging/`, Git/Graphify Dışı)

| # | Artefakt Dosyası | Grup & Kapsanan Özellik | Şema Sürümü | Satır Sayısı | Zaman Kapsamı | Eksiklik (Missingness) | Boyut | SHA-256 (İlk 16) |
| --- | --- | --- | --- | ---: | --- | --- | ---: | --- |
| 1 | `staging_terrain_features_v1.json.gz` | `TOPOGRAPHY` (`7` özellik) | `wf4b.pre_assembly_staging_table.v1` | `1.042` (`229`+`813`) | Statik `2011–2015` DSM (`EGM2008`) | `elev_std: 3` (tek-piksel kıyı), `aspect_n/e: 189` (düz/su); diğer `4` özellik `0` | `33.167 B` | `ff1f78b273a30c8b` |
| 2 | `staging_land_cover_features_v1.json.gz` | `LAND_COVER` (`7` özellik) | `wf4b.pre_assembly_staging_table.v1` | `1.042` (`229`+`813`) | Statik 2021 proxy (yayım `2022-10-01Z`) | **`0` eksik** (`7/7` özellik tam) | `28.047 B` | `9766878011dcb0f2` |
| 3 | `staging_calendar_features_2021_2025_v1.json.gz` | `SEASONALITY` (`2` özellik) | `wf4b.pre_assembly_staging_table.v1` | `1.826` gün | `2021-01-01..2025-12-31` (`00:00Z`) | **`0` eksik** | `27.924 B` | `629c6a1c2eff5b24` |
| 4 | `staging_vegetation_vnp13a1_2021_2025_v1.json.gz` | `VEGETATION` (`5` doğrudan + `1` erteli) | `wf4b.pre_assembly_staging_table.v1` | `52.432` (`232`×`226`) | `2020-12-18..2025-12-27` (`232` kompozit) | `ndvi/evi: 7.959` (`%15,18` gerçek QA/bulut/kıyı null; asla `0` doldurulmadı), `delta: 8.152`, `q_frac: 0` | `830.155 B` | `04bf7df20053c7d3` |
| 5 | `staging_gfs_0p25_2021_2025_v1.json.gz` | `METEOROLOGY (GFS)` (`2` özellik) | `wf4b.pre_assembly_staging_table.v1` | `3.960` (`990`×`4` lead) | `2021-02-15..2025-10-31` (`990` koşu, Seçenek G1) | **`0` eksik**, **`strict_as_of_eligible = 0`** | `50.523 B` | `2f4a66bebc0ba7aa` |
| 6 | `staging_meteorology_openmeteo_era5_index_v1.json.gz` | `METEOROLOGY (Open-Meteo ERA5)` (`14` özellik) | `wf4b.pre_assembly_staging_table.v1` | `3.296.016` saatlik satır (`8` shard) | `2018-01-01..2025-12-31` (`40/40` batch) | **`0` eksik değer** | `1.026 B` | `f1ad6e06f365e2e2` |
| 7 | `staging_meteorology_cds_era5_land_index_v1.json.gz` | `METEOROLOGY (CDS ERA5-Land)` (`3` özellik) | `wf4b.pre_assembly_staging_table.v1` | `73` ay (`365` `.nc`) | `2020-10..2025-12` (`63/63` birincil+warmup) + `10` tarihsel | `0` birincil/warmup eksik (`23` tarihsel ay `OPTIONAL`) | `6.109 B` | `09ff40c7a221e9e8` |

---

## 3. Korunan Zamansal Bütünlük ve Bilimsel Sınırlar

- **GFS `strict_as_of = 0`:** Arşivlenmiş tahmin hazır olma durumu, operasyonel `as-of` tahmin hazır olma durumu değildir.
- **ERA5 / ERA5-Land:** Retrospektif reanalizdir (`as_of_eligible = false`); iki seri kesinlikle ayrı tutulur.
- **VNP13A1 v002:** 16 günlük kompozittir (8 günlük kayan adım); yalnızca `composite_end_utc <= forecast_issue_time` olan kompozitler kullanılabilir (`publication_evidence = UNKNOWN`).
- **WorldCover 2021 `v200`:** `2022-10-01Z` yayım tarihli statik 2021 proxy'sidir; tarihsel değişimi yansıtmaz ve `2022-10-01Z` öncesi `strict-as-of` kullanılamaz.
- **FIRMS Geçmiş Termal Özellikler:** Gelecek sızıntısı (`observed_at < forecast_issue_time`) ve kapsama belirsizliği (`UNKNOWN != 0`) korunur; eksik VIIRS kapsamı sıfır veya negatif etiket olarak doldurulmaz.
