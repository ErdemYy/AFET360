# AFET360 — Arşiv Sayaç Uzlaştırma Raporu (8193 vs 8189 vs 8203)

- **Durum:** `PARTIALLY_RECONCILED_PENDING_DRIVE_AUDIT` (`REVIEW_REQUIRED_WITH_LIMITATIONS`)
- **Yöntem:** Kesin `pair_key` küme farkı analizi (`apps/api/afet360_api/wildfire_archive/reconciliation.py`). Kanıt olmadan hiçbir kayıt mükerrer veya pilot verisi olarak etiketlenmez.

## 1. Üç Sayının Kaynak Kanıtlı Karşılaştırması

| Sayaç | Değer | Kaynak Tanımı |
| --- | --- | --- |
| Önceki planlama referansı | **8.193** | Phase 4A-R3 CMR sezonluk (`7.613`) + Şubat kontrol (`580`) = `8.193` çift (`VIIRS_TOTAL_PAIRS`) |
| Nihai 28 paket manifesti | **8.189** | `pkg-04..pkg-29` (`7.609` sezonluk) + `pkg-30..pkg-31` (`580` kontrol) = `8.189` benzersiz çift |
| Kümülatif VIIRS sayacı | **8.203** | `compute_remaining_inventory()` çıktısı (`completed_granule_count_total_viirs`) |

## 2. `8193 - 8189 = 4` Farkının Kesin Kanıtı

`AFET360-CloudAcquisition/.local/cloud_prep/materialized_inventories/inventory_reconciliation_report.json` (`seasonal_overflow_count = 4`) ve `inventory_overflow_plan.json` dosyalarından doğrulanan **4 sezonluk taşma çifti** (`pkg-29` sonrası 50 GiB/paket tavanını aşan `2025-10-31` geçişleri, `requires_explicit_user_approval = true`):

1. `Suomi-NPP_20251031T113000.000Z` (`VNP14IMG` / `VNP03IMG`, `179,888 MB`)
2. `NOAA-20_20251031T114800.000Z` (`VJ114IMG` / `VJ103IMG`, `172,207 MB`)
3. `NOAA-21_20251031T231800.000Z` (`VJ214IMG` / `VJ203IMG`, `170,938 MB`)
4. `Suomi-NPP_20251031T234800.000Z` (`VNP14IMG` / `VNP03IMG`, `173,224 MB`)

Bu 4 kayıt mükerrer değildir; açık kullanıcı onayı gerektiren 50 GiB taşma planında ayrılmıştır.

## 3. `8203 - 8189 = 14` Farkının Kod ve Küme Analizi

`cloud_production.py` içindeki `compute_remaining_inventory()` fonksiyonu şu toplamı hesaplar:

```text
unique_seasonal_completed = LOCAL_JUL2021_COMPLETED_PAIRS (14)
                          + CLOUD_PILOT_MAY2021_COMPLETED_PAIRS (5)
                          + production_newly_acquired_seasonal (7.604)
unique_control_completed  = production_newly_acquired_control (580)
completed_granule_count_total_viirs = 14 + 5 + 7.604 + 580 = 8.203
```

Buradaki `+14` sabiti, Phase 4A-R3 yerel ardışık bloğu (`block_2021_fire_season_jul15_18`, `production_blocks_ledger.json`) için eklenmektedir. Bu 14 kaydın `pkg-05` (`2021-06-15..2021-07-30`) içindeki Drive dosyalarıyla tam kesişimi (`local_historical_overlap_with_manifest`) ve manifest dışı Drive dosyaları (`out_of_manifest_drive_files`), Kaggle notebook **Hücre 5** çalıştırıldığında canlı Drive dosya listesi üzerinden kesin `pair_key` küme farkıyla doğrulanacaktır. Canlı Drive küme farkı tamamlanmadan 14 fark kesin mükerrer olarak sınıflandırılmaz.
