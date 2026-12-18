# AFET360 — Meteorolojik Bilimsel Doğrulama Protokolü (MET-0)

**Durum:** Tasarım kilitlendi (`MODEL_NOT_TRAINED`); tüm deneysel model ve tahmin doğrulamaları MET-3 .. MET-9 aşamalarında bu protokole uymak zorundadır.

---

## 1. Bağımsızlık ve Sızıntı Önleme İlkeleri

1. **Aynı Model Ailesi Yasağı:** ERA5 reanalizi ile aynı ECMWF veri asimilasyon ailesinden türetilen Open-Meteo ERA5 veya ERA5-Land birbirinin **bağımsız doğrulama kaynağı kabul edilmez**.
2. **Mekânsal Sızıntı Yasağı:** Rastgele grid hücresi bölme (random cell split) komşu hücrelerin yüksek mekânsal otokorelasyonu nedeniyle yapay olarak yüksek skor üretir ve **yasaktır**.
3. **Bağımsız Yer Gerçeği:** Reanaliz ve NWP doğrulaması için bağımsız istasyon gözlemleri (açık NOAA GHCN-Daily/ISD ve izin alındığında MGM MEVBİS) zorunludur.
4. **Sürekli Beceri ≠ Olay Tespiti:** Sürekli değişken becerisi (`MAE`, `RMSE`, `Bias`, `CRPS`) ile ikili aşırı olay tespit performansı (`POD`, `FAR`, `CSI`, `Brier`, `FSS`) ayrı raporlanır.

---

## 2. Zorunlu Doğrulama Katmanları

| Doğrulama Boyutu | Yöntem | Amaç |
| --- | --- | --- |
| Mekânsal Holdout | Blok / havza / il kümesi ayrımı | Komşu grid sızıntısını önlemek |
| İklim Bölgesi Holdout | 7 Türkiye iklim bölgesinden birini dışarıda bırakma (Leave-One-Region-Out) | Kıyı–iç kesim ve orografi genelleme testi |
| Zamansal Holdout | Kronolojik ileriye dönük bölme (ör. eğitim `<=2020`, test `2021–2025`) | İklim trendi ve rejim kayması testi |
| Fırtına / Olay-Grubu Holdout | Aynı sinoptik fırtınaya ait tüm gün ve illeri aynı kümede tutma | Aynı olayın hem eğitim hem testte yer almasını engellemek |
| Lead-Time Bazlı Doğrulama | `+6s`, `+12s`, `+24s`, `+48s`, `+72s`, `+120s` ayrı metrikler | Tahmin ufkuna göre beceri bozunmasını ölçmek |
| Referans (Baseline) Kıyasları | 1991–2020 klimatoloji baseline ve persistence baseline | Modelin naif referansları gerçekten geçtiğini kanıtlamak |
| Kalibrasyon ve Belirsizlik | Reliability diagram, Brier decomposition, CRPS, güven aralıkları | Kalibre edilmemiş olasılık yayınını engellemek |
| Sınıf Dengesizliği | Aşırı olaylarda (`R99p`, hortum, dolu) PR-AUC / CSI / BSS | Doğruluk (accuracy) yanılsamasını önlemek |
| Eksiklik, Kapsam ve Drift | Missingness oranı, gözlem kapsamı, raporlama yanlılığı, mevsimsel drift | Veri boşluğunda çekimser kalma (`ABSTENTION` / `INSUFFICIENT_DATA`) |
