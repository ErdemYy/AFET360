# AFET360 — Türkiye Ulusal 90 m Arazi Ön Tarama Mimarisi ve Edinim Planı

**Tarih:** 2026-12-16  
**Durum:** `PLANNED_NOT_EXECUTED` (LS-3 kapsamında ulusal bulk indirme veya işleme yapılmamıştır)

---

## 1. Ölçülen Pilot Benchmark vs Teorik Ulusal 90 m Tahmini

| Metrik | Ölçülen Rize 30 m Pilotu (`rize_ebs_pilot_v1`) | Teorik Ulusal 90 m Tahmini (Türkiye Geneli) |
|---|---:|---:|
| Alan | `2.332,77 km²` | `783.562 km²` |
| Çözünürlük | `30 m` (Copernicus GLO-30) | `90 m` (Copernicus GLO-90) |
| Pafta Sayısı | `2` pafta (`42,52 MiB`) | `~115` pafta (`~0,95 GiB` ham DEM) |
| Türetilen Katman Sayısı | `17` COG + yamaç birimleri + zenginleştirme | `17` COG |
| Kalıcı İşlenmiş Disk | **`146,48 MiB`** (ölçülen) | **`~5,34 GiB`** (teorik ölçekleme) |
| CPU Süresi (2 Thread) | **`96,60 s`** (ölçülen) | **`~60,1 dk`** (teorik) |
| Pik Bellek Hedefi | `<= 2 GiB` | `~1,5 GiB` (parçalı işleme ile) |
| Chunk / Tampon Boyutu | Tek pilot ızgarası + `20 px` (`600 m`) tampon | `2048 × 2048 px` + `20 px` (`1.800 m`) tampon |
| İşleme Sırası | `EPSG:32637` (Rize pilotu) | UTM Zon `35N → 36N → 37N → 38N` veya HydroBASINS L6 havza grupları |
| Checkpoint Kurtarma | SHA-256 manifest idempotent replay | Pafta / havza bazlı SHA-256 checkpoint |
| Paralellik Politikası | CPU-only, en fazla `2` thread | CPU-only, işçi başına `2` thread, sıralı pafta kuyruğu |

## 2. Onay Koşulu

Ulusal 90 m edinimi ve işlenmesi, bu manifestin kullanıcı tarafından açıkça onaylanması sonrasında ayrı bir kontrollü edinim fazında yürütülecektir.
