# AFET360 — MODEL-00 Aday Model Sicili (Model Candidate Registry)

**Tarih:** 29 Aralık 2026  
**Durum:** Tüm modeller **`MODEL_NOT_TRAINED`** · **`NOT_CALIBRATED`** · **`forecast_active=false`**  
**İlke:** Her afet için problem tanımına özgü hafif ve yorumlanabilir referans modellerle başlanır; yeterli veri/örneklem kanıtlanmadan büyük sinir ağları önerilmez.

---

## 1. Afet Bazında Aday Model Aileleri ve Hazırlık Durumu

| Afet | Ürün ID | Problem Tanımı | Zorunlu Basit Referans (Baseline) | Birincil Aday Modeller | İleri / Koşullu Adaylar | Engelli / Yasaklı Yaklaşımlar | Hazırlık Statüsü |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Deprem** | `EQ-P1` | Katalog tamlığı & sismisite | Homojen Poisson / sabit $M_c$ | Tinti-Mulargia ayrık MLE, Gutenberg-Richter, KDE | Mekânsal-zamansal kümeleme | Deterministik tahmin (YASAK) | `READY_FOR_RESEARCH_BASELINE` |
| **Deprem** | `EQ-P2` | Artçı olay olasılığı | Homojen Poisson | Omori-Utsu, Zamansal ETAS | Mekânsal-zamansal ETAS (çoklu dizi) | Sabit başlangıçsız tahmin iddiası | `READY_FOR_LIMITED_PILOT_MODEL` |
| **Deprem** | `EQ-P3` | PSHA / yer hareketi | ESHM20 referans kaya (`Vs30=800`) | ASB14 GMM + mantık ağacı | Vs30 zemin amplifikasyonlu GMM | Sığ geotekniksiz yerel hasar tahmini | `READY_FOR_LIMITED_PILOT_MODEL` |
| **Sel** | `FL-P1` | Statik taşkın duyarlılığı | HAND + TWI topografik eşik | Logistic Regression, Random Forest, LightGBM | XGBoost (50+ onaylı iz sonrası) | AHP / ağırlıklı uzman çakıştırması | `LABEL_INSUFFICIENT` |
| **Sel** | `FL-P2` | Dinamik yağış-akış | Klimatoloji / Persistence debi | HBV / GR4J kavramsal hidroloji | GloFAS kalibrasyonu, LightGBM akış | Debisiz sentetik akım eğitimi | `PHYSICAL_INPUTS_INSUFFICIENT` |
| **Sel** | `FL-P3` | 2B hidrodinamik yayılım | D8 hidrolik bağlantı taraması | LISFLOOD-FP / HEC-RAS 2B | — | 30m DSM ile su derinliği iddiası | `PHYSICAL_INPUTS_INSUFFICIENT` |
| **Heyelan** | `LS-P1` | Rize pilotu statik duyarlılık | Eğim-only (null benchmark), Frequency Ratio | Logistic Regression (PU), Random Forest, LightGBM | XGBoost, GAM | AHP; envanter dışını `y=0` saymak | `READY_FOR_LIMITED_PILOT_MODEL` |
| **Heyelan** | `LS-P3` | Yağış tetiklenme tahmini | Öncül yağış yüzdelik eşiği | Guzzetti I-D ampirik eşiği | LightGBM (50–100+ tarihli olayla) | 5 epizotla ML sınıflandırıcı eğitimi | `LABEL_INSUFFICIENT` |
| **Heyelan** | `LS-P4` | Fiziksel yamaç kararlılığı | — | Infinite Slope, TRIGRS, Newmark | — | SoilGrids'ten $c', \phi'$ uydurmak | `PHYSICAL_INPUTS_INSUFFICIENT` |
| **Meteoroloji** | `MET-P1` | Klimatoloji & aşırı indeks | 1991–2020 ampirik yüzdelikler | ETCCDI (Hyndman-Fan R8), GEV/GPD | — | Eksik yılda baseline dondurmak | `TEMPORAL_SUPPORT_INSUFFICIENT` |
| **Meteoroloji** | `MET-P2` | NWP ensemble kalibrasyonu | Persistence, Klimatoloji, Ham GEFS | EMOS (Gneiting), Quantile Mapping | LightGBM/XGBoost post-processing | 8–16 günle üretim kalibrasyonu | `DATA_COMPLETION_REQUIRED` |
| **Kuraklık** | `DR-P1` | Aylık kuraklık indeksi tahmini | Persistence, Seasonal Climatology | AR / ARIMA / SARIMAX | LightGBM / XGBoost (1–6 ay lead) | İndeks hesabını tahmin sunmak | `READY_FOR_RESEARCH_BASELINE` |
| **Kuraklık** | `DR-P2` | Mevsimsel ensemble & derin model | Persistence, Climatology | C3S SEAS5 EMOS / QM | Hafif panel LSTM *(yalnız yeterli panel kanıtıyla)* | Büyük Transformer/DNN (35y veride) | `DATA_COMPLETION_REQUIRED` |
| **Çığ** | `AV-P1` | Topografik PRA duyarlılığı | Eğim `28°–55°` geometrik kapı | Bühler/Veitinger bulanık PRA | — | PRA'yı gerçek çığ olayı saymak | `READY_FOR_LIMITED_PILOT_MODEL` |
| **Çığ** | `AV-P2/P3` | Dinamik çığ tahmini & yayılım | Kalibre edilmemiş alpha-beta (`24°`) | SNOWPACK, AvaFrame, RF/GBDT *(etiketle)* | — | 0/11 olayla ML; yabancı resmî eşik | `LABEL_INSUFFICIENT` / `PHYSICAL_INPUTS_INSUFFICIENT` |
| **Tsunami** | `TS-P1` | Sismik kaynak deformasyonu | Üniform Okada (1985) | Okada + Tanioka-Satake + Kajiura | Sonlu-fay (finite-fault) kayma | — | `READY_FOR_RESEARCH_BASELINE` |
| **Tsunami** | `TS-P2/P3` | Dalga yayılımı & kıyı su basması | Dijkstra su-içi varış süresi | 2B LSWE (açık deniz) | GeoClaw / NLSWE AMR *(datum+DTM ile)* | 30m DSM + datumsız su basması | `READY_FOR_LIMITED_PILOT_MODEL` / `PHYSICAL_INPUTS_INSUFFICIENT` |
| **Orman Yangını** | `WF-P1` | Muğla yangın olasılığı | FWI tabanlı eşik, Klimatoloji | Logistic Regression, Random Forest, XGBoost | LightGBM *(güvenli bağımlılıkla)* | 8.189 VIIRS çiftini bağımsız olay saymak | `PENDING_WILDFIRE_DATASET` |
