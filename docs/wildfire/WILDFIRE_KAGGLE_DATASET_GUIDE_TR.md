# AFET360 — Kaggle CPU-Only Bilimsel Arşiv Denetimi ve ML Veri Seti Hazırlama Kılavuzu (TR — WF-ARCHIVE-R + WF-DATASET-R)

Bu kılavuz, Google Drive üzerinde tamamlanmış 8.189 çiftlik VIIRS arşivini **0 B ham NASA yeniden indirmesiyle** bağımsız streaming SHA-256 doğrulamasından geçirmek, PR #9 şema adaptörleriyle sayaçları (`8193` / `8189` / `8203`) kesin `pair_key` küme farkıyla uzlaştırmak ve `MyDrive/AFET360_Cloud_Outputs/ml_dataset/v1/` altında sızıntısız Parquet/JSONL.gz ML veri seti ile gerçek QA + split raporları üretmek için hazırlanmıştır.

## 1. Teslim Edilen Dosyalar ve Sabit Sürüm Özeti

- **Kaggle Notebook:** `notebooks/AFET360_Wildfire_Scientific_Archive_And_Dataset_Kaggle.ipynb` (11 kod hücresi, tamamı çalışır üretim kodu)
- **Kaynak Paket Üretici & Doğrulayıcı:** `scripts/wildfire_archive_dataset.py` (`build-bundle`, `verify-bundle`, `inventory`, `products`)
- **Yerel Kaynak Paketi:** `.local/wildfire_dataset_release/AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip` ve `.sha256`
- **Sabit Sürüm Bundle SHA-256:** `49678f5a3af1e9c08f582e2a7f9f73ff9c524107ff0c3a8f456b3ea75f80a67a`
- **Sabitlenmiş Bağımlılıklar (`requirements_kaggle_dataset.txt`):** `httpx==0.28.1`, `pydantic==2.12.5`, `pyarrow==19.0.1`

## 2. Güvenlik, Güvenilirlik ve Arşiv Koruma Kuralları

1. **Orijinal Arşiv Salt Okunurdur:** `MyDrive/AFET360_Cloud_Outputs/production/` klasöründe hiçbir dosya silinmez, taşınmaz, yeniden adlandırılmaz veya değiştirilmez.
2. **Yalnız Sürümlü Çıktı Alanı:** Tüm yeni çıktılar yalnızca `MyDrive/AFET360_Cloud_Outputs/ml_dataset/v1/{checkpoints,batches,reports}/` altına yazılır; yükleme sonrası yerel ve uzak SHA-256 ile bayt uzunluğu doğrulanır ve geçici dosyalar temizlenir.
3. **Ham VIIRS Yeniden İndirme = 0 B:** Kaggle Secrets içinde `EARTHDATA_TOKEN` takılı olsa bile NASA Earthdata bağlantısı kod düzeyinde kalıcı olarak engellenmiştir.
4. **OAuth ve Ağ Güvenilirliği:** OAuth token uç noktası yalnızca Google HTTPS izin listesine (`oauth2.googleapis.com`, `accounts.google.com`) kısıtlıdır. Streaming GET sırasında HTTP 401 token yenileme, HTTP 429/5xx için sınırlı üstel geri çekilme + `Retry-After` ve ağ kesintisi sonrası `Range` ile güvenli devam uygulanır. Gizli değerler log/hata çıktılarında maskelenir.
5. **Güvenli Kaynak Paketi Açma:** Notebook Hücre 2, kaynak paketi ZIP dosyasını sabit sürüm SHA-256 ile doğrular; zip-slip, sembolik bağ, aşırı sıkıştırma oranı ve boyut aşımını fail-closed reddeder.
6. **Oturumlar Arası Gerçek Resume ve Tek Oturum Lease:** Sürümlü checkpoint dosyaları (`checkpoint_v0001.json`, ...) ve atomik işaretçi (`checkpoint_latest.json`) Google Drive `ml_dataset/v1/checkpoints/` altında saklanır. `manifest_fingerprint` veya `source_bundle_sha256` uyuşmazlığında eski checkpoint'e sessiz güvenilmez. `active_session_lease.json` eşzamanlı iki oturumu engeller.

## 3. Adım Adım Çalıştırma Talimatı

