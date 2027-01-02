# AFET360 — MODEL-03E-ACQ-03: Kaynak Kullanımı, Bütçe ve SHA-256 Raporu

**Tarih:** 2027-01-02 · **Çalışma Ortamı:** İzole Yerel CPU (`<= 2` thread, `<= 2 GiB` RSS) · **Bulut Aktarımı:** `0 B`

---

## 1. Transfer Bütçesi Muhasebesi

| Bütçe Kalemi | Onaylı Tavan | Gerçekleşen | Kalan | Durum |
| --- | --- | --- | --- | :-: |
| **İlk Pilot Edinim (Kahramanmaraş, `12` GeoTIFF)** | `10,0000 MiB` (`10.485.760 B`) | **`1,8158 MiB`** (`1.904.051 B`) | `8,1842 MiB` | **`PASS`** |
| **Toplam Yeni SoilGrids Transferi (`420` GeoTIFF)** | `160,0000 MiB` (`167.772.160 B`) | **`158,9796 MiB`** (`166.702.167 B`) | **`1,0204 MiB`** (`1.069.993 B`) | **`PASS`** |
| **Mevcut Rize SoilGrids Tekrar İndirmesi** | `0 B` | **`0 B`** (`24/24` SHA-256 doğrulandı) | `0 B` | **`PASS`** |
| **Ham VIIRS / DEM / GFS / Sentinel** | `0 B` | **`0 B`** | `0 B` | **`PASS`** |
| **Google Drive / Kaggle Bulut Aktarımı** | `0 B` | **`0 B`** | `0 B` | **`PASS`** |

---

## 2. İşlem, Bellek ve Disk Ölçümleri

| Metrik | Sınır | Gerçekleşen | Durum |
| --- | --- | --- | :-: |
| **Disk Ön Kontrolü (`C:`)** | `>= 1,0 GiB` | `25,43 GiB` boş (`27,31 GB`) | **`PASS`** |
| **Peak OS RSS** | `<= 2.048 MiB` (`2 GiB`) | **`226,258 MiB`** | **`PASS`** |
| **CPU Thread Sınırı** | `<= 2` | `<= 2` | **`PASS`** |
| **Toplam Edinim + QA Süresi** | — | `579,469 s` | **`RECORDED`** |
| **Başarılı / Başarısız Paket** | `0` başarısız | **`420` başarılı / `0` başarısız** | **`PASS`** |

---

## 3. Makine-Okunur Manifest ve Özellik Dosyaları (SHA-256)

Tüm ham ve işlenmiş dosyalar Git dışındaki `.local/research/soil/model03e_acq03/` dizinindedir (`.gitignore` korumalı):

| Dosya (`.local/research/soil/model03e_acq03/processed/`) | SHA-256 |
| --- | --- |
| `soilgrids_source_manifest.json` | `47b681ea317258337e731f66f473b89b3185ebe68326627953c7824bfdf1a764` |
| `shared_soil_feature_registry.json` | `c7e73d512f422f3ee74e015efaf6cf4687b47dea71ad8b3e03ee46cac50fcd70` |
| `province_81_soil_features.json` (`bdod > 0` maskeli) | `3e65d073434200f2bee1d0f7d23fb3b788a5cbc50a44e48a9050851a3713b5c3` |
| `hydrobasins_l6_soil_features.json` (`bdod > 0` maskeli) | `9ab30d50d23975b7183841f42a2d6ad61581ae3b9cf3937efa9aa7e08218ad9e` |

---

## 4. Paralel Süreç ve Mevcut Model İzolasyonu

- Aktif PowerShell `ERA5` `run-loop` (`.cdsapirc`, PID `34732`), `EWDS GloFAS v5` (`~/.ewdsapirc`), mevcut Rize `LS-P1` / `LS-P1R` ve diğer 7 afetin tüm çıktıları **hiçbir şekilde değiştirilmemiştir**.
