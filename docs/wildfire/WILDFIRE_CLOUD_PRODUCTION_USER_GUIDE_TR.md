# AFET360 — Google Colab Üretim Veri Edinim Kullanıcı Rehberi (TR)

## Minimum Adımlar (Kod Yazmadan)

1. **Google Drive Kaynak Paket Güncellemesi:**
   - Yerel bilgisayardan şu iki dosyayı Google Drive içindeki `MyDrive/AFET360_Cloud_Outputs/source_bundle/` klasörüne sürükleyip bırakın (eskilerinin üzerine yazın):
     - `AFET360_Cloud_Pilot_Source_Bundle.zip`
     - `AFET360_Cloud_Pilot_Source_Bundle.zip.sha256`
2. **Colab Secrets Kontrolü:**
   - Yeni NASA Earthdata Login token'ınızın Colab sol menü **Secrets** bölümünde `EARTHDATA_TOKEN` adıyla kayıtlı ve **Notebook access**'in açık olduğundan emin olun.
3. **Notebook Açma ve Güvenli Kurulum (`Ctrl+F9`):**
   - `notebooks/AFET360_Wildfire_Production_Acquisition_Colab.ipynb` dosyasını Google Colab'da açın ve **Runtime → Run all (`Ctrl+F9`)** çalıştırın.
   - Hücre 2 kaynak paketin SHA-256 özetini doğrular, bağımlılıkları kurar, Muğla AOI v1'i doğrular ve `progress_summary.json` üzerinden kalan envanteri gösterir (`0 B` gerçek indirme).
4. **Kontrollü 5 GiB Validation veya Üretim Oturumu Başlatma:**
   - **Hücre 3** form panelinde: `SOURCE_TYPE = viirs_coverage`, `PACKAGE_ID = pkg-04`, `SESSION_TRANSFER_LIMIT_GIB = 5_GIB_VALIDATION`, `SESSION_MAX_PAIRS = 30`, `SESSION_MAX_MINUTES = 30`, `PROGRESSION_SCOPE = SINGLE_PACKAGE` seçin.
   - Hazır olduğunuzda `APPROVE_REAL_PRODUCTION_SESSION = True` işaretleyip **Hücre 3 → Hücre 4 → Hücre 5** sırasıyla çalıştırın.
   - İlk ulaşılan sınırda (5 GiB, 30 çift veya 30 dk) oturum güvenle durur; tamamlanan 5 pilot çifti yeniden indirilmez ve Hücre 5 doğrulanmış ZIP + `.sha256` paketini Google Drive'a kaydeder.
5. **Kesinti Sonrası Devam (Resume):**
   - Colab oturumu koparsa yalnızca tekrar açıp Hücre 2 + Hücre 3 (`RESUME_EXISTING = True`) + Hücre 4 çalıştırmanız yeterlidir; sistem Google Drive checkpoint'inden kaldığı yerden devam eder.
