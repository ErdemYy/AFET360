# AFET360 — WF-4A-CLOUD-PILOT Nihai Kapanış ve Yerel Karantina Kabul Raporu

- **Tarih:** 2 Aralık 2026
- **Ajan:** Google Antigravity (`AFET360-CloudAcquisition` izole worktree)
- **Dal & Draft PR:** `antigravity/wf-4a-cloud-acquisition` · https://github.com/ErdemYy/AFET360/pull/9
- **Durumlar:**
  - `WF-4A-CLOUD-PREP`: **`ACCEPTED / CLOSED`**
  - `NASA Earthdata Authentication`: **`VERIFIED_REAL_COLAB`**
  - `Cloud Real Pilot`: **`COMPLETED — 5/5`**
  - `Pilot Local Quarantine Validation`: **`PASS` (`8/8` kontrol)**
  - `WF-4A-CLOUD-PILOT`: **`ACCEPTED / CLOSED — REAL_COLAB_VALIDATED`**
  - `Phase 4A`: **`IN_PROGRESS / REVIEW_REQUIRED`** · `Phase 4B`: **`NOT_STARTED`**

---

## 1. Gerçek Google Colab Pilot Özeti ve Canlı Kimlik Doğrulama

Kullanıcı tarafından Google Colab üzerinde yeni NASA Earthdata Login hesabı ve `COLAB_SECRETS` (`EARTHDATA_TOKEN`, son geçerlilik `2027-01-31T13:06:53+00:00`) ile yürütülen gerçek pilot başarıyla tamamlanmıştır:

- **Canlı Auth Preflight (`verify_earthdata_authentication`):**
  - `data.lpdaac.earthdatacloud.nasa.gov`: **`VERIFIED` (`HTTP 206`)**
  - `data.laadsdaac.earthdatacloud.nasa.gov`: **`VERIFIED` (`HTTP 206`)**
  - Yöntem: `EARTHDATA_BEARER_TOKEN` (host-kısıtlı yönlendirme, TLS doğrulamalı)
  - Teşhis transferi: **`128 B`** (`3,994 sn`)
- **Pilot Benchmark (`pkg-04-pilot-s001`, 2021-05-01):**
  - `status`: **`COMPLETED`**, `stop_reason`: `None`, `completed_total`: **`5 / 5`**, `skipped_resumed`: `0`
  - `cumulative_transfer_bytes`: **`910.024.787 B`** (`867,867 MiB <= 1 GiB`)
  - `diagnostic_transfer_bytes`: **`128 B`**
  - `failed_or_retry_transfer_bytes`: **`50 B`** (önceki başarısız auth denemelerinden sıfırlanmadan korundu)
  - `total_retries`: **`0`**
  - `wall_seconds`: **`65,33 sn`** (toplam indirme `42,171 sn`, toplam işleme `22,844 sn`)
  - `peak_ram_mib`: **`1.011,36 MiB`** (`<= 2.048 MiB`), `peak_temp_disk_mib`: **`176,67 MiB`** (`<= 2.048 MiB`), `temp_raw_files_remaining`: **`0`**
  - Ağırlıklı efektif indirme hızı: **`~20,58 MiB/s`** (önceki yerel Temmuz 2021 pilotu `4,85 MiB/s`; küçük 5 çiftlik pilot oranı **`~4,24x`**). **Not:** Bu 5 çiftlik ölçüm tüm 8.193 çiftlik arşiv için garanti edilmiş hız veya kesin bitiş süresi olarak iddia edilmez.

