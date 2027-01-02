# AFET360 — MODEL-03 Ulusal Genişleme ve Veri Yeterliliği Planı

- **Tarih:** 1 Ocak 2027
- **Durum:** **`PLANNING_ONLY_NO_EXECUTION`** *(Açık kullanıcı onayı olmadan yeni model eğitimi veya büyük harici veri edinimi başlatılmaz.)*

---

## 1. Kuraklık (`DR`) — 81 İl ve 115 Havza Ulusal Genişleme Fizibilitesi (Yüksek Öncelik · `0 B` Yeni İndirme)

Mevcut yerel `DR-2R..DR-10` arşivleri salt okunur denetlenmiştir:

- **Mevcut Doğrulanmış Ulusal Girdiler (`0 B` ek indirme):**
  - `DR-2R` (`era5_land_turkiye_spi_v2_repaired_1989_2025.npz`): `8.258` kara hücresi, `444` ay (`1989–2025`), **SPI-1/3/6/9/12/24**, `81` il + `115` HydroBASINS L6 havzası (%100 ulusal kapsama).
  - `DR-3R` (`drought3r_regional_spei_timeseries.npz` + `era5_land_spei_fao56_approx_1991_2020_v1_params.npz`): **SPEI-1/3/6/12/24** (`81` il + `115` havza).
  - `DR-4R` (`drought4r_regional_ssmi_timeseries.npz` + `era5_land_ssmi_l1_surface_1991_2020_v2_params.npz`): **SSMI** yüzey/kök bölgesi toprak nemi (`81` il + `115` havza).
  - `DR-7R` (`drought7r_sri_full_spatial_v3_1989_2025.npz`): **SRI** akış indeksi (`8.258` hücre, `81` il + `115` havza).
- **Genişleme Mimarisi (`DR-P2` Ulusal Bölgesel Kuraklık Paketleri):**
  - Mevcut ulusal ortalama `DR-P1` (`dr-p1-20261230T113914Z-a872cc2f`) değiştirilmeden korunur.
  - Her biri ayrı zaman serisi olarak **`81` il + `115` havza = `196` coğrafi birim × `4` indeks (`SPI-3/6`, `SPEI-3/6`, `SSMI`, `SRI`) × `4` vade (`1, 2, 3, 6` ay)** modellenebilir.
- **Zorunlu Bilimsel Sızıntı & Doğrulama Kuralları:**
  - **Eğitim-Dönemine Özel İndeks Fit'i:** Mevcut `1991–2020` sabit referanslı indeksler ile **`1991–2015` eğitim-only fit edilmiş** Gamma/Log-Logistic/Empirical indeksler kesinlikle ayrı raporlanmalıdır (aksi hâlde `2016–2020` doğrulama dağılım bilgisi eğitim dönemine sızar).
  - **Kronolojik Embargo:** `k` aylık birikim penceresi ve `L` aylık tahmin vadesi için `embargo >= max(L, k - 1)` ay zorunludur.
  - **Bağımsız Test İzolasyonu:** `2021–2025` bağımsız test dönemi model seçimi veya hiperparametre ayarı için asla tekrar kullanılmaz; tüm deney/ayarlama `1991–2015` (train) ve `2016–2020` (val) içinde kalır.

---

## 2. Sel ve Taşkın (`FL-P1..P4`) — Gerçek Veri Açığını Kapatma Planı

Mevcut `FL-3R` denetiminde `5/5` engelleyici kriter başarısızdır. Ulusal genişleme için aşamalı ve lisans-ayrımlı kaynak planı:

