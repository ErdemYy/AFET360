# AFET360 — WF-DATASET-R2 Bilimsel Arşiv Uzlaştırma Raporu

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Branch / Worktree:** `antigravity/wildfire-wf-archive-dataset` (`PR #69` üzerinde additive R2 tamamlaması)
- **Canlı Kaggle R2 Çalıştırması:** `NOT_RUN` (önceki canlı Kaggle v34 denetiminin gerçek kanıtları korunarak R2 uzlaştırma ve yeniden kullanım motoru eklendi)
- **Ham VIIRS Yeniden İndirme:** `0 B` · **Model Eğitimi:** `NOT_STARTED` · **Frontend (`apps/web/`):** `0` değişiklik

## 1. Gerçek Kaggle v34 Denetim Kanıtları (Değiştirilmeden Korundu)

| Metrik | Gerçek Kaggle v34 Değeri |
| --- | --- |
| Manifest çift sayısı | `8.189` |
| Drive `processed/` dosyası | `8.189` |
| Ledger `COMPLETED` çift sayısı | `8.189` |
| Orijinal `commit_journal.jsonl` committed sayısı | `8.184` |
| Bağımsız SHA-256 denetlenen çift | `8.189` (`8.662.392.251 B` okundu) |
| Tam audit `PASS` | `8.184` |
| Audit `FAIL` | `5` (yalnız `missing_in_commit_journal`) |
| Bekleyen / Eksik / Bozuk / Mükerrer | `0 / 0 / 0 / 0` |
| Checkpoint sürümü | `v34` |
| Audit records SHA-256 | `3e1b4ebacd8173c54d36a1cff0e49770712ff38f2c356348dca4c06b4cb2a781` |

## 2. 8.193 / 8.189 / 8.203 Sayaçlarının Kesin Küme Uzlaştırması

### 2.1 `8.193 - 8.189 = 4` Farkı (Onaylı Üretim Dışı Taşma)

Aşağıdaki 4 kayıt `inventory_overflow_plan.json` içinde onaylı 28 paket manifestinin (`8.189`) dışında bırakılan `2025-10-31` taşma çiftleridir; yeni edinim başlatılmaz:

- `NOAA-20_20251031T114800.000Z`
- `NOAA-21_20251031T231800.000Z`
- `Suomi-NPP_20251031T113000.000Z`
- `Suomi-NPP_20251031T234800.000Z`

### 2.2 `8.203 - 8.189 = 14` Farkının Kesin Kaynak ve Küme Kanıtı

Phase 4A-R3 yerel arşivi (`AFET360/.local/research/wildfire/processed/coverage/production_blocks/block_2021_fire_season_jul15_18__*.jsonl.gz`) ile PR #9'un 28 paket manifesti (`pkg-04..pkg-31_inventory.json`, `8.189` benzersiz çift) salt okunur karşılaştırılmıştır.

**Bulgular (`14/14` tam kesişim):**
- `local_historical_block_pairs_verified`: **14 çift**
- `local_historical_overlap_with_manifest`: **14 çift (`pkg-05` içinde 14/14 kesişim)**
- `local_historical_outside_manifest`: **0 çift**

| # | `pair_key` | Manifest Paketi | Kaynak Kanıtı |
| --- | --- | --- | --- |
| 1 | `NOAA-20_20210715T105400.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 2 | `NOAA-20_20210715T231200.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 3 | `NOAA-20_20210716T005400.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 4 | `NOAA-20_20210716T103600.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 5 | `NOAA-20_20210716T121200.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 6 | `NOAA-20_20210716T121800.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 7 | `NOAA-20_20210716T225400.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 8 | `Suomi-NPP_20210715T002400.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 9 | `Suomi-NPP_20210715T100000.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 10 | `Suomi-NPP_20210715T100600.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 11 | `Suomi-NPP_20210715T114200.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 12 | `Suomi-NPP_20210716T000600.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 13 | `Suomi-NPP_20210716T094200.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |
| 14 | `Suomi-NPP_20210716T112400.000Z` | `pkg-05` | `block_2021_fire_season_jul15_18` |

**Sonuç:** `cloud_production.py` içindeki `compute_remaining_inventory()` fonksiyonu, `pkg-05` içinde zaten edinilmiş olan bu 14 çifti `LOCAL_JUL2021_COMPLETED_PAIRS (14)` sabitiyle ikinci kez topladığı için `8.189 + 14 = 8.203` üretmiştir. Tarihsel `8.203` değeri sessizce `8.189` yapılmaz; `CountReconciliationReport` iki ayrı alanla raporlar:
- `canonical_archive_integrity_status = VERIFIED_CANONICAL_8189_COMPLETE`
- `historical_cumulative_counter_status = EXPLAINED_DOUBLE_COUNTED_LOCAL_BLOCK`
