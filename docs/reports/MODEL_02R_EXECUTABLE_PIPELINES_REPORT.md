# AFET360 — MODEL-02R: Gerçek Çalıştırılabilir Eğitim Boru Hatları Raporu

- **Tarih:** 2026-12-30
- **Dal / PR:** `antigravity/model02-multihazard-kaggle-training` (PR #74)
- **Önceki Statü Düzeltmesi:** Önceki MODEL-02 teslimatı `TRAINING_FRAMEWORK_SCAFFOLD_ONLY` olarak düzeltilmiştir.
- **Mevcut Statü:** `EXECUTABLE_PIPELINES_READY_FOR_KAGGLE` · `MODEL_NOT_TRAINED` · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · Uzak Kaggle eğitimi: `NOT_RUN`.

## 1. Notebook → Gerçek Çalıştırıcı Eşleşmesi

| Ürün | Notebook | Gerçek Çalıştırıcı Fonksiyonu |
|---|---|---|
| `DR-P1` | `AFET360_M02_Drought_DRP1_Baseline.ipynb` | `afet360_training.drought_trainer.run_drp1_training` |
| `WF-P1` | `AFET360_M02_Wildfire_WFP1_Mugla_Pilot.ipynb` | `afet360_training.wildfire_trainer.run_wfp1_training` |
| `EQ-P1_P2` | `AFET360_M02_Earthquake_EQP12_Statistical.ipynb` | `afet360_training.hazard_entrypoints.run_eq_p1_p2_study` |
| `LS-P1` | `AFET360_M02_Landslide_LSP1_Rize_PU.ipynb` | `afet360_training.hazard_entrypoints.run_ls_p1_pu_training` |
| `TS-P1_P2` | `AFET360_M02_Tsunami_TSP12_Physical.ipynb` | `afet360_training.hazard_entrypoints.run_ts_p1_p2_simulation` |
| `AV-P1` | `AFET360_M02_Avalanche_AVP1_PRA_Sensitivity.ipynb` | `afet360_training.hazard_entrypoints.run_av_p1_pra_sensitivity` |
| `MET-P1` | `AFET360_M02_Meteorology_METP1_Climatology.ipynb` | Veri hazırlık kapısı (`2/105` ERA5 günlük; `105/105` olmadan bloklu) |
| `FL-P1` | `AFET360_M02_Flood_Blocked_Until_Labels.ipynb` | Sert veri hazırlık engeli (etiket, hidrometri ve DTM eksik) |

## 2. Google Drive İstemcisi ve Güvenlik

- `scripts/afet360_training/drive_client.py` (`Model02DriveClient`): PR #69 WF-DATASET-R3 mekanizmalarını yeniden kullanır; Kaggle `UserSecretsClient` ile `GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET`, `GDRIVE_REFRESH_TOKEN` (+ opsiyonel `GDRIVE_ROOT_FOLDER_ID`) destekler, TLS `verify=True`, HTTP 401 token yenileme, 429/5xx retry/backoff, streaming SHA-256 + byte-length doğrulaması, duplicate dosya engeli (`DriveDuplicateConflictError`), `production/` ve `ml_dataset/v1/` yazma yasağı (`DriveReadOnlyViolationError`), yükleme sonrası readback SHA-256 kontrolü ve oturumlar arası uzak checkpoint sahiplik kilidi (`acquire_remote_checkpoint_ownership`) uygular.
- `scripts/afet360_training/security.py`: Python 3.10–3.13 uyumluluğu, LightGBM kalıcı engeli, `safe_extract_zip` (zip-slip, symlink, zip-bomb ve zorunlu SHA-256 kontrolü). Kaggle üretim modunda doğrulanmamış yerel fallback yasaktır.
- `notebooks/model02/requirements-kaggle-model02.txt`: Sabitlenmiş bağımlılıklar (`numpy==2.2.6`, `pandas==2.2.3`, `pyarrow==19.0.1`, `scikit-learn==1.6.1`, `scipy==1.15.2`, `httpx==0.28.1`; LightGBM yok).

## 3. Model Kaydetme ve Zorunlu Round-Trip Parity

- `scripts/afet360_training/serialization.py` (`save_and_verify_model_roundtrip`, `load_verified_model`): Güvenilmeyen pickle dosyaları asla kullanılmaz.
- Logistic Regression (`coef`, `intercept`, imputer/scaler), Random Forest (her ağacın tüm `children_left`, `children_right`, `feature`, `threshold`, `pos_prob` dizileri), HistGradientBoosting (her ağacın tüm düğüm dizileri + `baseline_prediction`), AR/ARIMA ve Frequency Ratio modelleri eksiksiz `.model.npz` (`allow_pickle=False`) + `.model_meta.json` + `.sha256` olarak kaydedilir.
- Her model için zorunlu `fit -> predict -> serialize -> reload -> predict -> parity check` (`tolerance <= 1e-6`) yürütülür.

## 4. Kuraklık (DR-P1) Gerçek Çalıştırma Talimatı

1. Yerel doğrulanmış DR-2R / DR-3R / DR-4R artifact'larından `build_drought_compact_package(...)` ile `drp1_compact_timeseries_v1.npz` paketini üretin ve Drive'da şu yola yükleyin:
   `AFET360_Cloud_Outputs/model_training/v1/shared_data/drought/drp1_compact_timeseries_v1.npz`
2. Kaggle'a `AFET360_M02_Drought_DRP1_Baseline.ipynb` ve `afet360_model02_source_bundle.zip` dosyalarını ekleyin; 3 Drive Secret'ını ve `GDRIVE_ROOT_FOLDER_ID` değerini tanımlayın.
3. Önce `AFET360_EXECUTION_MODE=PRECHECK_ONLY` ile veri ve SHA-256 doğrulamasını yapın; ardından `AFET360_EXECUTION_MODE=TRAINING_APPROVED` ile 1/2/3/6 aylık gerçek eğitimi başlatın.

## 5. Orman Yangını (WF-P1) Gerçek Çalıştırma Talimatı

1. Ham VIIRS indirmesi yapılmaz (`0 B`). Mevcut Drive `AFET360_Cloud_Outputs/ml_dataset/v1/` altındaki 36 WF-DATASET-R3 Parquet partisyonu salt okunur olarak okunur.
2. Notebook, 36/36 partisyonun streaming SHA-256, şema, satır muhasebesi (`227.168` toplam, `595` pozitif, `156.835` geçerli negatif, `69.738` hariç/belirsiz, `439` olay grubu, `0` sızıntı) doğrulamasını bağımsız yürütür ve `DRIVE_MANIFEST_VERIFIED` değerini gerçek kanıttan hesaplar.
3. `AFET360_EXECUTION_MODE=TRAINING_APPROVED` ile Prevalence, Logistic Regression, Random Forest ve HistGradientBoosting modellerini eğitir, parity kontrolünü yapar ve çıktıları yalnız `AFET360_Cloud_Outputs/model_training/v1/models/wildfire/<run_id>/` altına yazar.

## 6. Güncel Paket ve Notebook SHA-256 Değerleri

- `afet360_model02_source_bundle.zip` (`45.244 B`): `db282723daf96330501c2ed4d38901edd22ef294e219103fe7ad57090a58d2d3`
- `AFET360_M02_Drought_DRP1_Baseline.ipynb`: `8f11a03bf12b1c1070ef8afed567243b7ce3ff888bd753464307bab8c803a5f6`
- `AFET360_M02_Wildfire_WFP1_Mugla_Pilot.ipynb`: `e08a391eebbbe57a40db7af4e87b320e0a55461350b8aaaf57b1e569f67e3247`
- `AFET360_M02_Earthquake_EQP12_Statistical.ipynb`: `db036fd2f88fad69d9e6cb86bb7409ea6ec2315b17b7fde781c5e56991ab63fb`
- `AFET360_M02_Landslide_LSP1_Rize_PU.ipynb`: `a5e2b5aebcc57c106a7f6d9c886fc392490ada333dbfb16c4e53b312f4336efe`
- `AFET360_M02_Tsunami_TSP12_Physical.ipynb`: `b016c8e0862062cc1ce81fc61b6a95522ee42617f2619b3a52b9f22eec9c6b9f`
- `AFET360_M02_Avalanche_AVP1_PRA_Sensitivity.ipynb`: `d12e688ff98a83628d8e10866f163c44eb7898b77c775918d1a997156dbc782d`
- `AFET360_M02_Meteorology_METP1_Climatology.ipynb`: `2c77c3e7c7a6c1ed12356cf0c7d37def671a19cdae6b408125b59b794edafb15`
- `AFET360_M02_Flood_Blocked_Until_Labels.ipynb`: `6f6860824f1f51426ff15e49582f6bca1b27d911ea318b84a34b8ba0eb031230`

## 7. Test Sonuçları ve Açık Engeller

- **Yerel Entegrasyon ve Uçtan Uca Fixture Testleri:** `10/10 PASS` (`test_model02_training_framework.py` + `test_model02r_executable_pipelines.py`), `ruff=0`, `mypy=0` (13 dosya).
- **Uzak Kaggle Üretim Eğitimi:** `NOT_RUN` (kullanıcı adına uzak oturum başlatılmadı).
- **Açık Engeller:** `MET-P1` (`2/105` ERA5 günlük), `FL-P1` (doğrulanmış sel etiketleri/hidrometri/DTM eksik), `TS-P3` (kıyı DTM/batimetri eksik).

## 8. MODEL-02R-FINAL Güncellemeleri (Gerçek Veri Seti Uyumluluğu & Kaggle Yürütme Kapısı)

- **17 Sütunlu WF-DATASET-R3 Adaptörü (`wf_r3_adapter.py`):** PR #69 `DatasetSampleRecord` şeması (`sample_id..provenance_json`), gerçek Drive yolları (`ml_dataset/v1/{batches,reports,checkpoints}`), batch commit journal'dan zorunlu beklenen SHA-256 (eksik hash'te fail-closed), `training_split_manifest.json` (`TRAIN`, `VALIDATION`, `TEST`, `SPATIAL_HOLDOUT_TEST`, `EMBARGO_PURGED`), açık sayısal JSON feature allowlist, `NULL fire_target -> -1` koruması ve gerçekten bağımsız `SPATIAL_HOLDOUT_TEST` değerlendirmesi.
- **Gerçek DR-P1 Kompakt Veri Paketi (`.local/model02_packages/drp1_compact_timeseries_v1.npz`):**
  - Kaynak: `era5_land_turkiye_spi_v2_repaired_1989_2025.npz` (`76.914.243 B`)
  - Üretilen Paket: `drp1_compact_timeseries_v1.npz` (`15.714 B`), SHA-256: `b8f70bdb525964a5b409af101b13c0ac0c50639983e44e442ac42fae10ab520c`
  - Kapsam: `NATIONAL_AGGREGATE_SPI3_BASELINE` (`444` ay, `1989-01..2025-12`; 81 il/115 havza eğitimi iddia edilmez).
  - Drive Yükleme Hedefi: `AFET360_Cloud_Outputs/model_training/v1/shared_data/drought/drp1_compact_timeseries_v1.npz`
- **Google Drive Kanonik Kök Çözümleyici:** `resolve_archive_root_folder_id()` — `AFET360_Cloud_Outputs/AFET360_Cloud_Outputs` mükerrer klasörünü engeller ve 3 OAuth Secret ile otomatik kök keşfini destekler.
- **Güvenlik & Manifest Düzeltmeleri:** `pyarrow==27.0.0` (19.0.1 kaldırıldı), üretimde eksik `scikit-learn` için sessiz fallback yasaklandı (fail-closed), manifest `artifact_path` alanı doğrudan yeniden yüklenebilir tam `.model.npz` dosyasını gösterir.
- **Doğrulama:** `14/14` pytest PASS, `ruff=0`, `mypy=0` (`14` kaynak dosya). Uzak Kaggle eğitimi: `NOT_RUN`.