| Hedef Ürün | Öncelikli Açık / İzinli Kaynak | Kısıtlı Kurumsal Kaynak (Ayrı İzin Kapısı) | Bilimsel Sınır |
| --- | --- | --- | --- |
| **`FL-P3` Akım / Debi** | **Copernicus EWDS GloFAS v4 Tarihsel Akım (`CC-BY-4.0`)** | **DSİ Akım Gözlem İstasyonları (AGİ)** *(kurumsal protokol zorunlu)* | **GloFAS hidrolojik model çıktısıdır; gerçek istasyon (AGİ) ölçümü olarak sunulamaz.** |
| **`FL-P1 / FL-P2` Olay & Duyarlılık** | **Copernicus EMS Rapid Mapping** doğrulanabilir taşkın ayak izleri + **lisansı netleştirilmiş açık tarihsel envanter** + tamamlanan **`105/105` günlük ERA5** | **AFAD / DSİ resmî taşkın olay ve zarar envanteri** *(kurumsal izin zorunlu)* | Gözlem kapsamı kanıtlanmayan havzalar negatif etiketlenmez; `61` DFO kaydı lisans belirsizliği çözülmeden üretime alınmaz. |
| **`FL-P4` Fiziksel Su Basması** | Yalnızca kavramsal HAND/TWI pilot araştırması (GLO-30 30 m DSM) | **HGM / Belediye çıplak zemin LiDAR DTM + nehir kesitleri** | GLO-30 30 m DSM ile kentsel su basması simülasyonu yapılamaz. |

---

## 3. Diğer Afetlerin Ulusal Genişleme Fizibilitesi ve Veri Açıkları

| Afet | Mevcut Kapsam | Ulusal Genişleme Fizibilitesi | Açık Kaynak İhtiyacı | Kısıtlı Kaynak İhtiyacı | Gerçek Bağımsız Doğrulama Seti |
| --- | --- | --- | --- | --- | --- |
| **Orman Yangını (`WF`)** | Muğla pilot AOI (`439` olay) | **Orta–Yüksek** (Akdeniz/Ege 8–12 yüksek riskli il → ulusal) | MODIS/Sentinel-2 VCI/VHI, tamamlanan `105/105` ERA5, GFS/ECMWF prospektif NWP | **OGM resmî yanmış alan poligonları** | Muğla dışı bağımsız coğrafi test illeri (örn. Antalya, İzmir, Çanakkale, Hatay) |
| **Deprem (`EQ`)** | Ege & Muğla açıkları (`6` artçı kohortu) | **Yüksek** (KAFZ, DAFZ, Batı Anadolu ulusal katalog — yerel/açık kaynak ayrımıyla) | AFAD + USGS ulusal açık katalog (`CC-BY`/Public Domain; ISC hariç tutulursa bulut uyumlu) | KOERI / ISC yeniden dağıtım izni | 2023 Kahramanmaraş & tarihsel büyük anaşok artçı dizileri (kronolojik ileri pencere) |
| **Heyelan (`LS`)** | Rize pilotu (`43` pozitif yamaç birimi, `5` pozitif `5 km` blok) | **Düşük–Orta** (Doğu Karadeniz → ulusal envanter olmadan imkânsız) | Açık uydu tabanlı (Sentinel-1/2) çok-bölge heyelan envanterleri, mevcut `114/118` GLO-30 | **MTA & AFAD Ulusal Heyelan Envanteri** | Rize dışı bağımsız iller (Artvin, Trabzon, Giresun, Bartın, Kastamonu) |
| **Tsunami (`TS`)** | Ege / Doğu Akdeniz açık deniz (`2017`, `2020`) | **Orta (Açık Deniz)** / **Düşük (Kıyı Inundation)** | EMODnet 2024 yüksek çözünürlüklü batimetri + IOC/NOAA mareograf zaman serileri | **SHOD kıyı batimetrisi + HGM kıyı DTM** (dikey datum uzlaştırmalı) | Marmara / Doğu Akdeniz çoklu mareograf gözlem setleri |
| **Çığ (`AV`)** | 6 dağlık pilot (`643` PRA, `0/11` eğitilebilir olay) | **Düşük** (`114/118` DEM tek başına yetersizdir) | Sentinel-1 SAR çığ enkazı (debris) akademik veri setleri + ERA5 günlük kar/sıcaklık | **MGM kar paketi / stratigrafi & AFAD çığ olay poligonları** | Konum-doğrulanmış tarihsel çığ başlangıç & yayılım poligonları |
| **Meteoroloji (`MET`)** | `6` GHCN istasyonu + `4/105` ERA5 | **Yüksek** (`105/105` ERA5 tamamlandığında 81 il tam kapsama) | Mevcut `run-loop` ile `105/105` ERA5 + prospektif GFS/GEFS as-of arşivi | **MGM 81 il sinoptik istasyon ağı** | `2021–2025` bağımsız ERA5/GHCN dönemi + prospektif as-of NWP doğrulaması |
