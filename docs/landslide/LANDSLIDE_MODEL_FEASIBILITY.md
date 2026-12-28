# AFET360 — Heyelan Modelleme Fizibilitesi (LS-5 & LS-6 Araştırma Taslağı)

**Tarih:** 15 Aralık 2026 · **LS-0 Kuralı:** Gerçek model eğitimi yapılmaz (`MODEL_NOT_TRAINED`). AHP veya ağırlıklı çakıştırma (weighted overlay) çıktısı asla doğrulanmış risk olasılığı olarak sunulmaz; geoteknik parametreler varsayılarak ulusal Newmark/TRIGRS sonucu üretilmez.

## 1. Yöntem Aileleri Karşılaştırması

| Aile | Aday Yöntemler | Veri Gereksinimi | Ölçek & Birim | CPU / Disk Maliyeti | Bilimsel Varsayım & Sınır | LS-5/LS-6 Önerisi |
| --- | --- | --- | --- | --- | --- | --- |
| **İstatistiksel** | Frequency Ratio (FR), Information Value (IV), Weights of Evidence (WoE), Logistic Regression (LR), GAM | Lisanslı envanter + DEM + litoloji/örtü | Yamaç birimi veya 30–90 m raster | Çok düşük (CPU-only, dakika ölçeği) | WoE koşullu bağımsızlık varsayar; LR doğrusal logit; yorumlanabilirliği yüksek | **LS-5 zorunlu referans baseline'ları (LR + GAM + FR)** |
| **Makine Öğrenmesi** | Random Forest, XGBoost, LightGBM, SVM | Lisanslı envanter + çoklu şartlandırıcı faktör | Yamaç birimi (birincil) + 30 m pilot | Düşük–Orta (CPU-only, LightGBM/RF < 2 GiB RAM) | Mekânsal otokorelasyona aşırı uyum riski; kalibrasyon ve PU farkındalığı şart | **LS-5 birincil adaylar: LightGBM & Random Forest** (SVM yalnız küçük altkümelerde) |
| **Fiziksel (Sığ Stabilite)** | Infinite Slope ($F_s$), TRIGRS (Baum et al., 2008), Newmark Displacement (Jibson, 2011) | Toprak kalınlığı, $c'$, $\phi'$, $\gamma$, hidrolik iletkenlik $K_s$, PGA/Arias şiddeti | Yerel havza / yüksek çözünürlüklü DEM (≤ 10–30 m) | Orta–Yüksek (geçici sızma çözücüleri ağır) | **Türkiye geneli doğrulanmış $c', \phi'$ ve toprak derinliği haritası YOKTUR.** Parametre varsayımıyla ulusal sonuç üretilemez | **Ulusal üretim için UYGUN DEĞİL**; yalnız saha geoteknik verisi bulunan yerel araştırma vakalarında koşullu deney |
| **Tetikleyici Modelleri** | Yağış I-D eşikleri (Guzzetti et al., 2008), öncül yağış, toprak nemi, sismik PGA göstergesi, kar erimesi | Tarihli olay envanteri + saatlik/günlük yağış (ERA5-Land, IMERG, MGM) veya ShakeMap PGA | Bölgesel / havza | Düşük (CPU-only) | Eşik aşımı kesin heyelan garantisi değildir; yüksek yanlış alarm oranı | **LS-6 birincil araştırma odağı** (tarihli Doğu Karadeniz & Kahramanmaraş envanterleriyle) |

## 2. Yasaklı Kısayollar

1. **AHP / Heuristic Weighted Overlay:** Uzman puanlamasıyla üretilen indeksler doğrulanmış duyarlılık veya risk olasılığı olarak sunulamaz.
2. **Parametre Varsayımlı Ulusal Fiziksel Model:** SoilGrids 2.0 (250 m yüzey tekstürü), kohezyon ($c'$), içsel sürtünme açısı ($\phi'$) veya anakaya derinliği yerine geçmez.
3. **Eğim-Only Harita:** Yalnız eğim eşiği kesilerek "heyelan risk haritası" üretilemez; eğim yalnızca en basit referans baseline (null benchmark) olarak kullanılır.
