# AFET360 — MODEL-00 Zamansal Semantik ve Veri Sızıntısı (Temporal Leakage) Denetim Raporu

**Tarih:** 29 Aralık 2026  
**Referans Sözleşme:** `docs/TEMPORAL_SEMANTICS.md` · `docs/SCIENTIFIC_BOUNDARIES.md`

---

## 1. Sekiz Afette Strict As-Of ve Zaman Sızıntısı Denetimi

| Afet | Mevcut Veri Zaman Semantiği | `strict_as_of_eligible` | Başlıca Sızıntı Riskleri | MODEL-01 Zorunlu Koruma Mekanizması |
| --- | --- | :---: | --- | --- |
| **Deprem** | Katalog revizyonları (USGS/EMSC/ISC) olay sonrası güncellenir; ISC bülteni 2–3 yıl gecikmelidir | `false` | (1) Gelecek revizyonla düzeltilmiş büyüklüğün $t_0$'da biliniyormuş gibi kullanılması; (2) Eğitim/test sınırında `(e1, e2]` yarı-açık aralığının ihlali; (3) Sabit başlangıçlı çok-adımlı yerine tek-adım koşullu değerlendirmenin tahmin gibi sunulması | Yarı-açık `(t_0, t_0 + \Delta t]` pencere; yalnız `t <= t_0` katalog verisiyle fit; revizyon zaman damgası yoksa `RETROSPECTIVE_NOT_AS_OF` etiketi zorunlu |
| **Sel ve Taşkın** | Statik havza + 2 tarihsel CEMS olayı | `false` | Olay sonrası uydu haritalamasının veya olay günü toplam yağışının ön-tahmin girdisi gibi kullanılması | Dinamik modelde feature cutoff `t_cutoff < t_onset`; statik duyarlılıkta yalnızca olay öncesi arazi/havza özellikleri |
| **Heyelan** | Statik 1.211 iz + 5 tarihsel yağış epizotu (ERA5 reanalysis) | `false` | (1) Olay sonrası çekilen arazi örtüsü/DEM'in olay öncesi gibi kullanılması; (2) Reanalysis verisinin gerçek zamanlı tahmin gibi sunulması | Statik duyarlılıkta tarihsiz mekânsal ayrım (`STATIC_SUSCEPTIBILITY`); tetiklenme modelinde `t_cutoff <= t_onset - 24h` embargo |
| **Meteoroloji** | NOAA S3 `Last-Modified` ilk yayın zamanı değildir; Open-Meteo canlı tahmininde `forecast_initialized_at` belirsizdir | `false` | (1) `retrieved_at` zamanının `forecast_initialized_at` yerine konması; (2) 1991–2020 yüzdelik/klimatoloji fit'ine test yılı gözlemlerinin sızması | `retrieved_at != forecast_initialized_at` kuralı; klimatoloji ve EMOS/QM parametreleri **yalnızca training set** üzerinde fit edilir; Zhang et al. (2005) leave-one-year-out bootstrap korunur |
| **Kuraklık** | ERA5-Land aylık reanalysis (`1989–2025`); 1991–2020 referans fit dondurulmuş, 2021–2025 değerlendirme ayrılmış | `RETROSPECTIVE` (`false` for live as-of) | (1) **Hareketli pencere sızıntısı (en kritik):** SPI-12/SPEI-12/SRI-12 hedefleri 12 aylık örtüşen pencereler içerir; `t` ve `t+1` arasında 11 ay ortaktır! (2) Tüm seri üzerinden Gamma/Log-Logistic/scaler fit edilmesi | **Temporal embargo zorunlu:** Lead-time $L$ ve pencere $k$ için eğitim-test arasında en az $\max(L, k-1)$ ay embargo veya kesin `1991–2020` train / `2021–2025` test ayrımı; tüm dağılım ve ölçekleyiciler yalnız `<= 2020-12` verisiyle fit edilir |
| **Çığ** | 3 kış epizodu saatlik ERA5-Land + 1850s–2009 olaylar | `false` | Epizot dönemi özetinin olay öncesi tetikleyici bağlamı gibi kullanılması (`EPISODE_PERIOD_SUMMARY` ≠ `CO_TEMPORAL_TRIGGER_CONTEXT`) | AV-5R ayrımı korunur; olay zamanından önceki `6/12/24/48/72` saatlik pencere kesin kesilir |
| **Tsunami** | Tarihsel katalog + 2017/2020 moment tensörleri | `false` | Olay sonrası nihai GCMT moment tensörünün erken uyarı anında ($t_0 + 2$ dk) biliniyormuş gibi değerlendirilmesi | Fiziksel hindcast (`RETROSPECTIVE_HINDCast`) ile gerçek zamanlı erken uyarı kesin ayrılır |
| **Orman Yangını** | Kaggle 8.189 VIIRS çifti (Muğla 2021–2025); `as_of_eligible=false` | `false` | (1) Aynı çok-günlü yangın epizodunun bir gününün train, ertesi gününün test setine düşmesi; (2) Günlük maksimum sıcaklığın sabahki yangın başlangıcı için kullanılması | **Olay-gruplu (fire-episode clustered) + kronolojik yıl ayrımı** (örn. 2021–2023 train, 2024 val, 2025 test) + minimum 72 saatlik temporal embargo + `t_cutoff` öncesi meteoroloji |

---

## 2. Değişmez Zaman Sızıntısı Kuralları (MODEL-01 Ön Koşulu)

1. `published_at` veya `forecast_initialized_at` asla uydurulmaz; `retrieved_at` asla yayın/başlatma zamanı yerine geçmez.
2. Tüm normalizasyon, imputer, dağılım fit'i (Gamma, Log-Logistic, Quantile Mapping), PCA ve eşik seçimi **strictly training-only** yapılır.
3. Kronolojik zaman serisi modellerinde **random split kesinlikle yasaktır**.
4. Örtüşen pencereli serilerde (SPI-3/6/12/24, öncül yağış, çok-günlü yangın/artçı dizileri) **temporal embargo** zorunludur.
