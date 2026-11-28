# AFET360 — Kalan Phase 4A Bilimsel Veri Edinim Envanteri (Salt-Okunur Denetim)

- **Denetim tarihi:** 28 Kasım 2026 (salt-okunur yerel durum incelemesi; hiçbir yerel indirme yeniden başlatılmadı).
- **Aktif edinim süreci:** **YOK** (`package_runner_state.json` içindeki `active_pid: 22680` artık çalışmıyor; kullanıcı yerel indirmeyi yavaşlık nedeniyle durdurmuştur).
- **Onaylı bilimsel kapsam:** Muğla AOI v1 (`EPSG:32635`, `229` adet `10 km` primary ve `813` adet `5 km` sensitivity grid hücresi, `24/48/72` saat tahmin ufku).
- **Toplam kalıcı yerel bilimsel arşiv boyutu:** **`576,87 MiB`** (`raw: 443,75 MiB`, `processed: 133,03 MiB`, `manifests: 0,09 MiB`, `runner: 0,00 MiB`).

## 1. Genel İlerleme Özeti

| Metrik | Gerçek Değer (`compute_runner_status`) |
| --- | --- |
| Tamamlanan paket sayısı | **`0 / 31`** |
| Gerçekleşen toplam ağ transferi | **`3,664 GiB`** (pilotlar dahil) |
| Kalan tahmini ağ transferi | **`1.421,626 GiB`** (`~1,388 TiB`) |
| Proje toplam üst sınırı | `1.540,0 GiB` |
| Genel ilerleme (transfer bazlı) | **`%0,257`** |
| Kullanıcının durduğu son nokta | `pkg-01` — CDS ERA5-Land `2018-09` (`QUEUED`, `2026-11-28T15:44:25Z`); Open-Meteo ERA5 `37/40` batch tamam (`2026-11-28T14:26:13Z`, `failed_count=1`) |

## 2. 31 Paketlik Ayrıntılı Durum Tablosu

| Paket ID | Durum | Tamamlanan / Hedef | Kalan | Gerçek Transfer (GiB) | Tahmini Toplam (GiB) | Üst Sınır (GiB) | Checkpoint Kimliği | Son Hata |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `pkg-01` | `IN_PROGRESS` (durmuş) | `19 / 108` (`ERA5 37/40 batch`, `CDS 10/96 ay`) | `89` | `0.0460` | `0.50` | `1` | `era5_checkpoint.json` + `cds_era5_land_monthly_checkpoint.json` | Yok (`2018-09 QUEUED`, `era5 failed=1`) |
| `pkg-02` | `PARTIAL` | `6 / 990` gün | `984` | `0.0810` | `13.29` | `20` | `gfs_production_checkpoint.json` | Yok |
| `pkg-03` | `PARTIAL` | `20 / 240` granül | `220` | `1.1410` | `13.81` | `15` | `vnp13a1_streaming_checkpoint.json` | Yok |
| `pkg-04`..`pkg-24` (21 paket) | `PENDING` | `0 / 293` (paket başı) | `293` / paket (`6.153`) | `0.0000` | `49.98` / paket (`1.049,58`) | `50` / paket | `production_blocks_ledger.json` (henüz başlamadı) | Yok |
| `pkg-25`..`pkg-29` (5 paket) | `PENDING` | `0 / 292` (paket başı) | `292` / paket (`1.460`) | `0.0000` | `49.81` / paket (`249,05`) | `50` / paket | `production_blocks_ledger.json` (henüz başlamadı) | Yok |
| `pkg-30`..`pkg-31` (2 paket) | `PENDING` | `0 / 290` (paket başı) | `290` / paket (`580`) | `0.0000` | `49.53` / paket (`99,06`) | `50` / paket | `production_blocks_ledger.json` (henüz başlamadı) | Yok |

> [!NOTE]
> VIIRS plan tahminleri (`7.613` sezonluk + `580` kontrol = `8.193` eşleşmiş çift, tahmini `1.397,69 GiB`) **gerçekleşmiş transfer değildir**; bugüne kadar yalnızca `14` Temmuz 2021 pilot çifti (`2,396 GiB`) ve `3` streaming pilotu işlenmiştir.
