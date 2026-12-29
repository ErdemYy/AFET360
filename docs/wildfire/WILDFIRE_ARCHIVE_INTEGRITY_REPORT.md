# AFET360 — Orman Yangını Tarihsel Arşiv Bütünlük Raporu (WF-ARCHIVE)

- **Durum:** `REVIEW_REQUIRED_WITH_LIMITATIONS`
- **Canlı Google Drive Bağımsız SHA-256 Denetimi:** `NOT_RUN` (bu oturumda canlı Google Drive erişimi yoktur; çalıştırılabilir Kaggle CPU-only notebook teslim edilmiştir)
- **Ham VIIRS Yeniden İndirme:** `0 B` (kalıcı olarak engellenmiştir)
- **Arşiv Kökü (Salt Okunur):** `MyDrive/AFET360_Cloud_Outputs/production/`
- **Yeni Revizyonlu Çıktı Klasörü:** `MyDrive/AFET360_Cloud_Outputs/ml_dataset/v1/`

## 1. Gerçek Arşiv Checkpoint Özeti (Son Kaggle Raporu)

| Alan | Bildirilen Değer | Doğrulama Durumu |
| --- | --- | --- |
| Status | `COMPLETED_100PCT_VERIFIED` | Kaggle edinim raporu (bağımsız yeniden SHA-256 beklenir) |
| `planned_total_pairs` | `8.189` | Yerel 28 paket envanteriyle doğrulandı (`7.609` sezonluk + `580` kontrol) |
| `completed_verified_pairs` | `8.189` | Canlı Drive bağımsız streaming SHA-256: `NOT_RUN` |
| `manifest_completion_pct` | `100` | Canlı Drive denetimiyle doğrulanacak |
| `missing_pairs_count` / `failed` / `quarantined` / `conflict` / `duplicate` | `0 / 0 / 0 / 0 / 0` | Canlı Drive denetimiyle doğrulanacak |
| `PKG-31` | `290/290` | Envanterle uyumlu |
| `completed_granule_count_total_viirs` | `8.203` | Ayrı uzlaştırma raporunda çözümlendi |

## 2. Doğrulanan Google Drive Klasör Yapısı (Salt Okunur)

Mevcut `AFET360-CloudAcquisition` (`kaggle_drive_completion.py`) kaynak kodundan doğrulanan yapı:

- `MyDrive/AFET360_Cloud_Outputs/production/inventory/` — `pkg-04_inventory.json` .. `pkg-31_inventory.json`
- `MyDrive/AFET360_Cloud_Outputs/production/checkpoints/production_ledger.json` — kalıcı transfer ve SHA-256 defteri
- `MyDrive/AFET360_Cloud_Outputs/production/checkpoints/commit_journal.jsonl` — write-ahead commit günlüğü
- `MyDrive/AFET360_Cloud_Outputs/production/manifests/progress_summary.json` — ilerleme özeti
- `MyDrive/AFET360_Cloud_Outputs/production/processed/<pkg_id>/*.coverage.json` — 8.189 işlenmiş VIIRS kapsam JSON dosyası
- `MyDrive/AFET360_Cloud_Outputs/source_bundle/` — Kaggle kaynak paketi

Orijinal arşivde hiçbir silme, taşıma, yeniden adlandırma veya üzerine yazma yapılmaz (`ReadOnlyGoogleDriveClient` yazma iznini yalnızca `ml_dataset/v1/` altına kısıtlar).

## 3. Bağımsız Streaming SHA-256 Denetim Motoru

`apps/api/afet360_api/wildfire_archive/integrity_audit.py` motoru:

1. Google Drive API'sinin `sha256Checksum` metadata alanına **tek başına güvenmez**.
2. Her işlenmiş `.coverage.json` dosyasını 1 MiB sabit parçalarla (`STREAM_CHUNK_BYTES`) akış hâlinde okuyarak bağımsız SHA-256 ve gerçek bayt uzunluğunu hesaplar.
3. Her benzersiz manifest çifti için 12 kontrolü doğrular: dosya varlığı, gerçek bayt sayısı, bağımsız SHA-256, manifest hash eşleşmesi, `commit_journal.jsonl` paritesi, paket envanteri paritesi, benzersiz `fire_granule_id` / `geo_granule_id`, kaynak uydu (`platform`), `acquisition_timestamp_utc`, coğrafi destek (`EPSG:32635`, `MUGLA_REFERENCE_SHA256`, `229`/`813` hücre), işlenmiş şema (`afet360.wildfire.viirs_pair_coverage.v1`) ve QC durumu.
4. Kaggle 12 saat sınırı için 11 saatte (`39.600 s`) güvenli duruş, checkpoint ve kaldığı yerden devam (`resume`) destekler.

## 4. Yerel Doğrulama ve Açık Kısıtlar

- Yerel çevrimdışı unit, bozuk hash, eksik dosya, şema hatası, journal paritesi ve checkpoint testleri `PASS`.
- Canlı 8.189 Drive dosyasının bağımsız streaming SHA-256 doğrulaması henüz Kaggle üzerinde çalıştırılmamıştır (`NOT_RUN`); bu tamamlanmadan arşiv bütünlüğü nihai `VERIFIED_PASS` ilan edilmez.
