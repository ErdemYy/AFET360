# AFET360 — Belirsizlik Çerçevesi ve Olasılıksal Kalibrasyon

**Sürüm:** 1.0 (Phase FL-0)  
**Tarih:** 12 Aralık 2026  
**İlgili Politika:** [Bilimsel Sınırlar](../SCIENTIFIC_BOUNDARIES.md) · [Doğrulama Protokolü](FLOOD_VALIDATION_PROTOCOL.md)

---

## 1. Altı Temel Belirsizlik Kaynağı

Taşkın modellemesinde tek bir nokta tahmini (ör. "su derinliği 1,4 m" veya "olasılık %82") bilimsel olarak eksik ve yanıltıcıdır. AFET360 Sel Modülü aşağıdaki altı belirsizlik kaynağını açıkça ayırır ve her ürün katmanında raporlar:

| # | Belirsizlik Kaynağı | Fiziksel / Veri Kökeni | AFET360 Temsil Yöntemi |
| --- | --- | --- | --- |
| **U1** | **Meteorolojik Belirsizlik** | Konvektif yağış konum/şiddet hatası, kaba grid yumuşatması (ERA5 63 mm vs. yerel >300 mm), NWP başlangıç koşulu sapması | Topluluk dağılımı (ensemble spread), yüzdelik bantlar (`p10 / p50 / p90`), kaynak çözünürlük uyarısı |
| **U2** | **Hidrolojik Parametre Belirsizliği** | Yağış-akış (GR4J/HBV) parametre eş-sonuçluluğu (equifinality), baraj regülasyonu bilinmezliği | Parametre topluluğu (GLUE / bootstrap), `regulated_basin` bayrağı |
| **U3** | **Arazi / DEM Belirsizliği** | GLO-30 DSM dikey hatası (±1–4 m), bitki örtüsü/bina yüksekliği, nehir batimetrisi eksikliği | DEM çözünürlük & dikey doğruluk metadata'sı, HAND duyarlılık aralığı |
| **U4** | **Gözlem Belirsizliği** | SAR gölge/layover, kentsel çift-yansıma, 6–12 gün geçiş aralığı, GFM algoritmaları arası uyumsuzluk | GFM topluluk olasılığı (`flood_likelihood`), `exclusion_mask`, `observation_status` |
| **U5** | **Model ve Yapısal Belirsizlik** | Farklı model aileleri (Lojistik, RF, LightGBM, GloFAS) arasındaki yapısal ayrışma | Çok-modelli aralık, k-kat havza-blok varyansı, konformal/bootstrap tahmin aralıkları |
| **U6** | **Mekânsal Transfer Belirsizliği** | Eğitim havzası dışındaki yeni iklim/topografya bölgelerine (OOD) aktarım hatası | Alan-dışı (OOD) uzaklık bayrağı, görülmemiş bölge holdout hata bandı |

---

## 2. Kalibrasyon ve Yayın Kapısı

1. **Kalibre Edilmemiş Yüzde Yasağı:** `docs/SCIENTIFIC_BOUNDARIES.md` uyarınca, tutulmuş test setinde güvenilirlik diyagramı ve ECE ile doğrulanmamış hiçbir ham model skoru "taşkın olasılığı (%)" olarak yayımlanamaz.
2. **Kalibrasyon Yöntemleri:**
   - İkili sınıflandırma (duyarlılık / eşik aşımı): Bağımsız kalibrasyon diliminde **Platt Scaling** (küçük örneklemde aşırı öğrenmeye karşı güvenli) veya **Isotonic Regression** (yeterli örneklem varsa).
   - Sürekli debi öngörüsü: Topluluk yayılımı düzeltmesi (EMOS / Quantile Regression / Conformal Prediction) ile %50 ve %90 tahmin aralıkları.
3. **Çekinme (Abstention) Politikası:**
   - Gözlem kapsamı yetersizse → `INSUFFICIENT_DATA`
   - Geçerli doğrulanmış model yoksa → `NOT_AVAILABLE`
   - Alan-dışı (OOD) veya baraj-regüle havzada kalibrasyonsuz tahmin → açık `LOW_CONFIDENCE_OOD` veya `REGULATED_BASIN_UNCERTAIN` uyarısı.