| # | Pair Key | Platform | Boyut (MiB) | İndirme (s) | İşleme (s) | Hız (MiB/s) | Land Obs. Opp. | Cloud Frac. | Bow-Tie Frac. | Düşük-Piksel 10 km (`<25`) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | `Suomi-NPP_20210501T003000.000Z` | Suomi-NPP | 171,001 | 7,884 | 3,821 | 21,690 | `0,921680` | `0,078320` | `0,125040` | 41 |
| 2 | `Suomi-NPP_20210501T100600.000Z` | Suomi-NPP | 176,671 | 8,895 | 4,391 | 19,862 | `0,081622` | `0,918378` | `0,250169` | 0 |
| 3 | `NOAA-20_20210501T110000.000Z` | NOAA-20 | 175,402 | 7,945 | 5,394 | 22,077 | `0,545003` | `0,454997` | `0,000000` | 12 |
| 4 | `Suomi-NPP_20210501T114800.000Z` | Suomi-NPP | 176,114 | 8,039 | 4,745 | 21,907 | `0,773485` | `0,226515` | `0,250991` | 29 |
| 5 | `NOAA-20_20210501T231800.000Z` | NOAA-20 | 168,679 | 9,408 | 4,493 | 17,929 | `0,994790` | `0,005210` | `0,125772` | 42 |

---

## 2. Yerel Karantina Doğrulaması (`PASS — 8/8`)

- **İncelenen gerçek paket:** `AFET360_Real_Pilot_pkg-04-pilot-s001.zip` (`255.822 B` = `249,83 KiB`, `12` üye)
- **SHA-256 doğrulaması:** `3fe7df2547d7fcb613c180a8105398f13bd8c2ef7990912af246727fec97ba72` — **birebir eşleşti**.
- **Komutlar:** `scripts/wildfire_cloud_acquire.py inspect-import` (`QUARANTINE_DRY_RUN_VALID`) ve `import-bundle --commit` (`IMPORTED_TO_QUARANTINE`).
- **İzole karantina dizini:** `.local/cloud_prep/real_pilot_quarantine/real-pilot-pkg-04-pilot-s001-20261202T141713Z`
- **Ana arşiv koruması:** `real_archive_modified = false` (`.local/research/wildfire` değiştirilmedi).
- **8/8 doğrulama kapısı:** `manifest_verified`, `sha256_verified`, `granule_identity_verified`, `scientific_schema_verified`, `processing_version_verified`, `source_revision_verified`, `grid_identity_verified`, `transfer_budget_verified` — **tümü `true`**.

---

## 3. Bilimsel Parite, Sınırlar ve Üretimde Yeniden Kullanım

- **Kod paritesi:** Hem yerel (`coverage_streaming.py`) hem bulut (`cloud_real_pilot.py`) motoru aynı `compute_coverage_metrics`, `VIIRS_14IMG_FIRE_MASK_CLASSES`, `COVERAGE_ALGORITHM_VERSION = viirs-14img-03img-pixel-coverage.v2` ve `MuglaSpatialContext` (`EPSG:32635`, `229` primary / `813` sensitivity, `MUGLA_REFERENCE_SHA256`) uygulamasını kullanır.
- **Gerçek granül sayısal referans sınırı:** Yerel arşivdeki `14` çift Temmuz 15–18, 2021 bloğuna aittir; bu 5 Mayıs 1, 2021 çifti için yerel arşivde aynı granülün referans çıktısı **bulunmamaktadır** (sentetik parite gerçek sayısal pariteyle karıştırılmamıştır).
- **Bilimsel koruma:** `DataOrigin = OBSERVED` tüm 5 çiftte doğrulandı; ancak yalnızca `2021-05-01` gününü kapsadığı için 24/48/72 saat outcome penceresi **eksik/kısmi** (`INCOMPLETE_PARTIAL_BLOCK`) kabul edilir; **`0` negatif eğitim etiketi** üretilmiştir.
- **Üretim yeniden kullanımı (Pilot Reuse):** Tamamlanan 5 çiftin `pair_key`, `source_revision`, `processing_algorithm_version` ve `output_sha256` kayıtları üretim motoru tarafından otomatik tanınacak ve uyumlu oldukları sürece yeniden indirilmeden yeniden kullanılacaktır.
