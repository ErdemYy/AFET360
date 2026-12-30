# AFET360 — MODEL-01R Sekiz Afet Ürün Bazlı Model Hazırlık Matrisi

**Tarih:** 30 Aralık 2026  
**Dal / Worktree:** `antigravity/model01-national-shared-data` · `AFET360-Model-01` (PR #73)  
**Genel Durum:** **`REVIEW_REQUIRED_WITH_LIMITATIONS`** (`MODEL_NOT_TRAINED`, `NOT_CALIBRATED`, `forecast_active=false`, `official_warning=false`)

---

## 1. Model Türlerinin Ayrımı (Karıştırılmaz)

Bu değerlendirmede her ürün tek bir açık bilimsel sınıfa ayrılmıştır:
- **`PHYSICAL_MODEL`**: Fiziksel denklemler (Okada, 2B LSWE, hidrodinamik/kar akması).
- **`PHYSICAL_RULE_BASED`**: Fiziksel/topografik kural tabanlı aday haritalama (PRA).
- **`STATISTICAL_BASELINE`**: İstatistiksel katalog, klimatoloji, zaman serisi veya ekstrem değer baseline'ı.
- **`MACHINE_LEARNING`**: Etiketli veya PU (Positive-Unlabeled) makine öğrenmesi.
- **`FORECAST_POSTPROCESSING`**: NWP topluluk (ensemble) kalibrasyonu ve istatistiksel son-işleme.
- **`FORECAST_AND_EVENT_DETECTION`**: Mevsimsel tahmin veya olay tespiti (ani kuraklık).
- **`SCIENTIFICALLY_UNSUPPORTED`**: Bilimsel olarak desteklenmeyen ve geliştirilmeyecek ürünler (ör. kesin zaman/konum/büyüklük deprem tahmini).

---

## 2. Sekiz Afet İçin Ürün Bazlı Güncel Model Hazırlığı

### 1) Deprem

| Ürün | Model Türü | Gerçek Veri Kapsamı | Etiket Yeterliliği | Zamansal / Mekânsal Yeterlilik | Bilimsel Yöntem Adayları | Eğitim Hazır mı? | Kapsam | Eksik Veriler & Maliyet | Doğrulama & Kalibrasyon | Operasyonel Sınırlamalar |
| --- | --- | --- | --- | --- | --- | :---: | --- | --- | --- | --- |
| **EQ-P1** Katalog Tamlığı ($M_c$) & $b$-değeri | `STATISTICAL_BASELINE` | `103.832` kanonik olay, `81/81` il, DEM `114/118` (`114/114` kamu GLO-30) | Gözlemsel katalog yeterli | Ulusal, çok on yıllık | MaxC, MBS, Tinti-Mulargia MLE + bootstrap | **EVET** | Ulusal | `0 B` ek transfer | Zaman penceresi duyarlılığı, KS/Lilliefors | Deprem tahmini değildir; katalog karakterizasyonudur. |
| **EQ-P2** Artçı Olasılık & Sönümleme | `STATISTICAL_BASELINE` | `15` anaşok-artçı dizisi (`6.656` üye) | `15` pilot dizi yeterli | Sabit-başlangıçlı ileriye dönük pencereler | Homojen Poisson → Omori-Utsu → Zamansal ETAS | **EVET** | Pilot (`15` dizi) | `0 B` (genişletme `~5 MiB`) | N-test, S-test, IGPE, olasılık kalibrasyonu | Anaşok tahmini yapmaz; yalnız artçı hızı araştırma modelidir. |
| **EQ-P5/P6** Kesin Zaman / Konum / Büyüklük Deprem Tahmini | `SCIENTIFICALLY_UNSUPPORTED` | N/A | Desteklenmez | Bilimsel olarak desteklenmez | **YASAKLI — Geliştirilmeyecek** | **HAYIR** | Hariç | N/A | N/A | Bilimsel olarak mümkün/desteklenir değildir. |

### 2) Sel ve Taşkın

| Ürün | Model Türü | Gerçek Veri Kapsamı | Etiket Yeterliliği | Zamansal / Mekânsal Yeterlilik | Bilimsel Yöntem Adayları | Eğitim Hazır mı? | Kapsam | Eksik Veriler & Maliyet | Doğrulama & Kalibrasyon | Operasyonel Sınırlamalar |
| --- | --- | --- | --- | --- | --- | :---: | --- | --- | --- | --- |
| **FL-P1** Ulusal Topografik & Havza Sel Duyarlılığı | `STATISTICAL_BASELINE` | GLO-30 `114/118` (`76/81` il tam, `5` kısmi, `0` eksik; `4` pafta upstream 404) + `115/239` HydroBASINS | Yetersiz (`241` kayıt, `61` DFO reddedildi) | Kamu GLO-30 `%100` (`%96,61` toplam); taşkın poligonları yetersiz | Kural/indeks tabanlı TWI/havza (denetimli ML engelli) | **HAYIR** | Kısmi Ulusal (etiket eksik) | CEMS poligonları (`50–200 MiB`) + DSİ akım (lisans) + `4` sınır paftası (lisanslı DEM) | Havza blok CV, gerçek taşkın izi IoU/PR-AUC | DSM çıplak zemin DTM değildir; su derinliği vermez. |
| **FL-P2/P3** Dinamik Taşkın & 2B Kent Seli Hidrodinamiği | `PHYSICAL_MODEL` | Günlük ERA5 `2/105`; DSİ akım `0`; kent DTM `0` | Fiziksel/lisans engelli | Saatlik yağış, nehir kesit ve kent DTM eksik | HEC-RAS / LISFLOOD — giriş eksik | **HAYIR** | Engelli | DSİ hidrometri (lisans), GloFAS v4 (EWDS), kent LiDAR DTM | NSE, KGE, CSI | Resmî AFAD/MGM/DSİ taşkın uyarısı değildir. |

### 3) Heyelan

| Ürün | Model Türü | Gerçek Veri Kapsamı | Etiket Yeterliliği | Zamansal / Mekânsal Yeterlilik | Bilimsel Yöntem Adayları | Eğitim Hazır mı? | Kapsam | Eksik Veriler & Maliyet | Doğrulama & Kalibrasyon | Operasyonel Sınırlamalar |
| --- | --- | --- | --- | --- | --- | :---: | --- | --- | --- | --- |
| **LS-P1** Rize Pilot Statik Heyelan Duyarlılığı | `MACHINE_LEARNING` | `2.332,77 km²` Rize yamaç birimleri + `1.211` Zenodo poligonu + GLO-30 | PU-only (`negative_label_count=0`) | Yalnızca Rize pilotu; statik | Slope → FR → PU Logistic Regression → Random Forest | **EVET** | Pilot (Rize) | `0 B` ek transfer | 5-katlı `5 km` mekânsal blok CV, PU recall, kalibrasyon | Ulusal genelleme yapılmaz; gerçek negatif etiket yoktur. |
| **LS-P2/P3** Ulusal Heyelan & Yağış Tetiklemeli Dinamik Heyelan | `MACHINE_LEARNING` | GLO-30 `114/118` (`76/81` il tam, `5` kısmi); ulusal envanter & saatlik I-D yağış yok | Ulusal etiket eksik | `80` ilde doğrulanmış envanter yok | Ulusal PU/ML + I-D eşiği (etiket sonrası) | **HAYIR** | Engelli | MTA/AFAD ulusal envanter (lisans), ulusal litoloji, saatlik yağış | Leave-province-out CV + zamansal test | DEM tek başına ulusal heyelan modeli sağlamaz. |

### 4) Meteoroloji

| Ürün | Model Türü | Gerçek Veri Kapsamı | Etiket Yeterliliği | Zamansal / Mekânsal Yeterlilik | Bilimsel Yöntem Adayları | Eğitim Hazır mı? | Kapsam | Eksik Veriler & Maliyet | Doğrulama & Kalibrasyon | Operasyonel Sınırlamalar |
| --- | --- | --- | --- | --- | --- | :---: | --- | --- | --- | --- |
| **MET-P1** Ulusal Günlük Klimatoloji & ETCCDI (`1991–2025`) | `STATISTICAL_BASELINE` | Günlük ERA5 `2/105` (`era5_tr_tmax_1991`, `era5_tr_tmin_1991`; `era5_tr_prcp_1991` kuyrukta) + `59` GHCN + DEM `114/118` | Gözlem/reanaliz tabanlı | KISMİ (`2/105`; `105/105` gerekli) | WMO/ETCCDI kantil, Zhang (2005) bootstrap, GEV/GPD | **HAYIR** | Kısmi (`105/105` beklenir) | `0 B` yeni bütçe (mevcut `1,25 GiB` MET-3 bütçesinde `103` paket kaldı) | `1991–2020` fit / `2021–2025` eval, istasyon-grid QA | Reanalizdir; operasyonel tahmin veya MGM uyarısı değildir. |
| **MET-P2** NWP Ensemble Post-Processing (GFS/GEFS) | `FORECAST_POSTPROCESSING` | Pilot `16` gün GFS + `8` gün GEFS (`31` üye); `71` il ISD eksik | Örneklem yetersiz | Çok mevsimli/yıllı reforecast yok | EMOS / NGR, quantile mapping | **HAYIR** | Veri Tamamlama Gerekir | Çok yıllı NOAA ISD + çok mevsimli GEFS (ayrı onay; yeni GFS=`0 B`) | CRPS, Spread-Skill, PIT, strict-as-of | `forecast_active=false`; kalibrasyonsuz tahmin yok. |

### 5) Kuraklık

| Ürün | Model Türü | Gerçek Veri Kapsamı | Etiket Yeterliliği | Zamansal / Mekânsal Yeterlilik | Bilimsel Yöntem Adayları | Eğitim Hazır mı? | Kapsam | Eksik Veriler & Maliyet | Doğrulama & Kalibrasyon | Operasyonel Sınırlamalar |
| --- | --- | --- | --- | --- | --- | :---: | --- | --- | --- | --- |
| **DR-P1** Ulusal İstatistiksel Kuraklık Öngörüsü (`SPI/SPEI/SSMI/SRI`) | `STATISTICAL_BASELINE` | `8.258` kara hücresi, `444` ay (`1989–2025`), `81/81` il & `115` havza | Yeterli reanaliz serisi | Ulusal, `37` yıllık kesintisiz aylık seri | Persistence → Seasonal Climatology → AR/ARIMA → Kontrollü hafif ML | **EVET** | Ulusal (`81` il / `115` havza) | `0 B` ek transfer (MODEL-02 öncelik #1) | Kronolojik CV (`1991–2015`/`2016–2020`/`2021–2025`), embargo $\max(L, k-1)$, RMSE/CRPSS/Brier | Resmî kuraklık ilanı değildir; reanaliz tabanlı araştırmadır. |
| **DR-P2/P3** Mevsimsel SEAS5 & Pentad Flash Drought | `FORECAST_AND_EVENT_DETECTION` | SEAS5 `0 B`; günlük ERA5 `2/105`; TÜİK/DSİ kısmi | Veri eksik | SEAS5 hindcast ve `35` yıllık günlük seri eksik | Ford & Labosier (2017) pentad + SEAS5 kalibre topluluk | **HAYIR** | Veri Tamamlama Gerekir | C3S SEAS5/5.1 + `105/105` günlük ERA5 + DSİ akım (ayrı onay) | CRPSS, reliability, olay Hit/FAR | `forecast_active=false`. |

### 6) Çığ

| Ürün | Model Türü | Gerçek Veri Kapsamı | Etiket Yeterliliği | Zamansal / Mekânsal Yeterlilik | Bilimsel Yöntem Adayları | Eğitim Hazır mı? | Kapsam | Eksik Veriler & Maliyet | Doğrulama & Kalibrasyon | Operasyonel Sınırlamalar |
| --- | --- | --- | --- | --- | --- | :---: | --- | --- | --- | --- |
| **AV-P1** Topografik PRA Duyarlılığı | `PHYSICAL_RULE_BASED` | `6` pilot (`643` PRA) + GLO-30 `114/118` (`76/81` il tam, `5` kısmi) | Empirik doğrulama yok (`0/11` eğitilebilir olay) | Pilot tam; ulusal kar/orman eksik | Bühler et al. (2018) fuzzy PRA + duyarlılık | **EVET** *(kural tabanlı)* | Pilot (duyarlılık) | `0 B` (ulusal için kar/WorldCover gerekir) | Parametre duyarlılık analizi | Statik adaydır; olay olasılığı veya çığ uyarısı değildir. |
| **AV-P2/P3** Denetimli Çığ ML & Dinamik Akma | `MACHINE_LEARNING` / `PHYSICAL_MODEL` | `11` tarihsel olay (`0/11` pozitif aday), `0` negatif, `0` kar profili | Etiket yetersiz (`LABEL_INSUFFICIENT`) | Çığ ayak izi ve kar profili yok | Engelli — etiket olmadan ML yok | **HAYIR** | Engelli | AFAD TABB / MGM çığ envanteri & kar profili (lisans) | Gözlemlenmiş ayak izi ROC/PR + $\alpha$–$\beta$ | `official_avalanche_warning=false`. |

### 7) Tsunami

| Ürün | Model Türü | Gerçek Veri Kapsamı | Etiket Yeterliliği | Zamansal / Mekânsal Yeterlilik | Bilimsel Yöntem Adayları | Eğitim Hazır mı? | Kapsam | Eksik Veriler & Maliyet | Doğrulama & Kalibrasyon | Operasyonel Sınırlamalar |
| --- | --- | --- | --- | --- | --- | :---: | --- | --- | --- | --- |
| **TS-P1/P2** Analitik Fay (Okada) & 2B LSWE Açık Deniz | `PHYSICAL_MODEL` | `90` USGS $M\ge 6$, 2017/2020 MT, GEBCO `15s`, EMODnet `4` havza, `131` IOC/PSMSL, `28/28` kıyı ili DEM | 2017/2020 fiziksel olayları | Açık deniz yeterli; boğaz/liman yetersiz | Okada + Tanioka-Satake + Kajiura + 2B LSWE | **EVET** *(fiziksel)* | Açık Deniz Pilotu | `0 B` ek transfer | Mareograf varış süresi & polarite doğrulaması | Açık deniz araştırma simülasyonudur; resmi uyarı değildir. |
| **TS-P3** Kıyı Su Basması (Inundation) | `PHYSICAL_MODEL` | Kıyı GLO-30 DSM mevcut; kıyı DTM, yakın kıyı batimetri & dikey datum dönüşümü YOK | Fiziksel girdi yetersiz | `30 m` DSM yetersiz | GeoClaw / COMCOT — engelli | **HAYIR** | Engelli | `<5 m` topo-batimetri DTM + dikey datum dönüşüm gridi | Tarihsel run-up (`298` TR noktası) | **DEM edinimi tek başına tsunami su basması doğrulaması SAĞLAMAZ.** |

### 8) Orman Yangını

| Ürün | Model Türü | Gerçek Veri Kapsamı | Etiket Yeterliliği | Zamansal / Mekânsal Yeterlilik | Bilimsel Yöntem Adayları | Eğitim Hazır mı? | Kapsam | Eksik Veriler & Maliyet | Doğrulama & Kalibrasyon | Operasyonel Sınırlamalar |
| --- | --- | --- | --- | --- | --- | :---: | --- | --- | --- | --- |
| **WF-P1** Muğla Pilot Günlük Yangın Aktivitesi | `MACHINE_LEARNING` | `WF-DATASET-R3` (Kullanıcı Kaggle kanıtı: `8.189/8.189` VIIRS, `36/36` partisyon, `227.168` örnek, `595` pos / `156.835` neg / `69.738` hariç, `439` olay grubu, `0` sızıntı) + Muğla DEM | Ciddi sınıf dengesizliği (`%0,378` pozitif); Drive bağımsız denetlenmedi | Muğla pilotu tam (`spatial_coverage_complete=true`), ulusal değil | Logistic Regression / Random Forest / güvenli GBDT (LightGBM güvenlik kapısı korunur) | **HAYIR** *(Drive doğrulama + onay gerekir)* | Pilot (Muğla — `REVIEW_REQUIRED_WITH_LIMITATIONS`) | Drive SHA-256 doğrulaması (`0 B` VIIRS); eksik VCI/VHI & çok yıllı NWP | Event-group + spatial holdout (`21.824`) PR-AUC, Brier, kalibrasyon | Muğla pilot sınırı; Drive bağımsız doğrulanmadı; LightGBM güvenlik engeli kaldırılmaz. |
| **WF-P2/P3** Ulusal 81 İl Yangın Tahmini & Yayılım | `FORECAST_AND_PHYSICAL` | Ulusal DEM `114/118`; ulusal VIIRS etiketleme, OGM yakıt haritası, çok yıllı NWP yok | Ulusal etiket & yakıt yok | `80` ilde eğitim tablosu yok | Ulusal ML + Rothermel/FARSITE — engelli | **HAYIR** | Ulusal Hazır Değil | Ulusal VIIRS işleme, OGM yakıt haritası (lisans), çok yıllı NWP/VCI/VHI | Bölge-dışı spatial holdout + çok yıllı test | `forecast_active=false`; resmi OGM/AFAD uyarısı değildir. |
