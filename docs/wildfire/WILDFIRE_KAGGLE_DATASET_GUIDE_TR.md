# AFET360 — Kaggle CPU-Only Bilimsel Arşiv Uzlaştırma ve ML Veri Seti Üretim Kılavuzu (TR — WF-DATASET-R3)

Bu kılavuz, önceki canlı Kaggle v34 oturumunda tamamlanan `8.189` dosyalık bağımsız SHA-256 denetimini **sıfırdan tekrar okumadan** (değişmemiş `8.184` dosya için `0 B` yeniden okuma) sürdürmek, beş `pkg-04` legacy pilot kaydını append-only `VERIFIED_LEGACY_PILOT_REUSE` ile uzlaştırmak, gerçek Muğla Feature Bundle v1 ile bağlamak ve kullanıcı onayıyla yıl-ay bölümlü resumable Parquet ML veri setini üretmek için hazırlanmıştır.

## 1. Teslim Edilen Dosyalar, Yerel Yollar, Drive Hedefleri ve SHA-256 Özetleri

| Dosya | Gerçek Yerel Yol | Google Drive Hedef Klasörü | Boyut | SHA-256 |
| --- | --- | --- | --- | --- |
| **Source Bundle ZIP** | `.local/wildfire_dataset_release/AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip` | `MyDrive/AFET360_Cloud_Outputs/source_bundle/` | `71.826 B` (`70,1 KiB`) | `4c7016ec10d867894e244195f5362230c9bf7892a8bb57977cc7816299030160` |
| **Source Bundle `.sha256`** | `.local/wildfire_dataset_release/AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip.sha256` | `MyDrive/AFET360_Cloud_Outputs/source_bundle/` | `118 B` | — |
| **Feature Bundle v1 ZIP** | `.local/wildfire_dataset_release/AFET360_Wildfire_Mugla_Feature_Bundle_v1.zip` | `MyDrive/AFET360_Cloud_Outputs/feature_bundle/` *(veya `source_bundle/`)* | `4.525.882 B` (`4,316 MiB`) | `bb25a4d859ce5b0a5501452ebbe39c6542ed16bd5d79b7ed46f0f0b1ece12952` |
| **Feature Bundle `.sha256`** | `.local/wildfire_dataset_release/AFET360_Wildfire_Mugla_Feature_Bundle_v1.zip.sha256` | `MyDrive/AFET360_Cloud_Outputs/feature_bundle/` *(veya `source_bundle/`)* | `112 B` | — |
| **Kaggle Notebook** | `notebooks/AFET360_Wildfire_Scientific_Archive_And_Dataset_Kaggle.ipynb` | Kaggle → Import Notebook | `51.859 B` (11 kod hücresi) | — |

## 2. Kaggle Notebook Ayarları ve Gizli Anahtarlar (Secrets)

1. **Visibility:** `Private` · **Accelerator:** `None` (CPU-only) · **Internet:** `On`
2. **Add-ons → Secrets (iki yöntemden biri desteklenir):**
   - **Önerilen (3 ayrı Secret):** `GDRIVE_CLIENT_ID`, `GDRIVE_CLIENT_SECRET`, `GDRIVE_REFRESH_TOKEN` (+ opsiyonel `GDRIVE_ROOT_FOLDER_ID`)
   - **Geriye Uyumlu:** `GDRIVE_OAUTH_JSON` (+ opsiyonel `GDRIVE_ROOT_FOLDER_ID`)
3. **`EARTHDATA_TOKEN` gerekmez** (ekli olsa bile ham VIIRS indirmesi kalıcı olarak `0 B` engellidir).
4. **Sabit Sürüm Bağımlılıklar:** `httpx==0.28.1`, `pydantic==2.12.5`, `pyarrow==27.0.0` (Hücre 2 yüklü sürümleri `importlib.metadata` ile denetler, eski/zafiyetli sürümü günceller ve `pyarrow==27.0.0` doğrulamasını fail-closed yapar; önbellekten yüklenen bundle'larda dahi SHA-256 doğrulaması atlanmaz).

## 3. Üç Güvenli Çalışma Modu (`EXECUTION_MODE` — Hücre 1)

Notebook hem manuel hücre çalıştırmaya hem **Save Version → Save & Run All** arka plan oturumuna uygundur:

1. **`AUDIT_RECONCILIATION_ONLY`** *(Varsayılan güvenli mod)*:
   - Mevcut `checkpoint_v0034.json` dosyasını güvenli biçimde v3 şemasına geçirir.
   - Değişmemiş `8.184` dosyanın audit kanıtını yeniden kullanır (`0 B` yeniden okuma); yalnız `5` legacy `pkg-04` pilot dosyasını okuyup append-only `VERIFIED_LEGACY_PILOT_REUSE` ile uzlaştırır.
   - `8.193` / `8.189` / `8.203` sayaçlarını ve Muğla coğrafi kapsamını hesaplar; raporları `ml_dataset/v1/reports/` altına kaydeder ve lease'i bırakır. Dataset üretimi başlatmaz.
2. **`FEATURE_PREFLIGHT_ONLY`**:
   - Yukarıdaki adımlara ek olarak `AFET360_Wildfire_Mugla_Feature_Bundle_v1.zip` paketini SHA-256 doğrulamasıyla yükler (`WildfireFeatureStore`), 229 hücreli çapraz eşleştirme ve zaman desteği ön kontrolünü raporlar. Dataset üretimi başlatmaz.
3. **`APPROVED_DATASET_PRODUCTION`**:
   - **İki açık kullanıcı onayı** gerektirir: Hücre 1 içinde `EXECUTION_MODE = "APPROVED_DATASET_PRODUCTION"` **ve** `APPROVE_REAL_DATASET_PRODUCTION = True`.
   - `8.184 PASS + 5 VERIFIED_LEGACY_PILOT_REUSE = 8.189` kesin küme eşitliği ve `WildfireFeatureStore` doğrulaması geçerse yıl-ay bölümlü (`wildfire_dataset_YYYY-MM.parquet` + `.jsonl.gz`) sınırlı RAM üretimini çalıştırır, her bölüm sonrası Drive checkpoint günceller.
   - 11 saat sınırında durursa `STOPPED_WALL_CLOCK_LIMIT` yazar; yeni **Save & Run All** oturumu kaldığı aydan devam eder.
   - Tüm oturumların batch'leri tamamlandığında Hücre 10 toplu Dataset QA ve sızıntısız kronolojik/olay-gruplu/mekânsal split manifestini üretir. **Model eğitimi hiçbir modda başlamaz.**
