# AFET360 — Google Colab Sıfır-Kodlama Kontrollü Gerçek VIIRS Pilot Kullanıcı Kılavuzu

**Durum:** `READY_FOR_USER_EXECUTION` (`WF-4A-CLOUD-PREP: ACCEPTED / CLOSED`, `WF-4A-CLOUD-PILOT-ENABLEMENT: REVIEW_REQUIRED`)  
**Gerçek Pilot Kapsamı:** Yalnızca `pkg-04` (`2021-05-01`, 5 adet doğrulanmış NASA VIIRS çifti, beklenen ~867.87 MiB, sert üst sınır `<= 1 GiB`, `<= 15 dk`, tek worker, CPU-only).  
**Güvenlik Garantisi:** `Run All` güvenlidir (`ENABLE_REAL_CLOUD_PILOT = False` ve `ENABLE_REAL_CLOUD_ACQUISITION = False` varsayılandır). Sınırsız toplu veri edinimi ve gerçek yerel arşive (`.local/research/wildfire/`) doğrudan yazım **ENGELLİDİR**.

---

## 1. Ön Gereksinimler

1. **Google Hesabı ve Google Drive:** Çıktıların ve checkpoint dosyasının oturum kopmalarında korunması için Google Drive (`MyDrive/AFET360_Cloud_Outputs/real_pilot/`).
   - **Önemli Not:** Google AI Pro aboneliği otomatik olarak Colab Pro/Pro+ olarak varsayılmaz. Notebook'un **Hücre 2** adımı gerçek CPU, RAM ve disk kaynaklarını kendisi ölçer.
