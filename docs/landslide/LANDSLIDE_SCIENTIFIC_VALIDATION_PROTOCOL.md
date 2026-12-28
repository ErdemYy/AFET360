# AFET360 — Heyelan Bilimsel Doğrulama Protokolü (Preregistered Draft — LS-0)

**Durum:** `DRAFT_PENDING_USER_APPROVAL` (Eşikler ve pilot/holdout sınırları kullanıcı onayı olmadan dondurulmaz.)  
**Dayanaklar:** Brenning (2012), Roberts et al. (2017), Steger et al. (2016, 2017, 2021), Reichenbach et al. (2018).

## 1. Veri Sızıntısını (Leakage) Önleme Kuralları

1. **Rastgele piksel bölünmesi YASAKTIR:** Aynı heyelan poligonundan türetilen komşu 30 m/90 m raster hücrelerinin rastgele train/test kümelerine dağıtılması yapay olarak şişirilmiş (>0,95) AUROC üretir ve kesinlikle yasaktır.
2. **Mekânsal Blok Çapraz Doğrulama (Spatial Block CV):** Tüm LS-5 deneylerinde k-means veya ızgara tabanlı mekânsal bloklar (otokorelasyon menzilinin üzerinde blok genişliği) zorunludur.
3. **Olay Grubu Holdout (Event-Group Holdout):** Aynı fırtına, aynı eş-sismik deprem veya aynı heyelan poligonuna ait tüm örnekler tek bir grupta tutulur.
4. **Bağımsız Coğrafi Holdout (Geographic Holdout):** Eğitimde hiç görülmeyen bağımsız bir bölge (aday: Doğu Karadeniz eğitimi → **Batı Karadeniz** holdout; DAFZ → Marmara/ayrı fay segmenti) dış transfer testi olarak ayrılır.
5. **Zamansal Bölünme (Temporal Split):** Yalnız doğrulanmış `occurrence_date_utc` kanıtı bulunan olay envanterlerinde ileriye dönük zaman bölünmesi uygulanır; tarihsiz MTA poligonlarında zamansal split **uydurulmaz**.
6. **Raster Örtüşme Sızıntısı (Raster Overlap Leakage):** Normalizasyon, ölçekleme, PCA veya hedef kodlama parametreleri yalnızca eğitim bloğunda fit edilir; test/holdout piksellerine sızdırılmaz.

## 2. Örnekleme Yanlılığı ve Positive-Unlabeled (PU) Gerçekliği

- **Envanter eksikliği:** Türkiye'de yol, yerleşim ve kıyı koridorları dışındaki heyelanlar sistematik olarak eksik raporlanabilir (Steger et al., 2017, 2021).
- **Pseudo-absence vs. Doğrulanmış Negatif Etiket:** Heyelan kaydı bulunmayan bir hücre/yamaç birimi **doğrulanmış negatif (`OBSERVED_NEGATIVE`) değildir**; yalnızca **etiketsiz (unlabeled) / pseudo-absence** olarak adlandırılır.
- **Pozitif-Etiketsiz (PU) Öğrenme:** LS-5'te standart ikili sınıflandırıcılar ile birlikte PU-farkında örnekleme/ağırlıklandırma protokolü karşılaştırılır ve sınıf dengesizliği (class imbalance) açıkça raporlanır.
- **Konum ve Ölçek Belirsizliği:** 1:25.000 poligonlar ile 1–50 km belirsizliğe sahip nokta kayıtları (COOLR) aynı eğitim etiket havuzunda karıştırılmaz.

## 3. Değerlendirme Metrikleri ve Kalibrasyon

**AUROC tek başına model başarısı kabul edilmez.** Her LS-5/LS-7 deneyinde aşağıdakilerin tamamı raporlanır:
- **PR-AUC (Average Precision):** Ağır sınıf dengesizliğinde zorunlu ayrıştırma metriği.
- **Brier Score & Beklenen Kalibrasyon Hatası (ECE) + Güvenilirlik Diyagramı:** Bağımsız kalibrasyon kümesi (isotonic / Platt) üzerinde değerlendirilir.
- **Olay / Yamaç Birimi Düzeyi Metrikler:** Üst %5 / %10 / %20 duyarlılık sınıfında yakalanan bağımsız olay oranı (Success / Prediction Rate Curve).
- **Belirsizlik Nicelleştirme:** Mekânsal bootstrap veya ensemble tahmin aralığı (prediction interval).
- **OOD Tespiti & Çekinme (Abstention Policy):** Eğitim dağılımı dışındaki litoloji/iklim bölgelerinde veya eksik girdi durumunda model zorla skor üretmez; `INSUFFICIENT_DATA` / `OUT_OF_DISTRIBUTION` ile çekinir.

## 4. Aday Yeterlilik Kapıları (Dondurulmamış — Kullanıcı Onayı Bekler)

| Kriter | Aday Araştırma Eşiği | Not |
| --- | --- | --- |
| Spatial Block CV PR-AUC | Basit eğim-only baseline'ın istatistiksel olarak anlamlı biçimde üzerinde | Rastgele split sonucu kabul edilmez |
| Geographic Holdout Transferi | Bağımsız bölgede performans düşüşü açıkça raporlanır | Transfer başarısızsa ulusal genelleme iddia edilmez |
| Kalibrasyon (Brier / ECE) | Ham olasılık kalibre edilmeden yüzde olarak sunulmaz | Duyarlılık göreli indeks olarak kalabilir |
| Sampling Bias Denetimi | Yol/yerleşim mesafesi çıkarıldığında (ablation) performans kaybı raporlanır | Steger et al. (2021) uyumu |