### Adım 1 — Kaynak Paketi Google Drive'a Yükleme (Tek Seferlik)
Aşağıdaki iki dosyayı `MyDrive/AFET360_Cloud_Outputs/source_bundle/` klasörüne yükleyin (eski sürüm varsa güncelleyin; aynı klasörde çift dosya bırakmayın):
- `AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip`
- `AFET360_Wildfire_Archive_Dataset_Source_Bundle.zip.sha256`

### Adım 2 — Kaggle Notebook Kurulumu
1. Kaggle → **New Notebook** → **File → Import Notebook** ile `notebooks/AFET360_Wildfire_Scientific_Archive_And_Dataset_Kaggle.ipynb` dosyasını içe aktarın.
2. Sağ panel ayarları:
   - **Visibility:** `Private`
   - **Accelerator:** `None` (CPU-only)
   - **Internet:** `On`
   - **Add-ons → Secrets:** Mevcut `GDRIVE_OAUTH_JSON` (ve kullanıyorsanız `GDRIVE_ROOT_FOLDER_ID`) gizli anahtarlarını **Attach** yapın.

### Adım 3 — Keşif, Denetim, Uzlaştırma ve Kapsam (Hücre 1 → Hücre 7)
1. **Hücre 1–2:** Ortam, disk/bellek ön kontrolü, sabit SHA-256 ile güvenli kaynak paketi açma ve Drive bağlantısı (`0 B` NASA indirmesi).
2. **Hücre 3:** PR #9 şema adaptörleriyle (`production_ledger.json`, `PAIR_COMMITTED` olaylı `commit_journal.jsonl`, `*_inventory.json`, `progress_summary.json`, duplicate-korumalı `processed/`) arşiv keşfi, manifest parmak izi, oturum lease alımı ve Drive checkpoint yüklemesi.
3. **Hücre 4:** Bağımsız 1 MiB streaming SHA-256 denetimi (Drive metadata hash, bayt uzunluğu, 32 MiB JSON tavanı, batch'ler arası duplicate ve uzak dosya çakışma kontrolü). Süre 11 saate (`39.600 s`) yaklaşırsa Drive checkpoint yayınlanır; yeni oturumda kaldığı yerden devam eder.
4. **Hücre 5:** `8193` / `8189` / `8203` sayaçlarının gerçek kümeler üzerinden `pair_key` uzlaştırması.
5. **Hücre 6–7:** Gerçek gözlemlerden hesaplanan Muğla AOI v1 coğrafi kapsamı (tanımlı, en az 1 geçerli gözlemli, yangın tespit edilen, geçerli-yangınsız, eksik/yetersiz hücre sayıları ayrı ayrı; ulusal kapsam = `false`) ve çapraz afet değişken envanteri.

### Adım 4 — Kullanıcı Onay Kapısı, Batch Parquet Üretimi ve Dataset QA (Hücre 8 → Hücre 11)
1. Hücre 4–7 sonuçları ve kesin `pair_key` küme eşitliği doğrulandıktan sonra **Hücre 8** içinde `APPROVE_REAL_DATASET_PRODUCTION = True` yapın.
2. **Hücre 9:** Doğrulanmış coverage JSON dosyalarından hücre bazlı 7-durumlu etiketleme, bağımsız olay kümeleme, eksik özellikleri uydurmadan mevcut özellik arşivleriyle eşleştirme, yıl/ay bölümlü Parquet + JSONL.gz üretimi, SHA-256 doğrulamalı yükleme (`ml_dataset/v1/batches/`) ve geçici dosya temizliği. Veri seti bilimsel olarak üretilemiyorsa `MODEL_DATA_INSUFFICIENT` ile durur.
3. **Hücre 10:** Gerçek üretilmiş Parquet verisi üzerinden Dataset QA raporu (pozitif, geçerli negatif, bilinmeyen/hariç, bağımsız olay, zamansal/mekânsal kapsam, özellik eksikliği, duplicate, QC reddi) ve kronolojik + 72s embargo + olay-gruplu + mekânsal holdout split manifesti (SHA-256).
4. **Hücre 11:** Tüm kalıcı denetim, uzlaştırma, kapsam, QA ve özet artifact'larını `ml_dataset/v1/reports/` altına yükler ve oturum lease'ini serbest bırakır. **Model eğitimi bu notebook'ta yapılmaz.**
