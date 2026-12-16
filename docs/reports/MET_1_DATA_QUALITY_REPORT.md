# AFET360 — MET-1 Veri Kalitesi, Bütçe ve Kaynak Telemetri Raporu

**Tarih:** 2026-12-16 · **Manifest:** `.local/research/meteorology/manifests/met1_acquisition_manifest.json` (Git/Graphify dışı).

## 1. Gerçek Transfer, Disk, Bellek ve Süre Muhasebesi
| Kalem | Bütçe Üst Sınırı | Gerçek Ölçüm | Durum |
| --- | ---: | ---: | --- |
| Metadata (NOAA GHCN + ISD) | `<= 50 MiB` | **`14.389.373 B` (`13,72 MiB`)** | PASS |
| GHCN-Daily Pilotu (`14/14` istasyon) | `<= 35 MiB` | **`25.353.887 B` (`24,18 MiB`)** | PASS |
| ISD Global Hourly (`7` ist. × `2` yıl = `14` ist.-yılı) | `<= 45 MiB` | **`21.635.671 B` (`20,63 MiB`)** | PASS |
| ERA5 Karşılaştırma Pilotu (`7` ist., 2024) | `<= 20 MiB` | **`1.838.919 B` (`1,75 MiB`)** | PASS |
| **Toplam Yeni Dış Transfer** | **`<= 150 MiB`** | **`63.217.850 B` (`60,289 MiB`, `%40,2`)** | **PASS** |
| Kalıcı Yerel Disk (`.local/research/meteorology/`) | `<= 1 GiB` | **`60,319 MiB`** | PASS |
| Pik Süreç Belleği (Peak Working Set RSS) | `<= 2 GiB` | **`927,43 MiB`** | PASS |
| Toplam İşlem Süresi (CPU-only, `<= 2` thread) | — | **`160,12 s`** | PASS |

## 2. Gözlem Kalite Özeti (`663.756` Toplam Normalize Gözlem)
- **GHCN-Daily (`319.547`):** `319.306` `VALID`, `241` `REJECTED` (sağlayıcı `Q_FLAG` karantinası), `0` `SUSPECT`, `0` `TMAX < TMIN`.
- **ISD Global Hourly (`344.209`):** `320.594` `VALID`, `239` `SUSPECT`, `0` `REJECTED`, `23.376` `UNASSESSED` (sentinel / sakin rüzgâr `null` yön), `161` iz yağış (`is_trace=true`).
- **Değişmezler:** Gerçek ekstrem değerler otomatik silinmedi; homojenizasyon uygulanmadı (`homogenization_applied=false`); eksik üst-akış SHA-256 checksum'ı `upstream_parity_verified=false` olarak dürüstçe kaydedildi.
