# AFET360 — MODEL-00 Ön Kayıtlı Bilimsel Model Doğrulama Protokolü (Validation Protocol)

**Tarih:** 29 Aralık 2026  
**Kapsam:** MODEL-01 ve sonraki tüm modelleme fazlarında uyulması zorunlu ön kayıtlı (preregistered) doğrulama kuralları. **Bilimsel olarak gerekçelendirilmedikçe random split yasaktır.**

---

## 1. Evrensel Doğrulama Kapıları (Tüm 8 Afet İçin Zorunlu)

1. **Basit Referans Zorunluluğu (Baseline Beat Gate):** Hiçbir ML veya karmaşık model, kendi alanının basit referans modelini (Persistence, Seasonal Climatology, Homojen Poisson, Eğim-only, FWI eşiği) bağımsız test setinde anlamlı olarak geçmeden kabul edilmez.
2. **Training-Only Fit:** Ölçekleme, eksik değer doldurma, dağılım parametreleri (Gamma, Log-Logistic, EMOS, QM), hiperparametre seçimi ve karar eşikleri **yalnızca eğitim setinde** fit edilir.
3. **Strict As-Of & Temporal Embargo:** Tahmin kesim zamanı (`t_cutoff`) açıkça tanımlanır; hareketli pencere veya çok-günlü olay içeren serilerde eğitim ile test arasında zorunlu embargo bırakılır.
4. **Belirsizlik ve Kalibrasyon:** Tekil nokta tahmini veya ham skor yetersizdir; tüm olasılıksal modeller güvenilirlik diyagramı, Brier Score / ECE veya CRPS + belirsizlik aralığı (coverage %80/%90) ile raporlanır.
5. **Yanlış Alarm ve Kaçırılan Olay Dengesi:** Olay tahmin modellerinde POD (Probability of Detection / Recall), FAR (False Alarm Ratio), Miss Rate (`1 - POD`), CSI (Critical Success Index) ve eşik-bağımsız PR-AUC birlikte raporlanır.

---

## 2. Afet Bazında Ön Kayıtlı Ayrım (Split) ve Metrik Tablosu

| Afet & Ürün | Referans Model | Eğitim / Doğrulama / Test Ayrımı | Olay Grubu & Embargo | Mekânsal Holdout | Birincil Performans Metrikleri | Kalibrasyon & Belirsizlik Metrikleri |
| --- | --- | --- | --- | --- | --- | --- |
| **Kuraklık `DR-P1`** | Persistence + Seasonal Climatology | Kronolojik: `1991–2015` train, `2016–2020` val, `2021–2025` test (`1991–2020` ref fit dondurulmuş) | Pencere $k$ ve lead $L$ için $\max(L, k-1)$ ay embargo | 115 havza üzerinde leave-basin-out duyarlılığı | MAE, RMSE, Skill Score (`SS_pers`, `SS_clim`), Kuraklık başlangıç/bitiş POD/FAR/CSI | CRPS, CRPSS, %80/%90 tahmin aralığı kapsamı (PICP), PIT histogramı |
| **Deprem `EQ-P1/P2`** | Homojen Poisson + Omori-Utsu | Kronolojik dizi bölümü; her anaşok için sabit $t_0$ başlangıçlı ileriye dönük pencereler | Yarı-açık `(t_0, t_0 + Δt]` sınır koruması; anaşok-gruplu | Farklı fay/tektonik bölgelerden bağımsız diziler | Log-likelihood gain ($\Delta LL$), CSEP N-test, S-test, M-test | Olasılıksal olay sayısı aralığı (%95 Poisson/ETAS), Brier skoru |
| **Heyelan `LS-P1`** (Rize) | Eğim-only + Frequency Ratio | Statik (tarihsiz); 5-katlı **mekânsal blok CV** (`5 km` bloklar / alt-havza ayrımı) | Yamaç birimi gruplu (aynı yamaç bölünmez) | Doğu–Batı Rize havza holdout | PR-AUC, ROC-AUC, Top-k% alan yakalama oranı, PU-adjusted Recall | Brier Score, ECE (PU farkındalıklı göreli olasılık kalibrasyonu) |
| **Tsunami `TS-P1/P2`** | Dijkstra su-içi varış süresi | Tarihsel enstrümantal olay bazlı hindcast (2017 Bodrum-Kos, 2020 Samos) | Olay bazlı | Deniz havzası ayrımı | Varış süresi MAE/RMSE (dk), ilk dalga genliği oranı, Aida $K$ ve $\kappa$ | Kaynak parametre belirsizliği (nodal düzlem + slip duyarlılık zarfı) |
| **Orman Yangını `WF-P1`** *(WF-R2 sonrası)* | FWI eşiği + Mevsimsel Klimatoloji | Kronolojik yıl: `2021–2023` train, `2024` val, `2025` test | Çok-günlü yangın epizodu gruplu + `72 saat` embargo | Muğla içi mekânsal blok holdout (229/813 hücre) | PR-AUC, POD, FAR, Miss Rate, Lift@Top-5%/10% | Brier Skill Score (BSS), güvenilirlik diyagramı, bootstrap CI |
| **Meteoroloji `MET-P2`** *(veri sonrası)* | Persistence + Klimatoloji + Ham GEFS | Kronolojik mevsimsel blok: 2+ yıl train, 1 yıl test | Başlatma günü (`init_time`) gruplu + lead-time embargo | Leave-Station-Out (71 il ISD) | Fair CRPS, CRPSS, RMSE, rüzgâr/yağış Brier skoru | Spread-Skill oranı, Rank Histogram, PIT |
| **Sel `FL-P1/P2`** *(veri sonrası)* | HAND/TWI (statik); Klimatoloji (dinamik) | Kronolojik (dinamik) + Leave-Basin-Out (statik) | Taşkın epizodu gruplu + `7 gün` embargo | HydroBASINS L6 havza holdout | Statik: PR-AUC/CSI; Dinamik: NSE, KGE, Peak Flow MAE, POD/FAR | Predictive quantile coverage (%90), Brier skoru |
| **Çığ `AV-P1/P2`** *(veri sonrası)* | Eğim `28°–55°` / alpha-beta `24°` | Kronolojik kış sezonu ayrımı (sezon bölünmez) | Kış sezonu & fırtına epizodu gruplu | Dağlık bölge holdout (6 pilot arası) | POD, FAR, CSI, PRA/runout IoU | Güvenilirlik diyagramı, sürtünme parametre duyarlılığı |
