# AFET360 — WF-ARCHIVE + WF-DATASET Kabul Matrisi

- **Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**
- **Branch / Worktree:** `antigravity/wildfire-wf-archive-dataset` · `C:/Users/Erdem/Documents/AFET360-Wildfire-Dataset`
- **Model Eğitimi / Tahmin Aktivasyonu:** `NOT_STARTED` · **Frontend (`apps/web/`):** `0` değişiklik · **Ham VIIRS Yeniden İndirme:** `0 B`

| # | Gereksinim / Kalite Kapısı | Durum | Kanıt / Not |
| --- | --- | --- | --- |
| 1 | İzole branch & worktree (`antigravity/wildfire-wf-archive-dataset`) | `PASS` | `b1e6f27` tabanlı; mevcut dallar ve worktree'ler korundu |
| 2 | Orijinal Google Drive arşivi salt okunur (`production/` dokunulmaz, `ml_dataset/v1/` ayrı) | `PASS` | `ReadOnlyGoogleDriveClient` yazma allowlist + birim testi |
| 3 | Ham VIIRS yeniden indirme = `0 B` (`EARTHDATA_TOKEN` olsa bile bloklu) | `PASS` | `assert_zero_raw_viirs_download()` fail-closed + birim testi |
| 4 | Bağımsız 1 MiB streaming SHA-256 audit motoru (Drive metadata'ya tek başına güvenmez) | `PASS` (motor) / `NOT_RUN` (canlı Drive) | `integrity_audit.py` birim testleri PASS; canlı 8.189 dosya Kaggle'da çalışacak |
| 5 | Sayaç uzlaştırması (`8193` vs `8189` vs `8203`) kesin küme farkı | `PARTIAL_LOCAL_PROOF` / `NOT_RUN` (canlı Drive) | 4 taşma çifti `inventory_overflow_plan.json` ile kanıtlandı; +14 `compute_remaining_inventory` kaynağı saptandı; canlı Drive küme farkı Hücre 5'te |
| 6 | Coğrafi kapsam (`EPSG:32635`, `229`/`813`, 1/81 il Muğla pilot ayrımı) | `PASS` | Ulusal kapsam sahte bayrağı Pydantic ile engelli; ayrı ulusal genişletme planı yazılı |
| 7 | Çapraz afet veri envanteri (Meteorology, Drought SPI/SPEI/SSMI/Compound, Vegetation, DEM) | `PASS` | Salt okunur denetlendi; eksikler `INSUFFICIENT_INPUTS`/`NOT_AVAILABLE`; aylık veriyi günlük çoğaltma yasak |
| 8 | 7-durumlu yangın etiketi sözleşmesi + negatif etiket yeterlilik kapısı + olay kümeleme | `PASS` | `classify_cell_observation_status()` + `cluster_independent_fire_events()` doğrulandı |
| 9 | 3 ayrı ürün sözleşmesi (Static Susceptibility, Dynamic 24/48/72h, Active Detection) | `PASS` | `PRODUCT_CONTRACTS` karşılıklı ikame yasağıyla tanımlandı |
| 10 | 6-zaman-damgalı sızıntı koruması + aylık-ay-bitmeden-yasak + reanaliz/operasyonel ayrımı | `PASS` | `validate_sample_temporal_leakage()` birim testleri PASS |
| 11 | Kronolojik + embargo + mekânsal blok + olay-gruplu split (`TRAINING_FOLD_ONLY`) | `PASS` | `build_event_grouped_chronological_split()` rastgele split yasaklı |
| 12 | 15 metrikli Dataset QA raporu & `MODEL_DATA_INSUFFICIENT` kapısı | `PASS` (motor) / `NOT_RUN` (canlı veri) | Gerçek Drive verisi erişilmeden sahte metrik üretilmedi |
| 13 | 11 hücreli, Private, CPU-only Kaggle notebook + kaynak paketi | `PASS` | `notebooks/AFET360_Wildfire_Scientific_Archive_And_Dataset_Kaggle.ipynb` + SHA-256 ZIP |
| 14 | 12 zorunlu Türkçe belge + `PROJECT_STATUS.md` + `AGENT_HANDOFF.md` | `PASS` | Tüm belgeler oluşturuldu/güncellendi |
| 15 | Yerel hedefli testler + Ruff + Mypy + Güvenlik + Exact-Head CI | `PASS` (yerel) | `77/77` wildfire pytest PASS, `ruff` `0` hata, `mypy` strict `0` hata (`8` dosya), `apps/web/` `0` değişiklik, canlı Kaggle/Drive `NOT_RUN` |
