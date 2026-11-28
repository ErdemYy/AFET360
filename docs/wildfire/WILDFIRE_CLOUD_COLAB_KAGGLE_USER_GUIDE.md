# AFET360 — Google Colab ve Kaggle Adım Adım Kullanıcı Rehberi (Türkçe)

Bu rehber, teknik bilgisi sınırlı bir kullanıcının AFET360 bulut veri işleme notebook'larını **güvenli şekilde** (şifre/token sızdırmadan ve yanlışlıkla büyük indirme başlatmadan) çalıştırabilmesi için ekran sırasına göre hazırlanmıştır.

> [!IMPORTANT]
> Her iki notebook'ta da gerçek veri indirme anahtarı varsayılan olarak **KAPALIDIR** (`ENABLE_REAL_CLOUD_ACQUISITION = False`). "Tümünü Çalıştır" (`Run All`) komutuna bassanız bile yalnızca güvenli sentetik test çalışır; gerçek büyük indirme başlamaz.

---

## BÖLÜM 1 — Google Colab (Birincil Ücretsiz Seçenek)

### Adım 1: Notebook Dosyasını Google Colab'a Yükleme
1. Tarayıcınızda **https://colab.research.google.com** adresini açın ve Google hesabınızla giriş yapın.
2. Açılan pencerede **Yükle (Upload)** sekmesine tıklayın.
3. Bilgisayarınızdan `notebooks/AFET360_Wildfire_Cloud_Acquisition_Colab.ipynb` dosyasını seçin.
4. Üst menüden **Çalışma zamanı (Runtime) -> Çalışma zamanı türünü değiştir (Change runtime type)** yolunu açın ve **CPU** seçili olduğundan emin olun (GPU gerekmez).

### Adım 2: Gizli Anahtarları (Secrets) Güvenle Tanımlama
1. Sol menüdeki **Anahtar (Secrets)** simgesine tıklayın.
2. **Yeni gizli anahtar ekle (Add new secret)** düğmesine basın:
   - Ad: `EARTHDATA_TOKEN` -> Değer: NASA Earthdata token'ınız (yalnızca gerçek pilot onaylandığında gereklidir).
   - (İsteğe bağlı meteoroloji paketi için) Ad: `CDSAPI_KEY` -> Değer: Copernicus CDS anahtarınız.
3. Her anahtarın yanındaki **Notebook erişimi (Notebook access)** düğmesini açık konuma getirin.
4. **ÖNEMLİ:** Token değerlerini asla kod hücrelerinin içine yapıştırmayın.

### Adım 3: Google Drive'ı Bağlama (Checkpoint Kaybını Önlemek İçin)
1. Sol menüdeki **Dosyalar (Files)** simgesine tıklayın ve **Drive'ı bağla (Mount Drive)** düğmesine basın.
2. Çıkan izin penceresini onaylayın. Böylece oturum kapansa bile işlenmiş küçük çıktılar ve checkpoint dosyaları `/content/drive/MyDrive/AFET360_Cloud_Outputs` klasöründe güvende kalır.

### Adım 4: Hücreleri Sırayla Çalıştırma
1. **Hücre 2–5:** CPU, RAM, geçici disk ve gizli anahtar hazırlığını kontrol eder (token değerleri ekrana yazılmaz).
2. **Hücre 6–8:** Hangi paketin ve küçük shard'ın (`<= 1 GiB`, `<= 10` çift) seçildiğini gösterir (Dry-Run, 0 B indirme).
3. **Hücre 9:** Sentetik test verisiyle tüm işleme, checkpoint ve geçici dosya temizliğini çevrimdışı doğrular.
4. **Hücre 10:** Gerçek indirme koruma hücresidir. Yalnızca siz açıkça onayladığınızda ve her iki bayrağı `True` yaptığınızda pilot kilidi kontrol edilir.
5. **Hücre 13–14:** İşlenmiş küçük çıktıları (ham HDF5 olmadan) SHA-256 doğrulamalı bir **ZIP paketine** dönüştürür ve 11 güvenlik kontrolünden geçirir.

### Adım 5: Küçük ZIP Paketini Bilgisayarınıza İndirme ve İçe Aktarma
1. Google Drive'daki `AFET360_Cloud_Outputs/exports/` klasöründen küçük `.zip` dosyasını bilgisayarınıza indirin.
2. Windows PowerShell'de önce dry-run ile paketi kontrol edin:
   ```powershell
   python scripts/wildfire_cloud_acquire.py inspect-import --bundle C:\indirdiginiz\pkg-04-s001_bundle.zip
   ```
3. `DRY_RUN_VALID` sonucunu gördükten sonra (ileride gerçek pilot onaylandığında) güvenli içe aktarımı gerçekleştirin.

---

## BÖLÜM 2 — Kaggle Notebooks (İkincil Ücretsiz Seçenek — Arka Planda Çalıştırma)

### Adım 1: Hesap ve İnternet Ayarı
1. **https://www.kaggle.com** adresine giriş yapın (Internet erişimi için Kaggle hesap ayarlarından telefon doğrulaması yapılmış olmalıdır).
2. Sol menüden **Code -> New Notebook** seçin.
3. Üst menüden **File -> Import Notebook** ile `notebooks/AFET360_Wildfire_Cloud_Acquisition_Kaggle.ipynb` dosyasını yükleyin.
4. Sağdaki **Notebook Options** panelinde:
   - **Accelerator:** `None` (CPU-only, 4 CPU / ~30 GB RAM).
   - **Internet:** Gerçek pilot yapılacağı zaman `On` (sentetik test için `Off` kalabilir).

### Adım 2: Kaggle Secrets Tanımlama
1. Üst menüden **Add-ons -> Secrets** bölümünü açın.
2. **Add a new Secret** ile `EARTHDATA_TOKEN` (ve gerekirse `CDSAPI_KEY`) ekleyin ve kutucuğu işaretleyin.

### Adım 3: Çalıştırma ve Çıktıyı Alma
1. Etkileşimli olarak hücreleri sırayla çalıştırın veya **Save Version -> Save & Run All (Commit)** ile arka planda çalıştırın (12 saate kadar tarayıcı kapalıyken bile çalışır; varsayılan olarak yalnızca sentetik test çalışır).
2. İşlem bittiğinde **Output** sekmesinden `/kaggle/working/` altındaki küçük `*_kaggle_bundle.zip` dosyasını bilgisayarınıza indirin ve yukarıdaki `inspect-import` komutuyla doğrulayın.
