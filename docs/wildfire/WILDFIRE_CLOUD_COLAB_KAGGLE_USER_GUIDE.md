# AFET360 — Google Colab Tek-Tıkla (Drive-First) Kontrollü Gerçek VIIRS Pilot Kullanıcı Kılavuzu

**Durum:** `READY_FOR_USER_EXECUTION` (`WF-4A-CLOUD-PREP: ACCEPTED / CLOSED`, `WF-4A-CLOUD-PILOT-ENABLEMENT: REVIEW_REQUIRED`)  
**Gerçek Pilot Kapsamı:** Yalnızca `pkg-04` (`2021-05-01`, 5 doğrulanmış NASA VIIRS çifti, ~867,87 MiB, sert sınırlar `<= 1 GiB`, `<= 900 sn`, tek worker, CPU-only, `<= 2 GiB` RAM).  
**Takılma Koruması:** Tarayıcıda takılabilen `google.colab.files.upload()` tamamen kaldırıldı. Kaynak paket **Google Drive** üzerinden otomatik bulunur ve tüm güvenli kurulum/ön-kontrol **tek bir hücrede (Hücre 2)** `Ctrl+F9` (`Run all`) ile çalışır.

---

## 1. Yalnızca 3 Manuel Adım (Sıfır Python Kodlaması)

### Adım 1 — Kaynak Paketi Google Drive'a Bir Kez Yükleyin
Tarayıcıda Google Drive (`https://drive.google.com`) içinde **`AFET360_Cloud_Outputs/source_bundle/`** klasörünü açın ve şu **iki dosyayı birden (ikisi de zorunlu)** sürükleyip bırakın:
- `C:\Users\Erdem\Documents\AFET360-CloudAcquisition\.local\cloud_pilot_release\AFET360_Cloud_Pilot_Source_Bundle.zip`
- `C:\Users\Erdem\Documents\AFET360-CloudAcquisition\.local\cloud_pilot_release\AFET360_Cloud_Pilot_Source_Bundle.zip.sha256`

*(Bu adım yalnızca bir kez yapılır; Colab oturumu kopsa bile dosyalar Drive'da kalır.)*

### Adım 2 — Notebook'u Açın ve `EARTHDATA_TOKEN` Ekleyin
1. [https://colab.research.google.com](https://colab.research.google.com) → **File → Upload notebook** → `C:\Users\Erdem\Documents\AFET360-CloudAcquisition\notebooks\AFET360_Wildfire_Cloud_Acquisition_Colab.ipynb`.
2. Sol kenar çubuğundaki **Secrets (anahtar simgesi)** bölümüne `EARTHDATA_TOKEN` (ana AFET360 `.env` dosyanızdaki NASA Earthdata Bearer token) ekleyin ve **Notebook access** anahtarını açın.
   - *İsteğe bağlı alternatif:* Token'ı yalnızca kendi özel Google Drive'ınızda `MyDrive/AFET360_Secrets/earthdata_token.txt` (`EARTHDATA_TOKEN=...` biçiminde) tutarsanız Hücre 2 bunu otomatik ve ekrana yazdırmadan okur. Token asla Git'e, notebook koduna veya ZIP paketlerine yazılmaz.

### Adım 3 — Tek Tıkla Çalıştırın (`Ctrl+F9` / Run all)
1. **Runtime → Run all (`Ctrl+F9`)** tıklayın.
   - **Hücre 2** otomatik olarak donanım ölçümü, Google Drive bağlantısı, zorunlu `.sha256` + sertleştirilmiş ZIP doğrulaması, minimal `pip` kurulumu, Muğla AOI v1 doğrulaması, `EARTHDATA_TOKEN` kontrolü, Dry-Run (`0 B`), Sentetik Smoke Test (`0 B`) ve 8/8 Readiness Gate raporunu tek seferde tamamlar.
   - **Hücre 3** varsayılan olarak `ENABLE_REAL_CLOUD_PILOT = False` olduğu için gerçek NASA indirmesi otomatik başlamaz (`Run all` güvenlidir).
2. Ön-kontrol raporu `"ready": true` verdiğinde **Hücre 3** içinde yalnızca `ENABLE_REAL_CLOUD_PILOT = True` yapıp **Hücre 4**'ü çalıştırın.
   - Hücre 4 tek seferde: 5 gerçek VIIRS çiftini indirir/işler (kesinti olursa tekrar çalıştırdığınızda kümülatif 1 GiB bütçeyi sıfırlamadan otomatik devam eder), ham HDF5 geçici dosyalarını siler, doğrulanmış `AFET360_Real_Pilot_pkg-04-pilot-s001.zip` + `.sha256` paketini Google Drive'a (`MyDrive/AFET360_Cloud_Outputs/exported_bundles/`) kaydeder ve benchmark özetini yazdırır.
3. *(İsteğe bağlı)* **Hücre 5** paketi tarayıcıdan yerel bilgisayarınıza indirir.

---

## 2. Yerel Karantina Doğrulama Komutu

```powershell
python scripts/wildfire_cloud_acquire.py inspect-import `
  --bundle "C:\Users\Erdem\Downloads\AFET360_Real_Pilot_pkg-04-pilot-s001.zip" `
  --target-dir ".local/cloud_prep/real_pilot_quarantine"
```

Gerçek yerel arşive (`.local/research/wildfire/`) yazım kalıcı olarak engellidir.

---

## 3. Alternatif Bulut Ortamları (Colab Yavaş/Yetersiz Kalırsa)

1. **Kaggle Notebook (Önerilen İlk Alternatif):**
   - **Artıları:** 9 saatlik kesintisiz arka plan çalışması (`Save & Run All (Commit)`), ücretsiz 4 vCPU / 30 GB RAM, Kaggle Secrets ile güvenli `EARTHDATA_TOKEN`, kaynak paketi özel Kaggle Dataset olarak tek seferde bağlama (sıfır tarayıcı upload takılması), 20 GB kalıcı `/kaggle/working/` çıktısı.
   - **Eksileri:** Çıktı ZIP'i her çalıştırma sonunda Kaggle Output'tan indirilir; 12 saatlik/haftalık CPU kota takibi gerekir.
2. **NASA Data-Proximate Computing (AWS `us-west-2` — Earthdata Cloud / Openscapes / MAAP):**
   - **Artıları:** NASA LPDAAC / LAADS DAAC S3 kovaları `us-west-2` bölgesinde olduğundan `1,27 TiB` çok yıllı VIIRS verisi dış internet egress'i olmadan çok yüksek bant genişliğiyle (`> 100 MiB/s`) doğrudan işlenebilir; uzun vadeli 26 paketlik VIIRS tam sezon işleme için en verimli mimaridir.
   - **Eksileri:** Kurumsal/akademik erişim veya AWS hesabı gerektirir; mevcut kontrollü 5 çiftlik pilot için gerekli değildir.
