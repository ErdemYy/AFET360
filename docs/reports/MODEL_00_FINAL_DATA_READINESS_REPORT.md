# AFET360 — MODEL-00 Ulusal Çoklu Afet Bilimsel Veri ve Model Yeterlilik Denetimi Nihai Raporu

**Tarih:** 29 Aralık 2026  
**Dal / Worktree:** `antigravity/model00-national-data-readiness` · `AFET360-Model-00`  
**Başlangıç Checkpoint'i:** PR #71 (`antigravity/live2-unified-live-integration`) · Görsel Kabul HEAD `f12f621a716967b1579eb4273db01ab12b5ace3c` (Full CI `52511986791` — SUCCESS, 19/19 PASS) · Görsel Kabul Kayıt Commit'i `363b66d21acc6d563eb42d75534d9df73d58abb4` (`USER_VISUAL_ACCEPTED`)  
**Migration Head:** `live_0001_continuous_acquisition` (`0` yeni migration)  
**Nihai Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`**  
**Değişmez Sınırlar:** `MODEL_NOT_TRAINED` · `NOT_CALIBRATED` · `forecast_active=false` · `official_warning=false` · `new_external_transfer_bytes=0` · `apps/web/ değişiklik=0` · `apps/api/ bilimsel motor değişikliği=0`

---

## 1. Yönetici Özeti ve Denetim Amacı

Bu rapor, AFET360 platformunun **8 afet türünde** (Deprem, Sel ve Taşkın, Heyelan, Meteorolojik Afetler, Kuraklık, Çığ, Tsunami, Orman Yangını) tüm yerel worktree'lerdeki gerçek bilimsel veri arşivlerini, izole PostGIS veritabanını (`359.491` bilimsel + `3.352` canlı satır) ve bağımsız Kaggle orman yangını kanıtlarını salt okunur biçimde denetleyerek **34 ayrık bilimsel ürün** için model geliştirme yeterliliğini ortaya koyar.

Denetim boyunca önceki devir belgelerindeki sayılar doğrudan kopyalanmamış; `apps/api/afet360_api/integration/artifact_registry.py` (`39` kayıtlı artifact) ve disk üzerindeki gerçek `.local/` arşivleri bağımsız olarak doğrulanmıştır. İki kritik kayıt tutarsızlığı diskte yakalanmıştır:
1. `drought_spi_national_v2_params_npz` kayıt defterinde `drought2r_spi_v2_fitted_params_1991_2020.npz` olarak işaretlenmiş ve `ARTIFACT_NOT_FOUND` dönmüştür; gerçek aktif dosya `AFET360-Drought-DR2/.local/research/drought/dr2r/era5_land_prcp_1991_2020_v2_fitted_parameters.npz` (`8,75 MiB`) ve onarılmış SPI V2 grid dosyası `era5_land_turkiye_spi_v2_repaired_1989_2025.npz` (`73,351 MiB`) olarak disktedir.
2. `AFET360-Drought-DR2/DR3/DR4` altında superseded V1 ve aktif V2 NPZ dosyaları birlikte yer almaktadır; `AFET360-WildfireML/.local/research/wildfire_ml_prep/synthetic/` altında ise sentetik test çıktıları bulunmaktadır. MODEL-00 aktif eğitim envanteri **yalnızca aktif, gerçek ve lisanslı** artifact'ları içerir.

---

## 2. Sekiz Afet × 34 Bilimsel Ürün Özet Hazırlık Tablosu

Makine tarafından okunabilir tam matris: [`model_00_readiness_matrix.json`](model_00_readiness_matrix.json) · [`model_00_readiness_matrix.csv`](model_00_readiness_matrix.csv)

| Afet | Hedef Bilimsel Ürün | Mevcut Gerçek Veri | Etiket Yeterliliği | Coğrafi Kapsam | Aday Model | Hazırlık Statüsü | Kritik Eksikler | Tahmini Ek Transfer | Sonraki Adım |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **Deprem** | Mekânsal-zamansal katalog, Mc ve b-değeri (`EQ-P1`) | 103.832 kanonik olay, 215 GEM GAF fay, 11.026 kümeleme | Pozitif zengin; AFAD/KOERI eksik, Mc heterojen | Ege/Muğla yoğun + ulusal referans | Tinti-Mulargia MLE, G-R, KDE | `READY_FOR_RESEARCH_BASELINE` | AFAD/KOERI homojenizasyonu, ISC 2023–2026 gecikmesi | 0–50 MiB | MODEL-01 ulusal katalog homojenizasyonu |
| **Deprem** | Artçı olasılığı (`EQ-P2`) | 15 dizi (6.656 üye), 2017 Bodrum-Kos & 2020 Samos | Büyük dizilerde yeterli; 2019 Bozkurt yetersiz | Ege/Batı Türkiye pilot dizileri | Poisson (ref), Omori-Utsu, Zamansal ETAS | `READY_FOR_LIMITED_PILOT_MODEL` | `as_of_eligible=false`, sabit-başlangıç çok-adımlı test | 5–30 MiB | 2023 Kahramanmaraş dâhil çok-dizi kronolojik ETAS |
| **Deprem** | PSHA / ESHM20 referans kaya (`EQ-P3`) | ESHM20 252 eğri + 8 COG + 215 fay | Referans kaya (`Vs30=800 m/s`); yerel zemin yok | Ege/Muğla + ulusal referans | ESHM20 PSHA, ASB14 GMM | `READY_FOR_LIMITED_PILOT_MODEL` | Ulusal Vs30 ve TBDY-2018 karşılaştırması | 20–80 MiB | Vs30 belirsizlik duyarlılığı |
| **Deprem** | Canlı sismik olay izleme (`EQ-P4`) | USGS ComCat 6 olay + revizyon | Olay tespiti açık; `M<2.5` AFAD/KOERI yok | Ulusal (`M>=2.5-3.0`) | Katalog birleştirme (ML değil) | `READY_FOR_LIMITED_PILOT_MODEL` | AFAD/KOERI erişimi, sürekli zamanlayıcı onayı | <5 MiB/gün | Revizyon gecikmesi ölçümü |
| **Deprem** | Deterministik gelecek deprem tahmini (`EQ-P5`) | Tarihsel kataloglar | Bilimsel öncü kanıtı yok | Uygulanamaz | **YASAKLI** | `NOT_MODEL_READY` | Bilimsel olarak çözümsüz / yasak | 0 B | Kesinlikle geliştirilmez |
| **Deprem** | Resmî deprem erken uyarısı (`EQ-P6`) | 0 gerçek zamanlı dalga formu | Operasyonel yetki yok | 0/81 il | Kapsam dışı (AFAD/KOERI) | `LICENSE_OR_ACCESS_BLOCKED` | SEEDLink ağı & yasal yetki | 0 B | Yalnız resmî bülten bağlantısı |
| **Sel ve Taşkın** | Statik taşkın duyarlılığı (`FL-P1`) | 239 HydroBASINS L6, pilot DEM, 2 CEMS olayı | 2 onaylı CEMS (61 DFO kilitli), 0 negatif | 81 il havza; 2/81 olay | HAND/TWI; yeterli etiketle RF/LGBM/XGB | `LABEL_INSUFFICIENT` | Lisanslı ulusal taşkın izi envanteri | 300–800 MiB | CEMS Türkiye tam arşivi + açık uydu izleri |
| **Sel ve Taşkın** | Dinamik yağış-akış tahmini (`FL-P2`) | HydroBASINS; 0 DSİ akım, 0 GloFAS/GPM | Debi ve su seviyesi gözlemi yok | 0/81 il akım | HBV/GR4J, GloFAS kalibrasyonu | `PHYSICAL_INPUTS_INSUFFICIENT` | DSİ akım/baraj, GloFAS v4, ERA5/GPM yağış | 1,5–3,0 GiB | ERA5 günlük + GloFAS v4 edinimi |
| **Sel ve Taşkın** | Fiziksel 2B hidrodinamik yayılım (`FL-P3`) | 30m DSM (çıplak zemin DTM yok) | Yüksek su izi (HWM) yok | 0/81 il | LISFLOOD-FP / HEC-RAS 2B | `PHYSICAL_INPUTS_INSUFFICIENT` | ≤1–5m LiDAR DTM, nehir batimetrisi | Kurumsal/>10 GiB | SYGM/DSİ iş birliği |
| **Sel ve Taşkın** | Canlı akım & resmî uyarı (`FL-P4`) | LIVE-1/2 sözleşmesi | Canlı akım yok | 0/81 il | Kapsam dışı (DSİ/MGM/AFAD) | `LICENSE_OR_ACCESS_BLOCKED` | DSİ/SYGM yetki kapısı | 0 B | Fail-closed koruma |
| **Heyelan** | Doğu Karadeniz / Rize statik duyarlılık (`LS-P1`) | 1.211 Zenodo izi, 17 Rize 30m COG, yamaç birimleri, SoilGrids | 1.211 pozitif poligon; 0 doğrulanmış negatif (PU) | Doğu Karadeniz / Rize pilot (~2.333 km²) | Eğim baseline, LR, RF, LightGBM, XGBoost | `READY_FOR_LIMITED_PILOT_MODEL` | Mekânsal blok CV, PU yanlılık, MTA 1:25k | 0–50 MiB | MODEL-01 Rize yamaç birimleri pilotu |
| **Heyelan** | Ulusal 81 il statik duyarlılık (`LS-P2`) | Yalnız Doğu Karadeniz pilotu | 76+ ilde envanter yok | ≤5/81 il | LR/RF/LGBM/XGB | `SPATIAL_SUPPORT_INSUFFICIENT` | Ulusal envanter + ulusal DEM + litoloji | 1,5–3,5 GiB | Ulusal 90m/30m DEM + açık envanter |
| **Heyelan** | Zamansal yağış tetiklenme (`LS-P3`) | 5 tarihli EBS epizotu (Open-Meteo ERA5) | Yalnız 5 epizot; 0 negatif fırtına | 5 nokta (Doğu Karadeniz) | I-D eşiği, öncül yağış + SSMI GBDT | `LABEL_INSUFFICIENT` | 50–100+ kesin tarihli olay + negatif fırtınalar | 0,5–1,5 GiB | Ortak ERA5 yağış + tarihli katalog |
| **Heyelan** | Fiziksel yamaç kararlılığı (`LS-P4`) | 30m DEM + SoilGrids 250m | Geoteknik ($c', \phi', z, K_s$) yok | 0/81 il | Infinite Slope, TRIGRS, Newmark | `PHYSICAL_INPUTS_INSUFFICIENT` | Saha geoteknik parametreleri | Saha/Kurumsal | Parametre varsayımı yasak |
| **Meteoroloji** | Ulusal klimatoloji & ETCCDI (`MET-P1`) | 59 GHCN (9/177 WMO), 150 ISD, ERA5 1–3/3 smoke | PRCP WMO=0; ulusal 35y ERA5 0/105 | 78/81 metadata; 0/81 ERA5 | ETCCDI, GEV/GPD | `TEMPORAL_SUPPORT_INSUFFICIENT` | 35y ulusal ERA5 günlük (105/105) | 1,1–1,25 GiB | 35y ERA5 günlük tamamlama (en yüksek ortak fayda) |
| **Meteoroloji** | Sıcaklık/rüzgâr ensemble kalibrasyonu (`MET-P2`) | 16 GFS günü, 8 tam 31-üyeli GEFS günü, 14 ISD-yıl | Gün sayısı kalibrasyon için çok az | 7 ISD pilot istasyonu | Persistence, Klimatoloji, EMOS, QM, GBDT | `DATA_COMPLETION_REQUIRED` | 1–3y GEFS/IFS reforecast + 71 il ISD | 1,5–3,0 GiB | ISD 71 il + çok-mevsimli GEFS eşleştirme |
| **Meteoroloji** | Aşırı yağış & konvektif ortam (`MET-P3`) | 4 vaka profili + MGM 2023/2025 toplu özet | 0 olay-bazlı etiket, 0 negatif | 4 pilot nokta | CAPE/Shear endeksi; LR/GBDT | `LABEL_INSUFFICIENT` | Lisanslı ESWD/MGM olay envanteri & radar | Kurumsal + 1–2 GiB | Akademik ESWD/MGM erişimi |
| **Meteoroloji** | Kar/kış, sis & toz (`MET-P4`) | 59 GHCN SNWD, 14 ISD; CAMS METADATA_ONLY | Kar raporlama yanlılığı; 0 CAMS verisi | 7 ISD pilot; CAMS 0/81 | Fiziksel eşikler, CAMS kalibrasyonu | `LICENSE_OR_ACCESS_BLOCKED` | CAMS ADS kimlik doğrulaması + MGM kar | 300–800 MiB | CAMS ADS hesap onayı + ISD görüş |
| **Meteoroloji** | Canlı tahmin & resmî uyarı (`MET-P5`) | Open-Meteo 5 nokta (240 kayıt) | `strict_as_of_eligible=false`, yetki yok | 5/81 il | Kapsam dışı (MGM) | `LICENSE_OR_ACCESS_BLOCKED` | MGM resmî uyarı protokolü | <10 MiB/gün | Fail-closed koruma |
| **Kuraklık** | Ulusal aylık kuraklık tahmini (`DR-P1`) | 444 ay ERA5-Land (8.258 hücre), aktif SPI/SPEI/SSMI V2 & SRI V3 | Sürekli indeks hedefi tam (420–444 ay) | **81/81 il (%98,94 TR)** | Persistence, Climatology, AR/ARIMA, LightGBM/XGBoost | `READY_FOR_RESEARCH_BASELINE` | C3S dinamik ensemble yok; bağımsız zaman örneği ~35y | **0 B** | **MODEL-01 öncelik #1:** 1–6 ay lead kronolojik baseline |
| **Kuraklık** | C3S mevsimsel kalibrasyon & LSTM (`DR-P2`) | 444 ay hedef hazır; C3S = 0 B | Tekil seride LSTM için etkin örnek sınırlı | 81/81 hedef; 0/81 C3S | C3S EMOS/QM; panel hafif LSTM | `DATA_COMPLETION_REQUIRED` | C3S SEAS5 1993–2025 hindcast | 1,0–2,5 GiB | C3S SEAS5 hindcast edinimi |
| **Kuraklık** | Flaş kuraklık pentad (`DR-P3`) | Motor hazır; Konya günlük CDS kuyrukta | Gerçek günlük/pentad seri yok | 0/81 il | EDDI/SESR, GBDT | `TEMPORAL_SUPPORT_INSUFFICIENT` | Günlük ERA5-Land toprak nemi + ET0 | 1,0–2,0 GiB | Ortak günlük ERA5 ile entegrasyon |
| **Kuraklık** | İl/havza tarımsal & hidrolojik etki (`DR-P4`) | WB WDI ulusal 34y + 5 MODIS pilotu + 5 JRC ROI | TÜİK 81 il verim & DSİ akım yok | 1 ulusal seri + 3–5 pilot | Panel regresyon, Regularized Linear/GBDT | `VALIDATION_DATA_INSUFFICIENT` | TÜİK 81 il verim + DSİ baraj/akım | 5–50 MiB | TÜİK açık il tarım tabloları |
| **Çığ** | Topografik PRA duyarlılığı (`AV-P1`) | 19 DEM (11 öncelikli), 643 PRA, WorldCover, 36 S2/MODIS | PRA olay etiketi değildir; 0 gözlenmiş iz | %14,48 (6 dağlık pilot) | Bulanık topografik PRA (kural tabanlı) | `READY_FOR_LIMITED_PILOT_MODEL` | Gözlenmiş başlangıç poligonu & ulusal dağ DEM | 0 B (pilot) / ~800 MiB (ulusal) | Pilot topografik duyarlılık |
| **Çığ** | Denetimli ML çığ tahmini (`AV-P2`) | 11 kanonik olay (1850s–2009), 4.320s ERA5-L | **0/11 eğitim adayı**, 0 negatif | 6 pilot (%14,48) | RF / GBDT (engelli) | `LABEL_INSUFFICIENT` | AFAD TABB / 200+ tarihli olay + kar günleri | Kurumsal | Etiket olmadan ML başlatılmaz |
| **Çığ** | Fiziksel kar paketi & yayılım (`AV-P3`) | 643 PRA, kalibre edilmemiş alpha-beta | Zayıf katman & gözlenmiş iz yok | 0/6 kalibrasyon | SNOWPACK, AvaFrame (engelli) | `PHYSICAL_INPUTS_INSUFFICIENT` | MGM kar istasyonları & gözlenmiş izler | 50–200 MiB | Yabancı eşikler resmî sunulmaz |
| **Çığ** | Resmî çığ uyarısı (`AV-P4`) | OSM/WorldPop maruziyet | Resmî yetki yok | 0/81 il | Kapsam dışı (AFAD/MGM) | `LICENSE_OR_ACCESS_BLOCKED` | AFAD/MGM yetkisi | 0 B | Fail-closed koruma |
| **Tsunami** | Analitik sismik kaynak (`TS-P1`) | 90 USGS M≥6, 2020/2017 MT, 5/5 benchmark | Analitik model (üniform slip sınırı açık) | 28 kıyı ili / 4 deniz | Okada, Tanioka-Satake, Kajiura | `READY_FOR_RESEARCH_BASELINE` | Sonlu fay kayma dağılımı & denizaltı heyelan | 0–10 MiB | MODEL-01 sonlu-fay duyarlılık kütüphanesi |
| **Tsunami** | 2B LSWE açık deniz yayılım (`TS-P2`) | GEBCO 2020, EMODnet 4 havza, 5 pilot, 273 olay | Varış süresi `n=3` (MAE=16,33 dk), `runup=NULL` | 4 deniz açık deniz | 2B LSWE, Dijkstra, GeoClaw | `READY_FOR_LIMITED_PILOT_MODEL` | Kıyı/liman batimetrisi & mareograf dalga formu | 100–400 MiB | 2017/2020 çok-istasyonlu doğrulama |
| **Tsunami** | Nonlineer kıyı su basması (`TS-P3`) | 51/51 GLO-30 DSM (çıplak zemin değil) | `IoU=NULL`, 0 datum dönüşümü | 0/28 kıyı ili | GeoClaw / NLSWE wetting-drying | `PHYSICAL_INPUTS_INSUFFICIENT` | Dikey datum uzlaştırma & ≤1–5m LiDAR DTM | Kurumsal/>5 GiB | Datum & DTM olmadan kapalı |
| **Tsunami** | Canlı mareograf & resmî uyarı (`TS-P4`) | 60 IOC katalog + 2 istasyon 1.425 ölçüm | `UNVERIFIED_STATION_DATUM`; tahmin ≠ ölçüm | 2/28 kıyı ili canlı | Kapsam dışı (KOERI-RETMC/AFAD) | `LICENSE_OR_ACCESS_BLOCKED` | TUDES/KOERI ağı & resmî yetki | <5 MiB/gün | Fail-closed koruma |
| **Orman Yangını** | Muğla pilotu yangın olasılığı (`WF-P1`) | Kaggle 8.189 VIIRS çifti (8.184 PASS, 0 bozuk), 229/813 hücre, 30m DEM | 8.189 çift ≠ bağımsız yangın; WF-DATASET-R2 sürüyor | 1/81 il (Muğla TR-48) | FWI baseline, LR, RF, XGBoost, LightGBM | `PENDING_WILDFIRE_DATASET` | WF-DATASET-R2 swath/bulut & feature bağlantısı | 0 B | WF-DATASET-R2 tamamlanmasını bekle |
| **Orman Yangını** | Ulusal 81 il yangın modeli (`WF-P2`) | Yalnız Muğla TR-48 | 80 ilde eğitim/doğrulama verisi yok | 1/81 il | FWI + RF/XGB/LGBM | `SPATIAL_SUPPORT_INSUFFICIENT` | Ulusal VIIRS (başlatılmaz), OGM envanteri | 3–8 GiB | Önce Muğla pilotu tamamlanır |
| **Orman Yangını** | Canlı aktif yangın & uyarı (`WF-P3`) | NASA FIRMS adaptörü (`AUTH_REQUIRED`) | Termal tespit ≠ başlangıç tahmini | 0/81 il canlı | FIRMS tespit (uyarı OGM/AFAD) | `LICENSE_OR_ACCESS_BLOCKED` | `MAP_KEY` onayı & OGM yetkisi | <5 MiB/gün | Kullanıcı `MAP_KEY` onayı |

---

## 3. Altı Temel Karar Sorusuna Net Yanıtlar

1. **Hangi afetlerin araştırma modellerine hemen başlanabilir (`0 B` ek transferle)?**
   - **Ulusal ölçekte tam hazır (`READY_FOR_RESEARCH_BASELINE`):** (1) **Kuraklık (`DR-P1`)** — 81/81 il, 8.258 kara hücresi, 444 ay onarılmış ERA5-Land V2/V3 ile Persistence, Seasonal Climatology, AR/ARIMA ve hafif GBDT; (2) **Deprem (`EQ-P1`)** — 103.832 kanonik olay üzerinde katalog homojenizasyonu, $M_c$ ve $b$-değeri; (3) **Tsunami (`TS-P1`)** — Okada/Tanioka-Satake/Kajiura analitik kaynak kütüphanesi.
   - **Sınırlı pilot ölçeğinde hazır (`READY_FOR_LIMITED_PILOT_MODEL`):** (4) **Heyelan (`LS-P1`)** — yalnızca Doğu Karadeniz / Rize pilotunda 1.211 iz + yamaç birimleri üzerinde LR/RF/LightGBM; (5) **Deprem (`EQ-P2`, `EQ-P3`)** — Ege dizilerinde Omori-Utsu/ETAS ve ESHM20 PSHA; (6) **Tsunami (`TS-P2`)** — 2B LSWE açık deniz pilotu; (7) **Çığ (`AV-P1`)** — 6 dağlık pilotta topografik PRA (kural tabanlı, ML değil).
2. **Hangileri önce ek veri veya uzlaştırma gerektirir?**
   - **Orman Yangını (`WF-P1`):** `PENDING_WILDFIRE_DATASET` — Kaggle 8.189 çiftinin WF-DATASET-R2 bilimsel uzlaştırma ve feature bağlantısı beklenir.
   - **Meteoroloji (`MET-P1`, `MET-P2`):** 35 yıllık ulusal ERA5 günlük (`0/105`) ve 71 il ISD + çok-mevsimli GEFS reforecast gereklidir.
   - **Sel (`FL-P1`, `FL-P2`, `FL-P3`), Heyelan tetiklenme (`LS-P3`), Çığ ML/fiziksel (`AV-P2`, `AV-P3`), Tsunami su basması (`TS-P3`):** Etiket (CEMS/AFAD/OGM), fiziksel girdi (DSİ akım, GloFAS, LiDAR DTM, dikey datum, kar profili) veya lisans kapısı açılmadan model geliştirilemez.
3. **Hangi ortak kaynak en fazla afet modülüne fayda sağlayacaktır?**
   - **1. Sıra — Ulusal 35 Yıllık Günlük ERA5 / ERA5-Land (`~1,1–1,25 GiB`):** Doğrudan **6 afet modülüne** (Meteoroloji, Kuraklık/Flaş Kuraklık, Sel, Heyelan tetiklenme, Çığ kar/rüzgâr, Orman Yangını FWI) hizmet eder.
   - **2. Sıra — Ulusal Copernicus DEM GLO-30/90m + Türevleri (`~1,5–2,5 GiB`):** **5 afet modülüne** (Sel, Heyelan, Çığ, Orman Yangını, Meteoroloji yükseklik düzeltmesi) hizmet eder.
   - **3. Sıra — NOAA ISD 71 İl Tam Saatlik İstasyon Arşivi (`~0,8–1,2 GiB`):** Meteoroloji kalibrasyonu, Sel/Heyelan yağış doğrulaması ve Kuraklık/Yangın yer doğrulaması sağlar.
4. **Türkiye geneli (81 il) model kapsamı için hangi veri eksikleri vardır?**
   - 81 il geometrisine sahip olmak 81 ilde model kurulabildiği anlamına gelmez. Şu an yalnızca **Kuraklık (`DR-P1`)** 81 il fiziksel değişken ve zaman serisi kapsamına sahiptir. Diğer 7 afette ulusal engelleyiciler: ulusal günlük ERA5 (`0/105`), ulusal 30m/90m DEM türevleri (yalnız Muğla, Rize, 11 çığ paftası ve 51 kıyı paftası mevcut), kurumsal etiketler (AFAD TABB, MGM şiddetli hava, DSİ akım, OGM yangın, TÜİK 81 il tarım) ve kıyı dikey datum + LiDAR DTM'dir.
5. **Hangi modeller yerelde, hangileri Kaggle üzerinde çalıştırılmalıdır?**
   - **Yerel CPU (`Ryzen 7 7735HS`, 8C/16T, `15,25 GiB` RAM, `66,70 GiB` boş disk):** Kuraklık AR/ARIMA/il-havza GBDT (`DR-P1`), Deprem $M_c$/$b$-değeri/Omori-Utsu/ETAS (`EQ-P1..P3`), Heyelan Rize pilotu LR/RF/LightGBM (`LS-P1`), Tsunami Okada & 2B LSWE (`TS-P1..P2`), Çığ pilot PRA (`AV-P1`).
   - **Kaggle CPU / Colab:** 35 yıllık ulusal ERA5 CDS çekimi, ulusal raster/DEM çıkarımı, C3S SEAS5 hindcast işleme, WF-DATASET-R2 sonrası Muğla VIIRS feature + LightGBM/XGBoost ve ulusal 8.258-hücre grid GBDT/panel deneyleri.
   - **Kaggle GPU (yalnız kanıtlanmış gerekçeyle):** Yeterli panel/örneklem kanıtlandığında Kuraklık zamansal derin model (`DR-P2`); mevcut 34 ürünün büyük çoğunluğunda büyük sinir ağı gerekmez.
   - **Harici HPC / Özel Fiziksel Çözücü:** 2B hidrodinamik sel (`FL-P3`), GeoClaw AMR kıyı su basması (`TS-P3`), AvaFrame/SNOWPACK (`AV-P3`).
6. **MODEL-01 hangi öncelik sırasıyla yürütülmelidir?**
   - **Öncelik 1 (Hemen, `0 B` transfer):** `DR-P1` (Ulusal 81 il Kuraklık Persistence/Climatology/AR/LightGBM kronolojik baseline).
   - **Öncelik 2 (Hemen, `0 B` transfer):** `EQ-P1` & `EQ-P2` (Deprem katalog $M_c$/$b$-değeri + çok-dizi Omori-Utsu/ETAS) + `LS-P1` (Rize pilotu mekânsal blok CV LR/RF/LightGBM) + `TS-P1` (Okada sonlu-fay kütüphanesi).
   - **Öncelik 3 (WF-DATASET-R2 tamamlandığında):** `WF-P1` (Muğla FWI + LR/RF/XGBoost pilotu).
   - **Öncelik 4 (Kullanıcı edinim onayıyla):** Ortak **35 yıllık ulusal günlük ERA5** + **71 il ISD** + **C3S SEAS5** edinimi → `MET-P1/P2`, `DR-P2/P3`, `FL-P1/P2` açılımı.
