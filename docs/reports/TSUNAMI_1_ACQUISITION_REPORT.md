# AFET360 — TSUNAMI-1 Veri Edinim ve Bütçe Raporu (`TSUNAMI_1_ACQUISITION_REPORT.md`)

**Tarih:** 2026-12-28 · **Faz:** `TSUNAMI-1` (`REVIEW_REQUIRED_WITH_LIMITATIONS`)  
**Protokol:** CPU-only (`<= 2` thread), tek eşzamanlı streaming HTTPS indirme, sıkı TLS (`verify=True`), kalıcı/yeniden başlatılabilir bütçe defteri (`.local/research/tsunami/ts1/budget_ledger.json`), başarısız/retry baytları toplama dahil.

## 1. Gerçek Transfer ve Donanım Muhasebesi

| Kategori | Üst Sınır | Gerçek Transfer (B) | Gerçek Transfer (MiB) | Kullanım | Durum |
| --- | --- | --- | --- | --- | --- |
| Smoke & Erişim Probları | `<= 20 MiB` | `51.432 B` | `0,049 MiB` | `%0,25` | PASS |
| Kıyı/Göl Vektörü (Natural Earth 10m) | `<= 20 MiB` | `5.419.136 B` | `5,168 MiB` | `%25,84` | PASS |
| GEBCO Bölgesel Batimetri (`GEBCO_2020`) | `<= 80 MiB` | `31.883.968 B` | `30,407 MiB` | `%38,01` | PASS |
| EMODnet DTM 2024 (4 Deniz Havzası) | `<= 350 MiB` | `188.779.504 B` | `180,034 MiB` | `%51,44` | PASS |
| Copernicus DEM GLO-30 Kıyı Paftaları | `<= 550 MiB` | `576.318.762 B` | `549,620 MiB` | `%99,93` | PASS (Bütçe kilidiyle güvenli durdurma) |
| **Toplam TSUNAMI-1 Transferi** | **`<= 1.000 MiB`** | **`802.452.802 B`** | **`765,279 MiB`** | **`%76,53`** | **PASS** |
| Başarısız / Retry Transferi | Dahil | `0 B` | `0,000 MiB` | `%0,00` | PASS |
| Yeni Yerel Disk Kullanımı (`.local/.../ts1/`) | `<= 3 GiB` | `915.212.454 B` | `872,815 MiB` | `%28,41` | PASS |
| Süre (Edinim + İşleme + QA) | — | — | — | `433,09 s` | PASS |

## 2. Yeniden Kullanılan Yerel Varlıklar (`0 B` Yeni Transfer)

- **geoBoundaries ADM1 TUR (81 İl):** `AFET360-Flood\.local\research\flood\fl1\raw\geoBoundaries-TUR-ADM1.geojson` (salt okunur SHA-256 doğrulandı).
- **Copernicus DEM GLO-30 (9 Yerel Kıyı Paftası, 0 B):**
  - Muğla Phase 3C: `N36E027`, `N36E028`, `N36E029`, `N37E027`, `N37E028` (5 kıyı kesişimi + 1 iç)
  - Rize Landslide: `N40E040`, `N41E040` (2 pafta)
  - Avalanche AV-1: `N37E035`, `N41E041` (2 kıyı paftası)

## 3. Engellenen veya Bütçe Sınırında Durdurulan Kaynaklar

- **EMODnet doğrudan ZIP indirme (`downloads.emodnet-bathymetry.eu`):** `HTTP 403 Forbidden` -> fail-closed; resmi EMODnet ERDDAP (`https://erddap.emodnet.eu/erddap/griddap/bathymetry_dtm_2024`, CC-BY-4.0) üzerinden edinildi.
- **GEBCO 2024/2025 tam küresel arşiv (> 4 GiB):** 80 MiB bütçe dışı olduğu için indirilmedi; izinli açık ERDDAP aynası üzerinden bölgesel `GEBCO_2020` 15 arc-second (`20°E–43°E, 33°N–45°N`) edinildi ve gerçek sürüm (`GEBCO_2020`) dürüstçe kaydedildi.
- **Copernicus DEM GLO-30 17 eksik Karadeniz/kıyı paftası:** `549,62 MiB / 550 MiB` sınırında `BudgetExceededError` ile güvenli biçimde durduruldu (`STOPPED_BUDGET_LIMIT`); tam liste `TSUNAMI_1_COASTAL_DEM_REPORT.md` içinde verilmiştir.
