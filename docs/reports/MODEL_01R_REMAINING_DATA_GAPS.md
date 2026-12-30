# AFET360 — MODEL-01R Kalan Veri Açıkları ve Edinim Maliyeti Raporu

**Tarih:** 30 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (PR #73)

---

## 1. Kritik Ortak Altyapı Açıkları (Kısmen Tamamlananlar)

| Veri Açığı | Mevcut Gerçek Durum | Kalan Miktar | Tahmini Transfer / Maliyet | Onay / Koşul |
| --- | --- | --- | ---: | --- |
| **Ulusal Günlük ERA5 (`1991–2025`)** | `3/3` smoke + **`2/105`** ulusal (`era5_tr_tmax_1991`, `era5_tr_tmin_1991`) `VERIFIED_COMPLETE`; `1/105` (`era5_tr_prcp_1991`) CDS `QUEUED` | `103` yıllık paket (`~1,5 MiB/paket`) | **`~155 MiB`** *(mevcut `1,25 GiB` MET-3 bütçesinde `1,18 GiB` kalan alanın içinde)* | Yeni bütçe gerekmez; ECMWF CDS seri kuyruk süresi (önerilen: bağımsız Colab notebook veya resumable local CLI) |
| **Ulusal Copernicus DEM GLO-30 (`DEM-BATCH-4`)** | **`106 / 118`** (`%89,83`) doğrulandı (`65/81` il tam, `14` kısmi, `2` eksik: Ardahan, Iğdır) | **`12`** pafta (`N37E040..42`, `N38E040/44`, `N39E043/44`, `N40E042..44`, `N41E042/43`) | **`~0,45–0,50 GiB`** (`~40 MiB/pafta`) | Kesin `1,6 GiB` tavanı dolduğu için durduruldu; tamamlamak için ayrı kullanıcı bütçe onayı gerekir |
| **WF-DATASET-R3 Google Drive Bağımsız Doğrulaması** | Kullanıcı Kaggle çıktısı kaydedildi (`227.168` örnek, `36/36` partisyon) | Drive Parquet/manifest SHA-256 doğrulaması | `0 B` ham VIIRS (yalnız türetilmiş manifest/tablo kontrolü) | Kullanıcı onayı ve Drive erişimi ile MODEL-02 öncesi denetim |

---

## 2. Afet Bazlı Bilimsel ve Lisans Veri Açıkları

| Afet | Eksik Kritik Veri | Neden Gerekli? | Erişim / Lisans Durumu | Tahmini Hacim |
| --- | --- | --- | --- | --- |
| **Orman Yangını** | VCI / VHI uydu bitki stresi & çok yıllı operasyonel NWP | Muğla pilot özellik tamlığı ve strict-as-of tahmin | NASA/Planetary Computer + NWP (ayrı onay) | `~200–500 MiB` |
| **Orman Yangını** | Ulusal 81 il VIIRS etiketleme + OGM yakıt/orman envanteri | `WF-P2/P3` ulusal kapsam ve yayılım | OGM lisans/izin gerekli | `>2 GiB` |
| **Meteoroloji** | `71` il çok yıllı NOAA ISD + çok mevsimli GEFS/ECMWF reforecast | `MET-P2` topluluk kalibrasyonu (EMOS/NGR) | Açık (ayrı kullanıcı transfer onayı gerekir; yeni GFS=`0 B`) | `~1–3 GiB` |
| **Kuraklık** | C3S SEAS5 / SEAS5.1 mevsimsel hindcast + TÜİK 81 il + DSİ akım | `DR-P2` mevsimsel tahmin & `DR-P4` etki doğrulaması | CDS (ayrı onay) + TÜİK/DSİ lisans | `~0,5–1,5 GiB` |
| **Sel ve Taşkın** | CEMS EMSR taşkın poligonları + DSİ hidrometri + GloFAS v4 + kent LiDAR DTM | `FL-P1` etiketleme, `FL-P2` akım, `FL-P3` 2B kent hidrodinamiği | CEMS açık; DSİ lisans; GloFAS EWDS ayrı onay; LiDAR DTM kısıtlı | `~0,5–5+ GiB` |
| **Heyelan** | AFAD / MTA ulusal heyelan envanteri + ulusal litoloji + saatlik yağış | `LS-P2/P3` 80 il genişletmesi ve I-D eşiği | Kurumsal lisans/izin gerekli | `~100–500 MiB` |
| **Çığ** | AFAD TABB / MGM çığ envanteri & gözlemlenmiş ayak izleri + kar profili | `AV-P2/P3` denetimli ML ve dinamik akma kalibrasyonu | Kurumsal lisans/izin gerekli | `~50–200 MiB` |
| **Tsunami** | Yüksek çözünürlüklü (`<5 m`) kıyı DTM + yakın kıyı batimetrisi + dikey datum dönüşüm gridi | `TS-P3` kıyı su basması (inundation) doğrulaması | Kurumsal / hidrografik izin gerekli | `~1–10+ GiB` |
| **Ortak Hidroloji** | Hidrolojik olarak koşullandırılmış çok-paftalı havza mozaiği (tam D8/D-inf akış birikimi & HAND) | Pafta-yerel `TWI_local` proxy yerine havza ölçeğinde gerçek HAND/akış birikimi | Mevcut `106` (veya `118`) DEM üzerine sonraki işlem fazı | `0 B` ek ağ (hesaplama) |
