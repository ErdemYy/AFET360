# AFET360 — Kaggle CPU-Only Bilimsel Arşiv Denetimi ve ML Veri Seti Hazırlama Kılavuzu (TR)

Bu kılavuz, Google Drive üzerinde tamamlanmış 8.189 çiftlik VIIRS arşivini **0 B ham NASA yeniden indirmesiyle** bağımsız streaming SHA-256 doğrulamasından geçirmek, sayaçları (`8193` / `8189` / `8203`) kesin küme farkıyla uzlaştırmak ve `MyDrive/AFET360_Cloud_Outputs/ml_dataset/v1/` altında sızıntısız ML veri seti üretmek için hazırlanmıştır.

## 1. Teslim Edilen Dosyalar

- **Kaggle Notebook:** `notebooks/AFET360_Wildfire_Scientific_Archive_And_Dataset_Kaggle.ipynb`
- **Kaynak Paket Üretici:** `scripts/wildfire_archive_dataset.py build-bundle`
- **Yerel Kaynak Paketi:** `.local/wildfire_dataset_release/AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip` ve `.sha256`

## 2. Güvenlik ve Arşiv Koruma Kuralları

1. **Orijinal Arşiv Salt Okunurdur:** `MyDrive/AFET360_Cloud_Outputs/production/` klasöründe hiçbir dosya silinmez, taşınmaz, yeniden adlandırılmaz veya değiştirilmez.
2. **Ham VIIRS Yeniden İndirme = 0 B:** Kaggle Secrets içinde `EARTHDATA_TOKEN` takılı olsa bile NASA Earthdata bağlantısı kod düzeyinde kalıcı olarak engellenmiştir.
3. **Sır Güvenliği:** `GDRIVE_OAUTH_JSON` ve `GDRIVE_ROOT_FOLDER_ID` değerleri asla çıktıya veya loglara yazdırılmaz.
4. **11 Saatlik Kontrollü Duruş:** Kaggle'ın 12 saatlik kesin kesintisine 1 saat kala (`39.600 s`) durur, checkpoint kaydeder ve yeni oturumda kaldığı yerden devam eder.

## 3. Adım Adım Çalıştırma Talimatı

### Adım 1 — Kaynak Paketi Google Drive'a Yükleme (Tek Seferlik)
Aşağıdaki iki dosyayı `MyDrive/AFET360_Cloud_Outputs/source_bundle/` klasörüne yükleyin:
- `AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip`
- `AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip.sha256`

### Adım 2 — Kaggle Notebook Kurulumu
1. Kaggle → **New Notebook** → **File → Import Notebook** ile `notebooks/AFET360_Wildfire_Scientific_Archive_And_Dataset_Kaggle.ipynb` dosyasını içe aktarın.
2. Sağ panel ayarları:
   - **Visibility:** `Private`
   - **Accelerator:** `None` (CPU-only)
   - **Internet:** `On`
   - **Add-ons → Secrets:** Mevcut `GDRIVE_OAUTH_JSON` (ve kullanıyorsanız `GDRIVE_ROOT_FOLDER_ID`) gizli anahtarlarını **Attach** yapın.

### Adım 3 — Denetim ve Uzlaştırma (Hücre 1 → Hücre 7)
1. **Hücre 1–3:** Ortam, disk/bellek ön kontrolü, Drive bağlantısı ve arşiv keşfini çalıştırın (`0 B` NASA indirmesi).
2. **Hücre 4:** Bağımsız 1 MiB streaming SHA-256 denetimini çalıştırın. Süre 11 saate yaklaşırsa checkpoint kaydedilir; yeni oturumda otomatik devam eder.
3. **Hücre 5–7:** Sayaç uzlaştırması (`8193`/`8189`/`8203`), Muğla AOI kapsam/etiket QA ve çapraz afet özellik envanterini inceleyin.

### Adım 4 — Kullanıcı Onay Kapısı ve Batch Veri Seti Üretimi (Hücre 8 → Hücre 11)
1. Hücre 4–7 sonuçları tatmin ediciyse **Hücre 8** içinde `APPROVE_REAL_DATASET_PRODUCTION = True` yapın.
2. **Hücre 9–11:** Yıl/ay bölümlü Parquet/JSONL.gz veri setini, Dataset QA raporunu ve sızıntısız split manifestini `MyDrive/AFET360_Cloud_Outputs/ml_dataset/v1/` altına kaydedin.
3. **Not:** Bu notebook model eğitimi başlatmaz; nihai durum `REVIEW_REQUIRED_WITH_LIMITATIONS` olarak kalır.
