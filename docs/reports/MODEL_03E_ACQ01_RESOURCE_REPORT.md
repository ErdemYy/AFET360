# AFET360 — MODEL-03E-ACQ-01: Kaynak Kullanımı, Bütçe ve SHA-256 Raporu

**Tarih:** 2027-01-02 · **Çalışma Ortamı:** İzole Yerel CPU (`<= 2` thread, `<= 2 GiB` RSS) · **Bulut Aktarımı:** `0 B`

---

## 1. Transfer Bütçesi Muhasebesi

| Bütçe Kalemi | Onaylı Tavan | Gerçekleşen | Kalan | Durum |
| --- | --- | --- | --- | --- |
| **İlk Pilot Edinim** | `5,0000 MiB` (`5.242.880 B`) | `0,0701 MiB` (`73.495 B`) | `4,9299 MiB` (`5.169.385 B`) | **`PASS`** |
| **Toplam Yeni Harici Transfer** | `60,0000 MiB` (`62.914.560 B`) | `22,0812 MiB` (`23.153.841 B`) | `37,9188 MiB` (`39.760.719 B`) | **`PASS`** |
| **Ham VIIRS / DEM / GFS / SoilGrids / Sentinel** | `0 B` | **`0 B`** | `0 B` | **`PASS`** |
| **Google Drive / Kaggle Bulut Aktarımı** | `0 B` | **`0 B`** | `0 B` | **`PASS`** |

---

## 2. İşlem ve Bellek Ölçümleri

| Metrik | Sınır | Gerçekleşen | Durum |
| --- | --- | --- | --- |
| **Peak OS RSS** | `<= 2.048 MiB` (`2 GiB`) | **`89,895 MiB`** | **`PASS`** |
| **CPU Thread Sınırı** | `<= 2` | `<= 2` | **`PASS`** |
| **Toplam Edinim + QA Süresi** | — | `148,375 s` | **`RECORDED`** |
| **Yeni Model Eğitimi** | Yasak (`0`) | `0` (`training_executed=false`) | **`PASS`** |

---

## 3. İndirilen Ham Artifact SHA-256 ve Lisans Sicili

Tüm dosyalar Git dışındaki izole `.local/research/landslide/model03e_acq01/` dizinine kaydedilmiştir (`.gitignore` korumalı).

| Source ID | DOI | Dosya | Lisans | Boyut (Byte) | MD5 | SHA-256 |
| --- | --- | --- | --- | --- | --- | --- |
| `zenodo_25707955_pilot_data` | `10.5281/zenodo.25707955` | `TR_Landslides_1991-2020_Data_Code.zip` | `cc-by-4.0` | `73.495` | `PASS` | `9bf7c21e4710d7a95b99ef5475894e1ffed7b5fa5d032ea605d76598a03a78e7` |
| `zenodo_25707955_national_shapefile` | `10.5281/zenodo.25707955` | `TR_Landslides_1991-2020_Shapefile.zip` | `cc-by-4.0` | `5.890.452` | `PASS` | `51a2a4804d3de18930cd27840f5b9b35adefd53996e3638c734370a183add39b` |
| `zenodo_20532878_coseismic_polygons` | `10.5281/zenodo.20532878` | `Coseismic_landslides.zip` | `cc-by-4.0` | `11.316.091` | `PASS` | `3756de1f74154e8ac3e067e02cd1aa8b80ec7328e329316e12e750336f5e1c3e` |
| `zenodo_20532878_lithology` | `10.5281/zenodo.20532878` | `lithology_studyarea.zip` | `cc-by-4.0` | `5.873.803` | `PASS` | `49a157a0fde878e03d3eafcc0c0b44ca08a7a0db3de64dba2a53410ad120adb6` |

---

## 4. İşlenmiş Makine-Okunur Manifestler

- `.local/research/landslide/model03e_acq01/processed/source_manifest.json` (`afet360-landslide-acq01-source-manifest-v1`)
- `.local/research/landslide/model03e_acq01/processed/event_manifest.json` (`afet360-landslide-acq01-event-manifest-v1`)
- `.local/research/landslide/model03e_acq01/processed/data_readiness_report.json` (`afet360-landslide-acq01-readiness-v1`)

---

## 5. Paralel Süreç ve Mevcut Model İzolasyonu

- Aktif ERA5 PowerShell `run-loop` (`.cdsapirc`, PID `34732`), EWDS GloFAS v5 (`~/.ewdsapirc`, `.local/research/flood/glofas_v5/`), Rize `LS-P1` / `LS-P1R` ve diğer 7 afetin modelleri **hiçbir şekilde değiştirilmemiştir**.