2. **NASA Earthdata Token (`EARTHDATA_TOKEN`):** NASA Earthdata Login hesabınızdan üretilmiş Bearer token (asla notebook koduna, `.env` dosyasına veya ZIP paketine yazmayın).
3. **Hazır Yerel Dosyalar (Git'e eklenmeyen yerel kaynak paketi dahil):**
   - **Notebook:** `notebooks/AFET360_Wildfire_Cloud_Acquisition_Colab.ipynb`
   - **Kaynak Paketi (ZIP):** `.local/cloud_pilot_release/AFET360_Cloud_Pilot_Source_Bundle.zip`
   - **Doğrulama Özeti (SHA-256):** `.local/cloud_pilot_release/AFET360_Cloud_Pilot_Source_Bundle.zip.sha256`

---

## 2. Adım Adım Sıfır-Kodlama Google Colab Akışı

Kullanıcı hiçbir Python kodu yazmaz; yalnızca aşağıdaki sırayı izler:

### Adım A — Notebook Yükleme
1. Tarayıcıda [https://colab.research.google.com](https://colab.research.google.com) adresini açın.
2. **File → Upload notebook** menüsünden `notebooks/AFET360_Wildfire_Cloud_Acquisition_Colab.ipynb` dosyasını yükleyin.
3. **Runtime → Change runtime type** bölümünde **CPU** seçili olsun (GPU gerekli değildir; pilot CPU-only çalışır).

### Adım B — `EARTHDATA_TOKEN` Sırrını Colab Secrets'a Ekleme
1. Sol kenar çubuğundaki **Secrets (anahtar simgesi)** sekmesini açın.
2. **Add new secret** düğmesine tıklayın:
   - **Name:** `EARTHDATA_TOKEN`
   - **Value:** NASA Earthdata Bearer token değeriniz
3. **Notebook access** anahtarını **AÇIK** konuma getirin.

### Adım C — Güvenli Ön-Kontrol Hücrelerini Çalıştırma (Hücre 2 → Hücre 9)
Hücreleri sırayla çalıştırın:
- **Hücre 2:** Gerçek Colab CPU/RAM/disk kaynaklarını ölçer.
- **Hücre 3:** Google Drive'ı bağlar ve `MyDrive/AFET360_Cloud_Outputs/real_pilot/` ile `synthetic_smoke/` dizinlerini oluşturur.
- **Hücre 4:** Dosya yükleme penceresi açılır. Yerel bilgisayarınızdan **`AFET360_Cloud_Pilot_Source_Bundle.zip`** ve **`AFET360_Cloud_Pilot_Source_Bundle.zip.sha256`** dosyalarını **ikisini birden (zorunlu)** seçip yükleyin. Eksik veya uyuşmayan `.sha256` dosyasında gerçek pilot fail-closed engellenir; hücre path containment, symlink, duplicate entry ve boyut/oran denetimleriyle güvenli açar.
- **Hücre 5:** Minimal bilimsel paketleri (`h5py`, `httpx`, `pydantic`, `pyproj`, `shapely`, `numpy`, `psutil`) kurar ve Muğla AOI v1 (229 primary / 813 sensitivity, `EPSG:32635`) referansını doğrular.
- **Hücre 6:** `EARTHDATA_TOKEN` varlığını doğrular (**token değerini asla ekrana yazdırmaz**).
- **Hücre 7:** `pkg-04-pilot-s001.json` planını (5 gerçek VIIRS çifti, ~867.87 MiB) **0 B transfer** ile özetler.
- **Hücre 8:** İzole `synthetic_smoke/` dizininde **0 B gerçek transfer** ile sentetik smoke testi çalıştırır.
- **Hücre 9:** 8/8 **Readiness Gate** ön-kontrol raporunu yazdırır. Tüm maddeler `true` ise gerçek pilota hazırsınız.

### Adım D — Kontrollü Gerçek Pilotu Onaylama ve Çalıştırma (Hücre 10 → Hücre 16)
1. **Hücre 10** içinde yalnızca aşağıdaki satırı `True` yapın:
   ```python
   ENABLE_REAL_CLOUD_PILOT = True
   ```
   (`ENABLE_REAL_CLOUD_ACQUISITION = False` satırına dokunmayın; toplu edinim daima kapalı kalır.)
2. **Hücre 11:** 5 gerçek NASA VIIRS çiftini tek tek indirir, Muğla 229/813 EPSG:32635 ızgarasına işler, atomik checkpoint yazar, **doğrulama sonrası ham HDF5/NetCDF geçici dosyalarını siler** ve gizli-bilgisiz canlı ilerleme gösterir.
   - Bağlantı koparsa yeniden bağlanıp Hücre 2–7 ve 10 (`True`) sonrası **Hücre 12 (Resume)** ile kaldığınız yerden güvenle devam edebilirsiniz. Kümülatif `1 GiB` sayacı sıfırlanmaz.
3. **Hücre 13:** İşlenmiş bilimsel çıktıları (`data_origin=observed`, 229/813 hücre sayıları, 9 kapsama metriği) doğrular.
4. **Hücre 14:** `AFET360_Real_Pilot_pkg-04-pilot-s001.zip` ve `.sha256` paketini üretir ve sertleştirilmiş güvenlik öz-denetiminden geçirir (0 ham HDF5/NetCDF, 0 sır).
5. **Hücre 15:** Paketi Google Drive'a (`MyDrive/AFET360_Cloud_Outputs/exported_bundles/`) kalıcı kaydeder ve tarayıcıdan indirmenizi başlatır.
6. **Hücre 16:** Gerçek ölçülen pilot benchmark özetini (indirme hızı, işleme süresi, pik RAM, geçici disk, yeniden deneme ve bütçe kullanımı — tam arşiv ETA iddiası **olmadan**) yazdırır.

---

## 3. Yerel Bilgisayarda Karantina Doğrulama Komutu

İndirdiğiniz `AFET360_Real_Pilot_pkg-04-pilot-s001.zip` paketini yerel bilgisayarınızda gerçek arşive dokunmadan **izole karantina** doğrulamasından geçirmek için PowerShell'de şu komutu çalıştırın:

```powershell
python scripts/wildfire_cloud_acquire.py inspect-import `
  --bundle "C:\Users\Erdem\Downloads\AFET360_Real_Pilot_pkg-04-pilot-s001.zip" `
  --target-dir ".local/cloud_prep/real_pilot_quarantine"
```

- Bu komut **salt-okunur dry-run** çalışır, 9 güvenlik/bilimsel/SHA-256/grid/bütçe kontrolünü doğrular ve `.local/research/wildfire/` dizinine **asla yazmaz**.
- İzole karantina dizinine kopyalamak için (yalnızca dry-run başarılı olduktan sonra) `import-bundle --commit` kullanılabilir; bu yine gerçek yerel arşive dokunmaz.

---

## 4. Kaggle Alternatifi Notu

Kaggle Notebook (`notebooks/AFET360_Wildfire_Cloud_Acquisition_Kaggle.ipynb`) sentetik doğrulama ve yedek çalışma ortamı olarak korunmaktadır. Birincil kontrollü gerçek pilot akışı yukarıdaki **Google Colab** notebook'u üzerinden yürütülür.
